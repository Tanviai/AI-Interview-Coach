from datetime import datetime, timezone
import json
import re
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy.sql import func
from app.models.interview import Interview, InterviewQuestion
from app.models.resume import Resume
from app.models.user import User, Profile
from app.schemas.interview import InterviewStart
from app.services.ai_provider import AIProviderService
from app.services.prompt_builder import PromptBuilderService
from app.services.question_bank import get_questions_for_interview, OFFLINE_QUESTION_BANK
from app.services.star_evaluator import evaluate_star
from app.services.evaluation_service import EvaluationService
from app.services.llm_service import LLMService

class InterviewEngineService:
    @staticmethod
    def get_total_questions(duration: int) -> int:
        """Determines the number of mock questions based on selected duration."""
        if duration <= 15:
            return 3
        elif duration <= 30:
            return 5
        elif duration <= 45:
            return 7
        return 9

    @classmethod
    def start_session(cls, db: Session, user_id: int, setup: InterviewStart) -> Interview:
        """Initializes a new mock interview session and generates the first question."""
        # 1. Fetch active resume if it exists
        resume = db.query(Resume).filter(Resume.user_id == user_id).first()
        resume_id = resume.id if resume else None
        
        total_q = cls.get_total_questions(setup.duration)

        # 2. Create Interview Session row
        exp_level = getattr(setup, "experience_level", "Mid-level") or "Mid-level"
        db_session = Interview(
            user_id=user_id,
            resume_id=resume_id,
            type=setup.interview_type,
            role=setup.role,
            company=setup.company,
            difficulty=setup.difficulty,
            experience_level=exp_level,
            duration_minutes=setup.duration,
            persona=setup.persona,
            status="in_progress"
        )
        db.add(db_session)
        db.commit()
        db.refresh(db_session)

        # 3. Generate first conversational question with TTS audio
        first_q_data = LLMService.generate_first_question(
            session=db_session,
            resume_data=resume.parsed_data if resume else None
        )

        # 4. Save first question row to DB
        db_question = InterviewQuestion(
            interview_id=db_session.id,
            question_number=1,
            question_text=first_q_data["question_text"],
            question_audio_url=first_q_data.get("question_audio_url"),
            is_follow_up=False,
            follow_up_context=None,
            grounding_mode=first_q_data.get("grounding_mode", "general_knowledge"),
            retrieved_sources=first_q_data.get("retrieved_sources")
        )
        db.add(db_question)
        db.commit()
        db.refresh(db_session)

        return db_session

    @classmethod
    def submit_answer(
        cls,
        db: Session,
        session_id: int,
        user_id: int,
        question_id: int,
        answer: str,
        audio_url: Optional[str] = None,
        video_url: Optional[str] = None,
        transcription_status: Optional[str] = None,
        video_analytics: Optional[Dict[str, Any]] = None,
        audio_analytics: Optional[Dict[str, Any]] = None,
        recording_consent: bool = False
    ) -> Dict[str, Any]:
        """Submits candidate's response, analyzes it with STAR and domain scoring, and generates next question."""
        # 1. Fetch Session
        session = db.query(Interview).filter(Interview.id == session_id, Interview.user_id == user_id).first()
        if not session:
            raise ValueError("Interview session not found.")
        
        if session.status == "completed":
            raise ValueError("Cannot submit answers to a completed session.")

        # 2. Fetch Question
        question = db.query(InterviewQuestion).filter(
            InterviewQuestion.id == question_id, 
            InterviewQuestion.interview_id == session_id
        ).first()
        if not question:
            raise ValueError("Question not found in this session.")

        if question.user_answer is not None and not video_url:
            raise ValueError("This question has already been answered.")

        total_questions = cls.get_total_questions(session.duration_minutes)

        # 3. Evaluate answer (STAR analysis + calibrated RAG evaluation rubrics)
        star_result = evaluate_star(answer)

        # Call the new calibrated rubric EvaluationService with RAG grounding
        eval_result = EvaluationService.evaluate_answer(
            question_text=question.question_text,
            user_answer=answer,
            role=session.role,
            interview_type=session.type
        )

        # 4. Update current question row (keeping technical correctness strictly separate from CV & audio analytics)
        question.user_answer = answer
        if audio_url:
            question.audio_url = audio_url
        if video_url:
            question.video_url = video_url
        if transcription_status:
            question.transcription_status = transcription_status
        question.score = eval_result.overall_score
        question.feedback_text = eval_result.summary or f"Overall score: {eval_result.overall_score}/10"
        question.evaluation_json = eval_result.model_dump()
        question.star_analysis = star_result
        question.grounding_mode = eval_result.grounding_mode
        question.retrieved_sources = eval_result.retrieved_sources
        if video_analytics is not None:
            question.video_analytics = video_analytics
        if audio_analytics is not None:
            question.audio_analytics = audio_analytics
        if recording_consent:
            question.recording_consent = True
            session.consent_given = True
        question.answered_at = func.now()

        # 5. Check if finished
        is_finished = question.question_number >= total_questions
        next_question_text = None
        next_question_id = None
        next_question_audio_url = None
        is_follow_up = False
        follow_up_context = None

        if not is_finished:
            next_q_num = question.question_number + 1

            next_q_data = LLMService.generate_next_conversational_question(
                db=db,
                session=session,
                current_question_number=question.question_number,
                total_questions=total_questions,
                last_answer=answer,
                last_score=question.score
            )

            next_question_text = next_q_data["question_text"]
            next_question_audio_url = next_q_data.get("question_audio_url")
            is_follow_up = next_q_data.get("is_follow_up", False)
            follow_up_context = next_q_data.get("follow_up_context")

            # Save next question row to DB with RAG grounding
            next_question_row = InterviewQuestion(
                interview_id=session_id,
                question_number=next_q_num,
                question_text=next_question_text,
                question_audio_url=next_question_audio_url,
                is_follow_up=is_follow_up,
                follow_up_context=follow_up_context,
                grounding_mode=next_q_data.get("grounding_mode", "general_knowledge"),
                retrieved_sources=next_q_data.get("retrieved_sources")
            )
            db.add(next_question_row)
            db.commit()
            db.refresh(next_question_row)
            next_question_id = next_question_row.id

        else:
            db.commit()

        progress = (question.question_number / total_questions) * 100

        return {
            "evaluation_summary": question.feedback_text,
            "score": question.score,
            "star_analysis": star_result,
            "evaluation_result": eval_result.model_dump(),
            "video_analytics": video_analytics,
            "audio_analytics": audio_analytics,
            "next_question": next_question_text,
            "next_question_id": next_question_id,
            "next_question_audio_url": next_question_audio_url,
            "is_follow_up": is_follow_up,
            "follow_up_context": follow_up_context,
            "grounding_mode": eval_result.grounding_mode,
            "retrieved_sources": eval_result.retrieved_sources,
            "progress": progress,
            "is_finished": is_finished
        }

    @classmethod
    def finish_session(cls, db: Session, session_id: int, user_id: int) -> Interview:
        """Closes the session, aggregates overall & STAR scores, and generates the final report."""
        session = db.query(Interview).filter(Interview.id == session_id, Interview.user_id == user_id).first()
        if not session:
            raise ValueError("Interview session not found.")
        
        if session.status == "completed":
            return session

        questions = db.query(InterviewQuestion).filter(
            InterviewQuestion.interview_id == session_id
        ).order_by(InterviewQuestion.question_number.asc()).all()

        answered_q = [q for q in questions if q.user_answer is not None]
        if not answered_q:
            raise ValueError("Cannot finish an interview with no answers submitted.")

        # Compute average STAR score across answered questions
        star_scores = []
        rel_scores, tech_cat_scores, concept_scores, comp_scores, comm_cat_scores, struct_scores = [], [], [], [], [], []
        aggregated_strengths: List[str] = []
        aggregated_weaknesses: List[str] = []
        aggregated_missing: List[str] = []
        aggregated_suggestions: List[str] = []
        sample_improved_answers: List[Dict[str, Any]] = []

        # Aggregate Phase 4 Audio & Video analytics separately from technical scores
        wpm_vals, filler_counts, filler_rates, pause_counts, pause_durations, speak_durs, consistency_scores = [], [], [], [], [], [], []
        combined_filler_map: Dict[str, int] = {}
        total_interruptions = 0
        audio_suggestions: List[str] = []

        face_vis_vals, cam_align_vals, cam_gaze_vals, posture_stab_vals, visual_scores = [], [], [], [], []
        visual_observations: List[str] = []
        visual_suggestions: List[str] = []
        head_orient_labels: List[str] = []
        posture_labels: List[str] = []

        for q in answered_q:
            if q.star_analysis and isinstance(q.star_analysis, dict):
                star_scores.append(q.star_analysis.get("star_score", 60.0))
            else:
                star_scores.append(60.0)

            ev = q.evaluation_json if isinstance(q.evaluation_json, dict) else {}
            cats = ev.get("category_scores") if isinstance(ev.get("category_scores"), dict) else {}
            q_score_10 = float(q.score or 7.0)
            rel_scores.append(float(cats.get("relevance", q_score_10)))
            tech_cat_scores.append(float(cats.get("technical_correctness", q_score_10)))
            concept_scores.append(float(cats.get("conceptual_understanding", q_score_10)))
            comp_scores.append(float(cats.get("completeness", q_score_10)))
            comm_cat_scores.append(float(cats.get("communication_quality", q_score_10)))
            struct_scores.append(float(cats.get("answer_structure", q_score_10)))

            for item in ev.get("strengths", []):
                if item not in aggregated_strengths:
                    aggregated_strengths.append(item)
            for item in ev.get("weaknesses", []):
                if item not in aggregated_weaknesses:
                    aggregated_weaknesses.append(item)
            for item in ev.get("missing_concepts", []):
                if item not in aggregated_missing:
                    aggregated_missing.append(item)
            for item in ev.get("suggestions", []):
                if item not in aggregated_suggestions:
                    aggregated_suggestions.append(item)

            sample_ans = ev.get("improved_sample_answer") or q.ideal_answer
            if sample_ans:
                sample_improved_answers.append({
                    "question_number": q.question_number,
                    "question_text": q.question_text,
                    "improved_answer": sample_ans
                })

            aa = q.audio_analytics if isinstance(q.audio_analytics, dict) else None
            if aa and aa.get("status") in ("completed", "text_only"):
                if aa.get("words_per_minute", 0) > 0:
                    wpm_vals.append(float(aa["words_per_minute"]))
                filler_counts.append(int(aa.get("filler_word_count", 0)))
                filler_rates.append(float(aa.get("filler_rate_pct", 0.0)))
                pause_counts.append(int(aa.get("long_pauses_count", 0)))
                pause_durations.append(float(aa.get("longest_pause_seconds", 0.0)))
                speak_durs.append(float(aa.get("speaking_duration_seconds", 0.0)))
                if aa.get("speaking_consistency_score", 0) > 0:
                    consistency_scores.append(float(aa["speaking_consistency_score"]))
                total_interruptions += int(aa.get("speech_interruptions_count", 0))
                for fw, cnt in (aa.get("filler_words_detected") or {}).items():
                    combined_filler_map[fw] = combined_filler_map.get(fw, 0) + int(cnt)
                for s_item in aa.get("suggestions", []):
                    if s_item not in audio_suggestions:
                        audio_suggestions.append(s_item)

            va = q.video_analytics if isinstance(q.video_analytics, dict) else None
            if va and va.get("status") == "completed":
                face_vis_vals.append(float(va.get("face_visibility_pct", 0.0)))
                orient = va.get("head_orientation") or {}
                cam_align_vals.append(float(orient.get("camera_aligned_pct", 0.0)))
                if orient.get("orientation_label"):
                    head_orient_labels.append(orient["orientation_label"])
                cam_gaze_vals.append(float(va.get("camera_gaze_pct", 0.0)))
                posture = va.get("posture") or {}
                posture_stab_vals.append(float(posture.get("posture_stability_score", 0.0)))
                if posture.get("shoulder_alignment"):
                    posture_labels.append(posture["shoulder_alignment"])
                visual_scores.append(float(va.get("visual_presence_score", 0.0)))
                for obs in va.get("observations", []):
                    if obs not in visual_observations:
                        visual_observations.append(obs)
                for vs in va.get("suggestions", []):
                    if vs not in visual_suggestions:
                        visual_suggestions.append(vs)

        avg_star_score = sum(star_scores) / len(star_scores) if star_scores else 65.0
        avg_rel_pct = round((sum(rel_scores) / len(rel_scores)) * 10.0, 1) if rel_scores else 70.0
        avg_tech_pct = round((sum(tech_cat_scores + concept_scores) / max(1, len(tech_cat_scores) + len(concept_scores))) * 10.0, 1)
        avg_comp_pct = round((sum(comp_scores) / len(comp_scores)) * 10.0, 1) if comp_scores else 70.0
        avg_comm_pct = round((sum(comm_cat_scores + struct_scores) / max(1, len(comm_cat_scores) + len(struct_scores))) * 10.0, 1)

        avg_wpm = round(sum(wpm_vals) / len(wpm_vals), 1) if wpm_vals else None
        speaking_metrics = {
            "analyzed_responses": len(wpm_vals),
            "avg_words_per_minute": avg_wpm or 0.0,
            "pacing_assessment": (
                "Optimal (105-165 WPM)" if (avg_wpm and 105 <= avg_wpm <= 165)
                else ("Fast (>165 WPM)" if (avg_wpm and avg_wpm > 165)
                else ("Measured (<105 WPM)" if avg_wpm else "Audio metrics unavailable"))
            ),
            "total_speaking_duration_sec": round(sum(speak_durs), 1),
            "total_filler_words": sum(filler_counts),
            "avg_filler_rate_pct": round(sum(filler_rates) / len(filler_rates), 1) if filler_rates else 0.0,
            "filler_breakdown": combined_filler_map,
            "total_long_pauses": sum(pause_counts),
            "longest_pause_sec": round(max(pause_durations, default=0.0), 2),
            "total_speech_interruptions": total_interruptions,
            "speaking_consistency_score": round(sum(consistency_scores) / len(consistency_scores), 1) if consistency_scores else 0.0,
            "suggestions": audio_suggestions[:4]
        }

        visual_metrics = {
            "analyzed_videos": len(visual_scores),
            "avg_visual_presence_score": round(sum(visual_scores) / len(visual_scores), 1) if visual_scores else 0.0,
            "avg_face_visibility_pct": round(sum(face_vis_vals) / len(face_vis_vals), 1) if face_vis_vals else 0.0,
            "avg_camera_alignment_pct": round(sum(cam_align_vals) / len(cam_align_vals), 1) if cam_align_vals else 0.0,
            "avg_camera_gaze_pct": round(sum(cam_gaze_vals) / len(cam_gaze_vals), 1) if cam_gaze_vals else 0.0,
            "avg_posture_stability_score": round(sum(posture_stab_vals) / len(posture_stab_vals), 1) if posture_stab_vals else 0.0,
            "dominant_head_orientation": max(set(head_orient_labels), key=head_orient_labels.count) if head_orient_labels else "Not Assessed",
            "dominant_posture_alignment": max(set(posture_labels), key=posture_labels.count) if posture_labels else "Not Assessed",
            "observations": visual_observations[:5],
            "suggestions": visual_suggestions[:4],
            "disclaimer": (
                "Observable camera framing, head orientation, gaze direction, and posture metrics only; "
                "does not measure psychological confidence, personality, or honesty."
            )
        }

        category_averages = {
            "relevance": round(sum(rel_scores) / len(rel_scores), 1) if rel_scores else 7.0,
            "technical_correctness": round(sum(tech_cat_scores) / len(tech_cat_scores), 1) if tech_cat_scores else 7.0,
            "conceptual_understanding": round(sum(concept_scores) / len(concept_scores), 1) if concept_scores else 7.0,
            "completeness": round(sum(comp_scores) / len(comp_scores), 1) if comp_scores else 7.0,
            "communication_quality": round(sum(comm_cat_scores) / len(comm_cat_scores), 1) if comm_cat_scores else 7.0,
            "answer_structure": round(sum(struct_scores) / len(struct_scores), 1) if struct_scores else 7.0,
        }

        # Transcript data
        transcript_data = []
        for q in answered_q:
            transcript_data.append({
                "question_number": q.question_number,
                "question_text": q.question_text,
                "user_answer": q.user_answer,
                "score": q.score,
                "feedback_text": q.feedback_text
            })

        report_data: Dict[str, Any] = {}
        try:
            if AIProviderService.is_ai_active():
                prompts = PromptBuilderService.build_report_prompt(
                    role=session.role,
                    company=session.company,
                    interview_type=session.type,
                    difficulty=session.difficulty,
                    transcript=transcript_data
                )
                raw_report = AIProviderService.get_llm_response(prompts["system"], prompts["user"])
                if raw_report.startswith("```"):
                    raw_report = re.sub(r"^```(?:json)?\n", "", raw_report)
                    raw_report = re.sub(r"\n```$", "", raw_report)
                report_data = json.loads(raw_report.strip())
            else:
                scores = [q.score for q in answered_q if q.score is not None]
                avg_10 = sum(scores) / len(scores) if scores else 7.0
                # Technical accuracy remains strictly isolated from speaking/visual cues
                report_data = {
                    "overall_score": round(avg_10 * 10, 1),
                    "communication_score": avg_comm_pct,
                    "technical_score": avg_tech_pct,
                    "confidence_score": visual_metrics["avg_visual_presence_score"] or speaking_metrics["speaking_consistency_score"] or round(min((avg_10 - 0.3) * 10, 90.0), 1),
                    "summary": (
                        f"Completed {len(answered_q)}-question {session.type} mock interview for {session.role} "
                        f"({session.experience_level}) at {session.company}. Technical knowledge averaged {avg_tech_pct}%, "
                        f"answer relevance {avg_rel_pct}%, and answer completeness {avg_comp_pct}%."
                    ),
                    "strengths": aggregated_strengths[:5] or [
                        "Clear structure addressing core question intent",
                        "Consistent articulation of concepts"
                    ],
                    "weaknesses": aggregated_weaknesses[:5] or [
                        "Include deeper architecture trade-offs and edge cases",
                        "Quantify production outcomes cleanly"
                    ],
                    "recommendations": (aggregated_suggestions + audio_suggestions + visual_suggestions)[:6] or [
                        "Practice structuring behavioral examples with STAR metrics",
                        "Review core missing technical concepts highlighted per question"
                    ]
                }
        except Exception as e:
            print(f"Error compiling report: {e}")
            scores = [q.score for q in answered_q if q.score is not None]
            avg_10 = sum(scores) / len(scores) if scores else 7.0
            report_data = {
                "overall_score": round(avg_10 * 10, 1),
                "communication_score": avg_comm_pct,
                "technical_score": avg_tech_pct,
                "confidence_score": 72.0,
                "summary": f"Completed {len(answered_q)}-question mock interview session.",
                "strengths": aggregated_strengths[:4] or ["Completed session successfully", "Good communication"],
                "weaknesses": aggregated_weaknesses[:4] or ["Gaps in detail", "Add more metrics"],
                "recommendations": (aggregated_suggestions + audio_suggestions)[:4] or ["Review transcript feedback", "Practice with STAR framework"]
            }

        # Enforce technical correctness stays strictly separate from speaking/visual analytics
        report_data["technical_score"] = float(report_data.get("technical_score") or avg_tech_pct)
        report_data["relevance_score"] = avg_rel_pct
        report_data["completeness_score"] = avg_comp_pct
        report_data["category_averages"] = category_averages
        report_data["star_score"] = round(avg_star_score, 1)
        report_data["speaking_metrics"] = speaking_metrics
        report_data["visual_metrics"] = visual_metrics
        report_data["areas_for_improvement"] = aggregated_missing[:8] or report_data.get("weaknesses", [])
        report_data["sample_improved_answers"] = sample_improved_answers
        report_data["privacy_notice"] = (
            "Recordings are stored strictly for private candidate review and can be permanently deleted per-question or per-session at any time."
        )

        # Update Session Row
        session.status = "completed"
        session.completed_at = func.now()
        session.overall_score = float(report_data.get("overall_score", 75.0))
        session.star_score = round(avg_star_score, 1)
        session.communication_score = float(report_data.get("communication_score", 75.0))
        session.technical_score = float(report_data.get("technical_score", 75.0))
        session.confidence_score = float(report_data.get("confidence_score", 75.0))
        session.summary = report_data.get("summary", "")
        session.report_json = report_data

        # GAMIFICATION & STREAKS UPDATE
        profile = db.query(Profile).filter(Profile.user_id == user_id).first()
        if profile:
            profile.streak_count = (profile.streak_count or 0) + 1
            profile.last_activity_date = func.now()
            db.add(profile)

        db.commit()
        db.refresh(session)
        return session

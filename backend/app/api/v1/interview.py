import os
import hmac
import hashlib
import time
from fastapi import APIRouter, Depends, HTTPException, status, Response, UploadFile, File, Form, Header, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from app.core.config import settings
from app.core import security
from app.db.session import get_db
from app.models.interview import Interview, InterviewQuestion
from app.models.user import User
from app.schemas.interview import (
    InterviewStart,
    InterviewStartOut,
    AnswerIn,
    AnswerOut,
    InterviewFinishIn,
    InterviewSessionOut,
    InterviewHistoryOut,
    InterviewReportOut
)
from app.schemas.evaluation import VideoRecordUploadOut, QuestionFeedbackOut, EvaluationResult, CategoryScores
from app.services.interview_engine import InterviewEngineService
from app.services.speech_service import SpeechService
from app.services.audio_service import AudioService
from app.services.video_service import VideoService
from app.services.evaluation_service import EvaluationService
from app.services.pdf_generator import generate_interview_pdf
from app.api.deps import get_current_user

router = APIRouter(prefix="/interview", tags=["interview"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "uploads")
RECORDINGS_DIR = os.path.join(UPLOAD_DIR, "recordings")
os.makedirs(RECORDINGS_DIR, exist_ok=True)

ALLOWED_EXTENSIONS = {".webm", ".mp4", ".mkv", ".mov", ".ogg", ".wav", ".mp3"}
MEDIA_TOKEN_TTL_SEC = 7200  # 2 hours for signed media playback URLs


def _sign_media_token(question_id: int, user_id: int, media_type: str, expires_at: Optional[int] = None) -> str:
    exp = expires_at or (int(time.time()) + MEDIA_TOKEN_TTL_SEC)
    payload = f"{question_id}:{user_id}:{media_type}:{exp}"
    sig = hmac.new(settings.SECRET_KEY.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{exp}.{sig}"


def _verify_media_token(token: str, question_id: int, user_id: int, media_type: str) -> bool:
    try:
        exp_str, sig = token.split(".", 1)
        exp = int(exp_str)
        if exp < int(time.time()):
            return False
        expected = _sign_media_token(question_id, user_id, media_type, expires_at=exp)
        return hmac.compare_digest(token, expected)
    except Exception:
        return False


def _resolve_safe_recording_path(stored_ref: Optional[str]) -> Optional[str]:
    """Resolves stored reference cleanly inside RECORDINGS_DIR without leaking or allowing path traversal."""
    if not stored_ref:
        return None
    clean_ref = stored_ref.replace("rec_file:", "").strip()
    basename = os.path.basename(clean_ref)
    if not basename:
        return None
    candidate = os.path.abspath(os.path.join(RECORDINGS_DIR, basename))
    if not candidate.startswith(os.path.abspath(RECORDINGS_DIR)):
        return None
    return candidate


def _delete_stored_media_files(question: InterviewQuestion) -> bool:
    removed = False
    for ref in (question.video_url, question.audio_url):
        path = _resolve_safe_recording_path(ref)
        if path and os.path.exists(path):
            try:
                os.remove(path)
                removed = True
            except Exception as e:
                print(f"[Privacy] Failed removing recording file: {e}")
    return removed


def _build_protected_media_url(question_id: int, user_id: int, media_type: str, stored_ref: Optional[str]) -> Optional[str]:
    if not stored_ref:
        return None
    token = _sign_media_token(question_id, user_id, media_type)
    return f"/api/v1/interview/question/{question_id}/recording/media?media_type={media_type}&access={token}"


def _serialize_question(q: InterviewQuestion, user_id: int) -> Dict[str, Any]:
    return {
        "id": q.id,
        "question_number": q.question_number,
        "question_text": q.question_text,
        "question_audio_url": q.question_audio_url,
        "is_follow_up": q.is_follow_up or False,
        "follow_up_context": q.follow_up_context,
        "user_answer": q.user_answer,
        "audio_url": _build_protected_media_url(q.id, user_id, "audio", q.audio_url),
        "video_url": _build_protected_media_url(q.id, user_id, "video", q.video_url),
        "transcription_status": q.transcription_status,
        "score": q.score,
        "feedback_text": q.feedback_text,
        "star_analysis": q.star_analysis,
        "evaluation_json": q.evaluation_json,
        "video_analytics": q.video_analytics,
        "audio_analytics": q.audio_analytics,
        "recording_consent": bool(getattr(q, "recording_consent", False)),
        "grounding_mode": q.grounding_mode or "general_knowledge",
        "retrieved_sources": q.retrieved_sources or [],
    }


def _build_report_payload(session: Interview, questions: List[InterviewQuestion], user_id: int) -> Dict[str, Any]:
    report_json = session.report_json or {}
    answered = [q for q in questions if q.user_answer is not None]
    serialized_qs = [_serialize_question(q, user_id) for q in answered]

    return {
        "session_id": session.id,
        "role": session.role,
        "company": session.company,
        "interview_type": session.type,
        "difficulty": session.difficulty,
        "experience_level": getattr(session, "experience_level", "Mid-level") or "Mid-level",
        "duration_minutes": session.duration_minutes or 15,
        "created_at": session.created_at,
        "completed_at": session.completed_at,
        "overall_score": session.overall_score or 0.0,
        "star_score": session.star_score or report_json.get("star_score", 0.0),
        "communication_score": session.communication_score or 0.0,
        "technical_score": session.technical_score or 0.0,
        "confidence_score": session.confidence_score or 0.0,
        "relevance_score": float(report_json.get("relevance_score", session.overall_score or 0.0)),
        "completeness_score": float(report_json.get("completeness_score", session.overall_score or 0.0)),
        "category_averages": report_json.get("category_averages", {}),
        "speaking_metrics": report_json.get("speaking_metrics", {}),
        "visual_metrics": report_json.get("visual_metrics", {}),
        "areas_for_improvement": report_json.get("areas_for_improvement", report_json.get("weaknesses", [])),
        "sample_improved_answers": report_json.get("sample_improved_answers", []),
        "summary": session.summary or "",
        "strengths": report_json.get("strengths", []),
        "weaknesses": report_json.get("weaknesses", []),
        "recommendations": report_json.get("recommendations", []),
        "privacy_notice": report_json.get("privacy_notice"),
        "questions": serialized_qs,
    }

@router.post("/start", response_model=InterviewStartOut, status_code=status.HTTP_201_CREATED)
def start_interview(
    setup: InterviewStart,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Initializes a new mock interview session and returns metadata and the first question."""
    try:
        session = InterviewEngineService.start_session(db, current_user.id, setup)
        
        first_q = db.query(InterviewQuestion).filter(
            InterviewQuestion.interview_id == session.id,
            InterviewQuestion.question_number == 1
        ).first()

        if not first_q:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to generate the initial question."
            )

        total_q = InterviewEngineService.get_total_questions(session.duration_minutes)

        return {
            "session_id": session.id,
            "first_question": first_q.question_text,
            "question_id": first_q.id,
            "question_audio_url": first_q.question_audio_url,
            "role": session.role,
            "company": session.company or "Tech Company",
            "difficulty": session.difficulty,
            "experience_level": getattr(session, "experience_level", "Mid-level") or "Mid-level",
            "persona": session.persona,
            "total_questions": total_q
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start interview session: {str(e)}"
        )

@router.get("/session/{id}", response_model=InterviewSessionOut)
def get_session(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Fetches a current active or completed interview session by ID, validating ownership."""
    session = db.query(Interview).filter(Interview.id == id).first()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
    
    if session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    
    questions = db.query(InterviewQuestion).filter(
        InterviewQuestion.interview_id == id
    ).order_by(InterviewQuestion.question_number.asc()).all()

    curr_q_num = len(questions)
    total_q = InterviewEngineService.get_total_questions(session.duration_minutes)

    return {
        "id": session.id,
        "role": session.role,
        "company": session.company or "Tech Company",
        "difficulty": session.difficulty,
        "experience_level": getattr(session, "experience_level", "Mid-level") or "Mid-level",
        "interview_type": session.type,
        "persona": session.persona,
        "duration_minutes": session.duration_minutes,
        "status": session.status,
        "created_at": session.created_at,
        "current_question_number": curr_q_num,
        "total_questions": total_q,
        "questions": [_serialize_question(q, current_user.id) for q in questions]
    }

@router.post("/answer", response_model=AnswerOut)
def submit_answer_direct(
    answer_data: AnswerIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Submits answer directly with session_id specified in payload."""
    if not answer_data.session_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="session_id is required.")
    return submit_answer(answer_data.session_id, answer_data, current_user, db)

@router.post("/session/{id}/answer", response_model=AnswerOut)
def submit_answer(
    id: int,
    answer_data: AnswerIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Submits answer to current question, evaluates it, and generates next question."""
    try:
        result = InterviewEngineService.submit_answer(
            db=db,
            session_id=id,
            user_id=current_user.id,
            question_id=answer_data.question_id,
            answer=answer_data.answer
        )
        return result
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to submit answer: {str(e)}"
        )

@router.post("/finish", response_model=InterviewReportOut)
def finish_interview_direct(
    finish_data: InterviewFinishIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Finishes interview with session_id specified in payload."""
    return finish_interview(finish_data.session_id, current_user, db)

@router.post("/session/{id}/finish", response_model=InterviewReportOut)
def finish_interview(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Concludes the session, builds the performance assessment, and closes the transcript."""
    try:
        session = InterviewEngineService.finish_session(db, id, current_user.id)
        
        questions = db.query(InterviewQuestion).filter(
            InterviewQuestion.interview_id == id
        ).order_by(InterviewQuestion.question_number.asc()).all()

        return _build_report_payload(session, questions, current_user.id)
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to compile final report: {str(e)}"
        )

@router.get("/history", response_model=List[InterviewHistoryOut])
def get_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves all completed interview sessions for the authenticated user with Phase 4 summary indicators."""
    sessions = db.query(Interview).filter(
        Interview.user_id == current_user.id,
        Interview.status == "completed"
    ).order_by(Interview.created_at.desc()).all()
    
    history = []
    for s in sessions:
        report_json = s.report_json or {}
        speaking = report_json.get("speaking_metrics") or {}
        visual = report_json.get("visual_metrics") or {}
        has_recs = any(
            bool(q.video_url or q.audio_url)
            for q in db.query(InterviewQuestion).filter(InterviewQuestion.interview_id == s.id).all()
        )
        history.append({
            "id": s.id,
            "role": s.role,
            "company": s.company or "Company",
            "created_at": s.created_at,
            "overall_score": s.overall_score,
            "technical_score": s.technical_score,
            "communication_score": s.communication_score,
            "type": s.type,
            "status": s.status,
            "duration_minutes": s.duration_minutes,
            "has_recordings": has_recs,
            "avg_wpm": speaking.get("avg_words_per_minute") if speaking else None,
            "visual_presence_score": visual.get("avg_visual_presence_score") if visual else None
        })
    return history


@router.get("/history/compare")
def compare_interviews(
    session_ids: Optional[str] = Query(None, description="Comma-separated session IDs to compare"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Compares candidate performance trajectories across completed sessions."""
    query = db.query(Interview).filter(
        Interview.user_id == current_user.id,
        Interview.status == "completed"
    )
    if session_ids:
        try:
            ids = [int(x.strip()) for x in session_ids.split(",") if x.strip()]
            if ids:
                query = query.filter(Interview.id.in_(ids))
        except ValueError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid session_ids parameter.")

    sessions = query.order_by(Interview.created_at.asc()).limit(10).all()
    items = []
    for s in sessions:
        rj = s.report_json or {}
        sp = rj.get("speaking_metrics") or {}
        vis = rj.get("visual_metrics") or {}
        items.append({
            "session_id": s.id,
            "role": s.role,
            "company": s.company or "Company",
            "type": s.type,
            "created_at": s.created_at,
            "overall_score": round(s.overall_score or 0.0, 1),
            "technical_score": round(s.technical_score or 0.0, 1),
            "communication_score": round(s.communication_score or 0.0, 1),
            "star_score": round(s.star_score or 0.0, 1),
            "avg_wpm": sp.get("avg_words_per_minute", 0.0),
            "total_filler_words": sp.get("total_filler_words", 0),
            "visual_presence_score": vis.get("avg_visual_presence_score", 0.0),
        })

    delta_overall = 0.0
    if len(items) >= 2:
        delta_overall = round(items[-1]["overall_score"] - items[0]["overall_score"], 1)

    return {
        "sessions_compared": len(items),
        "overall_score_delta": delta_overall,
        "sessions": items
    }

@router.get("/report/{session_id}", response_model=InterviewReportOut)
def get_report(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves the completed mock interview report by session ID, validating ownership."""
    session = db.query(Interview).filter(Interview.id == session_id).first()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
        
    if session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
        
    if session.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Report is not available because the session is still in progress."
        )

    questions = db.query(InterviewQuestion).filter(
        InterviewQuestion.interview_id == session_id
    ).order_by(InterviewQuestion.question_number.asc()).all()

    return _build_report_payload(session, questions, current_user.id)

@router.get("/report/{session_id}/pdf")
def download_report_pdf(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generates and streams a downloadable PDF report for a completed session."""
    report_dict = get_report(session_id, current_user, db)
    
    pdf_buffer = generate_interview_pdf(report_dict)
    pdf_bytes = pdf_buffer.getvalue()
    
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=interview_report_{session_id}.pdf"
        }
    )

@router.post("/question/{question_id}/record", response_model=VideoRecordUploadOut)
async def upload_question_recording(
    question_id: int,
    file: UploadFile = File(...),
    session_id: Optional[int] = Form(None),
    consent_given: bool = Form(False),
    retain_recording: bool = Form(True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Accepts candidate's recorded video response (with explicit privacy consent),
    extracts audio, transcribes speech, runs Phase 4 Video (OpenCV + MediaPipe) and Audio
    communication analytics, evaluates answer with RAG, and enforces file & retention policies.
    """
    # 0. Explicit Consent Validation (Feature 9)
    if not consent_given:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit user recording consent is required before uploading or processing media."
        )

    # 1. Fetch Question and verify ownership
    question = db.query(InterviewQuestion).filter(InterviewQuestion.id == question_id).first()
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview question not found.")

    session = db.query(Interview).filter(Interview.id == question.interview_id).first()
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this interview session.")

    if session.status == "completed":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot upload to a completed session.")

    # 2. Strictly Validate File Extension & MIME Type (Feature 9)
    orig_name = file.filename or "recording.webm"
    ext = os.path.splitext(orig_name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported recording file format '{ext or 'unknown'}'. Allowed formats: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )

    content_type = (file.content_type or "").lower()
    if content_type and not (
        content_type.startswith("video/")
        or content_type.startswith("audio/")
        or content_type == "application/octet-stream"
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid MIME content type '{content_type}'. Only video or audio streams are accepted."
        )

    timestamp = int(time.time())
    video_filename = f"video_q{question_id}_{timestamp}{ext}"
    video_path = os.path.join(RECORDINGS_DIR, video_filename)

    # 3. Save video file locally in chunks (up to 100MB limit, non-empty)
    max_size = 100 * 1024 * 1024
    file_size = 0
    try:
        with open(video_path, "wb") as buffer:
            chunk_size = 1024 * 1024
            while chunk := await file.read(chunk_size):
                file_size += len(chunk)
                if file_size > max_size:
                    buffer.close()
                    if os.path.exists(video_path):
                        os.remove(video_path)
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail="Video file exceeds 100MB limit."
                    )
                buffer.write(chunk)
    except HTTPException:
        raise
    except Exception as e:
        if os.path.exists(video_path):
            os.remove(video_path)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to save video: {e}")

    if file_size == 0:
        if os.path.exists(video_path):
            os.remove(video_path)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded recording file is empty.")

    # 4. Extract audio from video using FFmpeg
    audio_filename = f"audio_q{question_id}_{timestamp}.wav"
    audio_path = os.path.join(RECORDINGS_DIR, audio_filename)
    extracted_wav_exists = False
    try:
        SpeechService.extract_audio_from_video(video_path, audio_path)
        extracted_wav_exists = os.path.exists(audio_path)
    except Exception as e:
        print(f"[Warning] Audio extraction issue: {e}")
        audio_path = video_path

    # 5. Transcribe candidate speech
    transcription_res = SpeechService.transcribe(
        audio_path=audio_path,
        video_path=video_path,
        question_context=question.question_text
    )
    transcript_text = transcription_res.transcript

    # 6. Phase 4: Observable Audio & Computer Vision Analytics (isolated from technical correctness)
    audio_analytics_res = AudioService.analyze_communication(
        transcript=transcript_text,
        audio_path=audio_path if extracted_wav_exists else None,
        duration_seconds=transcription_res.duration_seconds,
    )
    video_analytics_res = VideoService.analyze_video(video_path)

    # 7. Privacy Retention Check: If candidate did NOT authorize long-term retention, delete raw media after analysis
    if retain_recording:
        stored_video_ref = f"rec_file:{video_filename}"
        stored_audio_ref = f"rec_file:{audio_filename}" if extracted_wav_exists else None
    else:
        for temp_path in (video_path, audio_path if extracted_wav_exists else None):
            if temp_path and os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except Exception:
                    pass
        stored_video_ref = None
        stored_audio_ref = None

    submit_res = InterviewEngineService.submit_answer(
        db=db,
        session_id=session.id,
        user_id=current_user.id,
        question_id=question_id,
        answer=transcript_text,
        audio_url=stored_audio_ref,
        video_url=stored_video_ref,
        transcription_status=transcription_res.status,
        video_analytics=video_analytics_res.model_dump(),
        audio_analytics=audio_analytics_res.model_dump(),
        recording_consent=consent_given,
    )

    protected_video_url = _build_protected_media_url(question.id, current_user.id, "video", stored_video_ref)
    protected_audio_url = _build_protected_media_url(question.id, current_user.id, "audio", stored_audio_ref)

    # Convert evaluation result to EvaluationResult model
    eval_dict = submit_res.get("evaluation_result") or {}
    eval_model = EvaluationResult(
        overall_score=float(eval_dict.get("overall_score", question.score or 7.0)),
        category_scores=CategoryScores(**(eval_dict.get("category_scores") or {
            "relevance": 7.0,
            "technical_correctness": 7.0,
            "conceptual_understanding": 7.0,
            "completeness": 7.0,
            "communication_quality": 7.0,
            "answer_structure": 7.0
        })),
        strengths=eval_dict.get("strengths", []),
        weaknesses=eval_dict.get("weaknesses", []),
        missing_concepts=eval_dict.get("missing_concepts", []),
        suggestions=eval_dict.get("suggestions", []),
        improved_sample_answer=eval_dict.get("improved_sample_answer") or question.ideal_answer or "An ideal response addresses key architectural trade-offs.",
        summary=eval_dict.get("summary") or question.feedback_text,
        grounding_mode=eval_dict.get("grounding_mode", "general_knowledge"),
        retrieved_sources=eval_dict.get("retrieved_sources", [])
    )

    return VideoRecordUploadOut(
        question_id=question.id,
        video_url=protected_video_url,
        audio_url=protected_audio_url,
        transcript=transcript_text,
        transcription_status=transcription_res.status,
        evaluation=eval_model,
        video_analytics=video_analytics_res.model_dump(),
        audio_analytics=audio_analytics_res.model_dump(),
        is_finished=submit_res.get("is_finished", False),
        next_question=submit_res.get("next_question"),
        next_question_id=submit_res.get("next_question_id"),
        next_question_audio_url=submit_res.get("next_question_audio_url"),
        is_follow_up=submit_res.get("is_follow_up", False),
        follow_up_context=submit_res.get("follow_up_context"),
        grounding_mode=eval_model.grounding_mode,
        retrieved_sources=eval_model.retrieved_sources,
        progress=submit_res.get("progress", 0.0)
    )

@router.get("/question/{question_id}/recording/media")
def stream_protected_recording(
    question_id: int,
    media_type: str = Query("video", pattern="^(video|audio)$"),
    access: Optional[str] = Query(None, description="Short-lived HMAC signed playback token"),
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    """
    Owner-verified streaming endpoint for candidate recordings.
    Prevents exposing internal filesystem paths or serving public static recording directories.
    """
    question = db.query(InterviewQuestion).filter(InterviewQuestion.id == question_id).first()
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recording not found.")

    session = db.query(Interview).filter(Interview.id == question.interview_id).first()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")

    authorized = False
    if access and _verify_media_token(access, question_id, session.user_id, media_type):
        authorized = True
    elif authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
        payload = security.decode_access_token(token)
        if payload and str(session.user_id) == str(payload.get("sub")):
            authorized = True

    if not authorized:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized recording access.")

    stored_ref = question.video_url if media_type == "video" else question.audio_url
    file_path = _resolve_safe_recording_path(stored_ref)
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recording file has been deleted or is unavailable.")

    ext = os.path.splitext(file_path)[1].lower()
    mime_map = {
        ".webm": "video/webm",
        ".mp4": "video/mp4",
        ".mkv": "video/x-matroska",
        ".mov": "video/quicktime",
        ".ogg": "audio/ogg",
        ".wav": "audio/wav",
        ".mp3": "audio/mpeg",
    }
    return FileResponse(path=file_path, media_type=mime_map.get(ext, "application/octet-stream"))

@router.delete("/question/{question_id}/recording")
def delete_question_recording(
    question_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Permanently deletes the raw video and audio files for a single question from disk and MySQL references."""
    question = db.query(InterviewQuestion).filter(InterviewQuestion.id == question_id).first()
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")

    session = db.query(Interview).filter(Interview.id == question.interview_id).first()
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    removed = _delete_stored_media_files(question)
    question.video_url = None
    question.audio_url = None
    db.commit()

    return {
        "status": "deleted",
        "question_id": question_id,
        "files_removed_from_disk": removed
    }

@router.delete("/session/{session_id}")
def delete_interview_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Permanently deletes an entire interview session, all question records, and all associated video/audio files."""
    session = db.query(Interview).filter(Interview.id == session_id).first()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview session not found.")

    if session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    questions = db.query(InterviewQuestion).filter(InterviewQuestion.interview_id == session_id).all()
    files_deleted = 0
    for q in questions:
        if _delete_stored_media_files(q):
            files_deleted += 1

    db.delete(session)
    db.commit()

    return {
        "status": "deleted",
        "session_id": session_id,
        "recordings_removed": files_deleted
    }

@router.get("/question/{question_id}/feedback", response_model=QuestionFeedbackOut)
def get_question_feedback(
    question_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves full evaluation rubrics, protected video/audio URLs, CV/speech analytics, and scores."""
    question = db.query(InterviewQuestion).filter(InterviewQuestion.id == question_id).first()
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")

    session = db.query(Interview).filter(Interview.id == question.interview_id).first()
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    eval_json = question.evaluation_json or {}
    category_scores = None
    if "category_scores" in eval_json and isinstance(eval_json["category_scores"], dict):
        category_scores = CategoryScores(**eval_json["category_scores"])

    return QuestionFeedbackOut(
        question_id=question.id,
        question_number=question.question_number,
        question_text=question.question_text,
        question_audio_url=question.question_audio_url,
        is_follow_up=question.is_follow_up or False,
        follow_up_context=question.follow_up_context,
        user_answer=question.user_answer,
        video_url=_build_protected_media_url(question.id, current_user.id, "video", question.video_url),
        audio_url=_build_protected_media_url(question.id, current_user.id, "audio", question.audio_url),
        transcription_status=question.transcription_status,
        overall_score=question.score,
        feedback_text=question.feedback_text,
        evaluation_json=eval_json,
        video_analytics=question.video_analytics,
        audio_analytics=question.audio_analytics,
        category_scores=category_scores,
        strengths=eval_json.get("strengths", []),
        weaknesses=eval_json.get("weaknesses", []),
        missing_concepts=eval_json.get("missing_concepts", []),
        suggestions=eval_json.get("suggestions", []),
        improved_sample_answer=eval_json.get("improved_sample_answer") or question.ideal_answer,
        grounding_mode=question.grounding_mode or "general_knowledge",
        retrieved_sources=question.retrieved_sources or []
    )

@router.post("/question/{question_id}/tts")
def get_or_generate_question_tts(
    question_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generates or returns existing spoken TTS audio for a specific question."""
    question = db.query(InterviewQuestion).filter(InterviewQuestion.id == question_id).first()
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")

    session = db.query(Interview).filter(Interview.id == question.interview_id).first()
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    if not question.question_audio_url:
        from app.services.tts_service import TTSService
        audio_url = TTSService.generate_speech(
            text=question.question_text,
            session_id=session.id,
            question_number=question.question_number,
            persona=session.persona or "Friendly"
        )
        question.question_audio_url = audio_url
        db.commit()

    return {
        "question_id": question.id,
        "question_audio_url": question.question_audio_url
    }

@router.post("/question/{question_id}/evaluate", response_model=QuestionFeedbackOut)
def evaluate_question_answer(
    question_id: int,
    answer_data: Optional[AnswerIn] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Triggers or updates AI answer evaluation for a specific question."""
    question = db.query(InterviewQuestion).filter(InterviewQuestion.id == question_id).first()
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")

    session = db.query(Interview).filter(Interview.id == question.interview_id).first()
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    answer_text = answer_data.answer if (answer_data and answer_data.answer) else question.user_answer
    if not answer_text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No answer provided to evaluate.")

    eval_result = EvaluationService.evaluate_answer(
        question_text=question.question_text,
        user_answer=answer_text,
        role=session.role,
        interview_type=session.type
    )

    question.user_answer = answer_text
    question.score = eval_result.overall_score
    question.feedback_text = eval_result.summary or f"Score: {eval_result.overall_score}/10"
    question.evaluation_json = eval_result.model_dump()
    db.commit()
    db.refresh(question)

    return get_question_feedback(question_id, current_user, db)

@router.get("/question/{question_id}/transcript")
def get_question_transcript(
    question_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Fetches candidate transcript and transcription status."""
    question = db.query(InterviewQuestion).filter(InterviewQuestion.id == question_id).first()
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")

    session = db.query(Interview).filter(Interview.id == question.interview_id).first()
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    return {
        "question_id": question.id,
        "transcript": question.user_answer,
        "transcription_status": question.transcription_status,
        "audio_url": _build_protected_media_url(question.id, current_user.id, "audio", question.audio_url),
        "video_url": _build_protected_media_url(question.id, current_user.id, "video", question.video_url)
    }

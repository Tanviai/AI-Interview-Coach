import os
import re
import json
import random
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from app.models.interview import Interview, InterviewQuestion
from app.models.resume import Resume
from app.services.ai_provider import AIProviderService
from app.services.tts_service import TTSService
from app.services.question_bank import OFFLINE_QUESTION_BANK, get_questions_for_interview

from app.services.rag.retriever import RetrieverService

class LLMService:
    """
    Conversational AI Interviewer Engine:
    - Integrates RAG retrieval to ground interview questions in technical reference material.
    - Adapts difficulty and follow-ups based on candidate's previous answers.
    - Synthesizes natural interviewer speech using TTSService.
    - Prevents repetition within an interview session.
    """

    @classmethod
    def generate_first_question(
        cls,
        session: Interview,
        resume_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Generates the opening question grounded in RAG knowledge and synthesizes TTS audio.
        """
        role = session.role
        company = session.company or "our team"
        difficulty = session.difficulty or "Medium"
        interview_type = session.type or "Technical"
        experience_level = getattr(session, "experience_level", "Mid-level") or "Mid-level"
        persona = session.persona or "Friendly"

        # 1. RAG Semantic Retrieval for Question 1
        rag_res = RetrieverService.retrieve_for_question_generation(
            role=role,
            company=company,
            interview_type=interview_type,
            difficulty=difficulty,
            current_question_number=1
        )
        grounding_mode = rag_res.grounding_mode
        retrieved_sources = [s.model_dump() for s in rag_res.sources]

        question_text = ""

        # 2. Try LLM Generation with RAG Context
        if AIProviderService.is_ai_active():
            rag_context_prompt = ""
            if rag_res.found:
                rag_context_prompt = f"""\n--- GROUND TRUTH KNOWLEDGE BASE MATERIAL ---
{rag_res.context_text}
Ground your question in the architectural principles or concepts above."""

            system_prompt = f"""You are an elite interviewer acting as a {persona}.
Your goal is to conduct a realistic, conversational {interview_type} interview for a {experience_level} {role} position at {company}.
Tone: Professional, conversational, encouraging.{rag_context_prompt}

CRITICAL INSTRUCTIONS:
- Generate ONLY the opening question.
- Keep the question concise and spoken-friendly (1-2 sentences maximum).
- Do NOT output pleasantries like 'Hello! Welcome! Today we will...'. Start directly with the opening question or a brief 1-phrase greeting.
- Tailor the question specifically to a {experience_level} {role}."""

            user_prompt = f"Ask the first opening question for a {experience_level} {role} applying to {company}. Interview Type: {interview_type}."
            if resume_data and "skills" in resume_data:
                user_prompt += f" Candidate key skills: {', '.join(resume_data.get('skills', [])[:5])}."

            try:
                question_text = AIProviderService.get_llm_response(system_prompt, user_prompt, temperature=0.3)
                question_text = question_text.strip().strip('"')
            except Exception as e:
                print(f"[LLMService] LLM first question generation failed: {e}")

        # 3. Fallback Question (leverages RAG sources if available)
        if not question_text:
            if rag_res.found and rag_res.sources:
                top_topic = rag_res.sources[0].topic
                question_text = f"For this {experience_level} {role} interview, can you walk me through your understanding of {top_topic} and how you apply it in production?"
            else:
                question_text = cls._get_bank_opening_question(role, interview_type, experience_level, company)

        # 4. Generate Spoken Audio via TTSService (skips in offline/test environments)
        audio_url = None
        if os.environ.get("SKIP_TTS") != "1":
            audio_url = TTSService.generate_speech(
                text=question_text,
                session_id=session.id,
                question_number=1,
                persona=persona
            )

        return {
            "question_text": question_text,
            "question_audio_url": audio_url,
            "is_follow_up": False,
            "follow_up_context": None,
            "grounding_mode": grounding_mode,
            "retrieved_sources": retrieved_sources
        }

    @classmethod
    def generate_next_conversational_question(
        cls,
        db: Session,
        session: Interview,
        current_question_number: int,
        total_questions: int,
        last_answer: str,
        last_score: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Analyzes the candidate's last response and decides whether to ask a targeted follow-up
        or transition to the next topic with adaptive difficulty. Synthesizes voice audio.
        """
        # Collect existing questions to prevent repetition
        asked_questions = db.query(InterviewQuestion).filter(
            InterviewQuestion.interview_id == session.id
        ).order_by(InterviewQuestion.question_number.asc()).all()

        existing_texts = [q.question_text for q in asked_questions]
        last_q = asked_questions[-1] if asked_questions else None
        
        # Decide if follow-up is warranted
        # Ask follow-up if:
        # - Not the final question
        # - Last question wasn't already a follow-up
        # - Candidate response has substantive keywords or ambiguity worth drilling down into
        should_ask_follow_up = False
        follow_up_context = None

        if (
            current_question_number < total_questions
            and last_q
            and not getattr(last_q, "is_follow_up", False)
            and last_answer
            and len(last_answer.split()) >= 15
        ):
            # 50% chance or performance-triggered follow-up
            should_ask_follow_up = (last_score is not None and (last_score < 6.0 or last_score >= 8.0)) or (current_question_number % 2 == 0)

        role = session.role
        company = session.company or "our team"
        difficulty = session.difficulty or "Medium"
        interview_type = session.type or "Technical"
        experience_level = getattr(session, "experience_level", "Mid-level") or "Mid-level"
        persona = session.persona or "Friendly"

        # Adaptive difficulty: Adjust difficulty based on running average score
        scores = [q.score for q in asked_questions if q.score is not None]
        avg_score = sum(scores) / len(scores) if scores else 7.0
        if avg_score >= 8.0:
            effective_difficulty = "Hard"
        elif avg_score < 5.5:
            effective_difficulty = "Foundational"
        else:
            effective_difficulty = difficulty

        next_q_num = current_question_number + 1

        # 1. RAG Retrieval for Next Question or Targeted Follow-Up
        if should_ask_follow_up and last_q:
            rag_res = RetrieverService.retrieve(
                query=f"{role} follow-up on: {last_answer[:180]}",
                top_k=2
            )
        else:
            rag_res = RetrieverService.retrieve_for_question_generation(
                role=role,
                company=company,
                interview_type=interview_type,
                difficulty=effective_difficulty,
                current_question_number=next_q_num,
                previous_topics=existing_texts
            )

        grounding_mode = rag_res.grounding_mode
        retrieved_sources = [s.model_dump() for s in rag_res.sources]

        question_text = ""

        # 2. Attempt LLM Conversational Generation with RAG Context
        if AIProviderService.is_ai_active():
            transcript_summary = []
            for q in asked_questions:
                if q.user_answer:
                    transcript_summary.append(f"Q{q.question_number}: {q.question_text}\nAnswer: {q.user_answer[:160]}...")

            conversation_str = "\n".join(transcript_summary)

            rag_context_prompt = ""
            if rag_res.found:
                rag_context_prompt = f"""\n--- GROUND TRUTH KNOWLEDGE BASE MATERIAL ---
{rag_res.context_text}
Base your question on the concepts, architecture, or edge cases above."""

            system_prompt = f"""You are a senior hiring manager conducting an interactive {interview_type} mock interview as a {persona}.
Role: {role} ({experience_level}) at {company}. Current Question #{next_q_num} of {total_questions}.
Performance trend: {effective_difficulty} difficulty.{rag_context_prompt}

CRITICAL GUIDELINES:
- Ask ONE concise question (maximum 2 sentences).
- If 'is_follow_up' is TRUE: Ask a sharp, conversational follow-up specifically digging into the candidate's last answer (e.g. asking for trade-offs, edge cases, or failure scenarios).
- If 'is_follow_up' is FALSE: Smoothly transition to a new topic suitable for a {experience_level} {role}.
- Never repeat any previously asked question.
- Avoid preamble, markdown formatting, or greeting filler. Output ONLY the question text."""

            user_prompt = f"""Conversation history so far:
{conversation_str}

Candidate's last answer to '{last_q.question_text if last_q else ''}':
"{last_answer}"

Generate Question #{next_q_num}. (Follow-up required: {should_ask_follow_up})"""

            try:
                raw_q = AIProviderService.get_llm_response(system_prompt, user_prompt, temperature=0.35)
                clean_q = raw_q.strip().strip('"')
                if clean_q and len(clean_q) > 10 and clean_q not in existing_texts:
                    question_text = clean_q
                    if should_ask_follow_up:
                        follow_up_context = f"Follow-up based on response to Q{last_q.question_number if last_q else 1}"
            except Exception as e:
                print(f"[LLMService] LLM question generation error: {e}")

        # 3. Rule-Based Fallback Question Generator (leveraging RAG sources when present)
        if not question_text:
            if should_ask_follow_up and last_q:
                question_text, follow_up_context = cls._generate_rule_based_follow_up(
                    last_q.question_text, 
                    last_answer, 
                    role, 
                    rag_sources=retrieved_sources
                )
            else:
                should_ask_follow_up = False
                if rag_res.found and rag_res.sources:
                    top_topic = rag_res.sources[0].topic
                    question_text = f"Moving to our next topic on {top_topic}, what key architectural trade-offs do you consider when implementing it in a production {role} environment?"
                else:
                    question_text = cls._get_bank_adaptive_question(
                        role=role,
                        interview_type=interview_type,
                        experience_level=experience_level,
                        difficulty=effective_difficulty,
                        existing_questions=existing_texts,
                        question_number=next_q_num
                    )

        # 4. Generate Spoken Audio via TTSService (skips in offline/test environments)
        audio_url = None
        if os.environ.get("SKIP_TTS") != "1":
            audio_url = TTSService.generate_speech(
                text=question_text,
                session_id=session.id,
                question_number=next_q_num,
                persona=persona
            )

        return {
            "question_text": question_text,
            "question_audio_url": audio_url,
            "is_follow_up": should_ask_follow_up,
            "follow_up_context": follow_up_context,
            "grounding_mode": grounding_mode,
            "retrieved_sources": retrieved_sources
        }

    @classmethod
    def _generate_rule_based_follow_up(
        cls, 
        previous_q: str, 
        answer: str, 
        role: str,
        rag_sources: Optional[List[Dict[str, Any]]] = None
    ) -> tuple[str, str]:
        """Crafts a realistic follow-up question digging into candidate's previous response using RAG concepts."""
        ans_lower = answer.lower()

        # If RAG sources are available, prioritize the grounded topic
        if rag_sources and len(rag_sources) > 0:
            top_src = rag_sources[0]
            top_topic = top_src.get("topic", "")
            if "normalization" in top_topic.lower():
                return (
                    "Can you explain the specific difference between 2NF and 3NF, and why eliminating transitive dependencies is necessary?",
                    "RAG follow-up on normalization (2NF vs 3NF)"
                )
            elif "gil" in top_topic.lower() or "memory" in top_topic.lower():
                return (
                    "How does Python's cyclic garbage collector specifically handle circular references that reference counting cannot deallocate?",
                    "RAG follow-up on Python memory management"
                )
            elif "tcp" in top_topic.lower() or "handshake" in top_topic.lower():
                return (
                    "Why is the TIME_WAIT state critical in the TCP connection termination handshake, and what happens if client ports are exhausted?",
                    "RAG follow-up on TCP state transitions"
                )

        if any(w in ans_lower for w in ["database", "sql", "postgres", "redis", "query", "normalization"]):
            return (
                "Building on your database explanation, how would you handle data consistency and replication lag in a high-concurrency setup?",
                "Follow-up on database scaling and consistency"
            )
        elif any(w in ans_lower for w in ["react", "component", "hook", "state", "redux"]):
            return (
                "You mentioned component state management. What specific trade-offs do you consider between local component state and global store subscriptions?",
                "Follow-up on frontend state architecture"
            )
        elif any(w in ans_lower for w in ["team", "conflict", "disagree", "decision"]):
            return (
                "Regarding that situation with your team, how did you verify that the agreed solution succeeded without lingering technical debt?",
                "Follow-up on team collaboration outcomes"
            )
        elif any(w in ans_lower for w in ["api", "rest", "graphql", "microservice"]):
            return (
                "In that API architecture, how did you handle rate-limiting, authentication token expiration, and backward compatibility for existing clients?",
                "Follow-up on API resilience and contracts"
            )
        elif any(w in ans_lower for w in ["array", "tree", "hash", "algorithm", "time", "complexity"]):
            return (
                "What would be the worst-case space and time complexity if the input dataset is extremely skewed or almost sorted?",
                "Follow-up on algorithmic edge cases"
            )

        return (
            f"Can you dive deeper into the primary trade-offs of that design choice for a production {role} environment?",
            "Follow-up on architectural trade-offs"
        )

    @classmethod
    def _get_bank_opening_question(cls, role: str, interview_type: str, experience_level: str, company: str) -> str:
        """Opening question from curated bank."""
        if interview_type == "HR":
            return f"Welcome! To begin, please walk me through your background and why you are targeting this {role} role at {company}."
        elif interview_type == "Behavioral":
            return f"To start off, could you tell me about the most impactful technical project you've worked on and your specific contributions to it?"
        elif interview_type in ["Coding", "DSA"]:
            return "To kick off our coding session, can you explain the memory layout and time complexity differences between an Array and a Linked List?"
        else: # Technical
            if "front" in role.lower():
                return "Let's begin with frontend fundamentals: how does the Virtual DOM reconciliation algorithm work in React, and when does it trigger component re-renders?"
            elif "back" in role.lower():
                return "To start, walk me through how you design and index database schemas for read-heavy versus write-heavy applications."
            else:
                return f"For this {experience_level} {role} interview, can you describe how HTTPS establishes an encrypted connection during the SSL/TLS handshake?"

    @classmethod
    def _get_bank_adaptive_question(
        cls,
        role: str,
        interview_type: str,
        experience_level: str,
        difficulty: str,
        existing_questions: List[str],
        question_number: int
    ) -> str:
        """Selects an unasked question matching type and role."""
        pool = get_questions_for_interview(role, interview_type, total_questions=10, difficulty=difficulty)
        
        # Filter out questions already asked
        unasked = [q["question"] for q in pool if q["question"] not in existing_questions]
        if unasked:
            return unasked[0]

        # Fallback pool
        general_qs = [
            f"How do you approach automated testing and code quality in your daily {role} workflow?",
            "Describe how you troubleshoot an intermittent performance spike or memory leak in production.",
            "Tell me about a time when you had to prioritize quick delivery over technical perfection. How did you manage the debt?",
            "What is the difference between synchronous and asynchronous I/O, and how does your backend runtime handle concurrent connections?",
            "Can you explain the difference between Top-Down Memoization and Bottom-Up Tabulation in Dynamic Programming?"
        ]
        unasked_general = [q for q in general_qs if q not in existing_questions]
        return unasked_general[0] if unasked_general else general_qs[(question_number - 1) % len(general_qs)]

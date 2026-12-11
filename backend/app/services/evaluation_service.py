import json
import re
from typing import Dict, Any, List, Optional
from pydantic import ValidationError

from app.schemas.evaluation import EvaluationResult, CategoryScores
from app.services.ai_provider import AIProviderService
from app.services.star_evaluator import evaluate_star

from app.services.rag.retriever import RetrieverService, RetrievalResult

EVALUATION_SYSTEM_PROMPT = """You are a senior FAANG technical hiring bar raiser and expert interview evaluator.
Your job is to objectively evaluate candidate interview answers with rigorous, explicit criteria.

### SCORING RUBRICS (Each scored from 0.0 to 10.0):
1. **Relevance** (0-10): Directly addresses every nuance of the question.
2. **Technical Correctness** (0-10): Flawless technical accuracy, exact industry terminology, recognizes nuance and tradeoffs.
3. **Conceptual Understanding** (0-10): Demonstrates deep first-principles intuition, explains why certain designs work.
4. **Completeness** (0-10): Thorough response addressing edge cases, scalability, lifecycle, and failure modes.
5. **Communication Quality** (0-10): Concise, articulate, professional, confident, and free of unnecessary filler.
6. **Answer Structure** (0-10): Exemplary framing (Definition -> Tradeoffs -> Example for technical).

CRITICAL EVALUATION GUIDELINES:
- Distinguish between:
  1. Correct answers expressed differently (DO NOT penalize for different phrasing or wording if semantic understanding is sound).
  2. Partially correct answers (captured basic ideas but missed architecture nuances or edge cases).
  3. Incorrect answers (containing misconceptions or factual errors).
  4. Missing details (compare against the reference benchmarks if provided).
- If reference knowledge benchmarks are provided, identify specific missing concepts from the benchmarks.
- Output ONLY a single valid JSON object matching the required schema."""

class EvaluationService:
    """
    Evaluates candidate responses using calibrated rubrics via LLM or rule-based fallback,
    grounded in RAG reference materials and verified with Pydantic schemas.
    """

    @classmethod
    def evaluate_answer(
        cls,
        question_text: str,
        user_answer: str,
        role: Optional[str] = "Software Engineer",
        interview_type: Optional[str] = "Technical"
    ) -> EvaluationResult:
        """
        Evaluates a candidate's answer against the given question and returns a validated EvaluationResult,
        grounded in retrieved reference materials.
        """
        cleaned_answer = (user_answer or "").strip()

        # Handle empty or trivial answer immediately
        if not cleaned_answer or len(cleaned_answer.split()) < 3:
            return cls._generate_empty_evaluation(question_text)

        # 1. Retrieve Reference Knowledge & Concepts from Knowledge Base
        rag_res = RetrieverService.retrieve_for_evaluation(
            question_text=question_text,
            user_answer=cleaned_answer,
            interview_type=interview_type or "Technical"
        )
        grounding_mode = rag_res.grounding_mode
        retrieved_sources = [s.model_dump() for s in rag_res.sources]

        # 2. Attempt LLM evaluation if AI provider is active
        if AIProviderService.is_ai_active():
            try:
                rag_instruction = ""
                if rag_res.found:
                    rag_instruction = f"""
--- KNOWLEDGE BASE GROUND TRUTH BENCHMARKS ---
{rag_res.context_text}

Compare the candidate's answer against the reference benchmarks above.
Do NOT penalize if candidate expresses correct concepts with different wording.
Identify exact missing concepts from the benchmarks above."""
                else:
                    rag_instruction = """
NOTE: The knowledge base does not contain direct reference documents for this specific question.
Evaluate using general model knowledge, maintaining fair and calibrated scoring standards."""

                user_prompt = f"""Target Role: {role}
Interview Type: {interview_type}
{rag_instruction}

INTERVIEW QUESTION:
{question_text}

CANDIDATE ANSWER:
{cleaned_answer}

Evaluate the candidate's answer using the strict scoring rubrics. Output valid JSON only."""

                raw_response = AIProviderService.get_llm_response(
                    system_prompt=EVALUATION_SYSTEM_PROMPT,
                    user_prompt=user_prompt,
                    temperature=0.2
                )

                # Clean markdown JSON wrapping if present
                clean_json_str = raw_response.strip()
                if clean_json_str.startswith("```"):
                    clean_json_str = re.sub(r"^```(?:json)?\s*", "", clean_json_str)
                    clean_json_str = re.sub(r"\s*```$", "", clean_json_str)

                parsed_data = json.loads(clean_json_str)
                validated_result = EvaluationResult(**parsed_data)
                validated_result.grounding_mode = grounding_mode
                validated_result.retrieved_sources = retrieved_sources

                if not rag_res.found and validated_result.summary:
                    if "general model knowledge" not in validated_result.summary.lower():
                        validated_result.summary += " (Evaluated using general model knowledge)"

                return validated_result
            except Exception as e:
                print(f"[EvaluationService] LLM evaluation error: {e}. Falling back to rubric engine.")

        # 3. Rule-based rubric fallback engine (grounded in RAG if available)
        return cls._generate_rubric_evaluation(
            question_text, 
            cleaned_answer, 
            role, 
            interview_type,
            rag_res=rag_res
        )

    @classmethod
    def _generate_empty_evaluation(cls, question_text: str) -> EvaluationResult:
        """Generates evaluation for empty, inaudible, or non-responsive answers."""
        return EvaluationResult(
            overall_score=1.0,
            category_scores=CategoryScores(
                relevance=1.0,
                technical_correctness=1.0,
                conceptual_understanding=1.0,
                completeness=1.0,
                communication_quality=1.0,
                answer_structure=1.0
            ),
            strengths=[],
            weaknesses=["No substantive answer provided to the interview question."],
            missing_concepts=["Core concepts relevant to the prompt", "Practical implementation details"],
            suggestions=[
                "Attempt every question even if uncertain by clarifying assumptions first.",
                "Structure your thoughts using fundamental principles before answering."
            ],
            improved_sample_answer=cls._get_sample_answer_for_question(question_text),
            summary="The response was empty or too brief to demonstrate technical competence."
        )

    @classmethod
    def _generate_rubric_evaluation(
        cls,
        question_text: str,
        answer: str,
        role: Optional[str] = "Software Engineer",
        interview_type: Optional[str] = "Technical",
        rag_res: Optional[RetrievalResult] = None
    ) -> EvaluationResult:
        """
        Deterministic, rule-based rubric evaluation simulating industry-standard evaluation.
        Calculates scores based on length, structure, STAR elements, and domain keyword density,
        grounded in retrieved knowledge chunks when available.
        """
        words = answer.split()
        word_count = len(words)
        q_lower = question_text.lower()
        ans_lower = answer.lower()

        # Check for STAR elements if behavioral or situational
        star_data = evaluate_star(answer)
        is_behavioral = (
            interview_type and "behavioral" in interview_type.lower()
        ) or any(w in q_lower for w in ["tell me about", "describe a time", "conflict", "challenge", "failure"])

        # Base scoring based on depth & word count
        if word_count >= 80:
            base_score = 8.0
        elif word_count >= 45:
            base_score = 7.0
        elif word_count >= 20:
            base_score = 5.5
        else:
            base_score = 4.0

        # Relevance calculation
        q_keywords = [w for w in re.findall(r"\b[a-zA-Z]{4,}\b", q_lower) if w not in {"what", "how", "tell", "about", "your", "with", "from", "when"}]
        matched_keywords = [kw for kw in q_keywords if kw in ans_lower]
        keyword_ratio = len(matched_keywords) / max(len(q_keywords), 1)
        relevance_score = min(10.0, max(3.0, round(base_score + (keyword_ratio * 2.0), 1)))

        # RAG Grounding Alignment: Reward semantic alignment with retrieved technical concepts
        rag_bonus = 0.0
        if rag_res and rag_res.found and rag_res.context_text:
            ref_words = set(re.findall(r"\b[a-zA-Z]{4,}\b", rag_res.context_text.lower()))
            ans_content_words = set(re.findall(r"\b[a-zA-Z]{4,}\b", ans_lower))
            common_concepts = ref_words.intersection(ans_content_words)
            if len(common_concepts) >= 6:
                rag_bonus = 1.5
            elif len(common_concepts) >= 3:
                rag_bonus = 1.0

        # Technical correctness & conceptual understanding
        tech_score = min(10.0, max(3.0, round(base_score + (0.5 if word_count > 50 else -0.5) + rag_bonus, 1)))
        concept_score = min(10.0, max(3.0, round(base_score + (0.8 if len(matched_keywords) >= 2 else -0.5) + rag_bonus, 1)))
        completeness_score = min(10.0, max(3.0, round(base_score + (1.0 if word_count > 60 else -1.0), 1)))
        comm_score = min(10.0, max(4.0, round(base_score + 0.5, 1)))

        # Structure score
        if is_behavioral and star_data.get("star_score", 0) >= 75:
            structure_score = 8.5
        elif "\n" in answer or any(token in ans_lower for token in ["first", "second", "additionally", "finally", "because"]):
            structure_score = min(9.0, base_score + 1.0)
        else:
            structure_score = max(4.0, base_score - 0.5)

        # Weighted overall
        overall = round(
            (relevance_score * 0.20) +
            (tech_score * 0.25) +
            (concept_score * 0.20) +
            (completeness_score * 0.15) +
            (comm_score * 0.10) +
            (structure_score * 0.10),
            1
        )

        strengths: List[str] = []
        weaknesses: List[str] = []
        missing_concepts: List[str] = []
        suggestions: List[str] = []

        if relevance_score >= 7.0:
            strengths.append("Directly addressed the primary intent of the question.")
        else:
            weaknesses.append("Did not fully address all aspects asked in the prompt.")

        if word_count >= 50:
            strengths.append("Provided detailed context and elaboration on technical concepts.")
        else:
            weaknesses.append("Response was brief and lacked concrete implementation examples.")

        if structure_score >= 7.5:
            strengths.append("Structured the answer logically with clear progression.")
        else:
            suggestions.append("Structure answers with a clear framework: define the concept, state trade-offs, and give an example.")

        # Domain-specific missing concepts & sample answer
        missing_concepts, sample_answer = cls._extract_domain_guidance(question_text, answer)

        suggestions.append("Quantify the impact of your solution (e.g. latency reduced by X%, throughput increased).")

        grounding_mode = rag_res.grounding_mode if rag_res else "general_knowledge"
        retrieved_sources = [s.model_dump() for s in rag_res.sources] if (rag_res and rag_res.found) else []

        if rag_res and rag_res.found and rag_res.sources:
            top_source = rag_res.sources[0]
            strengths.append(f"Grounded against knowledge base topic: {top_source.topic}")
            summary_text = f"Evaluated using knowledge base reference material from '{top_source.document_name}'. Overall score: {overall}/10."
        else:
            summary_text = f"Solid foundation covering key points with an overall score of {overall}/10. (Evaluated using general model knowledge)"

        return EvaluationResult(
            overall_score=overall,
            category_scores=CategoryScores(
                relevance=relevance_score,
                technical_correctness=tech_score,
                conceptual_understanding=concept_score,
                completeness=completeness_score,
                communication_quality=comm_score,
                answer_structure=structure_score
            ),
            strengths=strengths,
            weaknesses=weaknesses,
            missing_concepts=missing_concepts,
            suggestions=suggestions,
            improved_sample_answer=sample_answer,
            summary=summary_text,
            grounding_mode=grounding_mode,
            retrieved_sources=retrieved_sources
        )

    @classmethod
    def _extract_domain_guidance(cls, question_text: str, answer: str) -> tuple[List[str], str]:
        """Provides topic-aligned missing concepts and improved benchmark answer."""
        q_lower = question_text.lower()

        if "hook" in q_lower or "react" in q_lower or "frontend" in q_lower:
            missing = [
                "Dependency array pitfalls in useEffect",
                "Memoization with useMemo/useCallback",
                "Custom hook extraction for reusability"
            ]
            sample = (
                "In React, state management and component lifecycle are governed by built-in hooks. "
                "For local reactive state, useState and useReducer provide predictable state transitions. "
                "For side effects (API calls, subscriptions), useEffect handles synchronization with the DOM, "
                "where clean dependency arrays and return cleanup functions prevent stale closures and memory leaks. "
                "For performance optimization, useCallback memoizes handler functions while useMemo prevents costly recomputations. "
                "In enterprise codebases, encapsulating complex logic into custom hooks maintains clean separation between UI and state."
            )
            return missing, sample

        elif "database" in q_lower or "sql" in q_lower or "query" in q_lower or "index" in q_lower:
            missing = [
                "Query execution analysis via EXPLAIN / EXPLAIN ANALYZE",
                "Indexing strategies (Composite B-Tree indexes, covering indexes)",
                "Connection pooling and database read replicas"
            ]
            sample = (
                "To optimize database performance in production, I take a systematic approach: "
                "First, analyze slow query logs and examine query plans with EXPLAIN to spot full table scans. "
                "Second, ensure high-cardinality filtering columns and foreign keys are covered with optimal composite B-Tree indexes. "
                "Third, eliminate N+1 query patterns using eager loading or batch joins. "
                "Finally, offload read-heavy endpoints with Redis caching and configure connection pooling to prevent connection exhaustion under high traffic."
            )
            return missing, sample

        elif "conflict" in q_lower or "team" in q_lower or "deadline" in q_lower or "challenge" in q_lower:
            missing = [
                "Quantified final project outcome",
                "Long-term post-mortem or preventative process change",
                "Explicit empathy and stakeholder communication"
            ]
            sample = (
                "In my previous project, we faced conflicting opinions on whether to rewrite a legacy microservice or refactor it incrementally under a tight 6-week deadline. "
                "As the tech lead, I facilitated a design review where we drafted an ADR (Architecture Decision Record) evaluating technical debt, risk, and timeline. "
                "We agreed on an incremental strangler-fig pattern that decoupled the highest-traffic routes first. "
                "This enabled us to deploy safely on schedule with zero customer downtime, while reducing latency by 35%."
            )
            return missing, sample

        # Generic default
        return (
            ["Trade-off considerations", "Concrete real-world metrics", "Scalability constraints"],
            "An effective response begins with a crisp 1-sentence definition of the principle, follows with the primary architectural trade-offs, and concludes with a concrete production example detailing measurable outcomes."
        )

    @classmethod
    def _get_sample_answer_for_question(cls, question_text: str) -> str:
        _, sample = cls._extract_domain_guidance(question_text, "")
        return sample

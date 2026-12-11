import re
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from app.services.rag.vector_store import VectorStore

class RetrievedSource(BaseModel):
    document_name: str
    category: str
    topic: str
    similarity_score: float
    snippet: str

class RetrievalResult(BaseModel):
    query: str
    found: bool
    sources: List[RetrievedSource]
    context_text: str
    grounding_mode: str  # "rag_grounded" or "general_knowledge"

class RetrieverService:
    """
    Semantic retrieval engine for finding targeted interview reference materials,
    technical architecture concepts, and rubric benchmarks from the ChromaDB vector base.
    """

    SIMILARITY_THRESHOLD = 0.30  # Chunks with similarity below this are considered irrelevant

    @classmethod
    def map_role_to_categories(cls, role: str, interview_type: str) -> List[str]:
        """Infers candidate's most relevant knowledge categories from role and interview type."""
        role_lower = role.lower()
        itype_lower = interview_type.lower()
        cats = []

        if "hr" in itype_lower:
            return ["hr_interviews"]
        if "behavioral" in itype_lower:
            return ["behavioral_interviews"]

        if any(w in role_lower for w in ["python", "django", "fastapi", "data"]):
            cats.append("python")
        if any(w in role_lower for w in ["java", "spring", "enterprise"]):
            cats.append("java")
        if any(w in role_lower for w in ["c++", "cpp", "systems", "embedded"]):
            cats.append("cpp")
        if any(w in role_lower for w in ["machine learning", "ml", "ai", "deep learning"]):
            cats.extend(["machine_learning", "python"])
        if any(w in role_lower for w in ["data science", "analytics", "scientist"]):
            cats.extend(["data_science", "python", "sql"])
        if any(w in role_lower for w in ["backend", "database", "fullstack", "architect"]):
            cats.extend(["dbms", "sql", "computer_networks", "operating_system"])
        if any(w in role_lower for w in ["coding", "dsa", "algorithms", "software engineer", "sde"]):
            cats.append("dsa")

        return list(set(cats)) if cats else ["dsa", "computer_networks", "dbms"]

    @classmethod
    def retrieve(
        cls,
        query: str,
        category: Optional[str] = None,
        job_role: Optional[str] = None,
        difficulty: Optional[str] = None,
        top_k: int = 3
    ) -> RetrievalResult:
        """
        Executes semantic search with optional metadata filtering and relevance thresholding.
        """
        store = VectorStore()
        
        where_filter = {}
        if category and category.lower() != "all":
            where_filter["category"] = category.lower()
        
        filter_arg = where_filter if where_filter else None

        raw_hits = store.query(query_text=query, n_results=top_k * 2, where_filter=filter_arg)

        # Apply similarity threshold
        filtered_sources = []
        context_snippets = []

        for h in raw_hits:
            sim = h.get("similarity_score", 0.0)
            if sim >= cls.SIMILARITY_THRESHOLD:
                doc_name = h.get("document_name", "Knowledge Base")
                topic = h.get("topic", "General")
                cat = h.get("category", "General")
                text = h.get("text", "").strip()

                filtered_sources.append(RetrievedSource(
                    document_name=doc_name,
                    category=cat,
                    topic=topic,
                    similarity_score=sim,
                    snippet=text[:250] + ("..." if len(text) > 250 else "")
                ))
                context_snippets.append(f"[{doc_name} | Topic: {topic}]\n{text}")

                if len(filtered_sources) >= top_k:
                    break

        found = len(filtered_sources) > 0
        context_text = "\n\n---\n\n".join(context_snippets) if found else ""
        grounding_mode = "rag_grounded" if found else "general_knowledge"

        return RetrievalResult(
            query=query,
            found=found,
            sources=filtered_sources,
            context_text=context_text,
            grounding_mode=grounding_mode
        )

    @classmethod
    def retrieve_for_question_generation(
        cls,
        role: str,
        company: str,
        interview_type: str,
        difficulty: str,
        current_question_number: int,
        previous_topics: Optional[List[str]] = None
    ) -> RetrievalResult:
        """Formulates targeted semantic query to extract reference topics for question generation."""
        cats = cls.map_role_to_categories(role, interview_type)
        cat_filter = cats[0] if len(cats) == 1 else None

        # Build retrieval query based on role and stage of interview
        stage_keywords = ["core concepts and fundamentals", "architecture and concurrency", "edge cases and optimization", "distributed design trade-offs"]
        stage = stage_keywords[(current_question_number - 1) % len(stage_keywords)]
        
        query = f"{role} {interview_type} {difficulty} {stage}"
        if previous_topics:
            query += f" covering concepts related to {', '.join(previous_topics[-2:])}"

        return cls.retrieve(query=query, category=cat_filter, job_role=role, difficulty=difficulty, top_k=2)

    @classmethod
    def retrieve_for_evaluation(
        cls,
        question_text: str,
        user_answer: str,
        interview_type: str
    ) -> RetrievalResult:
        """Retrieves ground-truth definitions, ideal solutions, and pitfall checks to evaluate candidate's answer."""
        # Query combining question intent and candidate keywords
        query = f"Reference answer and key concepts for: {question_text} | Candidate keywords: {user_answer[:180]}"
        return cls.retrieve(query=query, top_k=3)

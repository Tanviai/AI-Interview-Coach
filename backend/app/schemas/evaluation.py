from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class CategoryScores(BaseModel):
    relevance: float = Field(..., ge=0.0, le=10.0, description="Relevance to the interview question (0-10)")
    technical_correctness: float = Field(..., ge=0.0, le=10.0, description="Technical correctness and factual accuracy (0-10)")
    conceptual_understanding: float = Field(..., ge=0.0, le=10.0, description="Depth of grasp of core principles (0-10)")
    completeness: float = Field(..., ge=0.0, le=10.0, description="Thoroughness covering key dimensions (0-10)")
    communication_quality: float = Field(..., ge=0.0, le=10.0, description="Clarity, conciseness, and articulation (0-10)")
    answer_structure: float = Field(..., ge=0.0, le=10.0, description="Organization, logical flow, and framing (0-10)")

class EvaluationResult(BaseModel):
    overall_score: float = Field(..., ge=0.0, le=10.0, description="Overall weighted score out of 10")
    category_scores: CategoryScores
    strengths: List[str] = Field(default_factory=list, description="Candidate strengths identified")
    weaknesses: List[str] = Field(default_factory=list, description="Areas where the answer fell short")
    missing_concepts: List[str] = Field(default_factory=list, description="Important technical or domain concepts omitted")
    suggestions: List[str] = Field(default_factory=list, description="Actionable recommendations for improvement")
    improved_sample_answer: str = Field(..., description="An exemplar benchmark answer illustrating ideal response")
    summary: Optional[str] = Field(None, description="Short 1-2 sentence overall appraisal")
    grounding_mode: str = Field(default="general_knowledge", description="'rag_grounded' or 'general_knowledge'")
    retrieved_sources: List[Dict[str, Any]] = Field(default_factory=list, description="Knowledge base reference documents used")

class VideoRecordUploadOut(BaseModel):
    question_id: int
    video_url: Optional[str] = None
    audio_url: Optional[str] = None
    transcript: str
    transcription_status: str
    evaluation: EvaluationResult
    video_analytics: Optional[Dict[str, Any]] = None
    audio_analytics: Optional[Dict[str, Any]] = None
    is_finished: bool
    next_question: Optional[str] = None
    next_question_id: Optional[int] = None
    next_question_audio_url: Optional[str] = None
    is_follow_up: Optional[bool] = False
    follow_up_context: Optional[str] = None
    grounding_mode: Optional[str] = "general_knowledge"
    retrieved_sources: Optional[List[Dict[str, Any]]] = None
    progress: float

class QuestionFeedbackOut(BaseModel):
    question_id: int
    question_number: int
    question_text: str
    question_audio_url: Optional[str] = None
    is_follow_up: Optional[bool] = False
    follow_up_context: Optional[str] = None
    user_answer: Optional[str] = None
    video_url: Optional[str] = None
    audio_url: Optional[str] = None
    transcription_status: Optional[str] = None
    overall_score: Optional[float] = None
    feedback_text: Optional[str] = None
    evaluation_json: Optional[Dict[str, Any]] = None
    video_analytics: Optional[Dict[str, Any]] = None
    audio_analytics: Optional[Dict[str, Any]] = None
    category_scores: Optional[CategoryScores] = None
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    missing_concepts: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)
    improved_sample_answer: Optional[str] = None
    grounding_mode: Optional[str] = "general_knowledge"
    retrieved_sources: Optional[List[Dict[str, Any]]] = None

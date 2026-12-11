from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime

class InterviewStart(BaseModel):
    role: str = Field(..., example="Frontend Developer")
    company: str = Field(..., example="Google")
    difficulty: str = Field(..., example="Medium")
    experience_level: Optional[str] = Field("Mid-level", example="Mid-level")
    interview_type: str = Field(..., example="Technical")
    persona: str = Field(..., example="Friendly Mentor")
    duration: int = Field(15, example=15) # in minutes

class InterviewStartOut(BaseModel):
    session_id: int
    first_question: str
    question_id: int
    question_audio_url: Optional[str] = None
    role: str
    company: str
    difficulty: str
    experience_level: Optional[str] = "Mid-level"
    persona: str
    total_questions: int

class AnswerIn(BaseModel):
    session_id: Optional[int] = None
    question_id: int
    answer: str

class InterviewFinishIn(BaseModel):
    session_id: int

class QuestionEvaluation(BaseModel):
    score: float
    feedback: str
    category_scores: Dict[str, float]

class AnswerOut(BaseModel):
    evaluation_summary: str
    score: float
    star_analysis: Optional[Dict[str, Any]] = None
    evaluation_result: Optional[Dict[str, Any]] = None
    next_question: Optional[str] = None
    next_question_id: Optional[int] = None
    next_question_audio_url: Optional[str] = None
    is_follow_up: Optional[bool] = False
    follow_up_context: Optional[str] = None
    progress: float
    is_finished: bool

class InterviewQuestionOut(BaseModel):
    id: int
    question_number: int
    question_text: str
    question_audio_url: Optional[str] = None
    is_follow_up: Optional[bool] = False
    follow_up_context: Optional[str] = None
    user_answer: Optional[str] = None
    audio_url: Optional[str] = None
    video_url: Optional[str] = None
    transcription_status: Optional[str] = None
    score: Optional[float] = None
    feedback_text: Optional[str] = None
    star_analysis: Optional[Dict[str, Any]] = None
    evaluation_json: Optional[Dict[str, Any]] = None
    video_analytics: Optional[Dict[str, Any]] = None
    audio_analytics: Optional[Dict[str, Any]] = None
    recording_consent: Optional[bool] = False
    grounding_mode: Optional[str] = "general_knowledge"
    retrieved_sources: Optional[List[Dict[str, Any]]] = None

class InterviewSessionOut(BaseModel):
    id: int
    role: str
    company: str
    difficulty: str
    experience_level: Optional[str] = "Mid-level"
    interview_type: str
    persona: str
    duration_minutes: int
    status: str
    created_at: datetime
    current_question_number: int
    total_questions: int
    questions: List[InterviewQuestionOut]

class InterviewHistoryOut(BaseModel):
    id: int
    role: str
    company: Optional[str]
    created_at: datetime
    overall_score: Optional[float]
    technical_score: Optional[float] = None
    communication_score: Optional[float] = None
    type: str
    status: str
    duration_minutes: Optional[int] = 15
    has_recordings: bool = False
    avg_wpm: Optional[float] = None
    visual_presence_score: Optional[float] = None

class InterviewReportOut(BaseModel):
    session_id: int
    role: str
    company: Optional[str]
    interview_type: str
    difficulty: str
    experience_level: Optional[str] = "Mid-level"
    duration_minutes: Optional[int] = 15
    created_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    overall_score: float
    star_score: float = 0.0
    communication_score: float
    technical_score: float
    confidence_score: float
    # Feature 6: Explicit 15-section Performance Report dimensions
    relevance_score: float = 0.0
    completeness_score: float = 0.0
    category_averages: Dict[str, float] = Field(default_factory=dict)
    speaking_metrics: Dict[str, Any] = Field(default_factory=dict)
    visual_metrics: Dict[str, Any] = Field(default_factory=dict)
    areas_for_improvement: List[str] = Field(default_factory=list)
    sample_improved_answers: List[Dict[str, Any]] = Field(default_factory=list)
    summary: str
    strengths: List[str]
    weaknesses: List[str]
    recommendations: List[str]
    privacy_notice: Optional[str] = None
    questions: List[InterviewQuestionOut]

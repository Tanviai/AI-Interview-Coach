from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, JSON, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.session import Base

class Interview(Base):
    __tablename__ = "interviews"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True)
    
    type = Column(String(50), nullable=False)           # HR, Behavioral, Technical, Mixed, Coding
    role = Column(String(100), nullable=False)          # Frontend, Backend, etc.
    company = Column(String(100), nullable=True)        # Google, Amazon, etc.
    difficulty = Column(String(20), default="Medium")   # Easy, Medium, Hard
    experience_level = Column(String(50), default="Mid-level") # Fresher, Junior, Mid-level, Senior
    duration_minutes = Column(Integer, default=15)
    persona = Column(String(50), default="Friendly")    # Friendly, Strict HR, FAANG, Startup
    status = Column(String(50), default="in_progress")  # in_progress, completed
    
    # Evaluation Scores
    overall_score = Column(Float, nullable=True)
    communication_score = Column(Float, nullable=True)
    technical_score = Column(Float, nullable=True)
    star_score = Column(Float, nullable=True)
    confidence_score = Column(Float, nullable=True)
    
    # Detail analysis & summary report
    summary = Column(Text, nullable=True)
    report_json = Column(JSON, nullable=True)          # Detailed breakdown (strengths, weaknesses, tips, CV & speech aggregates)
    consent_given = Column(Boolean, default=False)     # Explicit user consent before video/audio recording
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    user = relationship("User", back_populates="interviews")
    questions = relationship("InterviewQuestion", back_populates="interview", cascade="all, delete-orphan")

class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    id = Column(Integer, primary_key=True, index=True)
    interview_id = Column(Integer, ForeignKey("interviews.id", ondelete="CASCADE"), nullable=False)
    question_number = Column(Integer, nullable=False)
    question_text = Column(Text, nullable=False)
    question_audio_url = Column(String(500), nullable=True) # AI TTS spoken question audio
    is_follow_up = Column(Boolean, default=False)
    follow_up_context = Column(String(500), nullable=True)
    ideal_answer = Column(Text, nullable=True)
    
    # User's response
    user_answer = Column(Text, nullable=True)
    audio_url = Column(String(500), nullable=True)     # For voice interviews
    video_url = Column(String(500), nullable=True)     # For video interviews
    transcription_status = Column(String(50), default="completed") # pending, completed, failed
    
    # AI Evaluation for this single question
    score = Column(Float, nullable=True)
    feedback_text = Column(Text, nullable=True)
    star_analysis = Column(JSON, nullable=True)        # Detected Situation, Task, Action, Result for behavioral
    evaluation_json = Column(JSON, nullable=True)      # Detailed scores for relevance, grammar, depth, etc.
    
    # RAG Grounding & Sources (Phase 3)
    grounding_mode = Column(String(50), default="general_knowledge") # rag_grounded, general_knowledge
    retrieved_sources = Column(JSON, nullable=True)    # Source citations [{document_name, topic, similarity_score, snippet}]

    # Phase 4: Observable Video & Audio Communication Analytics + Privacy
    video_analytics = Column(JSON, nullable=True)      # Facial landmarks, gaze/orientation, posture alignment
    audio_analytics = Column(JSON, nullable=True)      # WPM, filler words, long pauses, fluency consistency
    recording_consent = Column(Boolean, default=False) # Explicit recording consent logged

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    answered_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    interview = relationship("Interview", back_populates="questions")

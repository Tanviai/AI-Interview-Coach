from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.session import Base

class Interview(Base):
    __tablename__ = "interviews"

    id = Column(Integer, primary key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    type = Column(String(50), nullable=False)           # HR, Behavioral, Technical, Coding, System Design
    role = Column(String(100), nullable=False)          # Frontend, Backend, etc.
    company = Column(String(100), nullable=True)        # Google, Amazon, etc.
    difficulty = Column(String(20), default="Medium")
    duration_minutes = Column(Integer, default=15)
    persona = Column(String(50), default="Friendly")    # Friendly, Strict HR, FAANG, Startup
    
    # Evaluation Scores
    overall_score = Column(Float, nullable=True)
    communication_score = Column(Float, nullable=True)
    technical_score = Column(Float, nullable=True)
    star_score = Column(Float, nullable=True)
    confidence_score = Column(Float, nullable=True)
    
    # Detail analysis & summary report
    summary = Column(Text, nullable=True)
    report_json = Column(JSON, nullable=True)          # Detailed breakdown (strengths, weaknesses, tips)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    user = relationship("User", back_populates="interviews")
    questions = relationship("InterviewQuestion", back_populates="interview", cascade="all, delete-orphan")

class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    id = Column(Integer, primary key=True, index=True)
    interview_id = Column(Integer, ForeignKey("interviews.id", ondelete="CASCADE"), nullable=False)
    question_text = Column(Text, nullable=False)
    ideal_answer = Column(Text, nullable=True)
    
    # User's response
    user_answer = Column(Text, nullable=True)
    audio_url = Column(String(500), nullable=True)     # For voice interviews
    
    # AI Evaluation for this single question
    score = Column(Float, nullable=True)
    feedback_text = Column(Text, nullable=True)
    star_analysis = Column(JSON, nullable=True)        # Detected Situation, Task, Action, Result for behavioral
    evaluation_json = Column(JSON, nullable=True)      # Detailed scores for relevance, grammar, depth, etc.
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    interview = relationship("Interview", back_populates="questions")

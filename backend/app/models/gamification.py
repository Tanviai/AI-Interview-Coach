from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.session import Base

class UserAchievement(Base):
    __tablename__ = "user_achievements"

    id = Column(Integer, primary key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    achievement_key = Column(String(50), nullable=False)   # e.g., "first_interview", "streak_3", "perfect_score"
    title = Column(String(100), nullable=False)             # e.g., "First Step"
    description = Column(String(255), nullable=False)
    unlocked_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    user = relationship("User", back_populates="achievements")

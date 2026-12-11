from app.db.session import Base
from app.models.user import User, Profile
from app.models.resume import Resume
from app.models.interview import Interview, InterviewQuestion
from app.models.mentor import MentorChat
from app.models.gamification import UserAchievement
from app.models.coding import CodingSubmission

# Alias for compatibility with user requirements
MentorMessage = MentorChat

# Export Base and all models
__all__ = [
    "Base",
    "User",
    "Profile",
    "Resume",
    "Interview",
    "InterviewQuestion",
    "MentorChat",
    "MentorMessage",
    "UserAchievement",
    "CodingSubmission"
]

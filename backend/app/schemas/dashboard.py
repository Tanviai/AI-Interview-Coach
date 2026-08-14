from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class DashboardSummary(BaseModel):
    total_interviews: int = 0
    average_score: float = 0.0
    best_score: float = 0.0
    current_streak: int = 0
    longest_streak: int = 0
    completed_interviews: int = 0


class PerformanceCategory(BaseModel):
    category: str
    label: str
    score: float = 0.0


class DashboardPerformance(BaseModel):
    categories: list[PerformanceCategory] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)


class RecentInterview(BaseModel):
    id: int
    type: str
    role: str
    company: Optional[str] = None
    difficulty: str
    score: Optional[float] = None
    status: str
    created_at: datetime
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AchievementOut(BaseModel):
    id: int
    achievement_key: str
    title: str
    description: str
    unlocked_at: datetime

    class Config:
        from_attributes = True

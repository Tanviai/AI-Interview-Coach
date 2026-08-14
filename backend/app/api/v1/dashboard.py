from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.dashboard import (
    AchievementOut,
    DashboardPerformance,
    DashboardSummary,
    RecentInterview,
)
from app.services.dashboard import (
    build_achievements,
    build_performance,
    build_recent_interviews,
    build_summary,
    refresh_dashboard_data,
)

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interviews = refresh_dashboard_data(current_user, db)
    return build_summary(current_user, interviews)


@router.get("/performance", response_model=DashboardPerformance)
def get_dashboard_performance(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interviews = refresh_dashboard_data(current_user, db)
    return build_performance(interviews)


@router.get("/recent-interviews", response_model=list[RecentInterview])
def get_recent_interviews(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interviews = refresh_dashboard_data(current_user, db)
    return build_recent_interviews(interviews)


@router.get("/achievements", response_model=list[AchievementOut])
def get_achievements(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    refresh_dashboard_data(current_user, db)
    return build_achievements(db, current_user.id)

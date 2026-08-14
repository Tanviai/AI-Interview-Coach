"""Dashboard data aggregation helpers."""

from collections import Counter
from statistics import mean

from sqlalchemy.orm import Session

from app.models.gamification import UserAchievement
from app.models.interview import Interview
from app.models.user import User
from app.schemas.dashboard import (
    AchievementOut,
    DashboardPerformance,
    DashboardSummary,
    PerformanceCategory,
    RecentInterview,
)
from app.services.gamification import check_and_award_achievements, compute_streaks, get_activity_dates


CATEGORY_FIELDS = [
    ("behavioral", "star_score", "Behavioral"),
    ("technical", "technical_score", "Technical"),
    ("communication", "communication_score", "Communication"),
    ("problem_solving", "confidence_score", "Problem Solving"),
    ("overall", "overall_score", "Overall"),
]

DEFAULT_WEAKNESSES = [
    "Problem Explanation",
    "STAR → Action section",
    "Technical Depth",
]


def _avg(values: list[float]) -> float:
    return round(mean(values), 1) if values else 0.0


def _interview_status(interview: Interview) -> str:
    if interview.completed_at and interview.overall_score is not None:
        return "completed"
    if interview.completed_at:
        return "completed"
    return "in_progress"


def _collect_report_items(interviews: list[Interview], key: str) -> list[str]:
    items: list[str] = []
    for interview in interviews:
        if not interview.report_json or not isinstance(interview.report_json, dict):
            continue
        raw = interview.report_json.get(key, [])
        if isinstance(raw, list):
            items.extend(str(item) for item in raw if item)
        elif isinstance(raw, str) and raw.strip():
            items.append(raw.strip())
    return items


def _derive_weaknesses(categories: list[PerformanceCategory]) -> list[str]:
    scored = [c for c in categories if c.category != "overall" and c.score > 0]
    if not scored:
        return DEFAULT_WEAKNESSES[:]

    scored.sort(key=lambda c: c.score)
    weaknesses = [f"Improve {c.label} (currently {c.score:.0f}%)" for c in scored[:3]]
    return weaknesses


def _derive_strengths(categories: list[PerformanceCategory], report_strengths: list[str]) -> list[str]:
    if report_strengths:
        counts = Counter(report_strengths)
        return [item for item, _ in counts.most_common(4)]

    scored = [c for c in categories if c.category != "overall" and c.score > 0]
    if not scored:
        return ["Consistent practice", "Willingness to learn"]

    scored.sort(key=lambda c: c.score, reverse=True)
    return [f"Strong {c.label} ({c.score:.0f}%)" for c in scored[:3]]


def get_user_interviews(db: Session, user_id: int) -> list[Interview]:
    return (
        db.query(Interview)
        .filter(Interview.user_id == user_id)
        .order_by(Interview.created_at.desc())
        .all()
    )


def build_summary(user: User, interviews: list[Interview]) -> DashboardSummary:
    completed = [i for i in interviews if i.completed_at is not None]
    scores = [i.overall_score for i in completed if i.overall_score is not None]

    activity_dates = get_activity_dates(completed or interviews)
    current_streak, longest_streak = compute_streaks(activity_dates)

    if user.profile and user.profile.streak_count and current_streak == 0:
        current_streak = user.profile.streak_count

    return DashboardSummary(
        total_interviews=len(interviews),
        completed_interviews=len(completed),
        average_score=_avg(scores),
        best_score=round(max(scores), 1) if scores else 0.0,
        current_streak=current_streak,
        longest_streak=longest_streak,
    )


def build_performance(interviews: list[Interview]) -> DashboardPerformance:
    completed = [i for i in interviews if i.completed_at is not None]

    categories: list[PerformanceCategory] = []
    for key, field, label in CATEGORY_FIELDS:
        values = [
            getattr(i, field)
            for i in completed
            if getattr(i, field) is not None
        ]
        categories.append(
            PerformanceCategory(category=key, label=label, score=_avg(values))
        )

    report_strengths = _collect_report_items(completed, "strengths")
    report_weaknesses = _collect_report_items(completed, "weaknesses")

    strengths = _derive_strengths(categories, report_strengths)
    weaknesses = report_weaknesses[:4] if report_weaknesses else _derive_weaknesses(categories)

    return DashboardPerformance(
        categories=categories,
        strengths=strengths,
        weaknesses=weaknesses,
    )


def build_recent_interviews(interviews: list[Interview], limit: int = 10) -> list[RecentInterview]:
    recent: list[RecentInterview] = []
    for interview in interviews[:limit]:
        recent.append(
            RecentInterview(
                id=interview.id,
                type=interview.type,
                role=interview.role,
                company=interview.company,
                difficulty=interview.difficulty,
                score=interview.overall_score,
                status=_interview_status(interview),
                created_at=interview.created_at,
                completed_at=interview.completed_at,
            )
        )
    return recent


def build_achievements(db: Session, user_id: int) -> list[AchievementOut]:
    achievements = (
        db.query(UserAchievement)
        .filter(UserAchievement.user_id == user_id)
        .order_by(UserAchievement.unlocked_at.desc())
        .all()
    )
    return [AchievementOut.model_validate(a) for a in achievements]


def refresh_dashboard_data(user: User, db: Session) -> list[Interview]:
    check_and_award_achievements(user, db)
    db.refresh(user)
    return get_user_interviews(db, user.id)

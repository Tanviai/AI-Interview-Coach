"""Reusable gamification and achievement logic."""

from datetime import date, datetime, timedelta, timezone
from typing import Iterable

from sqlalchemy.orm import Session

from app.models.gamification import UserAchievement
from app.models.interview import Interview
from app.models.user import Profile, User

ACHIEVEMENT_DEFINITIONS: dict[str, dict[str, str]] = {
    "first_interview": {
        "title": "First Interview",
        "description": "Completed your first mock interview.",
    },
    "interviews_5": {
        "title": "5 Interviews Completed",
        "description": "Completed 5 mock interviews.",
    },
    "interviews_10": {
        "title": "10 Interviews Completed",
        "description": "Completed 10 mock interviews.",
    },
    "streak_7": {
        "title": "7 Day Streak",
        "description": "Practiced for 7 consecutive days.",
    },
    "streak_30": {
        "title": "30 Day Streak",
        "description": "Practiced for 30 consecutive days.",
    },
    "score_80": {
        "title": "Score Above 80",
        "description": "Achieved an interview score above 80%.",
    },
    "score_90": {
        "title": "90+ Score",
        "description": "Achieved an interview score above 90%.",
    },
}


def _to_date(value: datetime | date | None) -> date | None:
    if value is None:
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if value.tzinfo is None:
        return value.date()
    return value.astimezone(timezone.utc).date()


def compute_streaks(activity_dates: Iterable[date]) -> tuple[int, int]:
    """Return (current_streak, longest_streak) from unique activity dates."""
    unique_dates = sorted(set(activity_dates))
    if not unique_dates:
        return 0, 0

    longest = 1
    current_run = 1
    for i in range(1, len(unique_dates)):
        if unique_dates[i] - unique_dates[i - 1] == timedelta(days=1):
            current_run += 1
        else:
            longest = max(longest, current_run)
            current_run = 1
    longest = max(longest, current_run)

    today = datetime.now(timezone.utc).date()
    yesterday = today - timedelta(days=1)
    last_date = unique_dates[-1]

    if last_date < yesterday:
        return 0, longest

    current = 1
    for i in range(len(unique_dates) - 1, 0, -1):
        if unique_dates[i] - unique_dates[i - 1] == timedelta(days=1):
            current += 1
        else:
            break

    return current, longest


def get_activity_dates(interviews: list[Interview]) -> list[date]:
    dates: list[date] = []
    for interview in interviews:
        if interview.completed_at:
            d = _to_date(interview.completed_at)
        else:
            d = _to_date(interview.created_at)
        if d:
            dates.append(d)
    return dates


def sync_profile_streak(profile: Profile, current_streak: int, db: Session) -> None:
    profile.streak_count = current_streak
    profile.last_activity_date = datetime.now(timezone.utc)
    db.add(profile)


def _award_if_missing(
    db: Session,
    user_id: int,
    achievement_key: str,
    existing_keys: set[str],
) -> UserAchievement | None:
    if achievement_key in existing_keys or achievement_key not in ACHIEVEMENT_DEFINITIONS:
        return None

    definition = ACHIEVEMENT_DEFINITIONS[achievement_key]
    achievement = UserAchievement(
        user_id=user_id,
        achievement_key=achievement_key,
        title=definition["title"],
        description=definition["description"],
    )
    db.add(achievement)
    existing_keys.add(achievement_key)
    return achievement


def check_and_award_achievements(user: User, db: Session) -> list[UserAchievement]:
    """
    Evaluate achievement criteria and award any newly earned achievements.
    Intended to be called after interview completion or on dashboard load.
    """
    interviews = (
        db.query(Interview)
        .filter(Interview.user_id == user.id)
        .order_by(Interview.created_at.asc())
        .all()
    )
    completed = [i for i in interviews if i.completed_at is not None]
    completed_count = len(completed)

    scores = [i.overall_score for i in completed if i.overall_score is not None]
    best_score = max(scores) if scores else 0

    activity_dates = get_activity_dates(completed or interviews)
    current_streak, longest_streak = compute_streaks(activity_dates)

    profile = user.profile
    if profile:
        sync_profile_streak(profile, current_streak, db)

    existing = (
        db.query(UserAchievement)
        .filter(UserAchievement.user_id == user.id)
        .all()
    )
    existing_keys = {a.achievement_key for a in existing}
    newly_awarded: list[UserAchievement] = []

    checks: list[tuple[bool, str]] = [
        (completed_count >= 1, "first_interview"),
        (completed_count >= 5, "interviews_5"),
        (completed_count >= 10, "interviews_10"),
        (longest_streak >= 7 or current_streak >= 7, "streak_7"),
        (longest_streak >= 30 or current_streak >= 30, "streak_30"),
        (best_score >= 80, "score_80"),
        (best_score >= 90, "score_90"),
    ]

    for condition, key in checks:
        if condition:
            awarded = _award_if_missing(db, user.id, key, existing_keys)
            if awarded:
                newly_awarded.append(awarded)

    if newly_awarded:
        db.commit()

    return newly_awarded

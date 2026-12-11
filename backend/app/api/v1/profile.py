from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app.db.session import get_db
from app.models.user import User, Profile
from app.api.deps import get_current_user

router = APIRouter(prefix="/profile", tags=["profile"])

class ProfileUpdateIn(BaseModel):
    name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    college: Optional[str] = None
    branch: Optional[str] = None
    graduation_year: Optional[str] = None
    target_company: Optional[str] = None
    target_role: Optional[str] = None
    skills: Optional[str] = None
    github: Optional[str] = None
    linkedin: Optional[str] = None
    bio: Optional[str] = None

class ProfileResponse(BaseModel):
    id: int
    user_id: int
    email: str
    name: str
    first_name: Optional[str]
    last_name: Optional[str]
    college: Optional[str]
    branch: Optional[str]
    graduation_year: Optional[str]
    target_company: Optional[str]
    target_role: Optional[str]
    skills: Optional[str]
    github: Optional[str]
    linkedin: Optional[str]
    bio: Optional[str]
    streak_count: int
    resume_score: Optional[int]

def _build_profile_response(user: User, profile: Profile) -> dict:
    full_name = f"{profile.first_name or ''} {profile.last_name or ''}".strip()
    if not full_name:
        full_name = user.email.split("@")[0]

    return {
        "id": profile.id,
        "user_id": user.id,
        "email": user.email,
        "name": full_name,
        "first_name": profile.first_name,
        "last_name": profile.last_name,
        "college": profile.college,
        "branch": profile.branch,
        "graduation_year": profile.graduation_year,
        "target_company": profile.target_company,
        "target_role": profile.target_role or profile.role_preference,
        "skills": profile.skills,
        "github": profile.github,
        "linkedin": profile.linkedin,
        "bio": profile.bio,
        "streak_count": profile.streak_count or 0,
        "resume_score": profile.resume_score
    }

@router.get("", response_model=ProfileResponse)
def get_user_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves the profile of the authenticated user, initializing it if missing."""
    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    if not profile:
        profile = Profile(user_id=current_user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)

    return _build_profile_response(current_user, profile)

@router.put("", response_model=ProfileResponse)
def update_user_profile(
    payload: ProfileUpdateIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Updates candidate profile details and persists them in MySQL."""
    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    if not profile:
        profile = Profile(user_id=current_user.id)
        db.add(profile)

    if payload.name:
        parts = payload.name.strip().split(" ", 1)
        profile.first_name = parts[0]
        profile.last_name = parts[1] if len(parts) > 1 else ""
    elif payload.first_name is not None or payload.last_name is not None:
        if payload.first_name is not None:
            profile.first_name = payload.first_name
        if payload.last_name is not None:
            profile.last_name = payload.last_name

    if payload.college is not None:
        profile.college = payload.college
    if payload.branch is not None:
        profile.branch = payload.branch
    if payload.graduation_year is not None:
        profile.graduation_year = payload.graduation_year
    if payload.target_company is not None:
        profile.target_company = payload.target_company
    if payload.target_role is not None:
        profile.target_role = payload.target_role
        profile.role_preference = payload.target_role
    if payload.skills is not None:
        profile.skills = payload.skills
    if payload.github is not None:
        profile.github = payload.github
    if payload.linkedin is not None:
        profile.linkedin = payload.linkedin
    if payload.bio is not None:
        profile.bio = payload.bio

    db.commit()
    db.refresh(profile)

    return _build_profile_response(current_user, profile)

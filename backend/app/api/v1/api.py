from fastapi import APIRouter
from app.api.v1.auth import router as auth_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.resume import router as resume_router
from app.api.v1.interview import router as interview_router
from app.api.v1.coding import router as coding_router
from app.api.v1.mentor import router as mentor_router
from app.api.v1.profile import router as profile_router
from app.api.v1.rag import router as rag_router

# Core API Router for version 1
api_router = APIRouter()

# Register sub-routers
api_router.include_router(auth_router)
api_router.include_router(dashboard_router)
api_router.include_router(resume_router)
api_router.include_router(interview_router)
api_router.include_router(coding_router)
api_router.include_router(mentor_router)
api_router.include_router(profile_router)
api_router.include_router(rag_router, prefix="/rag", tags=["RAG Knowledge Base"])

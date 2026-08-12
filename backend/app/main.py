from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy.sql import text
from contextlib import asynccontextmanager

from app.core.config import settings
from app.db.session import engine, get_db, Base
from app.api.v1.api import api_router
# Import models to ensure they are registered on Base.metadata before create_all
import app.models 

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Ensure tables exist
    try:
        Base.metadata.create_all(bind=engine)
        print("MySQL Database tables verified and created successfully.")
    except Exception as e:
        print(f"Failed to create database tables (check MySQL credentials): {e}")
    yield
    # Shutdown logic goes here (if any)

app = FastAPI(
    title="AI Interview Coach API",
    description="Backend API for the AI Interview Coach SaaS platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Register v1 router
app.include_router(api_router, prefix="/api/v1")

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {
        "message": "Welcome to the AI Interview Coach API. View documentation at /docs",
        "status": "online"
    }

@app.get("/api/v1/health")
def health_check(db: Session = Depends(get_db)):
    db_status = "unhealthy"
    try:
        db.execute(text("SELECT 1"))
        db_status = "healthy"
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"
        
    return {
        "status": "ok" if db_status == "healthy" else "error",
        "environment": settings.ENVIRONMENT,
        "database": db_status
    }

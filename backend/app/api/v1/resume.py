import os
import time
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.resume import Resume
from app.models.user import User, Profile
from app.schemas.resume import ResumeOut, JobMatchIn, JobMatchOut
from app.services.resume_parser import ResumeParserService
from app.services.ats_analyzer import ATSAnalyzerService
from app.api.deps import get_current_user

router = APIRouter(prefix="/resume", tags=["resume"])

# Directory configuration for local uploads
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "uploads")

def ensure_upload_dir_exists():
    if not os.path.exists(UPLOAD_DIR):
        os.makedirs(UPLOAD_DIR)

@router.post("/upload", response_model=ResumeOut, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Accepts, extracts, parses, and scores a PDF resume.
    Ensures a single resume per user (updates if one already exists).
    """
    # 1. Validate file extension and MIME type
    if not file.filename.lower().endswith(".pdf") or file.content_type != "application/pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Only PDF files are accepted."
        )

    # 2. Save file locally (enforcing size limits up to 5MB)
    ensure_upload_dir_exists()
    
    # Generate unique sanitized filename
    timestamp = int(time.time())
    safe_filename = f"resume_{current_user.id}_{timestamp}.pdf"
    file_path = os.path.join(UPLOAD_DIR, safe_filename)

    file_size = 0
    try:
        with open(file_path, "wb") as buffer:
            # Read in chunks to check size
            chunk_size = 1024 * 1024  # 1MB chunks
            while chunk := await file.read(chunk_size):
                file_size += len(chunk)
                if file_size > 5 * 1024 * 1024:  # 5MB limit
                    # Clean up file and abort
                    buffer.close()
                    os.remove(file_path)
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail="File too large. Maximum allowed size is 5MB."
                    )
                buffer.write(chunk)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Could not write file: {str(e)}"
        )

    # 3. Perform text extraction
    try:
        extracted_text = ResumeParserService.extract_text_from_pdf(file_path)
    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Error reading PDF content: {str(e)}"
        )

    # 4. Parse details into structured formats
    parsed_data = ResumeParserService.parse_resume(extracted_text)

    # 5. Run ATS analysis
    ats_results = ATSAnalyzerService.analyze_resume(parsed_data)
    ats_score = ats_results.get("ats_score", 0)

    # 6. Save or Update in database
    db_resume = db.query(Resume).filter(Resume.user_id == current_user.id).first()
    
    if db_resume:
        # Delete old file to save space
        if os.path.exists(db_resume.file_path):
            try:
                os.remove(db_resume.file_path)
            except Exception:
                pass
        
        # Update existing record
        db_resume.filename = file.filename
        db_resume.file_path = file_path
        db_resume.file_size = file_size
        db_resume.extracted_text = extracted_text
        db_resume.parsed_data = parsed_data
        db_resume.ats_analysis = ats_results
        db_resume.ats_score = ats_score
    else:
        # Create new record
        db_resume = Resume(
            user_id=current_user.id,
            filename=file.filename,
            file_path=file_path,
            file_size=file_size,
            extracted_text=extracted_text,
            parsed_data=parsed_data,
            ats_analysis=ats_results,
            ats_score=ats_score
        )
        db.add(db_resume)

    # Sync to Profile for backward/other components compatibility
    profile = current_user.profile
    if not profile:
        profile = Profile(user_id=current_user.id)
        db.add(profile)
    profile.resume_text = extracted_text
    profile.resume_score = ats_score

    db.commit()
    db.refresh(db_resume)
    
    return db_resume

@router.get("/me", response_model=ResumeOut)
def get_user_resume(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Retrieves the currently parsed resume information for the active user."""
    db_resume = db.query(Resume).filter(Resume.user_id == current_user.id).first()
    if not db_resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No resume uploaded yet."
        )
    return db_resume

@router.post("/analyze-job", response_model=JobMatchOut)
def match_job_description(
    payload: JobMatchIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Compares the user's current resume skills/history against a job description."""
    db_resume = db.query(Resume).filter(Resume.user_id == current_user.id).first()
    if not db_resume:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload a resume first before running job matching."
        )
    
    analysis = ATSAnalyzerService.analyze_job_description(db_resume.parsed_data, payload.job_description)
    return analysis

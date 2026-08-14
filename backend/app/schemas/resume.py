from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime

# Structured parsed resume information
class ParsedResumeData(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    professional_summary: Optional[str] = None
    education: List[Dict[str, Any]] = []
    work_experience: List[Dict[str, Any]] = []
    projects: List[Dict[str, Any]] = []
    technical_skills: List[str] = []
    certifications: List[str] = []
    achievements: List[str] = []
    links: List[str] = []

# Output schema for ATS Analysis
class ATSAnalysisResult(BaseModel):
    ats_score: int
    strengths: List[str] = []
    weaknesses: List[str] = []
    missing_sections: List[str] = []
    keyword_suggestions: List[str] = []
    formatting_suggestions: List[str] = []
    skill_matches: List[str] = []

# Response payload for resume uploads
class ResumeOut(BaseModel):
    id: int
    user_id: int
    filename: str
    file_size: int
    extracted_text: Optional[str] = None
    parsed_data: Optional[ParsedResumeData] = None
    ats_analysis: Optional[ATSAnalysisResult] = None
    ats_score: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Request schema for matching against a job description
class JobMatchIn(BaseModel):
    job_description: str

# Response schema for job description matching
class JobMatchOut(BaseModel):
    match_score: int
    matched_skills: List[str] = []
    missing_skills: List[str] = []
    important_keywords: List[str] = []
    recommendations: List[str] = []
    relevant_experience: List[str] = []

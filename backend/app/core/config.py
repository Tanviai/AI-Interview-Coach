import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    # App Settings
    ENVIRONMENT: str = "development"
    PORT: int = 8000
    
    # JWT Settings
    SECRET_KEY: str = "supersecretjwtkeythatshouldbechangedinproduction123!"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    
    # Database Settings (MySQL/SQLAlchemy)
    DATABASE_URL: str = "mysql+pymysql://root:rootpassword@localhost:3306/interview_coach"
    
    # AI Settings
    ACTIVE_LLM_PROVIDER: str = "openai"
    OPENAI_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    
    # Ollama Settings
    OLLAMA_API_BASE: str = "http://localhost:11434/v1"
    OLLAMA_MODEL: str = "llama3"
    
    # Text-To-Speech Settings
    ELEVENLABS_API_KEY: Optional[str] = None

    # Load from .env file if available
    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()

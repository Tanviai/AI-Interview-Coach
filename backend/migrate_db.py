from sqlalchemy import text
from app.db.session import engine, Base
import app.models

def migrate():
    print("Running database migrations...")
    Base.metadata.create_all(bind=engine)
    
    interview_columns = [
        ("status", "VARCHAR(50) DEFAULT 'in_progress'"),
        ("resume_id", "INT NULL"),
        ("star_score", "FLOAT NULL"),
        ("report_json", "JSON NULL"),
        ("persona", "VARCHAR(50) DEFAULT 'Friendly'"),
        ("duration_minutes", "INT DEFAULT 15"),
        ("experience_level", "VARCHAR(50) DEFAULT 'Mid-level'"),
        ("consent_given", "BOOLEAN DEFAULT FALSE")
    ]

    question_columns = [
        ("question_number", "INT DEFAULT 1"),
        ("answered_at", "DATETIME NULL"),
        ("star_analysis", "JSON NULL"),
        ("evaluation_json", "JSON NULL"),
        ("video_url", "VARCHAR(500) NULL"),
        ("transcription_status", "VARCHAR(50) DEFAULT 'completed'"),
        ("question_audio_url", "VARCHAR(500) NULL"),
        ("is_follow_up", "BOOLEAN DEFAULT FALSE"),
        ("follow_up_context", "VARCHAR(500) NULL"),
        ("grounding_mode", "VARCHAR(50) DEFAULT 'general_knowledge'"),
        ("retrieved_sources", "JSON NULL"),
        ("video_analytics", "JSON NULL"),
        ("audio_analytics", "JSON NULL"),
        ("recording_consent", "BOOLEAN DEFAULT FALSE")
    ]

    with engine.connect() as conn:
        for col_name, col_type in interview_columns:
            try:
                conn.execute(text(f"ALTER TABLE interviews ADD COLUMN {col_name} {col_type}"))
                conn.commit()
                print(f"Added column interviews.{col_name}")
            except Exception as e:
                pass

        for col_name, col_type in question_columns:
            try:
                conn.execute(text(f"ALTER TABLE interview_questions ADD COLUMN {col_name} {col_type}"))
                conn.commit()
                print(f"Added column interview_questions.{col_name}")
            except Exception as e:
                pass

    print("Migration completed.")

if __name__ == "__main__":
    migrate()

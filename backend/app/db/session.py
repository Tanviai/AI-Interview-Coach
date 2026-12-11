import re
from urllib.parse import unquote
import pymysql
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.core.config import settings

def create_database_if_not_exists():
    """
    Connects to MySQL server and ensures the database exists.
    This runs before SQLAlchemy engine is initialized to avoid connection errors.
    """
    url = settings.DATABASE_URL
    if "mysql" in url:
        # Parse connection URL: mysql+pymysql://user:password@host:port/dbname
        match = re.match(r"mysql\+pymysql://([^:]+):([^@]+)@([^:/]+)(?::(\d+))?/(.+)", url)
        if match:
            user, password, host, port, dbname = match.groups()
            user = unquote(user)
            password = unquote(password)
            port = int(port) if port else 3306
            # Remove any query parameters like ?charset=utf8
            if "?" in dbname:
                dbname = dbname.split("?")[0]
            
            try:
                # Connect to server without database
                conn = pymysql.connect(
                    host=host,
                    user=user,
                    password=password,
                    port=port
                )
                cursor = conn.cursor()
                cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{dbname}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
                conn.commit()
                cursor.close()
                conn.close()
                print(f"MySQL database '{dbname}' verified or created.")
            except Exception as e:
                print(f"Pre-startup database creation check failed (verify your MySQL credentials in .env): {e}")

# Check/Create the DB
create_database_if_not_exists()

# Initialize SQLAlchemy engine
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    """
    FastAPI dependency that provides a transactional database session.
    Closes the session after request completion.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

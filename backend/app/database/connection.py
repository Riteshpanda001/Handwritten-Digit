"""
Database engine, session factory, and table creation setup using SQLAlchemy.
Supports both SQLite (local development) and PostgreSQL (Render production).
"""
import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
from typing import Generator
from app.config import settings

# Normalize legacy postgres:// URI (used by Render/Heroku) to postgresql:// required by SQLAlchemy 2.0+
raw_db_url = settings.DATABASE_URL
if raw_db_url.startswith("postgres://"):
    DATABASE_URL = raw_db_url.replace("postgres://", "postgresql://", 1)
else:
    DATABASE_URL = raw_db_url

connect_args = {}
engine_kwargs = {}

if DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False
    sqlite_path = DATABASE_URL.replace("sqlite:///", "")
    dir_name = os.path.dirname(sqlite_path)
    if dir_name:
        os.makedirs(dir_name, exist_ok=True)
else:
    # PostgreSQL cloud connection pool settings
    engine_kwargs["pool_pre_ping"] = True
    engine_kwargs["pool_recycle"] = 300

engine = create_engine(DATABASE_URL, connect_args=connect_args, **engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def init_db():
    """Initializes database tables safely and handles backwards-compatible column additions."""
    Base.metadata.create_all(bind=engine)

    # Safe migration: ensure session_id column exists on pre-existing databases
    try:
        with engine.begin() as conn:
            if DATABASE_URL.startswith("sqlite"):
                cols = [row[1] for row in conn.execute(text("PRAGMA table_info(prediction_history)")).fetchall()]
                if cols and "session_id" not in cols:
                    conn.execute(text("ALTER TABLE prediction_history ADD COLUMN session_id VARCHAR"))
            elif "postgres" in DATABASE_URL:
                conn.execute(text("ALTER TABLE prediction_history ADD COLUMN IF NOT EXISTS session_id VARCHAR"))
    except Exception:
        pass


def get_db() -> Generator:
    """Dependency provider for database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

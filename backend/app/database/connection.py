"""
Database engine, session factory, and table creation setup using SQLAlchemy.
Supports both SQLite (local development) and PostgreSQL (Render production).
"""
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from typing import Generator

# Normalize legacy postgres:// URI (used by Render/Heroku) to postgresql:// required by SQLAlchemy
raw_db_url = os.getenv("DATABASE_URL", "sqlite:///./predictions.db")
if raw_db_url.startswith("postgres://"):
    DATABASE_URL = raw_db_url.replace("postgres://", "postgresql://", 1)
else:
    DATABASE_URL = raw_db_url

connect_args = {}
engine_kwargs = {}

if DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False
else:
    # PostgreSQL cloud connection settings
    engine_kwargs["pool_pre_ping"] = True
    engine_kwargs["pool_recycle"] = 300

engine = create_engine(DATABASE_URL, connect_args=connect_args, **engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def init_db():
    """Initializes database tables."""
    Base.metadata.create_all(bind=engine)


def get_db() -> Generator:
    """Dependency provider for database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

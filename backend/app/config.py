"""
Application Configuration settings using pydantic_settings.
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Handwritten Digit Classifier API"
    API_V1_STR: str = "/api/v1"
    # Path settings
    BASE_DIR: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DATABASE_URL: str = f"sqlite:///{os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'predictions.db').replace(chr(92), '/')}"
    MODEL_PATH: str = os.path.join(BASE_DIR, "models", "digit_classifier.pt")
    UPLOAD_DIR: str = os.path.join(BASE_DIR, "uploads")
    ARCHIVE_DIR: str = os.path.join(os.path.dirname(BASE_DIR), "archive")

    # Security settings
    ADMIN_TOKEN: Optional[str] = None

    # CORS settings (supports comma-separated URLs or wildcard *)
    ALLOWED_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,*"

    @property
    def cors_origins(self) -> list[str]:
        if not self.ALLOWED_ORIGINS:
            return ["http://localhost:5173", "http://127.0.0.1:5173"]
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]

    # Upload and rate limit settings
    MAX_UPLOAD_SIZE_MB: int = 5
    RATE_LIMIT_PREDICT: str = "60/minute"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

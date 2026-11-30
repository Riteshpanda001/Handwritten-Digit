"""
Utility functions for image validation, saving uploads, size limits, and base64 handling.
"""
import os
import uuid
import base64
from fastapi import HTTPException
from app.core.exceptions import InvalidImageFormatException
from app.core.constants import SUPPORTED_IMAGE_TYPES

MAX_UPLOAD_FILES = 20


def validate_image_size(file_bytes: bytes, max_mb: int = 5):
    """Validates that image bytes do not exceed the max upload size limit."""
    max_bytes = max_mb * 1024 * 1024
    if len(file_bytes) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Uploaded file exceeds maximum limit of {max_mb} MB."
        )


def save_upload_bytes(upload_dir: str, file_bytes: bytes, original_filename: str) -> str:
    """Saves raw uploaded image bytes with a sanitized extension and LRU cap to prevent disk leaks."""
    os.makedirs(upload_dir, exist_ok=True)
    raw_ext = os.path.splitext(original_filename)[1].lower()
    ext = raw_ext if raw_ext in [".png", ".jpg", ".jpeg", ".bmp", ".webp"] else ".png"
    unique_filename = f"{uuid.uuid4().hex}{ext}"
    target_path = os.path.join(upload_dir, unique_filename)
    with open(target_path, "wb") as f:
        f.write(file_bytes)

    # Prune oldest files if directory exceeds MAX_UPLOAD_FILES to prevent disk exhaustion
    try:
        files = [
            os.path.join(upload_dir, f)
            for f in os.listdir(upload_dir)
            if f != ".gitkeep" and os.path.isfile(os.path.join(upload_dir, f))
        ]
        if len(files) > MAX_UPLOAD_FILES:
            files.sort(key=os.path.getmtime)
            for old_file in files[:-MAX_UPLOAD_FILES]:
                try:
                    os.remove(old_file)
                except OSError:
                    pass
    except Exception:
        pass

    return unique_filename


def validate_content_type(content_type: str):
    """Validates if image content type is supported."""
    if content_type not in SUPPORTED_IMAGE_TYPES:
        raise InvalidImageFormatException(
            f"Unsupported content type: {content_type}. Supported: {SUPPORTED_IMAGE_TYPES}"
        )

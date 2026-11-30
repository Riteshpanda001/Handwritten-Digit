"""
Prediction endpoints for base64 canvas drawings and file image uploads.
"""
import logging
from typing import Optional
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Request, Header
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.schemas.prediction_schema import CanvasPredictionRequest, PredictionResponse
from app.services.prediction_service import PredictionService
from app.dependencies import get_prediction_service
from app.utils.image_utils import save_upload_bytes, validate_content_type, validate_image_size
from app.ml.model_loader import ModelLoader
from app.config import settings
from app.core.rate_limit import limiter

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/predict", tags=["Prediction"])


def _ensure_model_available():
    """Validates that the classifier model is loaded and ready for inference."""
    if not ModelLoader.is_loaded():
        # Attempt just-in-time load if model path configured
        if settings.MODEL_PATH:
            try:
                ModelLoader.load_model(settings.MODEL_PATH)
                if ModelLoader.is_loaded():
                    return
            except (FileNotFoundError, RuntimeError) as e:
                logger.error(f"Failed to load model from {settings.MODEL_PATH}: {e}")
                raise HTTPException(
                    status_code=503,
                    detail=f"Digit classifier model service is currently unavailable. Trained model artifact is not loaded: {e}"
                )
        raise HTTPException(
            status_code=503,
            detail="Digit classifier model service is currently unavailable. Trained model artifact is not loaded."
        )


@router.post("", response_model=PredictionResponse, summary="Predict Digit from Canvas Base64 Data (Base Route Alias)")
@router.post("/canvas", response_model=PredictionResponse, summary="Predict Digit from Canvas Base64 Data")
@limiter.limit(lambda: settings.RATE_LIMIT_PREDICT)
def predict_canvas(
    request: Request,
    payload: CanvasPredictionRequest,
    x_session_id: Optional[str] = Header(None, alias="X-Session-ID"),
    db: Session = Depends(get_db),
    prediction_service: PredictionService = Depends(get_prediction_service)
):
    """
    Accepts base64 encoded image string drawn on canvas, performs image normalization
    and auto-centering, and predicts the handwritten digit (0-9).
    """
    _ensure_model_available()

    if not payload.image_data or not payload.image_data.strip():
        raise HTTPException(
            status_code=400,
            detail="Drawing canvas payload is empty. Please draw a digit (0-9) before predicting."
        )

    # Guard against oversized canvas payload
    max_b64_len = int(settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024 * 1.4)
    if len(payload.image_data) > max_b64_len:
        raise HTTPException(
            status_code=413,
            detail=f"Canvas payload exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB."
        )

    try:
        return prediction_service.predict_canvas(payload.image_data, db=db, user_id=None, session_id=x_session_id)
    except HTTPException:
        raise
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))
    except Exception as e:
        logger.error(f"Unexpected error processing canvas prediction: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="An unexpected internal error occurred while processing the digit prediction."
        )


@router.post("/image", response_model=PredictionResponse, summary="Predict Digit from Uploaded Image File")
@limiter.limit(lambda: settings.RATE_LIMIT_PREDICT)
async def predict_image(
    request: Request,
    file: UploadFile = File(...),
    x_session_id: Optional[str] = Header(None, alias="X-Session-ID"),
    db: Session = Depends(get_db),
    prediction_service: PredictionService = Depends(get_prediction_service)
):
    """
    Accepts an uploaded image file (PNG, JPG, BMP, WebP), extracts the digit contour,
    centers and normalizes it to 28x28, and predicts the digit.
    """
    _ensure_model_available()

    if not file or not file.filename:
        raise HTTPException(status_code=400, detail="No file was uploaded. Please upload a valid digit image.")

    if file.content_type:
        validate_content_type(file.content_type)

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    validate_image_size(file_bytes, settings.MAX_UPLOAD_SIZE_MB)

    saved_filename = save_upload_bytes(settings.UPLOAD_DIR, file_bytes, file.filename or "digit.png")

    try:
        return prediction_service.predict_image_bytes(
            file_bytes, filename=saved_filename, db=db, user_id=None, session_id=x_session_id
        )
    except HTTPException:
        raise
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))
    except Exception as e:
        logger.error(f"Unexpected error processing image upload: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="An unexpected internal error occurred while analyzing the uploaded image."
        )

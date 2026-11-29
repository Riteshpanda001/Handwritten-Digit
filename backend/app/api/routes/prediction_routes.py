"""
Prediction endpoints for base64 canvas drawings and file image uploads.
"""
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Request
from sqlalchemy.orm import Session
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.database.connection import get_db
from app.schemas.prediction_schema import CanvasPredictionRequest, PredictionResponse
from app.services.prediction_service import PredictionService
from app.dependencies import get_prediction_service
from app.utils.image_utils import save_upload_bytes, validate_content_type, validate_image_size
from app.config import settings

router = APIRouter(prefix="/predict", tags=["Prediction"])
limiter = Limiter(key_func=get_remote_address)


@router.post("", response_model=PredictionResponse, summary="Predict Digit from Canvas Base64 Data (Base Route Alias)")
@router.post("/canvas", response_model=PredictionResponse, summary="Predict Digit from Canvas Base64 Data")
@limiter.limit(settings.RATE_LIMIT_PREDICT)
def predict_canvas(
    request: Request,
    payload: CanvasPredictionRequest,
    db: Session = Depends(get_db),
    prediction_service: PredictionService = Depends(get_prediction_service)
):
    """
    Accepts base64 encoded image string drawn on canvas, performs image normalization
    and auto-centering, and predicts the handwritten digit (0-9).
    """
    # Guard against oversized canvas payload
    max_b64_len = int(settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024 * 1.4)
    if len(payload.image_data) > max_b64_len:
        raise HTTPException(
            status_code=413,
            detail=f"Canvas payload exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB."
        )

    try:
        return prediction_service.predict_canvas(payload.image_data, db=db, user_id=None)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to process canvas prediction: {str(e)}")


@router.post("/image", response_model=PredictionResponse, summary="Predict Digit from Uploaded Image File")
@limiter.limit(settings.RATE_LIMIT_PREDICT)
async def predict_image(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    prediction_service: PredictionService = Depends(get_prediction_service)
):
    """
    Accepts an uploaded image file (PNG, JPG, BMP, WebP), extracts the digit contour,
    centers and normalizes it to 28x28, and predicts the digit.
    """
    if file.content_type:
        validate_content_type(file.content_type)
    
    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    validate_image_size(file_bytes, settings.MAX_UPLOAD_SIZE_MB)

    saved_filename = save_upload_bytes(settings.UPLOAD_DIR, file_bytes, file.filename or "digit.png")

    try:
        return prediction_service.predict_image_bytes(file_bytes, filename=saved_filename, db=db, user_id=None)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to process image file: {str(e)}")

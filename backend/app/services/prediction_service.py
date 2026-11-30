"""
Prediction service handling machine learning inference and database logging.
"""
import logging
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
from app.ml.predictor import DigitPredictor
from app.services.preprocessing_service import PreprocessingService
from app.database.repositories import PredictionRepository

logger = logging.getLogger(__name__)


class PredictionService:
    """Orchestrates preprocessing, model inference, and record persistence."""

    def __init__(self, model_path: str):
        self.predictor = DigitPredictor(model_path)

    def predict_canvas(
        self,
        image_data: str,
        db: Session,
        user_id: Optional[int] = None,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Processes base64 canvas data, runs prediction, and logs to history database."""
        tensor_input = PreprocessingService.process_canvas(image_data)
        prediction_result = self.predictor.predict(tensor_input)

        # Log prediction to database history with defensive exception handling
        try:
            record = PredictionRepository.create_record(
                db=db,
                input_type="canvas",
                predicted_digit=prediction_result["predicted_digit"],
                confidence=prediction_result["confidence"],
                confidence_scores=prediction_result["confidence_scores"],
                user_id=user_id,
                session_id=session_id
            )
            prediction_result["record_id"] = record.id
            prediction_result["created_at"] = record.created_at or datetime.now(timezone.utc)
        except Exception as db_err:
            logger.warning(f"Database logging skipped due to connection or storage error: {db_err}")
            prediction_result["record_id"] = None
            prediction_result["created_at"] = datetime.now(timezone.utc)

        return prediction_result

    def predict_image_bytes(
        self,
        image_bytes: bytes,
        filename: str,
        db: Session,
        user_id: Optional[int] = None,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Processes uploaded image bytes, runs prediction, and logs to database."""
        tensor_input = PreprocessingService.process_image(image_bytes)
        prediction_result = self.predictor.predict(tensor_input)

        try:
            record = PredictionRepository.create_record(
                db=db,
                input_type="image_upload",
                predicted_digit=prediction_result["predicted_digit"],
                confidence=prediction_result["confidence"],
                confidence_scores=prediction_result["confidence_scores"],
                image_filename=filename,
                user_id=user_id,
                session_id=session_id
            )
            prediction_result["record_id"] = record.id
            prediction_result["created_at"] = record.created_at or datetime.now(timezone.utc)
        except Exception as db_err:
            logger.warning(f"Database logging skipped due to connection or storage error: {db_err}")
            prediction_result["record_id"] = None
            prediction_result["created_at"] = datetime.now(timezone.utc)

        return prediction_result

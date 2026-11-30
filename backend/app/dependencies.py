"""
Dependency injection bindings for FastAPI endpoints.
"""
from typing import Optional
from app.config import settings
from app.services.prediction_service import PredictionService
from app.services.model_service import ModelService
from app.services.history_service import HistoryService

_prediction_service: Optional[PredictionService] = None
_model_service: Optional[ModelService] = None
_history_service: Optional[HistoryService] = None


def get_prediction_service() -> PredictionService:
    global _prediction_service
    if _prediction_service is None or _prediction_service.predictor.model_path != settings.MODEL_PATH:
        _prediction_service = PredictionService(model_path=settings.MODEL_PATH)
    return _prediction_service


def get_model_service() -> ModelService:
    global _model_service
    if _model_service is None or _model_service.model_path != settings.MODEL_PATH:
        _model_service = ModelService(model_path=settings.MODEL_PATH)
    return _model_service


def get_history_service() -> HistoryService:
    global _history_service
    if _history_service is None:
        _history_service = HistoryService()
    return _history_service

"""
Endpoints for querying model information and triggering model reload.
"""
import logging
from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException
from app.config import settings
from app.schemas.model_schema import ModelInfoResponse, ModelReloadResponse
from app.services.model_service import ModelService
from app.dependencies import get_model_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/model", tags=["Model Information"])


@router.get("/info", response_model=ModelInfoResponse, summary="Get Model Architecture Metadata")
def get_model_info(model_service: ModelService = Depends(get_model_service)):
    """Returns details about loaded classifier model, input shapes, device, and class labels."""
    return model_service.get_info()


@router.post("/reload", response_model=ModelReloadResponse, summary="Reload Model Weights from Disk")
def reload_model(
    x_admin_token: Optional[str] = Header(None, alias="X-Admin-Token"),
    model_service: ModelService = Depends(get_model_service)
):
    """Triggers forced reload of model weights file from disk into memory."""
    if settings.ADMIN_TOKEN:
        if not x_admin_token or x_admin_token != settings.ADMIN_TOKEN:
            raise HTTPException(
                status_code=401,
                detail="Unauthorized: Invalid or missing X-Admin-Token header."
            )
    else:
        logger.warning("ADMIN_TOKEN is unset; POST /model/reload is currently unprotected.")

    try:
        return model_service.reload()
    except FileNotFoundError as e:
        logger.error(f"Model file not found during reload: {e}")
        raise HTTPException(
            status_code=404,
            detail=f"Model artifact not found: {e}"
        )
    except RuntimeError as e:
        logger.error(f"Runtime error during model reload: {e}")
        raise HTTPException(
            status_code=503,
            detail=f"Failed to reload model: {e}"
        )

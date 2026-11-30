"""
Model loading service singleton for PyTorch model inference.
"""
import os
import torch
import logging
from typing import Optional
from app.ml.model_architecture import DigitCNN

logger = logging.getLogger(__name__)


class ModelLoader:
    """Singleton model manager that loads, validates, and caches the trained PyTorch weights."""
    _instance: Optional["ModelLoader"] = None
    _model: Optional[DigitCNN] = None
    _model_path: Optional[str] = None
    _device: torch.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ModelLoader, cls).__new__(cls)
        return cls._instance

    @classmethod
    def load_model(cls, model_path: str, force_reload: bool = False) -> DigitCNN:
        """Loads and validates weights from model_path into DigitCNN instance.

        Raises:
            FileNotFoundError: If the model weight file does not exist.
            RuntimeError: If the checkpoint is corrupted or incompatible.
        """
        if cls._model is not None and not force_reload and cls._model_path == model_path:
            return cls._model

        logger.info(f"Loading trained digit classifier weights from {model_path} onto {cls._device}")

        if not os.path.exists(model_path):
            cls._model = None
            cls._model_path = None
            err_msg = f"Trained model artifact not found at '{model_path}'. Cannot initialize classifier."
            logger.error(err_msg)
            raise FileNotFoundError(err_msg)

        try:
            state_dict = torch.load(model_path, map_location=cls._device, weights_only=True)
            if not isinstance(state_dict, (dict, torch.nn.modules.container.OrderedDict)):
                raise ValueError(f"Expected state_dict dictionary but received {type(state_dict).__name__}")

            model = DigitCNN(num_classes=10)
            model.load_state_dict(state_dict, strict=True)
            model.to(cls._device)
            model.eval()

            cls._model = model
            cls._model_path = model_path
            logger.info(f"Successfully loaded and verified trained PyTorch CNN from {model_path}")
            return cls._model
        except Exception as e:
            cls._model = None
            cls._model_path = None
            logger.error(f"Failed to load or validate PyTorch model weights from {model_path}: {e}", exc_info=True)
            raise RuntimeError(f"Corrupted or incompatible model weights at '{model_path}': {e}") from e

    @classmethod
    def get_model(cls) -> Optional[DigitCNN]:
        return cls._model

    @classmethod
    def is_loaded(cls) -> bool:
        return cls._model is not None

    @classmethod
    def get_device(cls) -> torch.device:
        return cls._device

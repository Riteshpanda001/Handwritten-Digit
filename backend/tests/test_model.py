"""
Unit tests for model architecture and inference predictor.
"""
import sys
import os
import torch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from app.ml.model_architecture import DigitCNN
from app.ml.predictor import DigitPredictor
from app.ml.model_loader import ModelLoader
from app.config import settings
from app.main import app

client = TestClient(app)


def test_digit_cnn_forward():
    model = DigitCNN(num_classes=10)
    model.eval()
    dummy_input = torch.randn(2, 1, 28, 28)
    output = model(dummy_input)
    assert output.shape == (2, 10)


def test_digit_predictor():
    predictor = DigitPredictor(settings.MODEL_PATH)
    dummy_input = torch.zeros((1, 28, 28), dtype=torch.float32)
    dummy_input[0, 5:23, 14] = 1.0  # draw vertical stroke for digit 1
    result = predictor.predict(dummy_input)

    assert "predicted_digit" in result
    assert 0 <= result["predicted_digit"] <= 9
    assert "confidence" in result
    assert len(result["probabilities"]) == 10


def test_missing_model_file_returns_503(monkeypatch):
    """Assert that when model weights cannot be loaded, prediction returns HTTP 503."""
    original_model = ModelLoader._model
    original_path = ModelLoader._model_path

    # Unload the model and point settings to nonexistent file
    ModelLoader._model = None
    ModelLoader._model_path = None
    monkeypatch.setattr(settings, "MODEL_PATH", "/nonexistent/path/weights.pt")

    try:
        response = client.post(
            "/api/v1/predict/canvas",
            json={"image_data": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="}
        )
        assert response.status_code == 503
        assert "unavailable" in response.json()["detail"].lower()
    finally:
        # Restore model
        ModelLoader._model = original_model
        ModelLoader._model_path = original_path
        from app import dependencies
        dependencies._prediction_service = None
        dependencies._model_service = None


def test_reload_endpoint_missing_file_returns_404(monkeypatch):
    """Assert that POST /model/reload with nonexistent file returns HTTP 404."""
    original_model = ModelLoader._model
    original_path = ModelLoader._model_path

    from app.dependencies import get_model_service
    from app.services.model_service import ModelService

    # Override model service to use nonexistent path
    fake_service = ModelService("/nonexistent/model.pt")
    app.dependency_overrides[get_model_service] = lambda: fake_service

    try:
        response = client.post("/api/v1/model/reload")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
    finally:
        app.dependency_overrides.pop(get_model_service, None)
        ModelLoader._model = original_model
        ModelLoader._model_path = original_path

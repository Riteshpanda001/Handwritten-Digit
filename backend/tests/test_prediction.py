"""
Unit tests for API prediction routes and history endpoints without authentication requirements.
"""
import sys
import os
import io
import base64
from PIL import Image, ImageDraw
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.main import app
from app.database.connection import Base, get_db

client = TestClient(app)


@pytest.fixture(autouse=True)
def override_test_db(tmp_path):
    """Use an isolated temporary SQLite database for tests to prevent modifying predictions.db."""
    test_db_path = tmp_path / "test_predictions.db"
    test_engine = create_engine(
        f"sqlite:///{test_db_path}",
        connect_args={"check_same_thread": False}
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    def _get_test_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _get_test_db
    yield
    app.dependency_overrides.pop(get_db, None)


def test_predict_canvas_endpoint():
    img = Image.new("L", (28, 28), color=0)
    draw = ImageDraw.Draw(img)
    draw.line((5, 5, 20, 20), fill=255, width=4)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64_str = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")

    response = client.post("/api/v1/predict/canvas", json={"image_data": b64_str})
    assert response.status_code == 200
    data = response.json()
    assert "predicted_digit" in data
    assert "confidence" in data
    assert "record_id" in data


def test_predict_empty_canvas_returns_400():
    img = Image.new("L", (28, 28), color=0)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64_str = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")

    response = client.post("/api/v1/predict/canvas", json={"image_data": b64_str})
    assert response.status_code == 400


def test_predict_image_endpoint():
    img = Image.new("L", (28, 28), color=255)
    draw = ImageDraw.Draw(img)
    draw.line([(14, 4), (14, 24)], fill=0, width=3)  # draw black digit stroke
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    response = client.post(
        "/api/v1/predict/image",
        files={"file": ("digit.png", buf, "image/png")}
    )
    assert response.status_code == 200
    data = response.json()
    assert "predicted_digit" in data


def test_history_endpoints():
    session_header = {"X-Session-ID": "test-session-123"}

    # Generate a prediction to populate history for this session
    img = Image.new("L", (28, 28), color=0)
    draw = ImageDraw.Draw(img)
    draw.line((5, 5, 20, 20), fill=255, width=4)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64_str = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")

    pred_resp = client.post("/api/v1/predict/canvas", json={"image_data": b64_str}, headers=session_header)
    assert pred_resp.status_code == 200

    response = client.get("/api/v1/history", headers=session_header)
    assert response.status_code == 200
    data = response.json()
    assert data["total_count"] >= 1
    assert len(data["records"]) >= 1

    # Clear history for this session
    clear_resp = client.delete("/api/v1/history/clear", headers=session_header)
    assert clear_resp.status_code == 200
    assert clear_resp.json()["status"] == "success"
    assert clear_resp.json()["deleted_count"] >= 1

    # Verify history is now empty for this session
    after_clear = client.get("/api/v1/history", headers=session_header)
    assert after_clear.status_code == 200
    assert after_clear.json()["total_count"] == 0


def test_clear_history_without_session_header_deletes_nothing():
    session_header = {"X-Session-ID": "test-session-keep"}

    # Create a record under a specific session
    img = Image.new("L", (28, 28), color=0)
    draw = ImageDraw.Draw(img)
    draw.line((5, 5, 20, 20), fill=255, width=4)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64_str = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")

    pred_resp = client.post("/api/v1/predict/canvas", json={"image_data": b64_str}, headers=session_header)
    assert pred_resp.status_code == 200

    # Attempt to clear history without X-Session-ID header
    clear_resp = client.delete("/api/v1/history/clear")
    assert clear_resp.status_code == 200
    clear_data = clear_resp.json()
    assert clear_data["status"] == "success"
    assert clear_data["deleted_count"] == 0

    # Confirm the session record was not deleted
    history_resp = client.get("/api/v1/history", headers=session_header)
    assert history_resp.status_code == 200
    assert history_resp.json()["total_count"] >= 1


def test_rate_limit_exceeded(monkeypatch):
    """Assert that exceeding RATE_LIMIT_PREDICT triggers HTTP 429."""
    from app.core.rate_limit import limiter
    from app.config import settings
    limiter.reset()
    monkeypatch.setattr(settings, "RATE_LIMIT_PREDICT", "2/minute")

    img = Image.new("L", (28, 28), color=0)
    draw = ImageDraw.Draw(img)
    draw.line((5, 5, 20, 20), fill=255, width=4)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64_str = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")

    headers = {"X-Forwarded-For": "203.0.113.195"}

    # Request 1 (allowed)
    r1 = client.post("/api/v1/predict/canvas", json={"image_data": b64_str}, headers=headers)
    assert r1.status_code == 200

    # Request 2 (allowed)
    r2 = client.post("/api/v1/predict/canvas", json={"image_data": b64_str}, headers=headers)
    assert r2.status_code == 200

    # Request 3 (exceeded -> HTTP 429)
    r3 = client.post("/api/v1/predict/canvas", json={"image_data": b64_str}, headers=headers)
    assert r3.status_code == 429
    limiter.reset()

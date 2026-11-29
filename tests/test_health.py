"""Unit tests for consultation booking health endpoint."""

from fastapi.testclient import TestClient

from src.main import app

CLIENT = TestClient(app)


def test_health_check() -> None:
    """Verify that /health endpoint responds with HTTP 200 and ok status."""
    response = CLIENT.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

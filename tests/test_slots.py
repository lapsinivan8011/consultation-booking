"""Unit tests for consultation slots endpoint."""

from fastapi.testclient import TestClient

from src.main import app

CLIENT = TestClient(app)


def test_list_slots() -> None:
    """Verify that /slots endpoint returns HTTP 200 and slot list."""
    response = CLIENT.get("/slots")
    assert response.status_code == 200
    payload = response.json()
    assert "slots" in payload
    assert len(payload["slots"]) == 3
    assert payload["slots"][0] == {"id": 1, "time": "10:00", "available": True}

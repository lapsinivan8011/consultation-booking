"""Unit tests for consultation booking endpoint."""

from fastapi.testclient import TestClient

import src.main as main_module
from src.main import app

CLIENT = TestClient(app)


def _reset_state() -> None:
    """Reset in-memory slots and bookings before each test."""
    main_module.BOOKINGS.clear()
    main_module.DEFAULT_SLOTS[:] = [
        {"id": 1, "time": "10:00", "available": True},
        {"id": 2, "time": "11:00", "available": True},
        {"id": 3, "time": "14:00", "available": False},
    ]


def test_create_booking_success() -> None:
    """Verify booking an available slot returns 201 and marks slot unavailable."""
    _reset_state()
    response = CLIENT.post(
        "/bookings",
        json={"slot_id": 1, "client_name": "Ivan"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["booking"]["slot_id"] == 1
    assert data["booking"]["client_name"] == "Ivan"

    slots_response = CLIENT.get("/slots")
    slots = slots_response.json()["slots"]
    assert slots[0]["available"] is False


def test_create_booking_unavailable_slot() -> None:
    """Verify booking an already unavailable slot returns HTTP 409."""
    _reset_state()
    response = CLIENT.post(
        "/bookings",
        json={"slot_id": 3, "client_name": "Ivan"},
    )
    assert response.status_code == 409


def test_create_booking_missing_slot() -> None:
    """Verify booking a nonexistent slot returns HTTP 404."""
    _reset_state()
    response = CLIENT.post(
        "/bookings",
        json={"slot_id": 999, "client_name": "Ivan"},
    )
    assert response.status_code == 404

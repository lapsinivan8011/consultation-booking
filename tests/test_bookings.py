"""Unit tests for consultation booking endpoints."""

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


def test_list_bookings() -> None:
    """Verify listing bookings returns created entries."""
    _reset_state()
    CLIENT.post("/bookings", json={"slot_id": 1, "client_name": "Ivan"})

    response = CLIENT.get("/bookings")
    assert response.status_code == 200
    bookings = response.json()["bookings"]
    assert len(bookings) == 1
    assert bookings[0]["client_name"] == "Ivan"


def test_cancel_booking_success() -> None:
    """Verify deleting a booking returns 204 and frees the slot."""
    _reset_state()
    created = CLIENT.post(
        "/bookings",
        json={"slot_id": 1, "client_name": "Ivan"},
    ).json()["booking"]

    delete_response = CLIENT.delete(f"/bookings/{created['id']}")
    assert delete_response.status_code == 204
    assert CLIENT.get("/bookings").json()["bookings"] == []
    assert CLIENT.get("/slots").json()["slots"][0]["available"] is True


def test_cancel_booking_missing() -> None:
    """Verify deleting a nonexistent booking returns HTTP 404."""
    _reset_state()
    response = CLIENT.delete("/bookings/999")
    assert response.status_code == 404

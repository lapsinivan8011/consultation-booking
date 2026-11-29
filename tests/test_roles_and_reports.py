"""Tests for role access, notifications, and workload report."""

from fastapi.testclient import TestClient

from src.main import BOOKINGS, DEFAULT_SLOTS, NOTIFICATIONS, app

client = TestClient(app)


def setup_function() -> None:
    """Reset in-memory state before each test."""
    DEFAULT_SLOTS[:] = [
        {"id": 1, "time": "10:00", "available": True},
        {"id": 2, "time": "11:00", "available": True},
        {"id": 3, "time": "14:00", "available": False},
    ]
    BOOKINGS.clear()
    NOTIFICATIONS.clear()


def test_teacher_can_create_slot() -> None:
    """Teacher role can add a new slot."""
    response = client.post(
        "/slots",
        json={"time": "16:00"},
        headers={"X-Role": "teacher"},
    )
    assert response.status_code == 201
    assert response.json()["slot"]["time"] == "16:00"


def test_student_cannot_create_slot() -> None:
    """Student role gets 403 when trying to create a slot."""
    response = client.post(
        "/slots",
        json={"time": "16:00"},
        headers={"X-Role": "student"},
    )
    assert response.status_code == 403


def test_booking_creates_notification() -> None:
    """Booking a slot records a notification."""
    response = client.post(
        "/bookings",
        json={"slot_id": 1, "client_name": "Иван"},
        headers={"X-Role": "student"},
    )
    assert response.status_code == 201

    notif_response = client.get("/notifications")
    assert notif_response.status_code == 200
    notifications = notif_response.json()["notifications"]
    assert len(notifications) == 1
    assert notifications[0]["event"] == "booking_created"


def test_workload_report_for_teacher() -> None:
    """Teacher can view workload statistics."""
    response = client.get("/reports/workload", headers={"X-Role": "teacher"})
    assert response.status_code == 200
    data = response.json()
    assert data["total_slots"] == 3
    assert data["booked_slots"] == 1
    assert data["free_slots"] == 2


def test_student_cannot_view_workload_report() -> None:
    """Student role gets 403 when trying to view workload report."""
    response = client.get("/reports/workload", headers={"X-Role": "student"})
    assert response.status_code == 403
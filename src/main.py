"""FastAPI application entry point for consultation booking."""

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Consultation Booking")

DEFAULT_SLOTS: list[dict[str, object]] = [
    {"id": 1, "time": "10:00", "available": True},
    {"id": 2, "time": "11:00", "available": True},
    {"id": 3, "time": "14:00", "available": False},
]

BOOKINGS: list[dict[str, object]] = []
NOTIFICATIONS: list[dict[str, object]] = []


class BookingRequest(BaseModel):
    """Payload for booking a consultation slot."""

    slot_id: int
    client_name: str


class SlotCreateRequest(BaseModel):
    """Payload for creating a new consultation slot."""

    time: str = Field(min_length=1)


def _require_teacher(x_role: str) -> None:
    """Allow access only for teacher role."""
    if x_role != "teacher":
        raise HTTPException(status_code=403, detail="Teacher role required")


@app.get("/health")
def health_check() -> dict[str, str]:
    """Return service health status."""
    return {"status": "ok"}


@app.get("/slots")
def list_slots() -> dict[str, list[dict[str, object]]]:
    """Return consultation slots."""
    return {"slots": [dict(slot) for slot in DEFAULT_SLOTS]}


@app.post("/slots", status_code=201)
def create_slot(
    payload: SlotCreateRequest,
    x_role: str = Header(default="student"),
) -> dict[str, object]:
    """Create a new consultation slot (teacher only)."""
    _require_teacher(x_role)
    new_id = max((int(slot["id"]) for slot in DEFAULT_SLOTS), default=0) + 1
    new_slot: dict[str, object] = {
        "id": new_id,
        "time": payload.time,
        "available": True,
    }
    DEFAULT_SLOTS.append(new_slot)
    return {"slot": dict(new_slot)}


@app.get("/bookings")
def list_bookings() -> dict[str, list[dict[str, object]]]:
    """Return all consultation bookings."""
    return {"bookings": [dict(booking) for booking in BOOKINGS]}


@app.post("/bookings", status_code=201)
def create_booking(
    payload: BookingRequest,
    x_role: str = Header(default="student"),
) -> dict[str, object]:
    """Book an available consultation slot (student only)."""
    if x_role != "student":
        raise HTTPException(status_code=403, detail="Student role required")

    target_slot = next(
        (slot for slot in DEFAULT_SLOTS if slot["id"] == payload.slot_id),
        None,
    )
    if target_slot is None:
        raise HTTPException(status_code=404, detail="Slot not found")
    if not target_slot["available"]:
        raise HTTPException(status_code=409, detail="Slot is already booked")

    target_slot["available"] = False
    booking: dict[str, object] = {
        "id": len(BOOKINGS) + 1,
        "slot_id": payload.slot_id,
        "client_name": payload.client_name,
    }
    BOOKINGS.append(booking)
    NOTIFICATIONS.append(
        {
            "event": "booking_created",
            "booking_id": booking["id"],
            "client_name": payload.client_name,
            "status": "sent",
        }
    )
    return {"booking": dict(booking)}


@app.delete("/bookings/{booking_id}", status_code=204)
def cancel_booking(booking_id: int) -> None:
    """Cancel an existing booking and free its slot."""
    booking_index = next(
        (index for index, item in enumerate(BOOKINGS) if item["id"] == booking_id),
        None,
    )
    if booking_index is None:
        raise HTTPException(status_code=404, detail="Booking not found")

    removed_booking = BOOKINGS.pop(booking_index)
    slot_id = removed_booking["slot_id"]
    for slot in DEFAULT_SLOTS:
        if slot["id"] == slot_id:
            slot["available"] = True
            break

    NOTIFICATIONS.append(
        {
            "event": "booking_cancelled",
            "booking_id": booking_id,
            "client_name": removed_booking["client_name"],
            "status": "sent",
        }
    )


@app.get("/notifications")
def list_notifications() -> dict[str, list[dict[str, object]]]:
    """Return sent booking notifications."""
    return {"notifications": [dict(item) for item in NOTIFICATIONS]}


@app.get("/reports/workload")
def teacher_workload_report(
    x_role: str = Header(default="student"),
) -> dict[str, object]:
    """Return teacher workload statistics (teacher only)."""
    _require_teacher(x_role)
    total = len(DEFAULT_SLOTS)
    booked = sum(1 for slot in DEFAULT_SLOTS if not slot["available"])
    free = total - booked
    load_percent = round((booked / total) * 100, 1) if total > 0 else 0.0
    return {
        "total_slots": total,
        "booked_slots": booked,
        "free_slots": free,
        "load_percent": load_percent,
    }
"""FastAPI application entry point for consultation booking."""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Consultation Booking")

DEFAULT_SLOTS: list[dict[str, object]] = [
    {"id": 1, "time": "10:00", "available": True},
    {"id": 2, "time": "11:00", "available": True},
    {"id": 3, "time": "14:00", "available": False},
]

BOOKINGS: list[dict[str, object]] = []


class BookingRequest(BaseModel):
    """Payload for booking a consultation slot."""

    slot_id: int
    client_name: str


@app.get("/health")
def health_check() -> dict[str, str]:
    """Return service health status."""
    return {"status": "ok"}


@app.get("/slots")
def list_slots() -> dict[str, list[dict[str, object]]]:
    """Return consultation slots."""
    return {"slots": [dict(slot) for slot in DEFAULT_SLOTS]}


@app.post("/bookings", status_code=201)
def create_booking(payload: BookingRequest) -> dict[str, object]:
    """Book an available consultation slot."""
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
    return {"booking": dict(booking)}

"""FastAPI application entry point for consultation booking."""

from fastapi import FastAPI

app = FastAPI(title="Consultation Booking")

DEFAULT_SLOTS: list[dict[str, object]] = [
    {"id": 1, "time": "10:00", "available": True},
    {"id": 2, "time": "11:00", "available": True},
    {"id": 3, "time": "14:00", "available": False},
]


@app.get("/health")
def health_check() -> dict[str, str]:
    """Return service health status."""
    return {"status": "ok"}


@app.get("/slots")
def list_slots() -> dict[str, list[dict[str, object]]]:
    """Return consultation slots."""
    return {"slots": [dict(slot) for slot in DEFAULT_SLOTS]}

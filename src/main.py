"""FastAPI application entry point for consultation booking."""

from fastapi import FastAPI

app = FastAPI(title="Consultation Booking")


@app.get("/health")
def health_check() -> dict[str, str]:
    """Return service health status."""
    return {"status": "ok"}

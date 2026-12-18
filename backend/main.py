"""Krigsspelsledaren – API:ets startpunkt."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="Krigsspelsledaren")

# Reserv om Vite-proxyn inte används: låt frontend anropa backend direkt.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class HealthResponse(BaseModel):
    status: str


@app.get("/api/health")
def get_health() -> HealthResponse:
    """Visar att backend är igång."""
    return HealthResponse(status="ok")

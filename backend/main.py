"""Krigsspelsledaren – API:ets startpunkt."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Det före yield körs när servern startar."""
    init_db()
    yield


app = FastAPI(title="Krigsspelsledaren", lifespan=lifespan)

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

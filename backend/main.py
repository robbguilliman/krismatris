"""Krigsspelsledaren – API:ets startpunkt. Adresserna finns i routers/."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from db import init_db
from packages import seed_db
from roles import describe_gm_code
from routers import ROUTERS


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Det före yield körs när servern startar."""
    init_db()
    seed_db()
    print(describe_gm_code(), flush=True)
    yield


app = FastAPI(title="Krigsspelsledaren", lifespan=lifespan)

# Reserv om Vite-proxyn inte används: låt frontend anropa backend direkt.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in ROUTERS:
    app.include_router(router)

"""Krigsspelsledaren – API:ets startpunkt. Adresserna finns i routers/."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from db import init_db, open_db
from roles import describe_gm_code
from routers import ROUTERS
from templates import load_built_in_templates
from website import serve_website


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Det före yield körs när servern startar."""
    init_db()
    with open_db() as connection:
        load_built_in_templates(connection)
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
serve_website(app)

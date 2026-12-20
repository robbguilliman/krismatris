"""Krigsspelsledaren – API:ets startpunkt. Adresserna finns i routers/."""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from db import init_db, open_db
from roles import describe_gm_code
from routers import ROUTERS
from security import SecurityHeaders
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


# Startfilerna döljer listan över alla adresser, se start.py. Utan openapi_url finns inte heller /docs.
openapi_url = None if os.environ.get("HIDE_DOCS") else "/openapi.json"
app = FastAPI(title="Krigsspelsledaren", lifespan=lifespan, openapi_url=openapi_url)

# Reserv om Vite-proxyn inte används: låt frontend anropa backend direkt.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(SecurityHeaders)  # läggs till sist, och ligger därför ytterst

for router in ROUTERS:
    app.include_router(router)
serve_website(app)

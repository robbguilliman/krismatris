"""Skyddet mot den som gissar koder, och säkerhetshuvudena på alla svar.

Koderna skyddar mot misstag, se roles.py. Det här gör att de inte heller går att pröva sig fram till.
"""

import time
from collections.abc import MutableMapping
from threading import Lock
from typing import Any

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Receive, Scope, Send

MAX_WRONG = 10  # olika felaktiga koder från samma enhet
WINDOW = 10 * 60  # sekunder

# Webbläsaren får bara hämta från appen själv, och ingen annan sida får visa appen i en ram.
CONTENT_POLICY = (
    "default-src 'self'; object-src 'none'; base-uri 'none'; "
    "form-action 'self'; frame-ancestors 'none'"
)
DOCS = ("/docs", "/redoc")  # FastAPI:s egna sidor hämtar kod utifrån. Finns bara under utveckling


class CodeGuard:
    """Minns felaktiga koder per enhet. Allt ligger i minnet och glöms när appen stängs."""

    def __init__(self) -> None:
        self.lock = Lock()  # FastAPI kan köra flera anrop samtidigt
        self.wrong: dict[str, dict[str, float]] = {}  # enhet -> kod -> när den senast prövades
        self.blocked: dict[str, float] = {}  # enhet -> när spärren släpper
        self.known: set[tuple[str, str]] = set()  # (enhet, kod) som har fungerat

    def is_blocked(self, device: str, code: str, now: float | None = None) -> bool:
        """En kod som redan har fungerat från enheten går förbi spärren. Nya koder gör det inte,
        inte ens rätt kod. Annars kunde den som gissar fortsätta tills det blir rätt."""
        now = time.monotonic() if now is None else now
        with self.lock:
            return self.blocked.get(device, 0) > now and (device, code) not in self.known

    def add_wrong(self, device: str, code: str, now: float | None = None) -> None:
        """Samma kod räknas en gång, för en gammal flik frågar var tredje sekund."""
        now = time.monotonic() if now is None else now
        with self.lock:
            codes = {old: at for old, at in self.wrong.get(device, {}).items() if at > now - WINDOW}
            is_new = code not in codes
            codes[code] = now
            self.wrong[device] = codes
            if len(codes) >= MAX_WRONG:
                self.blocked[device] = now + WINDOW
                del self.wrong[device]
                text = f"Spärrad i tio minuter: {device} prövade {MAX_WRONG} felaktiga koder"
                print(text, flush=True)
            elif is_new:
                print(f"Fel kod från {device} ({len(codes)} av {MAX_WRONG})", flush=True)

    def add_known(self, device: str, code: str) -> None:
        with self.lock:
            self.known.add((device, code))


guard = CodeGuard()


class SecurityHeaders:
    """Lägger till huvudena på varje svar, även på fel och filer."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message: MutableMapping[str, Any]) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["X-Content-Type-Options"] = "nosniff"
                headers["X-Frame-Options"] = "DENY"
                headers["Referrer-Policy"] = "no-referrer"  # spelarlänkarna innehåller koder
                if not scope["path"].startswith(DOCS):
                    headers["Content-Security-Policy"] = CONTENT_POLICY
                if scope["path"].startswith("/api"):
                    headers["Cache-Control"] = "no-store"  # dolda mål ska inte ligga kvar på disken
            await send(message)

        await self.app(scope, receive, send_with_headers)

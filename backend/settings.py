"""Läser hemligheter ur backend/.env. De ska aldrig stå i koden."""

import os
from pathlib import Path

ENV_PATH = Path(__file__).parent / ".env"


def read_setting(name: str, path: Path = ENV_PATH) -> str:
    """Värdet efter NAMN= i .env, annars miljövariabeln med samma namn, annars tom text."""
    if path.exists():
        # utf-8-sig klarar det osynliga tecken som Anteckningar kan lägga först i filen.
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            key, _, value = line.partition("=")
            if key.strip() == name and value.strip():
                return value.strip().strip("\"'")
    return os.environ.get(name, "")

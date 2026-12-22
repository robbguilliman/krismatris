"""Läser och sparar inställningar i backend/.env. Hemligheter ska aldrig stå i koden."""

import os
from pathlib import Path

ENV_PATH = (
    Path(os.environ["KRISMATRIS_DATA_DIR"])
    if os.environ.get("KRISMATRIS_DATA_DIR")
    else Path(__file__).parent
) / ".env"


def read_setting(name: str, path: Path | None = None) -> str:
    """Värdet efter NAMN= i .env, annars miljövariabeln med samma namn, annars tom text."""
    path = path or ENV_PATH
    if path.exists():
        # utf-8-sig klarar det osynliga tecken som Anteckningar kan lägga först i filen.
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if setting_name(line) == name and (value := line.partition("=")[2].strip()):
                return value.strip("\"'")
    return os.environ.get(name, "")


def write_setting(name: str, value: str, path: Path | None = None) -> None:
    """Sparar värdet på sin rad i .env och behåller resten. Saknas filen används .env.example."""
    path = path or ENV_PATH
    source = path if path.exists() else path.with_name(".env.example")
    lines = source.read_text(encoding="utf-8-sig").splitlines() if source.exists() else []
    place = next((n for n, line in enumerate(lines) if setting_name(line) == name), len(lines))
    kept = [line for line in lines if setting_name(line) != name]
    kept.insert(place, f"{name}={value}")
    # En ny fil byter plats med den gamla, så att ett avbrott aldrig lämnar en halv fil.
    draft = path.with_name(".env.tmp")
    draft.write_text("\n".join(kept) + "\n", encoding="utf-8")
    draft.replace(path)


def setting_name(line: str) -> str:
    return line.partition("=")[0].strip()

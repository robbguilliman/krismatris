"""Är AI:n på i appen? Gäller alla omgångar, till skillnad från modellen som väljs per omgång."""

import os
import re

from pydantic import BaseModel

from settings import read_setting, write_setting

KEY_NAME = "ANTHROPIC_API_KEY"
SWITCH_NAME = "AI_ENABLED"  # ändras i appen
LOCK_NAME = "KRISMATRIS_AI"  # av = låst, för en IT-avdelning. Ändras aldrig av appen
OFF = ("av", "off", "0", "nej", "false")
KEY_FORMAT = r"[A-Za-z0-9_-]{20,300}"


class AiSettings(BaseModel):
    has_key: bool  # själva nyckeln skickas aldrig till webbläsaren
    enabled: bool
    locked: bool
    off_reason: str | None  # None = AI:n går att använda
    can_save_key: bool  # bara från datorn som kör appen


class AiSettingsUpdate(BaseModel):
    enabled: bool | None = None
    api_key: str | None = None  # tom text tar bort nyckeln


def is_locked() -> bool:
    """Låset gäller om det står i .env eller i datorns miljövariabler. Det ena häver inte det andra."""
    values = (read_setting(LOCK_NAME), os.environ.get(LOCK_NAME, ""))
    return any(value.strip().lower() in OFF for value in values)


def is_enabled() -> bool:
    return read_setting(SWITCH_NAME).lower() not in OFF


def why_off() -> str | None:
    """Förklaringen som spelledaren ser, eller None när AI:n går att använda."""
    if is_locked():
        return "AI:n är låst av den som sköter datorn"
    if not is_enabled():
        return "AI:n är avstängd i hela appen"
    if not read_setting(KEY_NAME):
        return "API-nyckel saknas"
    return None


def describe(can_save_key: bool) -> AiSettings:
    return AiSettings(
        has_key=bool(read_setting(KEY_NAME)),
        enabled=is_enabled(),
        locked=is_locked(),
        off_reason=why_off(),
        can_save_key=can_save_key,
    )


def is_valid_key(key: str) -> bool:
    """Bara tecken som finns i en nyckel. En radbrytning hade kunnat ändra andra rader i .env."""
    return re.fullmatch(KEY_FORMAT, key) is not None


def save(update: AiSettingsUpdate) -> None:
    if update.api_key is not None:
        write_setting(KEY_NAME, update.api_key)
    if update.enabled is not None:
        write_setting(SWITCH_NAME, "på" if update.enabled else "av")

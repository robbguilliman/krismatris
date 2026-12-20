"""Gäller alla tester: de rör aldrig den riktiga backend/.env, och nyckeln är påhittad."""

from pathlib import Path

import pytest

import security
import settings

NAMES = ("GM_CODE", "ANTHROPIC_API_KEY", "AI_ENABLED", "KRISMATRIS_AI", "AI_MONTHLY_BUDGET")


@pytest.fixture(autouse=True)
def own_settings(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path_factory.mktemp("settings") / ".env"
    path.write_text("ANTHROPIC_API_KEY=pahittad-nyckel-for-tester\n", encoding="utf-8")
    monkeypatch.setattr(settings, "ENV_PATH", path)
    for name in NAMES:
        monkeypatch.delenv(name, raising=False)
    security.guard.__init__()  # glöm koderna från förra testet
    return path

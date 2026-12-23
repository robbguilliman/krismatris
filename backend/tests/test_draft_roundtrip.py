"""En mall som öppnas med Redigera och sparas utan ändringar ska bli exakt likadan.

Mallen går genom utkastet i Nytt scenario (fromPackage och toPackage i setupDraft.js) och
tillbaka. Testet kör den vägen i Node och jämför med originalet, så som servern sparar det."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from packages import ScenarioPackage
from zones import MAP_TEMPLATES

TESTS = Path(__file__).resolve().parent
BUILT_IN = sorted((TESTS.parent / "scenarios").glob("*.json"))
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node behövs för att köra setupDraft.js")


def through_the_draft(packages: list[dict]) -> list[dict]:
    maps = [template.model_dump() for template in MAP_TEMPLATES.values()]
    result = subprocess.run(
        [NODE, str(TESTS / "draft_roundtrip.mjs")],
        input=json.dumps({"maps": maps, "packages": packages}),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return json.loads(result.stdout)


def stored(package: dict) -> dict:
    """Paketet så som servern sparar det."""
    return ScenarioPackage.model_validate(package).model_dump()


def own_template_with_everything() -> dict:
    """En egen mall med egen kartbild och allt som går att fylla i."""
    return {
        "title": "Egen med allt",
        "background": "Bakgrund",
        "question": "Fråga?",
        "time_scale": "Ett drag är en vecka",
        "default_mode": "grund",
        "map_template": "blank",
        "map_image_id": "abc123",
        "map_overlay": "blank",
        "actors": [
            {
                "name": "Röd",
                "goal": "Mål",
                "secret_goal": "Dolt",
                "color": "#ef4444",
                "capabilities": [
                    {"name": "Bonus", "text": "T", "kind": "bonus", "value": 2, "uses": 3},
                    {"name": "Alltid", "text": "T", "kind": "privileged", "value": 1, "uses": None},
                ],
            },
            {"name": "Blå", "goal": "", "secret_goal": "", "color": "#3b82f6", "capabilities": []},
        ],
        "event_cards": [{"title": "Storm", "text": "Blåser", "modifier": -1, "actor": "Blå"}],
        "indicators": [
            {"name": "Ro", "description": "Lugnet", "start_value": 3, "higher_is_better": False}
        ],
        "start_facts": ["Bron är stängd"],
        "tokens": [
            {"label": "Röd", "actor": "Röd", "zone": "B3", "x": 26.0, "y": 44.0, "confirmed": True},
            {"label": "Blå", "actor": "Blå", "zone": None, "x": 5.0, "y": 93.0, "confirmed": False},
            {"label": "Fyren", "actor": None, "zone": "H6", "x": 88.0, "y": 88.0, "confirmed": True},
        ],
        "ai_background": "Regler",
        "ai_criteria": "Kriterier",
    }


@pytest.mark.parametrize("path", BUILT_IN, ids=lambda path: path.stem)
def test_built_in_template_survives_the_draft_unchanged(path: Path) -> None:
    original = json.loads(path.read_text(encoding="utf-8"))
    (after,) = through_the_draft([original])
    assert stored(after) == stored(original)


@pytest.mark.parametrize("overlay", ["blank", "hex", "none"])
def test_own_template_with_custom_map_survives_the_draft_unchanged(overlay: str) -> None:
    original = own_template_with_everything() | {
        "map_template": "hex" if overlay == "hex" else "blank",
        "map_overlay": overlay,
    }
    if overlay == "none":  # utan rutnät finns inga zoner
        original["tokens"] = [token | {"zone": None} for token in original["tokens"]]
    (after,) = through_the_draft([original])
    assert stored(after) == stored(original)

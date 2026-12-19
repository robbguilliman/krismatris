"""Västerös startläge är låst: fixturen sparades innan scenariot flyttade till vastero.json."""

import json
from pathlib import Path

import pytest

import db
from roles import GM
from routers.scenarios import get_scenario
from vastero import start_vastero

FIXTURE = Path(__file__).parent / "fixtures" / "vastero_start.json"
ACTOR = "(SELECT name FROM actors WHERE id = actor_id) AS actor"

# Allt som hör till startläget, utan id och åtkomstkoder.
QUERIES = {
    "scenario": "SELECT title, background, question, current_turn, status FROM scenarios",
    "actors": "SELECT name, goal, secret_goal, color, goal_result FROM actors ORDER BY id",
    "capabilities": f"""SELECT {ACTOR}, name, text, kind, value, uses, deck, in_hand
                        FROM capabilities ORDER BY id""",
    "cards": f"SELECT title, text, modifier, {ACTOR}, drawn_turn FROM cards ORDER BY id",
    "indicators": """SELECT name, description, min_value, max_value, start_value, value,
                            higher_is_better FROM indicators ORDER BY id""",
    "facts": "SELECT text, source_action_id, created_turn, revoked_turn FROM facts ORDER BY id",
    "tokens": f"SELECT label, {ACTOR}, x, y, confirmed FROM tokens ORDER BY id",
}
ZONE_FIELDS = {"name", "supports", "left", "right", "top", "bottom"}


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.init_db()
    start_vastero()


def read_start() -> dict[str, list[dict]]:
    with db.open_db() as connection:
        start = {
            name: [dict(row) for row in connection.execute(query)]
            for name, query in QUERIES.items()
        }
    start["zones"] = [zone.model_dump(include=ZONE_FIELDS) for zone in get_scenario(1, GM).zones]
    return start


def test_vastero_starts_exactly_as_before() -> None:
    start = read_start()
    expected = json.loads(FIXTURE.read_text(encoding="utf-8"))
    expected["scenario"][0]["title"] += ", omgång 1"  # det enda som en omgång har utöver mallen
    assert start == expected

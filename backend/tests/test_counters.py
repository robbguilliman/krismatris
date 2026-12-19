"""Tester för motargumenten som spelare skriver själva."""

import json
from pathlib import Path

import pytest

import db
import roles
from api_client import player_codes, request
from queries import fetch_action
from routers.ai import build_advice_prompt
from vastero import start_vastero

GM = "spelledarens-kod"


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Exempelscenariot (1) och ett eget scenario (2) med en aktör."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    db.init_db()
    start_vastero()
    request("POST", "/api/scenarios", GM, {"title": "Eget"})
    request("POST", "/api/scenarios/2/actors", GM, {"name": "A", "color": "#ffffff"})


def lay_actions(*actor_ids: int) -> None:
    for actor_id in actor_ids:
        body = {"actor_id": actor_id, "description": f"Plan {actor_id}"}
        assert request("POST", "/api/scenarios/1/actions", GM, body)[0] == 201
    if len(actor_ids) == 4:
        assert request("POST", "/api/scenarios/1/reveal-actions", GM)[0] == 200


def object_to(action_id: int, actor_id: int = 1, text: str = "Bron är stängd") -> tuple[int, dict]:
    code = player_codes()[actor_id - 1]
    return request("POST", f"/api/actions/{action_id}/counters", code, {"text": text})


def counters_seen_by(code: str | None, path: str = "/api/scenarios/1") -> list[str]:
    answer = request("GET", path, code)[1]
    actions = answer["actions"] if "actions" in answer else answer["turns"][0]["actions"]
    return [counter["text"] for action in actions for counter in action["player_counters"]]


def test_player_objects_to_another_action() -> None:
    lay_actions(1, 2, 3, 4)
    status, counter = object_to(2, text="  Bron är stängd ")
    assert status == 201
    assert (counter["text"], counter["actor_name"]) == ("Bron är stängd", "Västerö kommun")


def test_own_action_is_refused() -> None:
    lay_actions(1, 2, 3, 4)
    assert object_to(1)[0] == 403


def test_hidden_action_is_refused() -> None:
    lay_actions(1, 2, 3)
    assert object_to(2)[0] == 400


def test_decided_action_is_refused() -> None:
    lay_actions(1, 2, 3, 4)
    counter_id = object_to(2)[1]["id"]
    request("POST", "/api/actions/2/adjudicate", GM)
    assert object_to(2)[0] == 400
    assert request("DELETE", f"/api/counters/{counter_id}", player_codes()[0])[0] == 400
    assert object_to(3)[0] == 201  # de andra handlingarna är inte avgjorda än


def test_another_scenario_is_refused() -> None:
    lay_actions(1, 2, 3, 4)
    assert object_to(2, actor_id=5)[0] == 403


@pytest.mark.parametrize("text", ["", "   ", "x" * 201])
def test_text_must_have_a_sensible_length(text: str) -> None:
    lay_actions(1, 2, 3, 4)
    assert object_to(2, text=text)[0] == 422


def test_only_the_gm_and_the_writer_see_it_before_the_decision() -> None:
    lay_actions(1, 2, 3, 4)
    object_to(2)
    kommun, kraftbolag = player_codes()[:2]
    for path in ("/api/scenarios/1", "/api/scenarios/1/report"):
        assert counters_seen_by(GM, path) == counters_seen_by(kommun, path) == ["Bron är stängd"]
        assert counters_seen_by(kraftbolag, path) == counters_seen_by(None, path) == []
    # Antalet syns för alla, så att stegraden visar samma steg överallt.
    assert request("GET", "/api/scenarios/1")[1]["actions"][1]["counter_count"] == 1
    request("POST", "/api/actions/2/adjudicate", GM)
    for code in (GM, kommun, kraftbolag, None):
        assert counters_seen_by(code, "/api/scenarios/1/report") == ["Bron är stängd"]


def test_only_the_writer_and_the_gm_can_delete() -> None:
    lay_actions(1, 2, 3, 4)
    first, second = object_to(2)[1]["id"], object_to(2)[1]["id"]
    kommun, kraftbolag = player_codes()[:2]
    assert request("DELETE", f"/api/counters/{first}", kraftbolag)[0] == 403
    assert request("DELETE", f"/api/counters/{first}", kommun)[0] == 200
    assert request("DELETE", f"/api/counters/{second}", GM)[0] == 200
    assert request("DELETE", f"/api/counters/{second}", GM)[0] == 404


def test_advisor_gets_both_kinds_of_counter_arguments() -> None:
    lay_actions(1, 2, 3, 4)
    object_to(2)
    request("PUT", "/api/actions/2", GM, {"counter_arguments": "Stormen pågår"})
    with db.open_db() as connection:
        prompt = build_advice_prompt(connection, fetch_action(connection, 2))
    assert "## Motargument\nStormen pågår\nVästerö kommun: Bron är stängd" in prompt


def test_reset_removes_them() -> None:
    lay_actions(1, 2, 3, 4)
    object_to(2)
    assert request("POST", "/api/scenarios/1/reset", GM)[0] == 200
    lay_actions(1, 2, 3, 4)  # samma id som förut
    assert "stängd" not in json.dumps(request("GET", "/api/scenarios/1", GM)[1]["actions"])

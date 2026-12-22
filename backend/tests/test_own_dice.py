"""Egna tärningar, och siffran som visas före slaget."""

import pytest

import db
import roles
import routers.actions
from api_client import player_codes, request
from queries import fetch_action
from vastero import start_vastero

GM_CODE = "spelledarkod"
LOCK = "/api/actions/1/assessment"
DECIDE = "/api/actions/1/adjudicate"


def gm(method: str, path: str, body: dict | None = None, status: int | None = None) -> dict:
    code, answer = request(method, path, GM_CODE, body or {})
    assert status is None or code == status, answer
    return answer


def action_for(code: str | None, action_id: int = 1) -> dict:
    scenario = request("GET", "/api/scenarios/1", code)[1]
    return next(action for action in scenario["actions"] if action["id"] == action_id)


@pytest.fixture(autouse=True)
def laid(tmp_path, monkeypatch):
    """Alla handlingar är lagda och avslöjade."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM_CODE)
    db.init_db()
    start_vastero()
    for actor_id in (1, 2, 3, 4):
        gm("POST", "/api/scenarios/1/actions", {"actor_id": actor_id, "description": "X"}, 201)
    gm("POST", "/api/scenarios/1/reveal-actions", status=200)


@pytest.mark.parametrize(("roll", "success"), [(2, False), (5, False), (6, True), (12, True)])
def test_own_roll_decides(roll, success):
    action = gm("POST", DECIDE, {"strong_pro": 1, "own_roll": roll}, 200)
    assert (action["roll"], action["modifier"], action["own_dice"]) == (roll, 1, True)
    assert action["success"] is success


@pytest.mark.parametrize("roll", [1, 13, 0, -7, "sex", 6.5])
def test_impossible_roll(roll):
    gm("POST", DECIDE, {"own_roll": roll}, 422)
    assert action_for(GM_CODE)["success"] is None


def test_own_roll_without_dice():
    body = {"own_roll": 7, "forced_outcome": "success", "decision_reason": "Självklart"}
    gm("POST", DECIDE, body, 422)


def test_app_still_rolls(monkeypatch):
    monkeypatch.setattr(routers.actions, "roll_2d6", lambda: 9)
    action = gm("POST", DECIDE, status=200)
    assert (action["roll"], action["own_dice"]) == (9, False)


def test_number_is_shown_to_all_but_not_the_assessment():
    body = {"strong_pro": 2, "strong_counter": 1, "capability_ids": [1]}
    body |= {"gm_adjustment": -1, "decision_reason": "Hemlig motivering"}
    locked = gm("POST", LOCK, body, 200)
    value = locked["announced"]["capabilities"]
    parts = {
        "argument": 1,
        "card": 0,
        "capabilities": value,
        "coordination": 0,
        "gm": -1,
        "total": value,
    }
    assert locked["announced"] == parts
    assert locked["assessment"]["strong_pro"] == 2
    for code in (None, *player_codes()):
        seen = action_for(code)
        assert seen["announced"] == parts and seen["assessment"] is None
        assert "Hemlig motivering" not in str(request("GET", "/api/scenarios/1", code)[1])


def test_locked_assessment_counts():
    gm("POST", LOCK, {"strong_pro": 2, "capability_ids": [1]}, 200)
    action = gm("POST", DECIDE, {"strong_counter": 3, "own_roll": 4}, 200)
    assert action["argument_modifier"] == 2
    assert [card["id"] for card in action["capabilities"]] == [1]
    assert action["announced"] is None and action["assessment"] is None


def test_unlock():
    gm("POST", LOCK, {"strong_pro": 2}, 200)
    assert gm("DELETE", LOCK, status=200)["announced"] is None
    assert gm("POST", DECIDE, {"own_roll": 7}, 200)["modifier"] == 0


def test_locking_spends_no_cards_and_logs_nothing():
    gm("POST", LOCK, {"capability_ids": [1], "gm_adjustment": 1, "decision_reason": "Y"}, 200)
    with db.open_db() as connection:
        for table in ("action_capabilities", "gm_interventions"):
            assert connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0
    gm("POST", DECIDE, {"own_roll": 7}, 200)
    with db.open_db() as connection:
        kinds = connection.execute("SELECT kind FROM gm_interventions").fetchall()
    assert [row["kind"] for row in kinds] == ["justering"]


def test_reopen_gives_the_number_back():
    """Ett felskrivet slag rättas utan att bedömningen görs om."""
    gm("POST", LOCK, {"strong_pro": 2}, 200)
    gm("POST", DECIDE, {"own_roll": 11}, 200)
    action = gm("POST", "/api/actions/1/reopen", {"reason": "Skrev fel"}, 200)
    assert action["announced"]["total"] == 2 and action["own_dice"] is False
    assert gm("POST", DECIDE, {"own_roll": 4}, 200)["success"] is False


def test_forced_outcome_passes_the_lock():
    gm("POST", LOCK, {"gm_adjustment": 1, "decision_reason": "Y"}, 200)
    action = gm("POST", DECIDE, {"forced_outcome": "failure", "decision_reason": "Z"}, 200)
    assert action["success"] is False and action["gm_modifier"] == 0


def test_decided_action_cannot_be_locked():
    gm("POST", DECIDE, {"own_roll": 7}, 200)
    gm("POST", LOCK, status=400)
    gm("DELETE", LOCK, status=400)


def test_number_is_hidden_until_the_reveal():
    """Spelledaren får visa siffran i förväg, men andra ser den inte före avslöjandet."""
    with db.open_db() as connection:
        connection.execute("UPDATE scenarios SET revealed_turn = 0")
    gm("POST", LOCK, {"strong_pro": 1}, 409)
    gm("POST", LOCK, {"strong_pro": 1, "force": True, "reason": "Brådskar"}, 200)
    assert action_for(None)["announced"] is None
    assert action_for(player_codes()[0])["announced"]["total"] == 1
    # Motiveringen följer med till avgörandet och loggas en gång.
    gm("POST", DECIDE, {"own_roll": 7}, 200)
    with db.open_db() as connection:
        rows = connection.execute("SELECT reason FROM gm_interventions").fetchall()
        assert fetch_action(connection, 1)["own_dice"] == 1
    assert [row["reason"] for row in rows] == ["Brådskar"]


def test_report_marks_own_dice():
    gm("POST", DECIDE, {"own_roll": 8}, 200)
    assert "8 (egna tärningar) + 0 = 8" in str(gm("GET", "/api/scenarios/1/deck", status=200))


def test_cards_cannot_change_while_assessment_is_locked():
    """Händelsekort får inte dras eller läggas tillbaka medan en utannonserad siffra är låst."""
    drawn = gm("POST", "/api/scenarios/1/draw-card", status=200)
    gm("POST", LOCK, {"strong_pro": 1}, 200)
    gm("POST", "/api/scenarios/1/draw-card", status=409)
    gm("POST", f"/api/cards/{drawn['id']}/return", status=409)
    gm("DELETE", LOCK, status=200)
    gm("POST", f"/api/cards/{drawn['id']}/return", status=200)

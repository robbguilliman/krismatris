"""Tester för spelledarens ingrepp: justera, avgöra utan tärning, gå förbi regler och återöppna."""

import json
from pathlib import Path

import pytest

import db
import roles
from api_client import player_codes, request
from queries import fetch_action
from routers.ai import build_advice_prompt
from vastero import start_vastero, use_old_title

GM = "spelledarens-kod"
WHY = "Gruppen var överens"
FORCE = {"force": True, "reason": WHY}
GAME = "/api/scenarios/1"
REPORT = GAME + "/report"
BONUS = 1  # Krisledningsstab, +2 en gång för aktör 1
HIDDEN_ID = 5  # Falska konton


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Exempelscenariot i en egen databas. Tärningarna visar alltid 6."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    monkeypatch.setattr("routers.actions.roll_2d6", lambda: 6)
    db.init_db()
    start_vastero()


def gm(method: str, path: str, body: dict | None = None) -> dict:
    status, answer = request(method, path, GM, body)
    assert status in (200, 201), answer
    return answer


def lay_actions(*actor_ids: int) -> None:
    for actor_id in actor_ids:
        gm("POST", GAME + "/actions", {"actor_id": actor_id, "description": f"Plan {actor_id}"})


def start_deciding() -> None:
    lay_actions(1, 2, 3, 4)
    gm("POST", GAME + "/reveal-actions")


def decide(action_id: int, **body: object) -> dict:
    return gm("POST", f"/api/actions/{action_id}/adjudicate", body)


def interventions(code: str | None = GM) -> list[dict]:
    return request("GET", REPORT, code)[1]["interventions"]


def kinds() -> list[str]:
    return [item["kind"] for item in interventions()]


def card(capability_id: int) -> dict:
    actors = gm("GET", GAME)["actors"]
    return next(c for actor in actors for c in actor["capabilities"] if c["id"] == capability_id)


# --- Justering och avgörande utan tärning ---


def test_adjustment_changes_the_sum_and_is_logged() -> None:
    start_deciding()
    action = decide(1, gm_adjustment=1, decision_reason=WHY)
    assert (action["gm_modifier"], action["modifier"], action["roll"]) == (1, 1, 6)
    assert action["success"] is True  # 6 + 1
    [logged] = interventions()
    assert (logged["kind"], logged["reason"], logged["action_id"]) == ("justering", WHY, 1)
    assert "+1" in logged["description"]


def test_adjustment_is_limited_with_the_rest() -> None:
    start_deciding()
    assert decide(1, strong_pro=3, gm_adjustment=3, decision_reason=WHY)["modifier"] == 3
    assert decide(2, strong_counter=1, gm_adjustment=-3, decision_reason=WHY)["modifier"] == -3


@pytest.mark.parametrize(("outcome", "success"), [("success", True), ("failure", False)])
def test_outcome_without_dice(outcome: str, success: bool) -> None:
    start_deciding()
    action = decide(1, forced_outcome=outcome, decision_reason=WHY, capability_ids=[BONUS])
    assert (action["roll"], action["success"], action["forced_outcome"]) == (None, success, outcome)
    assert card(BONUS)["uses_left"] == 0  # kort fungerar som vanligt
    assert kinds() == ["utan tärning"]
    # Handlingen räknas som avgjord överallt.
    assert request("POST", "/api/actions/1/adjudicate", GM)[0] == 400
    gm("PUT", "/api/actions/1", {"narrative": "Det gick så"})
    result = gm("GET", REPORT)["actors"][0]
    assert (result["successes"], result["failures"]) == (int(success), int(not success))


def test_facts_can_follow_an_outcome_without_dice() -> None:
    start_deciding()
    decide(1, forced_outcome="success", decision_reason=WHY)
    assert gm("POST", GAME + "/facts", {"text": "Nytt", "source_action_id": 1})["created_turn"] == 1


@pytest.mark.parametrize(
    "body",
    [
        {"gm_adjustment": 1},
        {"forced_outcome": "success"},
        {"gm_adjustment": 1, "decision_reason": "  "},
        {"gm_adjustment": 1, "decision_reason": "x" * 201},
        {"gm_adjustment": 0, "decision_reason": WHY},
        {"gm_adjustment": 4, "decision_reason": WHY},
        {"forced_outcome": "kanske", "decision_reason": WHY},
        {"gm_adjustment": 1, "forced_outcome": "success", "decision_reason": WHY},
    ],
)
def test_invalid_decisions_are_refused(body: dict) -> None:
    start_deciding()
    assert request("POST", "/api/actions/1/adjudicate", GM, body)[0] == 422
    assert gm("GET", GAME)["actions"][0]["success"] is None and interventions() == []


# --- Gå förbi regler ---


def test_force_needs_a_reason() -> None:
    for body in ({"force": True}, {"force": True, "reason": " "}):
        assert request("POST", GAME + "/next-turn", GM, body)[0] == 422


def test_force_is_only_logged_when_a_rule_said_no() -> None:
    lay_actions(1, 2, 3, 4)
    gm("POST", GAME + "/reveal-actions", FORCE)
    assert interventions() == []


def test_player_cannot_force() -> None:
    code = player_codes()[0]
    own = {"actor_id": 1, "description": "Plan 1"}
    assert request("POST", GAME + "/actions", code, own | FORCE)[0] == 403
    for path in ("/next-turn", "/reveal-actions", "/draw-card"):
        assert request("POST", GAME + path, code, FORCE)[0] == 403
    start_deciding()
    body = FORCE | {"gm_adjustment": 1, "decision_reason": WHY}
    assert request("POST", "/api/actions/1/adjudicate", code, body)[0] == 403
    assert interventions() == []


def test_decide_before_the_reveal() -> None:
    lay_actions(1, 2)
    path = "/api/actions/1/adjudicate"
    status, answer = request("POST", path, GM)
    assert status == 409
    assert "Handling saknas" in answer["detail"] and "Visa handlingarna" in answer["detail"]
    assert decide(1, **FORCE)["roll"] == 6
    assert kinds() == ["regel"]

    # Bara den avgjorda handlingen blir synlig.
    plans = [action["description"] for action in request("GET", GAME)[1]["actions"]]
    assert plans == ["Plan 1", ""]
    # Den som inte har lagt sin handling får göra det, men ingen får lägga en extra.
    codes = player_codes()
    body = {"actor_id": 3, "description": "Plan 3"}
    assert request("POST", GAME + "/actions", codes[2], body)[0] == 201
    assert request("POST", GAME + "/actions", codes[2], body)[0] == 400


def test_reveal_without_everyone_lets_the_turn_go_on() -> None:
    lay_actions(1, 2, 3)
    assert request("POST", GAME + "/reveal-actions", GM)[0] == 409
    gm("POST", GAME + "/reveal-actions", FORCE)
    assert gm("GET", GAME)["skipped_actor_ids"] == [4]
    for action_id in (1, 2, 3):  # ingen ny fråga om den som saknas
        decide(action_id)
    assert gm("POST", GAME + "/next-turn")["current_turn"] == 2
    assert kinds() == ["regel"]
    assert gm("GET", GAME)["skipped_actor_ids"] == []


def test_next_turn_marks_undecided_actions_as_lapsed() -> None:
    start_deciding()
    decide(1)
    assert request("POST", GAME + "/next-turn", GM)[0] == 409
    gm("POST", GAME + "/next-turn", FORCE)
    actions = gm("GET", GAME)["actions"]
    assert [action["lapsed"] for action in actions] == [False, True, True, True]
    assert actions[1]["success"] is None
    for method, path in (("POST", "/api/actions/2/adjudicate"), ("PUT", "/api/actions/2")):
        status, answer = request(method, path, GM, {"description": "X"})
        assert (status, "utgick" in answer["detail"]) == (400, True)
    results = gm("GET", REPORT)["actors"]
    assert [(actor["successes"], actor["failures"]) for actor in results][1] == (0, 0)


def test_next_turn_waits_for_missing_actors() -> None:
    lay_actions(1)
    decide(1, **FORCE)
    status, answer = request("POST", GAME + "/next-turn", GM)
    assert (status, "Handling saknas" in answer["detail"]) == (409, True)
    gm("POST", GAME + "/next-turn", FORCE)


def test_empty_turn_can_be_skipped() -> None:
    assert request("POST", GAME + "/next-turn", GM)[0] == 409
    assert gm("POST", GAME + "/next-turn", FORCE)["current_turn"] == 2


def test_spent_card_can_be_used_and_the_count_stays_at_zero() -> None:
    start_deciding()
    decide(1, capability_ids=[BONUS])
    for action_id in (2, 3, 4):
        decide(action_id)
    gm("POST", GAME + "/next-turn")
    start_deciding()
    path = "/api/actions/5/adjudicate"
    assert request("POST", path, GM, {"capability_ids": [BONUS]})[0] == 409
    assert decide(5, capability_ids=[BONUS], **FORCE)["modifier"] == card(BONUS)["value"]
    assert card(BONUS)["uses_left"] == 0
    gm("POST", f"/api/capabilities/{BONUS}/restore-use", {"reason": WHY})
    assert card(BONUS)["uses_left"] == 1


def test_other_rules_can_be_passed() -> None:
    drawn = gm("POST", GAME + "/draw-card")["id"]
    start_deciding()
    position = {"x": 43, "y": 80}
    action = {"actor_id": 1, "description": "Extra"}
    steps = [("PATCH", "/api/tokens/1", position)]
    for step in steps:
        assert request(step[0], step[1], GM, step[2])[0] == 409
        gm(step[0], step[1], step[2] | FORCE)
    decide(1, forced_outcome="failure", decision_reason=WHY)
    steps = [
        ("POST", GAME + "/actions", action),
        ("POST", GAME + "/draw-card", {}),
        ("POST", f"/api/cards/{drawn}/return", {}),
        ("POST", GAME + "/facts", {"text": "Ändå", "source_action_id": 1}),
        ("POST", "/api/facts/1/revoke", {"action_id": 1}),
    ]
    for method, path, body in steps:
        assert request(method, path, GM, body)[0] == 409, path
        gm(method, path, body | FORCE)
    assert kinds().count("regel") == 6


def test_late_indicator_can_be_forced() -> None:
    own = gm("POST", "/api/scenarios", {"title": "Eget"})["id"]
    actor = gm("POST", f"/api/scenarios/{own}/actors", {"name": "A", "color": "#ffffff"})["id"]
    gm("POST", f"/api/scenarios/{own}/actions", {"actor_id": actor, "description": "X"})
    path = f"/api/scenarios/{own}/indicators"
    assert request("POST", path, GM, {"name": "I"})[0] == 409
    assert gm("POST", path, {"name": "I"} | FORCE)["value"] == 5


def test_impossible_things_cannot_be_forced() -> None:
    start_deciding()
    other_card = {"capability_ids": [4]}  # tillhör aktör 2
    assert request("POST", "/api/actions/1/adjudicate", GM, other_card | FORCE)[0] == 400
    pointless = {"strong_pro": 5, "capability_ids": [BONUS]}
    assert request("POST", "/api/actions/1/adjudicate", GM, pointless | FORCE)[0] == 400
    assert interventions() == []


# --- Återöppna och ge tillbaka kort ---


def test_reopen_returns_the_cards_and_clears_the_outcome() -> None:
    start_deciding()
    before = gm("GET", GAME)["actions"][0]
    decide(1, capability_ids=[BONUS], gm_adjustment=1, decision_reason=WHY)
    gm("PUT", "/api/actions/1", {"narrative": "Behålls"})
    reopened = gm("POST", "/api/actions/1/reopen", {"reason": "Felklick"})
    assert reopened == before | {"narrative": "Behålls"}
    # Spelare och projektor ser inte den sparade berättelsen förrän handlingen avgörs igen.
    assert request("GET", GAME)[1]["actions"][0]["narrative"] == ""
    assert card(BONUS)["uses_left"] == 1
    assert kinds() == ["justering", "återöppnat"]
    assert "slag 6 +3" in interventions()[1]["description"]
    decide(1, capability_ids=[BONUS])


def test_reopen_is_refused_with_linked_facts_and_changes() -> None:
    start_deciding()
    decide(1, forced_outcome="success", decision_reason=WHY)
    reopen = ("POST", "/api/actions/1/reopen", GM, {"reason": WHY})
    fact = gm("POST", GAME + "/facts", {"text": "Nytt", "source_action_id": 1})["id"]
    assert request(*reopen)[0] == 400
    gm("DELETE", f"/api/facts/{fact}")
    gm("POST", "/api/facts/1/revoke", {"action_id": 1})
    assert "upphävandet" in request(*reopen)[1]["detail"]
    assert gm("POST", "/api/facts/1/restore")["revoked_turn"] is None
    body = {"delta": 1, "reason": "X", "action_id": 1}
    change = gm("POST", "/api/indicators/1/changes", body)["id"]
    assert "Ångra först" in request(*reopen)[1]["detail"]
    gm("DELETE", f"/api/indicator-changes/{change}")
    assert request(*reopen)[0] == 200


def test_reopen_needs_a_decision_in_this_turn_and_a_reason() -> None:
    start_deciding()
    path = "/api/actions/1/reopen"
    assert request("POST", path, GM, {"reason": WHY})[0] == 400
    for action_id in (1, 2, 3, 4):
        decide(action_id)
    assert request("POST", path, GM, {})[0] == 422
    gm("POST", GAME + "/next-turn")
    assert request("POST", path, GM, {"reason": WHY})[0] == 400


def test_restore_use_keeps_the_old_decision() -> None:
    path = f"/api/capabilities/{BONUS}/restore-use"
    assert request("POST", path, GM, {"reason": WHY})[0] == 400  # inget är använt
    start_deciding()
    decided = decide(1, capability_ids=[BONUS])
    assert gm("POST", path, {"reason": WHY})["uses_left"] == 1
    assert gm("GET", GAME)["actions"][0] == decided
    assert kinds() == ["kort tillbaka"]
    assert request("POST", "/api/capabilities/999/restore-use", GM, {"reason": WHY})[0] == 404


def test_only_revocations_from_this_turn_are_undone() -> None:
    assert request("POST", "/api/facts/1/restore", GM)[0] == 400
    gm("POST", "/api/facts/1/revoke")
    gm("POST", GAME + "/next-turn", FORCE)
    assert request("POST", "/api/facts/1/restore", GM)[0] == 400


# --- Vem ser vad ---


def test_report_shows_reasons_but_never_the_notes() -> None:
    gm("POST", GAME + "/notes", {"text": "Hemlig anteckning"})
    start_deciding()
    decide(1, gm_adjustment=1, decision_reason=WHY)
    for code in (None, player_codes()[0]):
        status, report = request("GET", REPORT, code)
        assert status == 200
        assert [item["reason"] for item in report["interventions"]] == [WHY]
        assert "Hemlig anteckning" not in json.dumps(report, ensure_ascii=False)
        game = request("GET", GAME, code)[1]
        assert game["interventions"] == [
            {"id": 1, "turn": 1, "kind": "justering", "action_id": 1}
        ]
        assert WHY not in json.dumps(game, ensure_ascii=False)


def test_intervention_about_a_hidden_token_stays_hidden() -> None:
    lay_actions(1)
    gm("PATCH", f"/api/tokens/{HIDDEN_ID}", {"x": 43, "y": 80} | FORCE)
    codes = player_codes()
    assert interventions() == interventions(None) == interventions(codes[0]) == []
    assert len(gm("GET", GAME)["interventions"]) == 1
    assert len(interventions(codes[3])) == 1  # ägaren
    assert request("GET", GAME)[1]["interventions"] == []
    gm("POST", GAME + "/reveal-goals")
    assert len(interventions()) == len(interventions(None)) == 1


def test_the_advisor_never_gets_the_reasons() -> None:
    lay_actions(1, 2, 3, 4)
    decide(1, **FORCE)
    gm("POST", GAME + "/next-turn", FORCE)
    lay_actions(1)
    with db.open_db() as connection:
        prompt = build_advice_prompt(connection, fetch_action(connection, 5))
    assert WHY not in prompt and "(utgick)" in prompt


def test_reset_clears_the_log() -> None:
    start_deciding()
    decide(1, forced_outcome="success", decision_reason=WHY)
    gm("POST", GAME + "/reset")
    assert interventions() == []


def test_older_database_is_migrated() -> None:
    start_deciding()
    decide(1, capability_ids=[BONUS])
    with db.open_db() as connection:
        connection.execute("DROP TABLE gm_interventions")
        connection.execute("ALTER TABLE action_capabilities DROP COLUMN free")
        for column in ("gm_modifier", "forced_outcome", "lapsed"):
            connection.execute(f"ALTER TABLE actions DROP COLUMN {column}")
    use_old_title()
    db.init_db()
    action = gm("GET", GAME)["actions"][0]
    assert (action["gm_modifier"], action["forced_outcome"], action["lapsed"]) == (0, None, False)
    assert card(BONUS)["uses_left"] == 0

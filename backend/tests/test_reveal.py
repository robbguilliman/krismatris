"""Tester för avslöjandet av handlingarna och för markörerna som bara vissa får se."""

from contextlib import closing
from pathlib import Path

import pytest

import db
import roles
from api_client import player_codes, request
from queries import fetch_action
from routers.ai import build_advice_prompt
from vastero import start_vastero

GM = "spelledarens-kod"
HIDDEN = "Falska konton"
HIDDEN_ID = 5
OWNER, OTHER = 3, 0  # platsen i player_codes: påverkansaktören och kommunen


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    db.init_db()
    start_vastero()


def gm(method: str, path: str, body: dict | None = None) -> dict:
    status, answer = request(method, path, GM, body)
    assert status in (200, 201), answer
    return answer


def lay_actions(*actor_ids: int) -> None:
    for actor_id in actor_ids:
        body = {"actor_id": actor_id, "description": f"Plan {actor_id}"}
        gm("POST", "/api/scenarios/1/actions", body)


def reveal(code: str | None = GM) -> tuple[int, dict]:
    return request("POST", "/api/scenarios/1/reveal-actions", code)


def plans_seen_by(code: str | None) -> list[str]:
    scenario = request("GET", "/api/scenarios/1", code)[1]
    return [action["description"] for action in scenario["actions"]]


def labels_seen_by(code: str | None, path: str = "/api/scenarios/1") -> list[str]:
    return [token["label"] for token in request("GET", path, code)[1]["tokens"]]


def moves_seen_by(code: str | None, path: str = "/api/scenarios/1") -> int:
    answer = request("GET", path, code)[1]
    moves = answer["moves"] if "moves" in answer else answer["turns"][0]["moves"]
    return len([move for move in moves if move["token_id"] == HIDDEN_ID])


def move_hidden_token() -> None:
    """Avgör en handling och flyttar den dolda markören till Hamnen."""
    lay_actions(1, 2, 3, 4)
    assert reveal()[0] == 200
    gm("POST", "/api/actions/4/adjudicate")
    gm("PATCH", f"/api/tokens/{HIDDEN_ID}", {"x": 43, "y": 80, "action_id": 4})


# --- Avslöjandet ---


def test_each_role_sees_the_plans_at_the_right_time() -> None:
    code = player_codes()[1]
    lay_actions(1, 2, 3, 4)
    everything = ["Plan 1", "Plan 2", "Plan 3", "Plan 4"]
    assert plans_seen_by(GM) == everything
    assert plans_seen_by(code) == ["", "Plan 2", "", ""]
    assert plans_seen_by(None) == [""] * 4
    assert reveal()[1]["revealed_turn"] == 1
    assert plans_seen_by(code) == plans_seen_by(None) == everything


def test_reveal_waits_for_everyone() -> None:
    lay_actions(1, 2, 3)
    status, answer = reveal()
    assert (status, answer["detail"]) == (409, "Handling saknas från: Okänd påverkansaktör")
    assert plans_seen_by(None) == [""] * 3
    lay_actions(4)
    assert reveal(player_codes()[0])[0] == 403
    assert reveal()[0] == 200
    assert reveal()[0] == 200  # ett dubbelklick gör ingen skada


def test_nothing_is_decided_before_the_reveal() -> None:
    lay_actions(1, 2, 3, 4)
    status, answer = request("POST", "/api/actions/1/adjudicate", GM)
    assert (status, answer["detail"]) == (409, "Visa handlingarna för alla innan ni avgör dem")
    assert gm("GET", "/api/scenarios/1")["actions"][0]["roll"] is None
    reveal()
    gm("POST", "/api/actions/1/adjudicate")


def test_next_turn_is_hidden_again_and_earlier_turns_stay() -> None:
    lay_actions(1, 2, 3, 4)
    reveal()
    for action_id in (1, 2, 3, 4):
        gm("POST", f"/api/actions/{action_id}/adjudicate")
    gm("POST", "/api/scenarios/1/next-turn")
    lay_actions(1)
    assert plans_seen_by(None) == ["Plan 1", "Plan 2", "Plan 3", "Plan 4", ""]
    assert request("POST", "/api/actions/5/adjudicate", GM)[0] == 409


# --- Markörerna ---


def test_hidden_token_is_seen_by_the_gm_and_the_owner_only() -> None:
    codes = player_codes()
    assert HIDDEN in labels_seen_by(GM)
    assert HIDDEN in labels_seen_by(codes[OWNER])
    assert HIDDEN not in labels_seen_by(codes[OTHER])
    assert HIDDEN not in labels_seen_by(None)
    assert len(labels_seen_by(None)) == 6  # de andra markörerna syns

    gm("POST", f"/api/tokens/{HIDDEN_ID}/confirm")
    assert HIDDEN in labels_seen_by(None) and HIDDEN in labels_seen_by(codes[OTHER])
    gm("POST", f"/api/tokens/{HIDDEN_ID}/hide")
    assert HIDDEN not in labels_seen_by(None)
    assert request("POST", "/api/tokens/999/confirm", GM)[0] == 404


def test_hidden_neutral_token_is_for_the_gm_only() -> None:
    gm("POST", "/api/tokens/6/hide")
    for code in (None, *player_codes()):
        assert "Strömavbrott (norr)" not in labels_seen_by(code)
        assert "Strömavbrott (hamn)" in labels_seen_by(code)
    assert "Strömavbrott (norr)" in labels_seen_by(GM)
    assert "Strömavbrott (hamn)" in labels_seen_by(GM)


def test_moves_are_filtered_like_the_tokens() -> None:
    move_hidden_token()
    codes = player_codes()
    assert moves_seen_by(GM) == moves_seen_by(codes[OWNER]) == 1
    assert moves_seen_by(codes[OTHER]) == moves_seen_by(None) == 0
    gm("POST", f"/api/tokens/{HIDDEN_ID}/confirm")
    assert moves_seen_by(codes[OTHER]) == moves_seen_by(None) == 1


def test_report_shows_hidden_tokens_when_the_goals_are_revealed() -> None:
    move_hidden_token()
    codes, path = player_codes(), "/api/scenarios/1/report"
    for code, seen in ((GM, 0), (None, 0), (codes[OTHER], 0), (codes[OWNER], 1)):
        assert labels_seen_by(code, path).count(HIDDEN) == moves_seen_by(code, path) == seen
    gm("POST", "/api/scenarios/1/reveal-goals")
    for code in (GM, None, codes[OTHER], codes[OWNER]):
        assert labels_seen_by(code, path).count(HIDDEN) == moves_seen_by(code, path) == 1
    assert HIDDEN not in labels_seen_by(None)  # projektorn visar fortfarande läget i spelet


def test_advisor_does_not_know_about_hidden_tokens() -> None:
    lay_actions(1)

    def prompt() -> str:
        with db.open_db() as connection:
            return build_advice_prompt(connection, fetch_action(connection, 1))

    assert HIDDEN not in prompt() and "Reporter" in prompt()
    gm("POST", f"/api/tokens/{HIDDEN_ID}/confirm")
    assert HIDDEN in prompt()


# --- Nollställning och äldre databaser ---


def test_reset_hides_everything_again() -> None:
    move_hidden_token()
    gm("POST", f"/api/tokens/{HIDDEN_ID}/confirm")
    gm("POST", "/api/tokens/1/hide")
    scenario = gm("POST", "/api/scenarios/1/reset")
    assert scenario["revealed_turn"] == 0
    tokens = gm("GET", "/api/scenarios/1")["tokens"]
    assert [token["label"] for token in tokens if not token["confirmed"]] == [HIDDEN]


@pytest.mark.parametrize(("started", "revealed_turn"), [(False, 0), (True, 1)])
def test_older_database_gets_the_new_columns(started: bool, revealed_turn: int) -> None:
    if started:
        move_hidden_token()
    with closing(db.get_connection()) as connection:
        connection.execute("ALTER TABLE scenarios DROP COLUMN revealed_turn")
        connection.execute("ALTER TABLE tokens DROP COLUMN confirmed")
        connection.commit()
    for _ in range(2):  # den andra starten ändrar inget
        db.init_db()
        scenario = gm("GET", "/api/scenarios/1")
        assert scenario["revealed_turn"] == revealed_turn
        # Ett pågående spel behåller det som redan syntes.
        assert (HIDDEN in labels_seen_by(None)) is started

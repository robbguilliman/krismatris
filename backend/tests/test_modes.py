"""Tester för grundläge och fullt läge. Anropen går genom hela appen, med riktiga koder."""

import json
import re
from pathlib import Path

import pytest

import db
import roles
from ai_advisor import Advice
from api_client import player_codes, request
from features import FEATURES, LABELS
from game_logic import total_modifier
from models import ActionUpdate
from packages import PackageError, parse_package
from queries import fetch_action
from routers.actions import FIELD_FEATURES
from routers.ai import build_advice_prompt
from templates import load_built_in_templates
from vastero import start_vastero

GM = "spelledarens-kod"
GAME = "/api/scenarios/1"
FEATURES_JS = Path(__file__).parents[2] / "frontend" / "src" / "features.js"
BUILT_IN = [path.stem for path in (Path(db.__file__).parent / "scenarios").glob("*.json")]
SHORT = "TITEL\nStrejk\n{}\nAKTÖR\nNamn: Facket\n\nAKTÖR\nNamn: Chefen\n"
WHY = {"reason": "Gruppen är redo"}


@pytest.fixture(autouse=True)
def basic_game(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Västerö i grundläge som omgång 1."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    advice = Advice(arguments=[], question="", strong_pro=0, strong_counter=0)
    monkeypatch.setattr("routers.ai.ask_advisor", lambda prompt: advice)
    db.init_db()
    start_vastero(mode="grund")


def gm(method: str, path: str, body: dict | str | None = None) -> dict | list:
    status, answer = request(method, path, GM, body)
    assert status in (200, 201), (path, answer)
    return answer


def assert_off(method: str, path: str, body: dict | None, feature: str, code: str = GM) -> None:
    status, answer = request(method, path, code, body)
    assert (status, answer["detail"]) == (409, f"{LABELS[feature]} finns bara i fullt läge")


def lay_actions() -> list[int]:
    """Alla fyra spelare lägger en handling. Returnerar handlingarnas id."""
    turn = gm("GET", GAME)["current_turn"]
    for actor_id, code in enumerate(player_codes(), start=1):
        body = {"actor_id": actor_id, "description": f"Plan {turn}", "pro_arguments": "Därför"}
        assert request("POST", GAME + "/actions", code, body)[0] == 201
    return [action["id"] for action in gm("GET", GAME)["actions"] if action["turn"] == turn]


def play_turn() -> None:
    """Ett helt drag med bara det som finns i grundläget."""
    action_ids = lay_actions()
    gm("POST", GAME + "/reveal-actions")
    path = f"/api/actions/{action_ids[1]}/counters"
    assert request("POST", path, player_codes()[0], {"text": "Nej"})[0] == 201
    for action_id in action_ids:
        body = {"strong_pro": 2, "strong_counter": 1}
        assert gm("POST", f"/api/actions/{action_id}/adjudicate", body)["modifier"] == 1
        gm("PUT", f"/api/actions/{action_id}", {"narrative": "Så gick det"})
    gm("POST", GAME + "/next-turn")


# --- Listan ---


def test_python_and_javascript_have_the_same_list() -> None:
    script = FEATURES_JS.read_text(encoding="utf-8")
    body = re.search(r"export const FEATURES = \{(.*?)\n\}", script, re.DOTALL)[1]
    found = {
        name: re.findall(r"'(\w+)'", modes)
        for name, modes in re.findall(r"^\s*(\w+): \[(.*?)\]", body, re.MULTILINE)
    }
    assert found == FEATURES


def test_the_lists_only_use_names_that_exist() -> None:
    assert LABELS.keys() <= FEATURES.keys()
    assert set(FIELD_FEATURES.values()) <= LABELS.keys()
    assert FIELD_FEATURES.keys() <= ActionUpdate.model_fields.keys()


# --- Start ---


@pytest.mark.parametrize("mode", ["grund", "full"])
@pytest.mark.parametrize("key", BUILT_IN)
def test_every_built_in_template_starts_in_both_modes(key: str, mode: str) -> None:
    run = gm("POST", f"/api/templates/{key}/start", {"mode": mode})
    assert (run["mode"], run["start_mode"]) == (mode, mode)
    scenario = gm("GET", f"/api/scenarios/{run['id']}")
    assert bool(scenario["facts"]) == bool(scenario["cards_left"]) == (mode == "full")


def test_the_template_decides_the_default_mode() -> None:
    defaults = {item["key"]: item["default_mode"] for item in gm("GET", "/api/templates")}
    assert defaults == dict.fromkeys(BUILT_IN, "full") | {"vastero": "grund"}
    for key, mode in defaults.items():
        assert gm("POST", f"/api/templates/{key}/start")["mode"] == mode
    assert request("POST", "/api/templates/vastero/start", GM, {"mode": "lätt"})[0] == 422


def test_an_older_template_gets_full_mode() -> None:
    with db.open_db() as connection:
        connection.execute(
            """UPDATE scenario_templates SET package = json_remove(package, '$.default_mode')
               WHERE key = 'vastero'"""
        )
    assert gm("GET", "/api/templates")[0]["default_mode"] == "full"
    assert gm("POST", "/api/templates/vastero/start")["mode"] == "full"


def test_a_new_scenario_has_the_chosen_mode() -> None:
    actors = [{"name": name, "color": "#ffffff"} for name in ("A", "B")]
    for body in ({}, {"actors": actors}):
        body |= {"title": "Nytt", "mode": "grund"}
        run = gm("POST", "/api/scenarios", body)
        assert (run["mode"], run["start_mode"]) == ("grund", "grund")
    assert gm("GET", f"/api/scenarios/{run['id']}/package")["default_mode"] == "grund"
    assert gm("POST", "/api/scenarios", {"title": "Nytt"})["mode"] == "full"


def test_older_runs_become_full() -> None:
    with db.open_db() as connection:
        for column in ("mode", "start_mode"):
            connection.execute(f"ALTER TABLE scenarios DROP COLUMN {column}")
    db.init_db()
    scenario = gm("GET", GAME)
    assert (scenario["mode"], scenario["start_mode"]) == ("full", "full")
    assert scenario["facts"]


# --- Underlag i text och JSON ---


@pytest.mark.parametrize(
    ("heading", "mode"),
    [
        ("Läge: grund", "grund"),
        ("Läge: full", "full"),
        ("LÄGE\nGrundläge", "grund"),
        ("LÄGE\nFULLT LÄGE", "full"),
        ("LÄGE\n", "full"),
        ("", "full"),
    ],
)
def test_the_mode_can_be_written_in_text(heading: str, mode: str) -> None:
    text = SHORT.format(heading)
    assert parse_package(text.encode()).default_mode == mode
    assert gm("POST", "/api/scenarios/import/preview", text)["package"]["default_mode"] == mode
    template = gm("POST", "/api/scenarios/import", text)
    assert template["default_mode"] == mode
    assert gm("POST", f"/api/templates/{template['key']}/start")["mode"] == mode


def test_an_unknown_mode_is_explained() -> None:
    with pytest.raises(PackageError, match='Läge: förstår inte "svårt". Skriv grund eller full'):
        parse_package(SHORT.format("Läge: svårt").encode())
    example = json.dumps(db.read_example() | {"title": "Egen", "default_mode": "svårt"})
    assert request("POST", "/api/scenarios/import", GM, example)[0] == 422


# --- Grundläget nekar och döljer ---


def test_players_are_refused_what_is_off() -> None:
    code = player_codes()[0]
    plan = {"actor_id": 1, "description": "Plan"}
    extras = [
        ({"supporting_fact_ids": [1]}, "facts"),
        ({"chosen_capability_ids": [1]}, "capabilities"),
        ({"desired_result": "Ström"}, "desired_result"),
    ]
    for extra, feature in extras:
        assert_off("POST", GAME + "/actions", plan | extra, feature, code)
    assert gm("GET", GAME)["actions"] == []
    action = request("POST", GAME + "/actions", code, plan)[1]
    for extra, feature in extras:
        assert_off("PUT", f"/api/actions/{action['id']}", extra, feature, code)


def test_the_game_master_is_refused_what_is_off() -> None:
    action_ids = lay_actions()
    gm("POST", GAME + "/reveal-actions")
    card = {"title": "Nytt", "text": "X"}
    event = {"text": "X", "reason": "X"}
    with db.open_db() as connection:  # för att nå adresserna för det som redan finns
        connection.execute("INSERT INTO insights (scenario_id, turn, kind, text) VALUES (1,1,'risk','X')")
        connection.execute(
            "INSERT INTO indicator_changes (indicator_id, turn, delta, reason) VALUES (1, 1, 1, 'X')"
        )
    calls = [
        ("POST", GAME + "/facts", {"text": "X"}, "facts"),
        ("POST", "/api/facts/1/revoke", {}, "facts"),
        ("POST", "/api/facts/1/restore", {}, "facts"),
        ("DELETE", "/api/facts/1", {}, "facts"),
        ("POST", GAME + "/events", event | {"fact": "X"}, "facts"),
        ("POST", GAME + "/events", event | {"indicator_id": 1, "delta": 1}, "indicators"),
        ("POST", GAME + "/indicators", {"name": "X"}, "indicators"),
        ("POST", "/api/indicators/1/changes", {"delta": 1, "reason": "X"}, "indicators"),
        ("DELETE", "/api/indicator-changes/1", {}, "indicators"),
        ("POST", GAME + "/insights", {"kind": "risk", "text": "X"}, "insights"),
        ("DELETE", "/api/insights/1", {}, "insights"),
        ("POST", GAME + "/draw-card", {}, "event_deck"),
        ("POST", GAME + "/cards", card, "event_deck"),
        ("POST", GAME + "/cards", card | {"draw": True, "reason": "X"}, "event_deck"),
        ("POST", "/api/cards/1/return", {}, "event_deck"),
        (
            "POST",
            GAME + "/actors/1/capabilities",
            {"name": "X", "kind": "bonus", "value": 1},
            "capabilities",
        ),
        ("POST", "/api/capabilities/1/restore-use", WHY, "capabilities"),
        (
            "POST",
            f"/api/actions/{action_ids[0]}/adjudicate",
            {"capability_ids": [1]},
            "capabilities",
        ),
        (
            "POST",
            GAME + "/tokens",
            {"label": "X", "x": 5, "y": 5, "confirmed": False, "reason": "X"},
            "hidden_tokens",
        ),
    ]
    before = gm("GET", GAME)
    for method, path, body, feature in calls:
        assert_off(method, path, body, feature)
        assert_off(method, path, body | {"force": True, "reason": "Ändå"}, feature)
    assert gm("GET", GAME) == before  # inget gick igenom


def test_nobody_gets_data_that_is_off() -> None:
    with db.open_db() as connection:
        connection.execute("UPDATE cards SET drawn_turn = 1 WHERE id = 1")
    example = db.read_example()
    secrets = [
        *example["start_facts"],
        *(card["title"] for card in example["event_cards"]),
        *(indicator["name"] for indicator in example["indicators"]),
        *(card["name"] for actor in example["actors"] for card in actor["capabilities"]),
        *(token["label"] for token in example["tokens"] if not token["confirmed"]),
    ]
    for path in (GAME, GAME + "/report"):
        for code in (None, *player_codes()):
            status, answer = request("GET", path, code)
            sent = json.dumps(answer, ensure_ascii=False)
            assert status == 200
            for text in secrets:
                assert json.dumps(text, ensure_ascii=False) not in sent, (path, text)
    scenario = request("GET", GAME, player_codes()[0])[1]
    assert (scenario["facts"], scenario["indicators"], scenario["cards"]) == ([], [], [])
    assert (scenario["cards_left"], scenario["actors"][0]["capability_count"]) == (0, 0)
    assert scenario["actors"][0]["secret_goal"]  # det dolda målet är på
    assert len(gm("GET", GAME)["tokens"]) == 7  # spelledaren ser alla markörer


def test_the_rest_works_in_basic_mode() -> None:
    action_ids = lay_actions()
    others = request("GET", GAME, player_codes()[0])[1]["actions"]
    assert [action["description"] for action in others] == ["Plan 1", "", "", ""]  # dolda
    assert request("POST", f"/api/actions/{action_ids[0]}/adjudicate", GM, {})[0] == 409
    gm("POST", GAME + "/reveal-actions")
    gm("POST", f"/api/actions/{action_ids[0]}/advice")
    decision = {"gm_adjustment": 1, "decision_reason": "X"}
    assert gm("POST", f"/api/actions/{action_ids[0]}/adjudicate", decision)["modifier"] == 1
    gm("POST", GAME + "/events", {"text": "Färjan går", "reason": "X"})
    gm("POST", GAME + "/tokens", {"label": "Ny", "x": 5, "y": 5, "reason": "X"})
    assert len(gm("GET", GAME + "/invites")) == 4
    with db.open_db() as connection:
        prompt = build_advice_prompt(connection, fetch_action(connection, action_ids[1]))
    assert not any(fact in prompt for fact in db.read_example()["start_facts"])
    assert total_modifier(2, 1, 0, 0).total == 1  # utan kort är de 0


def test_only_rules_can_be_forced() -> None:
    """api.js visar Gör ändå bara när headern finns."""
    from fastapi import HTTPException

    from routers.cards import draw_card
    from routers.gm import reveal_actions

    with pytest.raises(HTTPException) as rule:
        reveal_actions(1)
    with pytest.raises(HTTPException) as off:
        draw_card(1)
    assert (rule.value.status_code, off.value.status_code) == (409, 409)
    assert rule.value.headers == {"X-Can-Force": "1"}
    assert off.value.headers is None


# --- Byte till fullt läge ---


def test_the_mode_can_be_switched_before_turn_three() -> None:
    play_turn()
    play_turn()
    assert request("POST", GAME + "/full-mode", GM, {})[0] == 422  # motivering krävs
    switched = gm("POST", GAME + "/full-mode", WHY)
    assert (switched["mode"], switched["start_mode"], switched["current_turn"]) == (
        "full",
        "grund",
        3,
    )
    logged = gm("GET", GAME + "/report")["interventions"][-1]
    assert (logged["kind"], logged["turn"], logged["description"], logged["reason"]) == (
        "läge",
        3,
        "Bytte till fullt läge",
        WHY["reason"],
    )

    example = db.read_example()
    scenario = gm("GET", GAME)
    assert [fact["text"] for fact in scenario["facts"]] == example["start_facts"]
    assert scenario["cards_left"] == len(example["event_cards"])
    assert len(scenario["actions"]) == 8
    gm("POST", GAME + "/draw-card")
    body = {"actor_id": 1, "description": "X", "supporting_fact_ids": [1]}
    assert request("POST", GAME + "/actions", player_codes()[0], body)[0] == 201
    gm("POST", "/api/indicators/1/changes", {"delta": 1, "reason": "X"})
    assert len(gm("GET", GAME + "/report")["indicators"]) == len(example["indicators"])


def test_switching_in_the_middle_of_a_turn_keeps_the_actions() -> None:
    action_ids = lay_actions()
    gm("POST", GAME + "/reveal-actions")
    gm("POST", f"/api/actions/{action_ids[0]}/adjudicate", {})
    gm("POST", GAME + "/full-mode", WHY)
    gm("POST", f"/api/actions/{action_ids[1]}/adjudicate", {"capability_ids": []})
    assert len(gm("GET", GAME)["actions"]) == 4


def test_there_is_no_way_back_but_a_reset() -> None:
    gm("POST", GAME + "/full-mode", WHY)
    status, answer = request("POST", GAME + "/full-mode", GM, WHY)
    assert (status, answer["detail"]) == (400, "Omgången spelas redan i fullt läge")
    gm("PATCH", GAME, {"mode": "grund"})  # fältet finns inte, så inget händer
    assert gm("GET", GAME)["mode"] == "full"
    assert gm("GET", GAME + "/package")["default_mode"] == "grund"  # startläget
    assert gm("POST", GAME + "/reset")["mode"] == "grund"
    assert gm("GET", GAME + "/report")["interventions"] == []

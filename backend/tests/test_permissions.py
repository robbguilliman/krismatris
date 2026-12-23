"""Tester för vad varje roll får se och göra. Anropen går genom hela appen, med riktiga koder."""

import json
from pathlib import Path

import pytest
from fastapi.routing import APIRoute

import db
import roles
from api_client import player_codes, request, view_codes
from fake_ai import fake_claude
from queries import fetch_action
from routers import ROUTERS
from routers.ai import build_advice_prompt
from vastero import start_vastero

GM = "spelledarens-kod"
SECRETS = [actor["secret_goal"] for actor in db.read_example()["actors"]]


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Exempelscenariot (1) och ett eget scenario (2). AI:n svarar utan att anropas."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    fake_claude(monkeypatch)
    db.init_db()
    start_vastero()
    gm("POST", "/api/scenarios", {"title": "Eget"})
    gm("POST", "/api/scenarios/2/actors", {"name": "A", "color": "#ffffff"})


def gm(method: str, path: str, body: dict | None = None) -> dict | list:
    status, answer = request(method, path, GM, body)
    assert status in (200, 201), (path, answer)
    return answer


def action_of(actor_id: int, **fields: object) -> dict:
    return {"actor_id": actor_id, "description": f"Plan {actor_id}", **fields}


def lay_actions(actor_ids: tuple[int, ...] = (1, 2, 3, 4)) -> None:
    for actor_id in actor_ids:
        gm("POST", "/api/scenarios/1/actions", action_of(actor_id))


def play_to(stage: str) -> None:
    """Spelar fram till läget där en adress går att använda."""
    if stage == "start":
        return
    if stage == "template":  # en egen mall, som går att ta bort
        gm("POST", "/api/scenarios/import", db.read_example() | {"title": "Egen"})
        return
    if stage == "card":
        gm("POST", "/api/scenarios/1/draw-card")
        return
    if stage == "revealed":
        gm("POST", "/api/scenarios/1/reveal-goals")
        return
    if stage == "ended":  # avslutad, men målen är inte avslöjade
        gm("PATCH", "/api/scenarios/1", {"status": "finished"})
        return
    if stage == "answered":  # svar 1 från aktör 1, och målen är avslöjade
        play_to("ended")
        path = "/api/scenarios/1/reflections/1"
        assert request("PUT", path, player_codes()[0], {"intent": "X"})[0] == 200
        gm("POST", "/api/scenarios/1/reveal-goals")
        return
    if stage == "notes":  # insikt 1, anteckning 1, faktum 4, ändring 1, åtgärd 1 och ritning 1
        gm("POST", "/api/scenarios/1/insights", {"kind": "risk", "text": "Hemlig insikt"})
        gm("POST", "/api/scenarios/1/notes", {"text": "Hemlig anteckning"})
        gm("POST", "/api/scenarios/1/action-items", {"text": "X", "owner_role": "Y"})
        gm("POST", "/api/scenarios/1/facts", {"text": "Nytt"})
        gm("POST", "/api/indicators/1/changes", {"delta": 1, "reason": "Därför"})
        gm(
            "POST",
            "/api/scenarios/1/annotations",
            {"kind": "arrow", "x1": 10, "y1": 20, "x2": 50, "y2": 60, "color": "#ef4444"},
        )
        return
    if stage == "undone":  # faktum 1 är upphävt
        gm("POST", "/api/facts/1/revoke")
        return
    if stage == "basic":  # omgången i grundläge
        with db.open_db() as connection:
            connection.execute("UPDATE scenarios SET mode = 'grund'")
        return
    if stage == "own":
        lay_actions((1,))
        return
    if stage == "finished":  # avslutad med handling 1 avgjord
        play_to("decided")
        gm("POST", "/api/scenarios/1/reveal-goals")
        gm("PATCH", "/api/scenarios/1", {"status": "finished"})
        return
    if stage == "analysed":  # del 1 av AI-analysen
        play_to("finished")
        gm("POST", "/api/scenarios/1/ai-analysis")
        return
    lay_actions()
    if stage == "ready":
        return
    gm("POST", "/api/scenarios/1/reveal-actions")
    if stage == "used":  # kort 1 är använt
        gm("POST", "/api/actions/1/adjudicate", {"capability_ids": [1]})
        return
    if stage == "counter":  # motargument 1, skrivet av aktör 1 mot handling 2
        path = "/api/actions/2/counters"
        assert request("POST", path, player_codes()[0], {"text": "Nej"})[0] == 201
        return
    decided = {"laid": (), "decided": (1,), "done": (1, 2, 3, 4)}[stage]
    for action_id in decided:
        gm("POST", f"/api/actions/{action_id}/adjudicate")


IDS = {
    "scenario_id": 1,
    "key": "vastero",
    "actor_id": 1,
    "action_id": 1,
    "insight_id": 1,
    "note_id": 1,
    "fact_id": 4,
    "indicator_id": 1,
    "change_id": 1,
    "token_id": 1,
    "annotation_id": 1,
    "counter_id": 1,
    "part_id": 1,
    "reflection_id": 1,
    "item_id": 1,
    "capability_id": 1,
}
import io

from PIL import Image


def _tiny_png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (2, 2), (12, 30, 44)).save(buf, format="PNG")
    return buf.getvalue()


OWN = {"scenario_id": 2}  # det egna scenariot har plats för fler aktörer och indikatorer
ACTION = "/api/actions/{action_id}"
SCENARIO = "/api/scenarios/{scenario_id}"

# (metod, adress, läge i spelet, innehåll, avvikande id)
GM_WRITES = [
    ("POST", "/api/scenarios", "start", {"title": "Nytt"}, {}),
    ("POST", "/api/scenarios/import", "start", db.read_example() | {"title": "Egen"}, {}),
    ("POST", "/api/scenarios/import/preview", "start", db.read_example() | {"title": "Egen"}, {}),
    (
        "POST",
        "/api/scenarios/restore",
        "start",
        {"format": "krismatris-omgang", "version": 1, "scenario": {"title": "Återställd"}},
        {},
    ),
    ("POST", "/api/templates/{key}/start", "start", {}, {}),
    ("PATCH", "/api/settings/ai", "start", {"enabled": True}, {}),
    ("POST", "/api/qr", "start", {"text": "http://192.168.1.20:8000/#/spela/abc"}, {}),
    ("POST", "/api/map-images", "start", _tiny_png(), {}),
    ("DELETE", "/api/templates/{key}", "template", {}, {"key": "egen"}),
    ("PUT", "/api/templates/{key}", "template", db.read_example() | {"title": "Egen"}, {"key": "egen"}),
    ("POST", SCENARIO + "/cards", "start", {"title": "Nytt", "text": "X"}, {}),
    (
        "POST",
        SCENARIO + "/tokens",
        "start",
        {"label": "Ny", "x": 5, "y": 5, "reason": "X"},
        {},
    ),
    ("POST", SCENARIO + "/events", "start", {"text": "Ny", "reason": "X"}, {}),
    ("PATCH", SCENARIO, "start", {"conclusions": "X"}, {}),
    ("DELETE", SCENARIO, "start", {}, {}),
    ("POST", SCENARIO + "/full-mode", "basic", {"reason": "X"}, {}),
    ("POST", SCENARIO + "/reveal-goals", "start", {}, {}),
    ("POST", SCENARIO + "/reveal-actions", "ready", {}, {}),
    ("PATCH", "/api/actors/{actor_id}", "revealed", {"goal_result": "delvis"}, {}),
    ("POST", SCENARIO + "/actors", "start", {"name": "B", "color": "#000000"}, OWN),
    (
        "POST",
        SCENARIO + "/actors/{actor_id}/capabilities",
        "start",
        {"name": "Kort", "kind": "bonus", "value": 1},
        {},
    ),
    (
        "POST",
        "/api/ai/sketch",
        "start",
        {"model": "haiku", "theme": "Strejk", "part": "scenario"},
        {},
    ),
    ("POST", "/api/ai/map", "start", {"model": "haiku", "title": "Strejken"}, {}),
    (
        "POST",
        "/api/ai/details",
        "start",
        {
            "model": "haiku",
            "title": "Strejken",
            "actors": [{"name": name, "color": "#ffffff"} for name in "AB"],
            "parts": ["indicators"],
        },
        {},
    ),
    ("PATCH", SCENARIO + "/ai", "start", {"model": "haiku"}, {}),
    ("POST", ACTION + "/advice", "laid", {}, {}),
    ("POST", SCENARIO + "/ai-analysis", "finished", {}, {}),
    ("PATCH", "/api/reflections/{reflection_id}", "answered", {"excluded": True}, {}),
    ("POST", SCENARIO + "/action-items", "start", {"text": "X", "owner_role": "Y"}, {}),
    ("PATCH", "/api/action-items/{item_id}", "notes", {"text": "X", "owner_role": "Y"}, {}),
    ("DELETE", "/api/action-items/{item_id}", "notes", {}, {}),
    ("PATCH", "/api/ai-analyses/{part_id}", "analysed", {"status": "godkänd"}, {}),
    ("POST", ACTION + "/narrative-draft", "decided", {}, {}),
    ("POST", ACTION + "/adjudicate", "laid", {}, {}),
    ("POST", ACTION + "/assessment", "laid", {"strong_pro": 1}, {}),
    ("DELETE", ACTION + "/assessment", "laid", {}, {}),
    ("POST", ACTION + "/reopen", "decided", {"reason": "Felklick"}, {}),
    ("POST", "/api/capabilities/{capability_id}/restore-use", "used", {"reason": "X"}, {}),
    ("POST", "/api/facts/{fact_id}/restore", "undone", {}, {"fact_id": 1}),
    ("POST", SCENARIO + "/next-turn", "done", {}, {}),
    ("POST", SCENARIO + "/insights", "start", {"kind": "risk", "text": "X"}, {}),
    ("PATCH", "/api/insights/{insight_id}", "notes", {"kind": "fråga", "text": "Y"}, {}),
    ("DELETE", "/api/insights/{insight_id}", "notes", {}, {}),
    ("POST", SCENARIO + "/notes", "start", {"text": "X"}, {}),
    ("PATCH", "/api/notes/{note_id}", "notes", {"text": "Y"}, {}),
    ("DELETE", "/api/notes/{note_id}", "notes", {}, {}),
    ("POST", SCENARIO + "/facts", "start", {"text": "X"}, {}),
    ("POST", "/api/facts/{fact_id}/revoke", "notes", {}, {}),
    ("DELETE", "/api/facts/{fact_id}", "notes", {}, {}),
    ("POST", SCENARIO + "/indicators", "start", {"name": "I"}, OWN),
    ("POST", "/api/indicators/{indicator_id}/changes", "start", {"delta": 1, "reason": "X"}, {}),
    ("DELETE", "/api/indicator-changes/{change_id}", "notes", {}, {}),
    ("POST", SCENARIO + "/reset", "start", {}, {}),
    ("PATCH", "/api/tokens/{token_id}", "start", {"x": 1, "y": 1}, {}),
    ("POST", "/api/tokens/{token_id}/confirm", "start", {}, {}),
    ("POST", "/api/tokens/{token_id}/hide", "start", {}, {}),
    (
        "POST",
        SCENARIO + "/annotations",
        "start",
        {"kind": "arrow", "x1": 10, "y1": 20, "x2": 40, "y2": 50, "color": "#ef4444"},
        {},
    ),
    ("DELETE", "/api/annotations/{annotation_id}", "notes", {}, {}),
    ("DELETE", SCENARIO + "/annotations", "notes", {}, {}),
    ("POST", SCENARIO + "/draw-card", "start", {}, {}),
    ("POST", "/api/cards/{card_id}/return", "card", {}, {}),
]
PLAYER_WRITES = [
    ("POST", SCENARIO + "/actions", "start", action_of(1), {}),
    ("PUT", ACTION, "own", {"description": "Ny plan"}, {}),
    ("DELETE", "/api/counters/{counter_id}", "counter", {}, {}),
]
# Spelledaren skriver motargument i handlingens eget fält.
# Svaren efter spelet är spelarnas egna.
PLAYERS_ONLY = [
    ("POST", ACTION + "/counters", "laid", {"text": "X"}, {"action_id": 2}),
    ("PUT", SCENARIO + "/reflections/{actor_id}", "ended", {"intent": "X"}, {}),
]


@pytest.mark.parametrize(
    ("method", "template", "stage", "body", "ids"),
    GM_WRITES + PLAYER_WRITES + PLAYERS_ONLY,
    ids=lambda value: value if isinstance(value, str) else "",
)
def test_writing(method: str, template: str, stage: str, body: dict, ids: dict) -> None:
    play_to(stage)
    drawn = gm("GET", "/api/scenarios/1")["cards"]
    path = template.format(**IDS | {"card_id": drawn[0]["id"] if drawn else 0} | ids)
    allowed = {(write[0], write[1]) for write in PLAYER_WRITES + PLAYERS_ONLY}
    player_may = (method, template) in allowed
    gm_may = (method, template) not in {(write[0], write[1]) for write in PLAYERS_ONLY}
    before = gm("GET", "/api/scenarios/1")

    assert request(method, path, None, body)[0] == 403
    assert request(method, path, None)[0] == 403  # nekas även med tomt innehåll
    assert request(method, path, "fel", body)[0] == 401
    assert request(method, path, view_codes()[0], body)[0] == 403  # läsvy får aldrig skriva
    if not player_may:
        assert request(method, path, player_codes()[0], body)[0] == 403
    assert gm("GET", "/api/scenarios/1") == before  # inget har ändrats
    if player_may:
        assert request(method, path, player_codes()[0], body)[0] in (200, 201)
    if not gm_may:
        assert request(method, path, GM, body)[0] == 403
    elif method != "DELETE" or not player_may:  # spelaren har redan tagit bort motargumentet
        gm(method, path, body)


def test_every_writing_endpoint_is_tested() -> None:
    tested = {(write[0], write[1]) for write in GM_WRITES + PLAYER_WRITES + PLAYERS_ONLY}
    writing = {
        (method, route.path)
        for router in ROUTERS
        for route in router.routes
        if isinstance(route, APIRoute)
        for method in route.methods - {"GET"}
    }
    assert tested == writing


def test_player_only_writes_for_the_own_actor_and_scenario() -> None:
    kommun, kraftbolag, *_, other_scenario = player_codes()
    actions = "/api/scenarios/1/actions"
    assert request("POST", actions, kommun, action_of(2))[0] == 403
    assert request("POST", actions, other_scenario, action_of(5))[0] == 403
    assert request("POST", "/api/scenarios/2/actions", kommun, action_of(1))[0] == 403
    assert request("POST", actions, kommun, action_of(1))[0] == 201
    assert request("PUT", "/api/actions/1", kraftbolag, {"description": "X"})[0] == 403
    assert gm("GET", "/api/scenarios/1")["actions"][0]["description"] == "Plan 1"


@pytest.mark.parametrize("field", ["counter_arguments", "narrative"])
def test_player_cannot_write_the_gm_fields(field: str) -> None:
    lay_actions()
    code = player_codes()[0]
    assert request("PUT", "/api/actions/1", code, {field: "X"})[0] == 403
    own = action_of(1, counter_arguments="X")
    assert request("POST", "/api/scenarios/1/actions", code, own)[0] == 403


def test_player_cannot_change_after_the_reveal() -> None:
    codes = player_codes()
    lay_actions()
    # Den som lämnade in sist får också ändra sig, fram till avslöjandet.
    for action_id, code in ((1, codes[0]), (4, codes[3])):
        path = f"/api/actions/{action_id}"
        assert request("PUT", path, code, {"description": "Ny"})[0] == 200
    gm("POST", "/api/scenarios/1/reveal-actions")
    status, answer = request("PUT", "/api/actions/1", codes[0], {"description": "Nyare"})
    assert (status, "visade för alla" in answer["detail"]) == (400, True)
    assert request("POST", "/api/scenarios/1/actions", codes[0], action_of(1))[0] == 400
    gm("PUT", "/api/actions/1", {"description": "Rättad"})  # spelledaren kan fortfarande rätta


def test_player_cannot_write_when_the_turn_is_being_decided() -> None:
    play_to("decided")
    code = player_codes()[0]
    assert request("PUT", "/api/actions/1", code, {"description": "X"})[0] == 400
    assert request("POST", "/api/scenarios/1/actions", code, action_of(1))[0] == 400


def test_player_chooses_own_cards_and_facts() -> None:
    code = player_codes()[0]
    own_card, other_card = (
        gm("GET", "/api/scenarios/1")["actors"][i]["capabilities"][0]["id"] for i in (0, 1)
    )
    body = action_of(1, chosen_capability_ids=[own_card], supporting_fact_ids=[2])
    status, action = request("POST", "/api/scenarios/1/actions", code, body)
    assert (status, action["chosen_capability_ids"]) == (201, [own_card])
    for wrong in ([other_card], [999], [own_card, own_card]):
        change = {"chosen_capability_ids": wrong}
        assert request("PUT", "/api/actions/1", code, change)[0] == 400
    assert request("PUT", "/api/actions/1", code, {"supporting_fact_ids": [99]})[0] == 400
    lay_actions((2, 3, 4))

    def chosen_by(viewer: str | None) -> list[int]:
        answer = request("GET", "/api/scenarios/1", viewer)[1]
        return answer["actions"][0]["chosen_capability_ids"]

    assert chosen_by(GM) == chosen_by(code) == [own_card]
    assert chosen_by(None) == chosen_by(player_codes()[1]) == []

    # Valet är bara en önskan: kortet förbrukas först om spelledaren väljer det.
    gm("POST", "/api/scenarios/1/reveal-actions")
    decided = gm("POST", "/api/actions/1/adjudicate")
    assert decided["capabilities"] == []


def test_advisor_does_not_get_the_chosen_cards() -> None:
    card = gm("GET", "/api/scenarios/1")["actors"][0]["capabilities"][0]
    action_id = gm("POST", "/api/scenarios/1/actions", action_of(1))["id"]
    with db.open_db() as connection:
        before = build_advice_prompt(connection, fetch_action(connection, action_id))
    gm("PUT", f"/api/actions/{action_id}", {"chosen_capability_ids": [card["id"]]})
    with db.open_db() as connection:
        after = build_advice_prompt(connection, fetch_action(connection, action_id))
    assert after == before


@pytest.mark.parametrize("path", ["/api/scenarios/1", "/api/scenarios/1/report"])
def test_reading_hides_what_the_role_may_not_see(path: str) -> None:
    play_to("notes")
    lay_actions((1, 2))
    hidden = ["Hemlig anteckning", "Hemlig insikt"]
    code = player_codes()[0]

    status, public = request("GET", path)
    text = json.dumps(public, ensure_ascii=False)
    assert status == 200
    assert not [item for item in [*SECRETS, *hidden, "Plan 1", "Plan 2"] if item in text]
    assert all(actor["capabilities"] == [] for actor in public["actors"])
    assert [actor["capability_count"] for actor in public["actors"]] == [3, 3, 3, 3]

    status, own = request("GET", path, code)
    text = json.dumps(own, ensure_ascii=False)
    assert status == 200
    assert SECRETS[0] in text and "Plan 1" in text
    assert not [item for item in [*SECRETS[1:], *hidden, "Plan 2"] if item in text]
    assert [len(actor["capabilities"]) for actor in own["actors"]] == [3, 0, 0, 0]
    assert request("GET", path, "fel")[0] == 401

    # Alla har lagt sina, men spelledaren har inte avslöjat dem.
    lay_actions((3, 4))
    for viewer, hidden_plan in ((None, "Plan 1"), (code, "Plan 4")):
        assert hidden_plan not in json.dumps(request("GET", path, viewer)[1])

    # Efter avslöjandet syns handlingarna för alla, men inte målen.
    gm("POST", "/api/scenarios/1/reveal-actions")
    text = json.dumps(request("GET", path, code)[1], ensure_ascii=False)
    assert all(f"Plan {i}" in text for i in (1, 2, 3, 4)) and SECRETS[1] not in text

    gm("POST", "/api/scenarios/1/reveal-goals")
    for viewer in (None, code):
        text = json.dumps(request("GET", path, viewer)[1], ensure_ascii=False)
        assert all(goal in text for goal in SECRETS)
        assert not [item for item in hidden if item in text]


def test_player_is_refused_in_another_scenario() -> None:
    for path in ("/api/scenarios/2", "/api/scenarios/2/report"):
        assert request("GET", path, player_codes()[0])[0] == 403
        assert request("GET", path, player_codes()[4])[0] == 200


def test_gm_sees_everything_and_the_report_waits_for_the_reveal() -> None:
    play_to("notes")
    full = gm("GET", "/api/scenarios/1")
    assert [actor["secret_goal"] for actor in full["actors"]] == SECRETS
    assert [len(actor["capabilities"]) for actor in full["actors"]] == [3, 3, 3, 3]
    report = gm("GET", "/api/scenarios/1/report")
    assert [actor["secret_goal"] for actor in report["actors"]] == [None] * 4
    assert [len(actor["capabilities"]) for actor in report["actors"]] == [3, 3, 3, 3]
    assert len(report["turns"][0]["insights"]) == 1


def test_card_count_falls_when_a_card_is_used() -> None:
    card = next(
        card
        for card in gm("GET", "/api/scenarios/1")["actors"][0]["capabilities"]
        if card["uses"] == 1
    )
    play_to("laid")
    gm("POST", "/api/actions/1/adjudicate", {"capability_ids": [card["id"]]})
    public = request("GET", "/api/scenarios/1")[1]
    assert public["actors"][0]["capability_count"] == 2
    assert public["actions"][0]["capabilities"][0]["name"] == card["name"]


def test_older_database_gets_the_new_column() -> None:
    lay_actions((1,))
    with db.open_db() as connection:
        connection.execute("ALTER TABLE actions DROP COLUMN chosen_capability_ids")
    db.init_db()
    assert gm("GET", "/api/scenarios/1")["actions"][0]["chosen_capability_ids"] == []


def test_player_cannot_submit_duplicate_action_in_same_turn() -> None:
    """Delad spelarkod får inte skapa dubbletthandlingar i samma drag, men spelledaren får lägga till extra."""
    code = player_codes()[0]
    assert request("POST", "/api/scenarios/1/actions", code, action_of(1))[0] == 201
    status, body = request("POST", "/api/scenarios/1/actions", code, action_of(1))
    assert status == 409
    assert "redan lämnat in" in body["detail"]
    # Spelledaren kan fortfarande lägga en extra handling åt samma aktör.
    assert request("POST", "/api/scenarios/1/actions", GM, action_of(1))[0] == 201


@pytest.mark.parametrize("path", ["/api/scenarios/1", "/api/scenarios/1/report"])
def test_viewer_sees_own_team_only_and_cannot_write_or_read_other_scenario(path: str) -> None:
    """Lagmedlemmens läskod ser samma sak som aktören själv men kan inte lämna in, svara eller läsa andra omgångar."""
    play_to("notes")
    lay_actions((1, 2))
    viewer_code = view_codes()[0]
    status, data = request("GET", path, viewer_code)
    text = json.dumps(data, ensure_ascii=False)
    assert status == 200
    assert SECRETS[0] in text and "Plan 1" in text
    assert not [
        item for item in [*SECRETS[1:], "Hemlig anteckning", "Hemlig insikt", "Plan 2"] if item in text
    ]
    assert [len(actor["capabilities"]) for actor in data["actors"]] == [3, 0, 0, 0]
    # Lagmedlem ser sin egen dolda markör men inte andras dolda markörer.
    gm("POST", "/api/tokens/1/hide")
    gm("POST", "/api/tokens/2/hide")
    if path == "/api/scenarios/1":
        tokens = request("GET", path, viewer_code)[1]["tokens"]
        token_ids = {token["id"] for token in tokens}
        assert 1 in token_ids and 2 not in token_ids
    # Nekas annat scenario och reflektionsstatus.
    assert request("GET", "/api/scenarios/2", viewer_code)[0] == 403
    assert request("GET", "/api/scenarios/2/report", viewer_code)[0] == 403
    assert request("GET", "/api/scenarios/1/reflections", viewer_code)[0] == 403

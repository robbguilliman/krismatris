"""Tester för det som spelledaren improviserar mitt i spelet: kort, markörer, aktörer, händelser."""

import json
from pathlib import Path

import pytest

import db
import roles
from api_client import player_codes, request
from vastero import start_vastero

GM = "spelledarens-kod"
WHY = "Gruppen frågade efter det"
GAME = "/api/scenarios/1"
FORCE = {"force": True, "reason": WHY}

CARD = {"title": "Nytt larm", "text": "Larmet går", "modifier": -2, "actor_id": 1, "draw": True}
TOKEN = {"label": "Drönare", "x": 50, "y": 50, "reason": WHY}
ACTOR = {"name": "Medierna", "goal": "Få svar", "color": "#a855f7", **FORCE}
EVENT = {"text": "En ny färja anländer", "reason": WHY}


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Exempelscenariot i en egen databas. Tärningarna visar alltid 6."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    monkeypatch.setattr("routers.actions.roll_2d6", lambda: 6)
    db.init_db()
    start_vastero()


def gm(method: str, path: str, body: dict | None = None) -> dict | list:
    status, answer = request(method, path, GM, body)
    assert status in (200, 201), answer
    return answer


def lay_actions(*actor_ids: int) -> None:
    for actor_id in actor_ids:
        gm("POST", GAME + "/actions", {"actor_id": actor_id, "description": f"Plan {actor_id}"})


def start_deciding() -> None:
    """Fyra handlingar är avslöjade och den första är avgjord."""
    lay_actions(1, 2, 3, 4)
    gm("POST", GAME + "/reveal-actions")
    gm("POST", "/api/actions/1/adjudicate")


def interventions() -> list[tuple[str, str, str]]:
    with db.open_db() as connection:
        rows = connection.execute("SELECT * FROM gm_interventions ORDER BY id").fetchall()
    return [(row["kind"], json.loads(row["payload"])["description"], row["reason"]) for row in rows]


def improvise_everything() -> None:
    gm("POST", GAME + "/cards", CARD | FORCE)
    actor = gm("POST", GAME + "/actors", ACTOR)
    gm("POST", GAME + "/tokens", TOKEN | {"actor_id": actor["id"]})
    gm("POST", GAME + "/cards", CARD | FORCE | {"actor_id": actor["id"]})
    card = {"name": "Direktsändning", "kind": "bonus", "value": 1, **FORCE}
    gm("POST", f"{GAME}/actors/{actor['id']}/capabilities", card)
    event = {"fact": "Färjan ligger i hamnen", "indicator_id": 1, "delta": 1}
    gm("POST", GAME + "/events", EVENT | event)


def start_state() -> dict:
    """Det som nollställningen ska återställa."""
    scenario = gm("GET", GAME)
    changing = ("revision", "current_turn", "actions")
    return {key: value for key, value in scenario.items() if key not in changing}


# --- Ny händelse ---


def test_a_new_card_is_drawn_at_once_and_counts() -> None:
    left = gm("GET", GAME)["cards_left"]
    card = gm("POST", GAME + "/cards", CARD | {"reason": WHY})
    assert (card["drawn_turn"], card["improvised_turn"]) == (1, 1)
    assert interventions() == [("improviserat", "Nytt händelsekort: Nytt larm", WHY)]
    assert gm("GET", GAME)["cards_left"] == left
    start_deciding()
    assert gm("GET", GAME)["actions"][0]["card_modifier"] == -2


def test_a_card_after_the_first_outcome_needs_force() -> None:
    start_deciding()
    status, answer = request("POST", GAME + "/cards", GM, CARD | {"reason": WHY})
    assert status == 409 and "börjat avgöras" in answer["detail"]
    gm("POST", GAME + "/cards", CARD | FORCE | {"actor_id": None})
    ((kind, description, _),) = interventions()  # bara ett ingrepp, fast en regel bröts
    assert kind == "improviserat" and "Gick förbi: Draget har börjat avgöras" in description
    gm("POST", "/api/actions/2/adjudicate")
    modifiers = [action["card_modifier"] for action in gm("GET", GAME)["actions"]]
    assert modifiers[:2] == [0, -2]


def test_an_improvised_card_needs_a_reason() -> None:
    assert request("POST", GAME + "/cards", GM, CARD)[0] == 422
    assert interventions() == []


def test_improvised_cards_do_not_count_towards_the_limit() -> None:
    for _ in range(16):
        gm("POST", GAME + "/cards", CARD | FORCE)
    assert gm("POST", GAME + "/cards", {"title": "Till leken", "text": "X"})["drawn_turn"] is None


def test_a_returned_improvised_card_disappears() -> None:
    left = gm("GET", GAME)["cards_left"]
    card = gm("POST", GAME + "/cards", CARD | FORCE)
    assert gm("POST", f"/api/cards/{card['id']}/return")["drawn_turn"] is None
    scenario = gm("GET", GAME)
    assert (scenario["cards"], scenario["cards_left"]) == ([], left)
    assert interventions() == []  # det hann inte påverka något
    card = gm("POST", GAME + "/cards", CARD | FORCE)
    start_deciding()
    assert request("POST", f"/api/cards/{card['id']}/return", GM)[0] == 409
    gm("POST", f"/api/cards/{card['id']}/return", FORCE)
    assert [kind for kind, *_ in interventions()] == ["improviserat", "regel"]


# --- Ny markör ---


def test_a_new_token_lands_in_a_zone() -> None:
    zone = gm("GET", GAME)["zones"][0]
    place = {"x": (zone["left"] + zone["right"]) / 2, "y": (zone["top"] + zone["bottom"]) / 2}
    token = gm("POST", GAME + "/tokens", TOKEN | place)
    assert (token["actor_id"], token["confirmed"], token["x"]) == (None, True, place["x"])
    assert interventions() == [("improviserat", f"Ny markör: Drönare, {zone['name']}", WHY)]
    assert "Drönare" in json.dumps(request("GET", GAME)[1], ensure_ascii=False)


@pytest.mark.parametrize("map_template", ["blank", "hex"])
def test_tokens_work_on_the_empty_maps(map_template: str) -> None:
    actors = [{"name": name, "color": "#ffffff"} for name in ("A", "B")]
    setup = {"title": "Eget", "map_template": map_template, "actors": actors}
    own = f"/api/scenarios/{gm('POST', '/api/scenarios', setup)['id']}"
    zone = next(zone for zone in gm("GET", own)["zones"] if zone["name"] == "C3")
    place = {"x": (zone["left"] + zone["right"]) / 2, "y": (zone["top"] + zone["bottom"]) / 2}
    gm("POST", own + "/tokens", TOKEN | place)
    assert interventions()[0][1] == "Ny markör: Drönare, C3"


def test_a_hidden_token_is_secret_until_the_goals_are_revealed() -> None:
    lay_actions(1)
    gm("POST", GAME + "/tokens", TOKEN | {"actor_id": 2, "confirmed": False})
    first, second = player_codes()[:2]
    for path in (GAME, GAME + "/report"):
        for code in (None, first):
            answer = request("GET", path, code)[1]
            assert "Drönare" not in json.dumps(answer, ensure_ascii=False)
            assert answer["interventions"] == []
    assert "Drönare" in json.dumps(request("GET", GAME, second)[1], ensure_ascii=False)
    assert gm("GET", GAME + "/report")["interventions"] == []
    gm("POST", GAME + "/reveal-goals")
    report = request("GET", GAME + "/report")[1]
    assert report["interventions"][0]["description"].startswith("Ny markör: Drönare")


def test_no_token_without_a_map() -> None:
    own_map = gm("POST", "/api/templates/vastero/start", {"with_map": False})["id"]
    status, answer = request("POST", f"/api/scenarios/{own_map}/tokens", GM, TOKEN)
    assert (status, answer["detail"]) == (400, "Omgången spelas utan karta i appen")
    assert request("POST", GAME + "/tokens", GM, TOKEN | {"actor_id": 99})[0] == 404


# --- Ny aktör ---


def test_the_actors_are_locked_without_force() -> None:
    plain = {"name": "Medierna", "color": "#a855f7"}
    status, answer = request("POST", GAME + "/actors", GM, plain)
    assert (status, answer["detail"]) == (409, "Aktörerna är låsta när spelet har startat")
    assert request("POST", GAME + "/actors", GM, plain | {"force": True})[0] == 422
    assert len(gm("GET", GAME)["actors"]) == 4
    assert interventions() == []


def test_a_new_actor_is_run_by_the_game_master_and_has_no_link() -> None:
    actor = gm("POST", GAME + "/actors", ACTOR)
    assert actor["gm_controlled"]
    db.init_db()  # en omstart får inte ge aktören en kod
    with db.open_db() as connection:
        row = connection.execute("SELECT * FROM actors WHERE id = ?", (actor["id"],)).fetchone()
    assert (row["access_code"], row["improvised_turn"]) == (None, 1)
    invites = gm("GET", GAME + "/invites")
    assert len(invites) == 4 and actor["id"] not in [invite["actor_id"] for invite in invites]
    assert not any(invite["path"].endswith("None") for invite in invites)
    for code in ("None", "", "null"):
        assert request("GET", "/api/me", code)[1].get("actor") is None
    assert len(gm("GET", GAME)["tokens"]) == len(db.read_example()["tokens"])  # ingen markör
    (entry,) = interventions()
    assert entry[0] == "improviserat" and entry[1].startswith("Ny aktör: Medierna")


def test_a_new_actor_before_the_reveal_takes_part_in_the_turn() -> None:
    lay_actions(1, 2, 3, 4)
    actor = gm("POST", GAME + "/actors", ACTOR)
    status, answer = request("POST", GAME + "/reveal-actions", GM)
    assert status == 409 and "Medierna" in answer["detail"]
    lay_actions(actor["id"])
    gm("POST", GAME + "/reveal-actions")


def test_a_new_actor_after_the_reveal_waits_for_the_next_turn() -> None:
    start_deciding()
    actor = gm("POST", GAME + "/actors", ACTOR)
    for action_id in (2, 3, 4):
        gm("POST", f"/api/actions/{action_id}/adjudicate")
    gm("POST", GAME + "/next-turn")
    lay_actions(1, 2, 3, 4)
    assert request("POST", GAME + "/reveal-actions", GM)[0] == 409  # nu väntar draget på den
    lay_actions(actor["id"])
    gm("POST", GAME + "/reveal-actions")


def test_capability_rules_can_be_passed() -> None:
    path = GAME + "/actors/1/capabilities"
    card = {"name": "Extra", "kind": "bonus", "value": 1}
    start_deciding()
    status, answer = request("POST", path, GM, card)
    assert status == 409 and "börjat avgöras" in answer["detail"]
    for _ in range(5):
        gm("POST", path, card | FORCE)
    assert {kind for kind, *_ in interventions()} == {"regel"}
    gm("POST", GAME + "/reset")
    names = [card["name"] for card in gm("GET", GAME)["actors"][0]["capabilities"]]
    assert "Extra" not in names


# --- Spelledarhändelse ---


def test_an_event_is_told_to_everyone() -> None:
    value = gm("GET", GAME)["indicators"][0]["value"]
    body = {"fact": "Färjan ligger i hamnen", "indicator_id": 1, "delta": 1}
    gm("POST", GAME + "/events", EVENT | body)
    assert interventions() == [("händelse", EVENT["text"], WHY)]
    for code in (GM, None, player_codes()[0]):
        scenario = request("GET", GAME, code)[1]
        assert [(e["turn"], e["text"]) for e in scenario["events"]] == [(1, EVENT["text"])]
        assert WHY not in json.dumps(scenario, ensure_ascii=False)  # motiveringen kommer sist
        assert scenario["facts"][-1]["text"] == "Färjan ligger i hamnen"
        indicator = scenario["indicators"][0]
        assert indicator["value"] == value + 1
        assert indicator["changes"][0]["reason"] == EVENT["text"]
    (turn,) = gm("GET", GAME + "/report")["turns"]
    assert turn["events"][0]["text"] == EVENT["text"]


def test_a_long_event_fits_as_the_reason_for_the_change() -> None:
    gm("POST", GAME + "/events", EVENT | {"text": "x" * 300, "indicator_id": 1, "delta": -1})
    assert len(gm("GET", GAME)["indicators"][0]["changes"][0]["reason"]) == 120


def test_a_failed_event_saves_nothing() -> None:
    before = gm("GET", GAME)
    step = {"fact": "Ska inte sparas", "indicator_id": 1, "delta": 2}
    with db.open_db() as connection:
        connection.execute("UPDATE indicators SET value = 10 WHERE id = 1")
    assert request("POST", GAME + "/events", GM, EVENT | step)[0] == 400
    assert request("POST", GAME + "/events", GM, EVENT | {"indicator_id": 1})[0] == 422
    other = gm("POST", "/api/templates/vastero/start", {"mode": "full"})["id"]
    foreign = gm("GET", f"/api/scenarios/{other}")["indicators"][0]["id"]
    body = step | {"indicator_id": foreign}
    assert request("POST", GAME + "/events", GM, EVENT | body)[0] == 400
    after = gm("GET", GAME)
    assert (after["facts"], after["events"]) == (before["facts"], [])


# --- Allt tillsammans ---


def test_the_report_shows_everything_that_was_improvised() -> None:
    start_deciding()
    improvise_everything()
    report = gm("GET", GAME + "/report")
    assert report["actors"][-1]["name"] == "Medierna"
    assert report["tokens"][-1]["label"] == "Drönare"
    (turn,) = report["turns"]
    assert [card["title"] for card in turn["cards"]] == ["Nytt larm", "Nytt larm"]
    assert [event["text"] for event in turn["events"]] == [EVENT["text"]]
    kinds = [item["kind"] for item in report["interventions"]]
    assert kinds == ["improviserat"] * 4 + ["regel", "händelse"]


def test_reset_removes_it_and_leaves_the_start_untouched() -> None:
    before = start_state()
    template = gm("GET", "/api/templates/vastero/package")
    package = gm("GET", GAME + "/package")
    start_deciding()
    improvise_everything()
    new_id = gm("GET", GAME)["actors"][-1]["id"]
    for action_id in (2, 3, 4):
        gm("POST", f"/api/actions/{action_id}/adjudicate")
    gm("POST", GAME + "/next-turn")
    lay_actions(new_id)  # aktören har också handlingar
    assert gm("GET", GAME + "/package") == package
    gm("POST", GAME + "/reset")
    assert start_state() == before
    assert interventions() == []
    assert gm("GET", GAME + "/package") == package
    assert gm("GET", "/api/templates/vastero/package") == template


def test_a_run_with_improvised_parts_can_be_deleted() -> None:
    improvise_everything()
    gm("DELETE", GAME)
    with db.open_db() as connection:
        for table in ("actors", "tokens", "cards", "capabilities", "gm_interventions"):
            assert connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0


def test_a_card_in_the_deck_can_not_point_at_an_improvised_actor() -> None:
    actor = gm("POST", GAME + "/actors", ACTOR)
    body = CARD | {"draw": False, "actor_id": actor["id"]}
    assert request("POST", GAME + "/cards", GM, body)[0] == 400


@pytest.mark.parametrize(
    ("path", "body"),
    [("cards", CARD | FORCE), ("tokens", TOKEN), ("actors", ACTOR), ("events", EVENT)],
)
def test_only_the_game_master_improvises(path: str, body: dict) -> None:
    before = gm("GET", GAME)
    for code in (None, player_codes()[0]):
        assert request("POST", f"{GAME}/{path}", code, body)[0] == 403
    assert gm("GET", GAME) == before
    assert interventions() == []


def test_an_older_database_gets_the_new_columns() -> None:
    with db.open_db() as connection:
        for table in ("actors", "tokens", "cards", "capabilities"):
            connection.execute(f"ALTER TABLE {table} DROP COLUMN improvised_turn")
        connection.execute("ALTER TABLE actors DROP COLUMN gm_controlled")
        codes = connection.execute("SELECT access_code FROM actors").fetchall()
    db.init_db()
    with db.open_db() as connection:
        assert connection.execute("SELECT access_code FROM actors").fetchall() == codes
    improvise_everything()
    assert len(gm("GET", GAME)["actors"]) == 5

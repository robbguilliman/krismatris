"""Tester för kartmallarna och exempelscenariot till varje karta."""

from pathlib import Path

import pytest

import db
import roles
from api_client import request
from packages import PackageError, parse_package
from templates import BUILT_IN_DIR, load_built_in_templates
from zones import MAP_TEMPLATES, OUTSIDE_ZONES, MapTemplate, Zone, place_in_zone, zone_at, zone_name

GM = "spelledarens-kod"
# Västerös zoner så som de var innan det fanns fler kartor.
ISLAND = {
    "north": (20, 85, 5, 35),
    "west": (8, 37, 35, 72),
    "center": (37, 80, 35, 70),
    "south": (30, 80, 70, 96),
    "bridge": (80, 98, 38, 62),
}
EXAMPLES = {
    path.stem: parse_package(path.read_bytes()) for path in BUILT_IN_DIR.glob("*.json")
}
every_map = pytest.mark.parametrize("template", MAP_TEMPLATES.values(), ids=MAP_TEMPLATES)


@pytest.fixture(autouse=True)
def database_with_templates(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    db.init_db()
    with db.open_db() as connection:
        load_built_in_templates(connection)


def all_zones(template: MapTemplate) -> list[Zone]:
    return [
        Zone(name=place.label, supports="", **place.model_dump(exclude={"label"}))
        for place in template.slots
    ]


def test_the_maps_have_the_agreed_number_of_places() -> None:
    assert {key: len(template.slots) for key, template in MAP_TEMPLATES.items()} == {
        "island": 5,
        "coast": 5,
        "city": 6,
        "border": 6,
        "grid": 6,
        "blank": 48,
        "hex": 48,
    }


def test_the_island_is_unchanged() -> None:
    assert {
        place.slot: (place.left, place.right, place.top, place.bottom)
        for place in MAP_TEMPLATES["island"].slots
    } == ISLAND


@pytest.mark.parametrize("key", [key for key in MAP_TEMPLATES if key not in ("island", "hex")])
def test_zones_do_not_overlap(key: str) -> None:
    """Öns väster och söder möts med några procents överlapp. Det lämnas som det var. Hexagonerna
    har ett eget test."""
    zones = all_zones(MAP_TEMPLATES[key])
    for index, one in enumerate(zones):
        assert 0 <= one.left < one.right <= 100 and 0 <= one.top < one.bottom <= 100
        for other in zones[index + 1 :]:
            assert (
                one.right <= other.left
                or other.right <= one.left
                or one.bottom <= other.top
                or other.bottom <= one.top
            ), (one.slot, other.slot)


@every_map
def test_tokens_end_up_in_the_right_zone(template: MapTemplate) -> None:
    zones = all_zones(template)
    for zone in zones:
        for index in range(20):
            assert zone_at(zones, *place_in_zone(zone, index)) == zone, (zone.slot, index)
    for number in range(11):  # här ställer underlaget markörer som är utanför zonerna
        assert zone_name(zones, 5, 93 - 8 * number) == OUTSIDE_ZONES


def in_hexagon(zone: Zone, x: float, y: float, margin: float) -> bool:
    """Om punkten ligger i hexagonen som ritas på kartan, minst margin enheter från kanten."""
    side = (zone.right - zone.left) * 10 / 2
    across = abs(x - (zone.left + zone.right) / 2) * 10
    down = abs(y - (zone.top + zone.bottom) / 2) * 8
    height = 3**0.5 / 2 * side
    return down <= height - margin and 3**0.5 * (side - across) - down >= 2 * margin


def test_every_point_belongs_to_the_hexagon_that_is_drawn_there() -> None:
    zones = all_zones(MAP_TEMPLATES["hex"])
    assert all(0 <= zone.left < zone.right <= 100 for zone in zones)
    assert all(0 <= zone.top < zone.bottom <= 100 for zone in zones)
    hits = 0
    for x in range(1, 100):
        for y in range(1, 100):
            drawn = [zone for zone in zones if in_hexagon(zone, x, y, margin=0.2)]
            assert len(drawn) <= 1
            if drawn:
                assert zone_at(zones, x, y) == drawn[0], (x, y)
                hits += 1
    assert hits > 6000  # hexagonerna täcker större delen av kartan


def test_there_is_an_example_for_every_map() -> None:
    assert {package.map_template for package in EXAMPLES.values()} == {
        key for key, template in MAP_TEMPLATES.items() if not template.fixed
    }


@pytest.mark.parametrize("key", EXAMPLES)
def test_every_example_can_be_started(key: str) -> None:
    package = EXAMPLES[key]
    status, run = request("POST", f"/api/templates/{key}/start", GM)
    assert (status, run["map_template"]) == (201, package.map_template)
    path = f"/api/scenarios/{run['id']}"
    for code in (GM, None):  # spelledaren och projektorn
        assert request("GET", path, code)[1]["map_template"] == package.map_template
    assert request("GET", path + "/report", GM)[1]["scenario"]["map_template"] == package.map_template

    scenario = request("GET", path, GM)[1]
    zones = [Zone(**zone) for zone in scenario["zones"]]
    assert len(zones) == len(MAP_TEMPLATES[package.map_template].slots)
    assert [zone_name(zones, token["x"], token["y"]) for token in scenario["tokens"]] == [
        token.zone or OUTSIDE_ZONES for token in package.tokens
    ]
    if key != "vastero":
        assert 3 <= len(package.actors) <= 6
        owners = {token.actor for token in package.tokens}
        for actor in package.actors:
            assert actor.goal and actor.secret_goal and actor.capabilities
            assert actor.name in owners  # alla har något på kartan
        assert request("GET", path + "/package", GM)[1] == exported(package, scenario)


def exported(package, scenario: dict) -> dict:
    """Exporten är samma paket, men med markörernas läge utskrivet."""
    content = package.model_dump()
    for token, placed in zip(content["tokens"], scenario["tokens"]):
        token |= {"x": placed["x"], "y": placed["y"]}
    return content


def test_only_vastero_is_the_intro() -> None:
    templates = request("GET", "/api/templates")[1]
    assert [template["key"] for template in templates if template["intro"]] == ["vastero"]
    assert len(templates) == len(EXAMPLES) == 8
    assert all(template["built_in"] for template in templates)


def test_the_maps_are_open_for_everyone() -> None:
    status, maps = request("GET", "/api/map-templates")
    assert status == 200
    assert [(item["id"], item["name"]) for item in maps] == [
        ("island", "ö"),
        ("coast", "kust"),
        ("city", "stad"),
        ("border", "gräns"),
        ("grid", "rutnät"),
        ("blank", "tomt rutnät"),
        ("hex", "tomt hexagonnät"),
    ]
    assert maps[2]["slots"][0] == {
        "slot": "center",
        "label": "centrum",
        "left": 32,
        "right": 58,
        "top": 35,
        "bottom": 65,
    }


def test_a_place_from_another_map_is_refused() -> None:
    package = EXAMPLES["klippevik"].model_copy(update={"map_template": "city"})
    with pytest.raises(PackageError, match="Zon 1, plats: ska vara något av center, north"):
        parse_package(package.model_dump_json().encode())


def gm(method: str, path: str, body: dict | None = None) -> dict | list:
    status, answer = request(method, path, GM, body)
    assert status in (200, 201), (path, answer)
    return answer


def make_actors(count: int) -> list[dict]:
    return [{"name": f"Aktör {number}", "color": "#ffffff"} for number in range(count)]


def add_actors(path: str, count: int) -> None:
    """Lägger till aktörer i efterhand, som i ett äldre scenario."""
    for actor in make_actors(count):
        gm("POST", path + "/actors", actor)


def test_a_new_scenario_with_a_chosen_map() -> None:
    zones = [
        {"slot": "harbor", "name": "Kajen", "supports": "sjöfart"},
        {"slot": "sea", "name": "Fjärden"},
        {"slot": "inland", "name": "Skogen"},
    ]
    body = {"title": "Eget", "map_template": "coast", "zones": zones}
    path = f"/api/scenarios/{gm('POST', '/api/scenarios', body)['id']}"
    scenario = gm("GET", path)
    assert (scenario["map_template"], scenario["has_map"]) == ("coast", True)
    assert [zone["name"] for zone in scenario["zones"]] == ["Kajen", "Fjärden", "Skogen"]

    # En markör var, även när aktörerna är fler än zonerna.
    path = f"/api/scenarios/{gm('POST', '/api/scenarios', body | {'actors': make_actors(4)})['id']}"
    scenario = gm("GET", path)
    placed = [Zone(**zone) for zone in scenario["zones"]]
    tokens = scenario["tokens"]
    assert [token["label"] for token in tokens] == [f"Aktör {number}" for number in range(4)]
    assert [token["actor_id"] for token in tokens] == [actor["id"] for actor in scenario["actors"]]
    assert [zone_name(placed, token["x"], token["y"]) for token in tokens] == [
        "Kajen",
        "Fjärden",
        "Skogen",
        "Kajen",
    ]
    assert len({(token["x"], token["y"]) for token in tokens}) == 4
    package = gm("GET", path + "/package")
    assert (package["map_template"], len(package["zones"]), len(package["tokens"])) == ("coast", 3, 4)


@pytest.mark.parametrize("key", ["blank", "hex"])
def test_a_new_scenario_with_an_empty_map(key: str) -> None:
    body = {"title": "Eget", "map_template": key, "actors": make_actors(4)}
    path = f"/api/scenarios/{gm('POST', '/api/scenarios', body)['id']}"
    scenario = gm("GET", path)
    assert len(scenario["zones"]) == 48
    zones = [Zone(**zone) for zone in scenario["zones"]]
    middle = {zone.name: ((zone.left + zone.right) / 2, (zone.top + zone.bottom) / 2) for zone in zones}
    assert middle["A1"] < middle["H6"]
    assert (zones[0].name, zones[-1].name) == ("A1", "H6")
    assert [zone_name(zones, token["x"], token["y"]) for token in scenario["tokens"]] == [
        "A1",
        "A2",
        "A3",
        "A4",
    ]
    # Flyttar loggas med rutornas namn.
    for actor in scenario["actors"]:
        gm("POST", path + "/actions", {"actor_id": actor["id"], "description": "X"})
    gm("POST", path + "/reveal-actions")
    action_id = gm("GET", path)["actions"][0]["id"]
    gm("POST", f"/api/actions/{action_id}/adjudicate", {})
    x, y = middle["C4"]
    move = {"x": x, "y": y, "action_id": action_id}
    gm("PATCH", f"/api/tokens/{scenario['tokens'][0]['id']}", move)
    (logged,) = gm("GET", path)["moves"]
    assert (logged["from_zone"], logged["to_zone"]) == ("A1", "C4")

    # Rutorna följer inte med i exporten, men kommer tillbaka när den importeras.
    package = gm("GET", path + "/package")
    assert package["zones"] == []
    copied = gm("POST", "/api/scenarios/import", package)["key"]
    template = gm("GET", "/api/templates")[-1]
    assert (template["map_name"], len(template["zones"])) == (MAP_TEMPLATES[key].name, 48)
    copy = gm("POST", f"/api/templates/{copied}/start")
    assert len(gm("GET", f"/api/scenarios/{copy['id']}")["zones"]) == 48


def test_a_new_scenario_without_a_map() -> None:
    path = f"/api/scenarios/{gm('POST', '/api/scenarios', {'title': 'Eget'})['id']}"
    add_actors(path, 2)
    scenario = gm("GET", path)
    assert (scenario["has_map"], scenario["zones"], scenario["tokens"]) == (False, [], [])


@pytest.mark.parametrize(
    ("body", "problem"),
    [
        ({"map_template": "moon"}, "Kartan finns inte"),
        ({"map_template": "coast"}, "Zoner: ange 3 till 5"),
        ({"map_template": "coast", "zones": [{"slot": "x", "name": "A"}] * 3}, "Zon 1, plats"),
        ({"map_template": "blank", "zones": [{"slot": "a1", "name": "A"}]}, "färdiga rutor"),
        ({"zones": [{"slot": "sea", "name": "A"}]}, "Välj en karta"),
    ],
)
def test_wrong_zones_in_a_new_scenario(body: dict, problem: str) -> None:
    status, answer = request("POST", "/api/scenarios", GM, {"title": "Eget"} | body)
    assert status == 400
    assert problem in answer["detail"]
    assert gm("GET", "/api/scenarios") == []


def test_a_new_actor_gets_a_token_only_when_the_map_is_shown() -> None:
    for map_template in ("blank", None):
        body = {"title": "Eget", "map_template": map_template}
        path = f"/api/scenarios/{gm('POST', '/api/scenarios', body)['id']}"
        add_actors(path, 1)
        scenario = gm("GET", path)
        assert len(scenario["tokens"]) == (map_template is not None)
        assert scenario["has_map"] == (map_template is not None)


def test_the_map_is_shown_even_if_every_visible_token_is_hidden() -> None:
    """Publiken ska inte få veta att gruppen spelar på en egen karta när markörerna är dolda."""
    path = f"/api/scenarios/{gm('POST', '/api/templates/systemfelet/start')['id']}"
    for token in gm("GET", path)["tokens"]:
        gm("POST", f"/api/tokens/{token['id']}/hide")
    public = request("GET", path)[1]
    assert (public["tokens"], public["has_map"]) == ([], True)


SETUP = {
    "title": "Eget",
    "question": "Hur?",
    "map_template": "blank",
    "actors": [
        {
            "name": "Kommunen",
            "goal": "Förtroende",
            "secret_goal": "Dolt",
            "color": "#3b82f6",
            "capabilities": [{"name": "Stab", "kind": "bonus", "value": 2, "uses": 1}],
            "x": 30,
            "y": 50,
        },
        {"name": "Bolaget", "color": "#eab308"},
    ],
}


def test_a_new_scenario_starts_with_all_its_actors() -> None:
    path = f"/api/scenarios/{gm('POST', '/api/scenarios', SETUP)['id']}"
    scenario = gm("GET", path)
    first, second = scenario["actors"]
    assert (first["name"], first["goal"], first["secret_goal"]) == ("Kommunen", "Förtroende", "Dolt")
    assert [card["name"] for card in first["capabilities"]] == ["Stab"]
    assert second["capabilities"] == []
    chosen, suggested = scenario["tokens"]
    assert (chosen["label"], chosen["x"], chosen["y"]) == ("Kommunen", 30, 50)
    zones = [Zone(**zone) for zone in scenario["zones"]]
    assert zone_name(zones, suggested["x"], suggested["y"]) == "A2"


def test_a_new_scenario_supports_six_actors() -> None:
    body = {"title": "Sex aktörer", "map_template": "blank", "actors": make_actors(6)}
    path = f"/api/scenarios/{gm('POST', '/api/scenarios', body)['id']}"
    scenario = gm("GET", path)
    assert len(scenario["actors"]) == 6
    zones = [Zone(**zone) for zone in scenario["zones"]]
    assert [zone_name(zones, token["x"], token["y"]) for token in scenario["tokens"]] == [
        "A1",
        "A2",
        "A3",
        "A4",
        "A5",
        "A6",
    ]


def test_the_actors_are_locked_when_the_game_has_started() -> None:
    path = f"/api/scenarios/{gm('POST', '/api/scenarios', SETUP)['id']}"
    new = {"name": "Sen", "color": "#ffffff"}
    status, answer = request("POST", path + "/actors", GM, new)
    assert (status, answer["detail"]) == (409, "Aktörerna är låsta när spelet har startat")
    assert len(gm("GET", path)["actors"]) == 2


@pytest.mark.parametrize(
    ("actors", "problem"),
    [
        (make_actors(1), "Aktörer: minst 2"),
        (make_actors(7), "Aktörer: högst 6"),
        (make_actors(1) * 2, "Aktör 0 finns flera gånger"),
        ([{"name": " ", "color": "#ffffff"}, *make_actors(1)], "Aktör 1, namn"),
        (
            [make_actors(1)[0] | {"capabilities": [{"name": ""}]}, {"name": "B", "color": "#ffffff"}],
            "förmågekort 1",
        ),
    ],
)
def test_wrong_actors_save_nothing(actors: list[dict], problem: str) -> None:
    body = {"title": "Eget", "actors": actors}
    status, answer = request("POST", "/api/scenarios", GM, body)
    assert status == 400
    assert problem in answer["detail"]
    assert gm("GET", "/api/scenarios") == []


def test_a_new_scenario_starts_with_its_details() -> None:
    body = {
        "title": "Eget",
        "map_template": "coast",
        "zones": [{"slot": slot, "name": slot} for slot in ("harbor", "inland", "sea")],
        "actors": [{"name": name, "color": "#ffffff"} for name in "AB"],
        "event_cards": [{"title": "Storm", "text": "Det blåser.", "modifier": -1, "actor": "A"}],
        "indicators": [{"name": "Oro", "start_value": 3, "higher_is_better": False}],
        "start_facts": ["Hamnen är stängd"],
        "tokens": [{"label": "Båt", "actor": "B", "zone": "sea", "confirmed": False}],
        "ai_background": "Bron är smal",
        "ai_criteria": "Tiden räknas",
    }
    run = gm("POST", "/api/scenarios", body)["id"]
    package = gm("GET", f"/api/scenarios/{run}/package")
    for field in ("start_facts", "ai_background", "ai_criteria"):
        assert package[field] == body[field]
    assert package["event_cards"][0]["actor"] == "A"
    assert package["indicators"][0]["start_value"] == 3
    assert [(item["label"], item["zone"], item["confirmed"]) for item in package["tokens"]] == [
        ("Båt", "sea", False)
    ]
    bad = body | {"event_cards": [{"title": "Storm", "text": "X", "actor": "C"}]}
    status, answer = request("POST", "/api/scenarios", GM, bad)
    assert (status, "aktören C finns inte" in answer["detail"]) == (400, True)

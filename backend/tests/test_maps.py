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
    }


def test_the_island_is_unchanged() -> None:
    assert {
        place.slot: (place.left, place.right, place.top, place.bottom)
        for place in MAP_TEMPLATES["island"].slots
    } == ISLAND


@pytest.mark.parametrize("key", [key for key in MAP_TEMPLATES if key != "island"])
def test_zones_do_not_overlap(key: str) -> None:
    """Öns väster och söder möts med några procents överlapp. Det lämnas som det var."""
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


def test_there_is_an_example_for_every_map() -> None:
    assert {package.map_template for package in EXAMPLES.values()} == set(MAP_TEMPLATES)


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
        assert 3 <= len(package.actors) <= 4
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
    assert len(templates) == len(EXAMPLES) == 5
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

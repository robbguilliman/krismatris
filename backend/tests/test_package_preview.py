"""Granskningen före import: hur underlaget tolkas, och byte av karta."""

from pathlib import Path

import pytest

import db
import roles
from api_client import request
from templates import load_built_in_templates
from zones import MAP_TEMPLATES, Zone, zone_name

GM = "spelledarens-kod"
IMPORT = "/api/scenarios/import"
PREVIEW = IMPORT + "/preview"
ACTORS = "TITEL\nStrejken\nAKTÖR\nNamn: Facket\nDolt mål: Hemligt\nAKTÖR\nNamn: Bolaget\n"


@pytest.fixture(autouse=True)
def database_with_templates(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    db.init_db()
    with db.open_db() as connection:
        load_built_in_templates(connection)


def zones(*places: str) -> str:
    return "".join(f"ZON\nNamn: Z{i}\nPlats: {place}\n" for i, place in enumerate(places))


def token(label: str, zone: str) -> str:
    return f"MARKÖR\nNamn: {label}\nTillhör: Facket\nZon: {zone}\n"


CITY = ACTORS + "KARTA\nstad\n" + zones("norr", "söder", "centrum", "öster") + token("Bil", "Z3")


def preview(content: str | dict, choice: str | None = None) -> dict:
    status, answer = request("POST", PREVIEW + (f"?map={choice}" if choice else ""), GM, content)
    assert status == 200, answer
    return answer


def test_a_preview_saves_nothing() -> None:
    before = request("GET", "/api/templates", GM)[1]
    answer = preview(CITY)
    package = answer["package"]
    assert (package["title"], package["map_template"]) == ("Strejken", "city")
    assert package["actors"][0]["secret_goal"] == "Hemligt"
    assert answer["map_chosen"] and answer["moved_zones"] == []
    assert request("GET", "/api/templates", GM)[1] == before
    assert request("GET", "/api/scenarios", GM)[1] == []


@pytest.mark.parametrize("code", [None, "fel"])
def test_only_the_game_master_can_preview(code: str | None) -> None:
    assert request("POST", PREVIEW, code, CITY)[0] in (401, 403)


def test_the_map_is_asked_for_when_it_is_missing() -> None:
    assert not preview(ACTORS)["map_chosen"]
    assert preview(ACTORS)["suggested_map"] is None
    answer = preview(ACTORS + zones("hamnen", "havet", "inlandet"))
    assert (answer["map_chosen"], answer["suggested_map"]) == (False, "coast")
    assert preview(ACTORS, "coast")["map_chosen"]
    assert preview(ACTORS, "ingen")["map_chosen"]


def test_a_file_without_a_map_is_asked_about_too() -> None:
    package = preview(CITY)["package"]
    assert preview(package)["map_chosen"]
    del package["map_template"], package["zones"], package["tokens"]
    assert not preview(package)["map_chosen"]


def test_zones_keep_their_place_when_the_new_map_has_it() -> None:
    answer = preview(CITY, "island")
    places = {zone["name"]: zone["slot"] for zone in answer["package"]["zones"]}
    assert (places["Z0"], places["Z1"]) == ("north", "south")
    assert answer["moved_zones"] == ["Z2", "Z3"]  # ön har varken centrum eller öster
    assert len(set(places.values())) == 4
    (moved,) = answer["package"]["tokens"]
    assert (moved["label"], moved["zone"]) == ("Bil", "Z3")  # markören följer med sin zon


@pytest.mark.parametrize("map_id", MAP_TEMPLATES)
def test_the_drawn_tokens_are_where_the_game_puts_them(map_id: str) -> None:
    answer = preview(CITY + token("Båt", "Z3") + token("Plan", "utanför"), map_id)
    assert answer["package"]["map_template"] == map_id
    drawn = [Zone(**zone) for zone in answer["zones"]]
    for place, saved in zip(answer["places"], answer["package"]["tokens"], strict=True):
        assert zone_name(drawn, place["x"], place["y"]) == (saved["zone"] or "utanför zonerna")

    key = request("POST", IMPORT, GM, answer["package"])[1]["key"]
    run = request("POST", f"/api/templates/{key}/start", GM)[1]
    scenario = request("GET", f"/api/scenarios/{run['id']}", GM)[1]
    assert scenario["map_template"] == map_id
    assert [(item["x"], item["y"]) for item in scenario["tokens"]] == [
        (place["x"], place["y"]) for place in answer["places"]
    ]


def test_a_map_without_zones_gets_names_and_a_token_for_each_actor() -> None:
    package = preview(ACTORS, "coast")["package"]
    assert "Hamnen" in [zone["name"] for zone in package["zones"]]
    assert [item["actor"] for item in package["tokens"]] == ["Facket", "Bolaget"]


def test_from_the_empty_grid_to_a_map_with_names() -> None:
    grid = preview(ACTORS + "KARTA\ntomt rutnät\n" + token("Bil", "C4"))["package"]
    assert grid["tokens"][0]["zone"] == "C4"
    coast = preview(grid, "coast")["package"]
    assert len(coast["zones"]) == 5
    assert coast["tokens"][0]["zone"] != "C4"


def test_no_map_keeps_the_names_of_the_places() -> None:
    package = preview(CITY, "ingen")["package"]
    assert (package["tokens"], len(package["zones"])) == ([], 4)
    key = request("POST", IMPORT, GM, package)[1]["key"]
    run = request("POST", f"/api/templates/{key}/start", GM)[1]
    assert not request("GET", f"/api/scenarios/{run['id']}", GM)[1]["has_map"]
    grid = preview(ACTORS + "KARTA\ntomt rutnät\n", "ingen")
    assert (grid["zones"], grid["places"]) == ([], [])


@pytest.mark.parametrize(
    ("content", "choice", "status", "problem"),
    [
        (CITY, "moon", 422, "Kartan finns inte"),
        (
            ACTORS + "KARTA\nstad\n" + zones("norr", "söder", "centrum", "öster", "väster", "bron"),
            "coast",
            422,
            "Kartan kust har 5 platser, men scenariot har 6 zoner",
        ),
        (ACTORS + "KARTA\nmånen\n", None, 422, 'Karta: förstår inte "månen"'),
        (ACTORS + "KARTA\nstad\n" + zones("hamnen", "norr", "söder"), None, 422, '"hamnen"'),
        (CITY.replace("Strejken", "Stormen över Västerö"), None, 409, "inbyggd mall"),
    ],
)
def test_problems_are_explained(content: str, choice: str, status: int, problem: str) -> None:
    path = PREVIEW + (f"?map={choice}" if choice else "")
    answer = request("POST", path, GM, content)
    assert answer[0] == status
    assert problem in answer[1]["detail"]

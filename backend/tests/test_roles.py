"""Tester för rollerna: rätt roll för varje kod, och att bara spelledaren kommer åt sitt."""

import sqlite3
from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.routing import APIRoute

import db
import roles
from api_client import player_codes, request
from models import ActorCreate, ScenarioCreate
from roles import GM as GM_ROLE
from roles import PUBLIC, Role, find_role
from routers import ROUTERS
from routers.actions import create_action, create_counter, delete_counter, update_action
from routers.actors import create_actor
from routers.debrief import get_reflections, save_reflection
from routers.gm import get_me
from routers.guides import get_first_game_guide, get_player_sheet  # agy
from routers.scenarios import (
    create_scenario,
    get_health,
    get_report,
    get_revision,
    get_scenario,
    list_scenarios,
    reset,
)
from settings import read_setting
from routers.map import get_map_image, list_map_templates
from routers.templates import list_templates
from vastero import TITLE, start_vastero

GM = "spelledarens-kod"


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Egen databas och egen kod, så att varken spelet eller .env används."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    db.init_db()
    start_vastero()


def test_role_follows_the_code() -> None:
    assert find_role(GM) == Role("gm")
    assert find_role(None) == find_role("") == Role("public")
    assert find_role(player_codes()[1]) == Role("player", actor_id=2, scenario_id=1)


@pytest.mark.parametrize("code", ["fel", GM + "x", "åäö"])
def test_wrong_code_gives_401(code: str) -> None:
    with pytest.raises(HTTPException) as error:
        find_role(code)
    assert error.value.status_code == 401


def test_me() -> None:
    assert request("GET", "/api/me", GM)[1]["role"] == "gm"
    assert request("GET", "/api/me")[1] == {"role": "public", "actor": None, "scenario": None}
    status, me = request("GET", "/api/me", player_codes()[1])
    assert (status, me["role"]) == (200, "player")
    assert me["actor"] == {"id": 2, "name": "Kraftbolaget", "color": "#eab308"}
    assert me["scenario"] == {"id": 1, "title": f"{TITLE}, omgång 1"}
    assert request("GET", "/api/me", "fel") == (401, {"detail": "Fel kod"})


def test_invites_and_network_are_only_for_the_gm(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("routers.gm.local_addresses", lambda: ["192.168.1.20"])
    for path in ("/api/scenarios/1/invites", "/api/network"):
        assert request("GET", path)[0] == 403
        assert request("GET", path, player_codes()[0])[0] == 403
        assert request("GET", path, "fel")[0] == 401
    _, invites = request("GET", "/api/scenarios/1/invites", GM)
    assert [invite["path"] for invite in invites] == [f"/#/spela/{c}" for c in player_codes()]
    assert (invites[1]["name"], invites[1]["color"]) == ("Kraftbolaget", "#eab308")
    assert request("GET", "/api/network", GM) == (
        200,
        {"addresses": ["192.168.1.20"], "local_only": False},
    )
    monkeypatch.setenv("LOCAL_ONLY", "1")
    assert request("GET", "/api/network", GM)[1]["local_only"] is True
    assert request("GET", "/api/scenarios/99/invites", GM)[0] == 404


def test_every_endpoint_is_locked_or_open_on_purpose() -> None:
    """En ny adress måste få dependencies=GM_ONLY eller läggas till här."""
    open_endpoints = {
        get_health,
        list_scenarios,
        list_map_templates,
        get_map_image,  # agy: uppladdad kartbild, öppen för projektor och spelare
        list_templates,  # aldrig paketet, se test_templates.py
        get_scenario,  # filtreras efter roll, se test_permissions.py
        get_report,
        get_revision,
        get_me,
        get_first_game_guide,  # agy
        get_player_sheet,  # agy
    }
    player_endpoints = {
        create_action,
        update_action,
        create_counter,
        delete_counter,
        get_reflections,
        save_reflection,
    }
    unlocked = {}
    for router in ROUTERS:
        for route in router.routes:
            if isinstance(route, APIRoute):
                checks = [part.call for part in route.dependant.dependencies]
                if roles.require_gm not in checks:
                    unlocked[route.endpoint] = bool(
                        {roles.require_participant, roles.require_player} & set(checks)
                    )
    assert unlocked.keys() == open_endpoints | player_endpoints
    assert {endpoint for endpoint, checked in unlocked.items() if checked} == player_endpoints


def test_player_codes_never_leak() -> None:
    answers = [
        get_scenario(1, GM_ROLE).model_dump_json(),
        get_scenario(1, PUBLIC).model_dump_json(),
        get_report(1, GM_ROLE).model_dump_json(),
        *(scenario.model_dump_json() for scenario in list_scenarios()),
    ]
    assert not any(code in answer for code in player_codes() for answer in answers)


def test_new_actors_get_their_own_code_and_reset_keeps_it() -> None:
    before = player_codes()
    reset(1)
    assert player_codes() == before
    own = create_scenario(ScenarioCreate(title="Eget")).id
    create_actor(own, ActorCreate(name="A", color="#ffffff"))
    codes = player_codes()
    assert len(set(codes)) == 5
    assert all(len(code) == 16 for code in codes)
    with pytest.raises(sqlite3.IntegrityError), db.open_db() as connection:
        connection.execute("UPDATE actors SET access_code = ? WHERE id = 2", (codes[0],))


def test_older_database_gets_codes() -> None:
    with db.open_db() as connection:
        connection.execute("DROP INDEX unique_access_code")
        connection.execute("ALTER TABLE actors DROP COLUMN access_code")
    db.init_db()
    codes = player_codes()
    assert len(set(codes)) == 4 and all(codes)
    db.init_db()
    assert player_codes() == codes  # koderna byts inte vid nästa start


def test_random_code_is_printed_when_none_is_set(monkeypatch: pytest.MonkeyPatch) -> None:
    assert GM not in roles.describe_gm_code()  # en egen kod skrivs aldrig ut
    monkeypatch.setattr(roles, "read_setting", lambda name: "")
    assert roles.RANDOM_GM_CODE in roles.describe_gm_code()
    assert find_role(roles.RANDOM_GM_CODE) == Role("gm")


def test_setting_is_read_from_the_file(tmp_path: Path) -> None:
    path = tmp_path / ".env"
    path.write_text("ANTHROPIC_API_KEY=x\nGM_CODE = 'storm'\n", encoding="utf-8")
    assert read_setting("GM_CODE", path) == "storm"


def test_local_addresses_are_usable() -> None:
    addresses = roles.local_addresses()
    assert len(set(addresses)) == len(addresses)
    assert not any(ip.startswith(("127.", "169.254.")) for ip in addresses)

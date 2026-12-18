"""Tester för rollerna: rätt roll för varje kod, och att bara spelledaren kommer åt sitt."""

import asyncio
import json
import sqlite3
from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.routing import APIRoute

import db
import main
import roles
from roles import Role, get_role
from settings import read_setting

GM = "spelledarens-kod"


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Egen databas och egen kod, så att varken spelet eller .env används."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    db.init_db()
    db.seed_db()


def player_codes() -> list[str]:
    with db.open_db() as connection:
        rows = connection.execute("SELECT access_code FROM actors ORDER BY id").fetchall()
    return [row["access_code"] for row in rows]


def request(method: str, path: str, code: str | None = None) -> tuple[int, dict | list]:
    """Skickar ett riktigt anrop genom appen, så att även reglerna vid adresserna testas."""
    path, _, query = path.partition("?")
    headers = [(b"content-type", b"application/json")]
    if code is not None:
        headers.append((b"x-access-code", code.encode()))
    scope = {
        "type": "http",
        "method": method,
        "path": path,
        "query_string": query.encode(),
        "headers": headers,
    }
    sent: list[dict] = []

    async def receive() -> dict:
        return {"type": "http.request", "body": b"{}"}

    async def send(message: dict) -> None:
        sent.append(message)

    asyncio.run(main.app(scope, receive, send))
    body = b"".join(message.get("body", b"") for message in sent)
    return sent[0]["status"], json.loads(body)


def test_role_follows_the_code() -> None:
    assert get_role(GM) == Role("gm")
    assert get_role(None) == get_role("") == Role("public")
    assert get_role(player_codes()[1]) == Role("player", actor_id=2, scenario_id=1)


@pytest.mark.parametrize("code", ["fel", GM + "x", "åäö"])
def test_wrong_code_gives_401(code: str) -> None:
    with pytest.raises(HTTPException) as error:
        get_role(code)
    assert error.value.status_code == 401


def test_me() -> None:
    assert request("GET", "/api/me", GM)[1]["role"] == "gm"
    assert request("GET", "/api/me")[1] == {"role": "public", "actor": None, "scenario": None}
    status, me = request("GET", "/api/me", player_codes()[1])
    assert (status, me["role"]) == (200, "player")
    assert me["actor"] == {"id": 2, "name": "Kraftbolaget", "color": "#eab308"}
    assert me["scenario"] == {"id": 1, "title": db.SEED_SCENARIO["title"]}
    assert request("GET", "/api/me", "fel") == (401, {"detail": "Fel kod"})


def test_invites_and_network_are_only_for_the_gm(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(main, "local_addresses", lambda: ["192.168.1.20"])
    for path in ("/api/scenarios/1/invites", "/api/network"):
        assert request("GET", path)[0] == 403
        assert request("GET", path, player_codes()[0])[0] == 403
        assert request("GET", path, "fel")[0] == 401
    _, invites = request("GET", "/api/scenarios/1/invites", GM)
    assert [invite["path"] for invite in invites] == [f"/#/spela/{c}" for c in player_codes()]
    assert (invites[1]["name"], invites[1]["color"]) == ("Kraftbolaget", "#eab308")
    assert request("GET", "/api/network", GM) == (200, {"addresses": ["192.168.1.20"]})
    assert request("GET", "/api/scenarios/99/invites", GM)[0] == 404


def test_only_the_shared_view_is_open() -> None:
    full, shared = "/api/scenarios/1", "/api/scenarios/1?view=projector"
    for code in (None, player_codes()[0]):
        assert request("GET", full, code)[0] == 403
        assert request("GET", shared, code)[0] == 200
        assert request("GET", "/api/scenarios/1/report", code)[0] == 403
        assert request("POST", "/api/scenarios/1/reset", code)[0] == 403
    assert request("GET", full, GM)[0] == 200
    assert request("POST", "/api/scenarios/1/reset", GM)[0] == 200


def test_every_endpoint_is_locked_or_open_on_purpose() -> None:
    """En ny adress måste få dependencies=GM_ONLY eller läggas till här."""
    open_endpoints = {
        main.get_health,
        main.list_scenarios,
        main.get_scenario,  # låst utom view=projector, se testet ovan
        main.get_revision,
        main.get_me,
    }
    unlocked = {
        route.endpoint
        for route in main.app.routes
        if isinstance(route, APIRoute)
        and roles.require_gm not in [part.call for part in route.dependant.dependencies]
    }
    assert unlocked == open_endpoints


def test_player_codes_never_leak() -> None:
    answers = [
        main.get_scenario(1).model_dump_json(),
        main.get_scenario(1, view="projector").model_dump_json(),
        main.get_report(1).model_dump_json(),
        *(scenario.model_dump_json() for scenario in main.list_scenarios()),
    ]
    assert not any(code in answer for code in player_codes() for answer in answers)


def test_new_actors_get_their_own_code_and_reset_keeps_it() -> None:
    before = player_codes()
    main.reset(1)
    assert player_codes() == before
    own = main.create_scenario(main.ScenarioCreate(title="Eget")).id
    main.create_actor(own, main.ActorCreate(name="A", color="#ffffff"))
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
    assert get_role(roles.RANDOM_GM_CODE) == Role("gm")


def test_setting_is_read_from_the_file(tmp_path: Path) -> None:
    path = tmp_path / ".env"
    path.write_text("ANTHROPIC_API_KEY=x\nGM_CODE = 'storm'\n", encoding="utf-8")
    assert read_setting("GM_CODE", path) == "storm"


def test_local_addresses_are_usable() -> None:
    addresses = roles.local_addresses()
    assert len(set(addresses)) == len(addresses)
    assert not any(ip.startswith(("127.", "169.254.")) for ip in addresses)

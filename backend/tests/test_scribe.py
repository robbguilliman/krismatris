# agy
"""Tester för Master/Servant-spelledare: sekreterarrollen (scribe)."""

from pathlib import Path

import pytest

import db
import roles
from api_client import player_codes, request
from vastero import TITLE, start_vastero

GM = "spelledarens-kod"


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    db.init_db()
    start_vastero()


def scribe_code(scenario_id: int = 1) -> str:
    status, answer = request("GET", f"/api/scenarios/{scenario_id}/scribe-invite", GM)
    assert status == 200
    assert answer["path"].startswith("/#/sekreterare/")
    return answer["path"].removeprefix("/#/sekreterare/")


def test_scribe_invite_and_me() -> None:
    code = scribe_code(1)
    # Bara spelledaren får hämta sekreterarlänken.
    assert request("GET", "/api/scenarios/1/scribe-invite")[0] == 403
    assert request("GET", "/api/scenarios/1/scribe-invite", player_codes()[0])[0] == 403
    assert request("GET", "/api/scenarios/1/scribe-invite", code)[0] == 403

    status, me = request("GET", "/api/me", code)
    assert status == 200
    assert me == {
        "role": "scribe",
        "actor": None,
        "scenario": {"id": 1, "title": f"{TITLE}, omgång 1"},
    }
    # Nollställning behåller sekreterarkoden.
    assert request("POST", "/api/scenarios/1/reset", GM)[0] == 200
    assert scribe_code(1) == code


def test_scribe_has_full_read_visibility_for_own_scenario_only() -> None:
    code = scribe_code(1)
    _, second = request("POST", "/api/scenarios", GM, {"title": "Annat spel"})
    other_id = second["id"]

    # Ser dolda mål, dolda markörer, anteckningar, insikter och oavslöjade handlingar i omgång 1.
    assert request("POST", "/api/scenarios/1/notes", GM, {"text": "Delad notering"})[0] == 201
    assert request("POST", "/api/scenarios/1/insights", GM, {"kind": "risk", "text": "Sårbarhet"})[0] == 201
    assert request("POST", "/api/scenarios/1/actions", GM, {"actor_id": 1, "description": "Hemlig plan"})[0] == 201

    status, detail = request("GET", "/api/scenarios/1", code)
    assert status == 200
    assert all(actor["secret_goal"] for actor in detail["actors"])
    assert any(not token["confirmed"] for token in detail["tokens"])
    assert detail["notes"][0]["text"] == "Delad notering"
    assert detail["insights"][0]["text"] == "Sårbarhet"
    assert detail["actions"][0]["description"] == "Hemlig plan"

    # Kan inte läsa eller skriva i en annan omgång.
    assert request("GET", f"/api/scenarios/{other_id}", code)[0] == 403
    assert request("GET", f"/api/scenarios/{other_id}/report", code)[0] == 403
    assert request("POST", f"/api/scenarios/{other_id}/notes", code, {"text": "Nej"})[0] == 403


def test_scribe_can_document_and_update_map_in_own_scenario() -> None:
    code = scribe_code(1)

    # Skapa handlingar åt aktörer (t.ex. lag utan mobil)
    for actor_id in (1, 2, 3, 4):
        status, _ = request(
            "POST",
            "/api/scenarios/1/actions",
            code,
            {"actor_id": actor_id, "description": f"Handling {actor_id}"},
        )
        assert status == 201

    # Master avslöjar draget -> sekreteraren skriver muntliga motargument
    assert request("POST", "/api/scenarios/1/reveal-actions", GM)[0] == 200
    status, updated = request(
        "PUT", "/api/actions/1", code, {"counter_arguments": "Stormen hindrar"}
    )
    assert (status, updated["counter_arguments"]) == (200, "Stormen hindrar")

    # Markörer är låsta innan något avgjorts: sekreteraren får 400 (aldrig 409/force)
    assert request("PATCH", "/api/tokens/1", code, {"x": 50, "y": 20})[0] == 400
    assert (
        request(
            "PATCH",
            "/api/tokens/1",
            code,
            {"x": 50, "y": 20, "force": True, "reason": "Försök"},
        )[0]
        == 403
    )

    # Master avgör handling 1 -> sekreteraren skriver berättelse, flyttar/bekräftar markör och ritar
    assert request("POST", "/api/actions/1/adjudicate", GM, {"own_roll": 10})[0] == 200
    status, narrated = request("PUT", "/api/actions/1", code, {"narrative": "Strömmen kom tillbaka."})
    assert (status, narrated["narrative"]) == (200, "Strömmen kom tillbaka.")
    assert request("PATCH", "/api/tokens/1", code, {"x": 50, "y": 20, "action_id": 1})[0] == 200
    assert request("POST", "/api/tokens/5/confirm", code)[0] == 200
    assert request("POST", "/api/tokens/5/hide", code)[0] == 200
    status, ann = request(
        "POST",
        "/api/scenarios/1/annotations",
        code,
        {"kind": "arrow", "x1": 10, "y1": 20, "x2": 50, "y2": 60, "color": "#ef4444"},
    )
    assert status == 201
    assert request("DELETE", f"/api/annotations/{ann['id']}", code)[0] == 200

    # Fakta, indikatorer, insikter, anteckningar
    status, fact = request("POST", "/api/scenarios/1/facts", code, {"text": "Bron är fri"})
    assert status == 201
    assert request("POST", f"/api/facts/{fact['id']}/revoke", code)[0] == 200
    assert request("POST", f"/api/facts/{fact['id']}/restore", code)[0] == 200
    assert request("DELETE", f"/api/facts/{fact['id']}", code)[0] == 200

    status, chg = request(
        "POST", "/api/indicators/1/changes", code, {"delta": 1, "reason": "Snabb insats"}
    )
    assert status == 201
    assert request("DELETE", f"/api/indicator-changes/{chg['id']}", code)[0] == 200

    status, ins = request(
        "POST", "/api/scenarios/1/insights", code, {"kind": "insikt", "text": "Bra samverkan"}
    )
    assert status == 201
    assert request("PATCH", f"/api/insights/{ins['id']}", code, {"kind": "risk", "text": "Uppdaterad"})[0] == 200
    assert request("DELETE", f"/api/insights/{ins['id']}", code)[0] == 200

    status, note = request("POST", "/api/scenarios/1/notes", code, {"text": "Kom ihåg bron"})
    assert status == 201
    assert request("PATCH", f"/api/notes/{note['id']}", code, {"text": "Ändrad"})[0] == 200
    assert request("DELETE", f"/api/notes/{note['id']}", code)[0] == 200

    # Efterhandsanalys: slutsatser och åtgärder
    assert request("PATCH", "/api/scenarios/1", code, {"conclusions": "Gruppens slutsats"})[0] == 200
    status, item = request(
        "POST",
        "/api/scenarios/1/action-items",
        code,
        {"text": "Öva reservkraft", "owner_role": "Teknisk chef"},
    )
    assert status == 201
    assert (
        request(
            "PATCH",
            f"/api/action-items/{item['id']}",
            code,
            {"text": "Öva reservkraft kvartalsvis", "owner_role": "Teknisk chef"},
        )[0]
        == 200
    )
    assert request("DELETE", f"/api/action-items/{item['id']}", code)[0] == 200


def test_scribe_cannot_use_master_controls() -> None:
    code = scribe_code(1)
    for actor_id in (1, 2, 3, 4):
        request("POST", "/api/scenarios/1/actions", GM, {"actor_id": actor_id, "description": "X"})

    # Alla flödes-, avgörande-, ingrepps-, AI- och admin-endpoints nekas med 403.
    forbidden = [
        ("POST", "/api/scenarios/1/reveal-actions", {}),
        ("POST", "/api/scenarios/1/draw-card", {}),
        ("POST", "/api/actions/1/assessment", {"strong_pro": 1}),
        ("POST", "/api/actions/1/adjudicate", {}),
        ("POST", "/api/scenarios/1/next-turn", {}),
        ("POST", "/api/scenarios/1/reveal-goals", {}),
        ("POST", "/api/scenarios/1/reset", {}),
        ("PATCH", "/api/scenarios/1", {"status": "finished"}),
        ("PATCH", "/api/scenarios/1", {"timer_action": "start", "timer_seconds": 300}),
        ("PATCH", "/api/scenarios/1", {"conclusions": "Ok", "status": "finished"}),
        ("DELETE", "/api/scenarios/1", {}),
        ("POST", "/api/scenarios/1/events", {"text": "Händelse", "reason": "Skäl"}),
        ("POST", "/api/scenarios/1/tokens", {"label": "Ny", "x": 10, "y": 10, "reason": "Skäl"}),
        ("POST", "/api/scenarios/1/cards", {"title": "Kort", "text": "Text"}),
        ("POST", "/api/actions/1/advice", {}),
        ("GET", "/api/scenarios/1/invites", None),
        ("GET", "/api/scenarios/1/deck", None),
        ("GET", "/api/settings/ai", None),
    ]
    for method, path, body in forbidden:
        status, _ = request(method, path, code, body)
        assert status == 403, (method, path, status)

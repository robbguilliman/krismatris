# agy
"""Tester för scenariotid (tidsram + tidsetiketter per drag) och mjuk beslutstimer."""

from pathlib import Path

import pytest

import db
import roles
from api_client import player_codes, request
from package_text import parse_text, write_text
from vastero import start_vastero

GM = "spelledarens-kod"


@pytest.fixture(autouse=True)
def game(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    db.init_db()
    start_vastero()


def gm(method: str, path: str, body: dict | None = None) -> dict | list:
    status, answer = request(method, path, GM, body)
    assert status in (200, 201), (path, answer)
    return answer


def test_time_scale_roundtrips_through_create_export_text_and_deck() -> None:
    body = {
        "title": "Energi i kris",
        "background": "Köldknäpp över regionen.",
        "question": "Hur klaras elnätet?",
        "time_scale": "Varje drag motsvarar 6 timmar. Drag 1: fredag kväll.",
        "actors": [
            {"name": "Kommunen", "color": "#3b82f6"},
            {"name": "Nätbolaget", "color": "#eab308"},
        ],
    }
    created = gm("POST", "/api/scenarios", body)
    sid = created["id"]
    assert created["time_scale"] == body["time_scale"]

    pkg = gm("GET", f"/api/scenarios/{sid}/package")
    assert pkg["time_scale"] == body["time_scale"]

    as_text = write_text(pkg)
    assert "TIDSRAM\nVarje drag motsvarar 6 timmar." in as_text
    assert parse_text(as_text)["time_scale"] == body["time_scale"]

    deck = gm("GET", f"/api/scenarios/{sid}/deck")
    scenario_slide = next(s for s in deck["slides"] if s["kind"] == "scenario")
    assert body["time_scale"] in str(scenario_slide["blocks"])


def test_turn_labels_save_advance_appear_in_deck_and_clear_on_reset() -> None:
    game_path = "/api/scenarios/1"
    # Sätt tidsetikett på drag 1 och kontrollera att projektorn ser den
    updated = gm("PATCH", game_path, {"turn_label": "Dag 1, kl. 18–22"})
    assert updated["turn_labels"] == {"1": "Dag 1, kl. 18–22"}
    public = request("GET", game_path)[1]
    assert public["turn_labels"] == {"1": "Dag 1, kl. 18–22"}

    # Lägg handlingar och avgör drag 1 så det syns i deck
    for actor_id in (1, 2, 3, 4):
        gm(
            "POST",
            f"{game_path}/actions",
            {"actor_id": actor_id, "description": f"Plan {actor_id}", "pro_arguments": "Skäl"},
        )
    gm("POST", f"{game_path}/reveal-actions")
    for action in gm("GET", game_path)["actions"]:
        gm("POST", f"/api/actions/{action['id']}/adjudicate", {"own_roll": 8})

    # Gå till drag 2 med ny tidsetikett
    nxt = gm("POST", f"{game_path}/next-turn", {"turn_label": "Dag 2, morgon"})
    assert nxt["current_turn"] == 2
    assert nxt["turn_labels"] == {"1": "Dag 1, kl. 18–22", "2": "Dag 2, morgon"}

    # Kontrollera att bildtiteln i deck innehåller etiketten
    deck = gm("GET", f"{game_path}/deck")
    turn1_slide = next(s for s in deck["slides"] if s["kind"] == "turn")
    assert turn1_slide["title"] == "Drag 1 · Dag 1, kl. 18–22"

    # Rensa drag 2:s etikett med tom sträng
    cleared = gm("PATCH", game_path, {"turn_label": ""})
    assert cleared["turn_labels"] == {"1": "Dag 1, kl. 18–22"}

    # Nollställning tömmer turn_labels men behåller time_scale
    gm("PATCH", game_path, {"time_scale": "6 timmar per drag"})
    after_reset = gm("POST", f"{game_path}/reset")
    assert after_reset["turn_labels"] == {}
    assert after_reset["time_scale"] == "6 timmar per drag"


def test_soft_timer_lifecycle_permissions_and_auto_clear() -> None:
    game_path = "/api/scenarios/1"
    # Spelare och publik får inte styra timern
    assert request("PATCH", game_path, player_codes()[0], {"timer_action": "start", "timer_seconds": 60})[0] == 403
    assert request("PATCH", game_path, None, {"timer_action": "start", "timer_seconds": 60})[0] == 403
    # Start utan sekunder nekas
    assert request("PATCH", game_path, GM, {"timer_action": "start"})[0] == 422

    started = gm("PATCH", game_path, {"timer_action": "start", "timer_seconds": 300})
    assert started["timer_ends_at"] is not None
    assert started["timer_paused_left"] is None

    paused = gm("PATCH", game_path, {"timer_action": "pause"})
    assert paused["timer_ends_at"] is None
    assert paused["timer_paused_left"] is not None
    assert 290 <= paused["timer_paused_left"] <= 300

    resumed = gm("PATCH", game_path, {"timer_action": "resume"})
    assert resumed["timer_ends_at"] is not None
    assert resumed["timer_paused_left"] is None

    # Nästa drag nollställer timern automatiskt
    nxt = gm("POST", f"{game_path}/next-turn", {"force": True, "reason": "Går vidare till drag 2"})
    assert nxt["timer_ends_at"] is None
    assert nxt["timer_paused_left"] is None

    # Start och manuell nollställning
    gm("PATCH", game_path, {"timer_action": "start", "timer_seconds": 180})
    cleared = gm("PATCH", game_path, {"timer_action": "clear"})
    assert cleared["timer_ends_at"] is None
    assert cleared["timer_paused_left"] is None

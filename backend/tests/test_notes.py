"""Tester för spelledarens anteckningar. Anropen går genom hela appen."""

from pathlib import Path

import pytest

import db
import roles
from api_client import player_codes, request
from vastero import start_vastero

GM = "spelledarens-kod"
GAME = "/api/scenarios/1"


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    db.init_db()
    start_vastero()


def gm(method: str, path: str, body: dict | None = None) -> dict:
    status, answer = request(method, path, GM, body)
    assert status in (200, 201), (path, answer)
    return answer


def write(text: str) -> dict:
    return gm("POST", GAME + "/notes", {"text": text})


def notes() -> list[tuple[int | None, str]]:
    return [(note["turn"], note["text"]) for note in gm("GET", GAME)["notes"]]


def test_notes_are_saved_one_by_one() -> None:
    write("  Första\nrad två ")
    write("Andra")
    assert notes() == [(1, "Första\nrad två"), (1, "Andra")]


def test_change_and_delete_touch_only_one_note() -> None:
    first, second = write("Första"), write("Andra")
    changed = gm("PATCH", f"/api/notes/{first['id']}", {"text": "Första, med tillägg"})
    assert changed == {**first, "text": "Första, med tillägg"}
    assert gm("DELETE", f"/api/notes/{second['id']}") == second
    assert notes() == [(1, "Första, med tillägg")]


def test_wrong_notes_are_refused() -> None:
    assert request("POST", GAME + "/notes", GM, {"text": "  "})[0] == 422
    assert request("POST", "/api/scenarios/99/notes", GM, {"text": "X"})[0] == 404
    assert request("PATCH", "/api/notes/99", GM, {"text": "X"})[0] == 404
    assert request("DELETE", "/api/notes/99", GM)[0] == 404


def test_only_the_gm_gets_the_notes() -> None:
    write("Hemligt")
    for code in (None, player_codes()[0]):
        assert request("GET", GAME, code)[1]["notes"] == []


def test_reset_keeps_the_notes_without_their_turn() -> None:
    write("Kvar")
    gm("POST", GAME + "/reset")
    assert notes() == [(None, "Kvar")]
    write("Ny")
    assert notes() == [(None, "Kvar"), (1, "Ny")]


def test_a_removed_run_takes_its_notes_along() -> None:
    write("Bort")
    gm("DELETE", GAME)
    with db.open_db() as connection:
        assert connection.execute("SELECT COUNT(*) FROM gm_notes").fetchone()[0] == 0


def test_the_old_text_becomes_one_note() -> None:
    with db.open_db() as connection:
        connection.execute("DROP TABLE gm_notes")
        connection.execute("UPDATE scenarios SET gm_notes = ' Rad ett\n\nRad två ' WHERE id = 1")
    db.init_db()
    db.init_db()  # en andra start ger inte en kopia
    assert notes() == [(None, "Rad ett\n\nRad två")]


def test_change_an_insight() -> None:
    old = gm("POST", GAME + "/insights", {"kind": "insikt", "text": "Kort"})
    path = f"/api/insights/{old['id']}"
    new = {"kind": "risk", "text": "Längre"}
    assert gm("PATCH", path, new) == {**old, **new}
    assert gm("GET", GAME)["insights"] == [{**old, **new}]
    assert request("PATCH", path, GM, {"kind": "risk", "text": "x" * 201})[0] == 422

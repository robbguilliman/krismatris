"""Tester för säkerhetskopiering och återställning av en hel spelad omgång."""

import base64
import io
import json
from pathlib import Path

import pytest
from PIL import Image

import db
import roles
from api_client import player_codes, raw_request, request, view_codes
from vastero import start_vastero

GM = "spelledarens-kod"


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    db.init_db()
    start_vastero()


def gm(method: str, path: str, body: dict | bytes | None = None) -> dict | list:
    status, answer = request(method, path, GM, body)
    assert status in (200, 201), (method, path, status, answer)
    return answer


def _tiny_png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), (20, 60, 120)).save(buf, format="PNG")
    return buf.getvalue()


def test_full_run_backup_and_restore_roundtrip_without_codes() -> None:
    """En rikt spelad omgång återställs komplett med ommappade ID:n och helt nya åtkomstkoder."""
    # Ladda upp en egen kartbild och koppla till scenariot.
    img = gm("POST", "/api/map-images", _tiny_png())
    gm("PATCH", "/api/scenarios/1", {"map_image_id": img["id"], "map_overlay": "none"})
    gm("POST", "/api/scenarios/1/draw-card")
    gm("POST", "/api/scenarios/1/notes", {"text": "Hemlig anteckning"})
    ins = gm("POST", "/api/scenarios/1/insights", {"kind": "risk", "text": "Viktig insikt"})
    gm(
        "POST",
        "/api/scenarios/1/annotations",
        {"kind": "arrow", "x1": 10, "y1": 20, "x2": 50, "y2": 60, "color": "#ef4444", "label": "Pil"},
    )
    # Improviserad aktör styrd av spelledaren.
    gm(
        "POST",
        "/api/scenarios/1/actors",
        {"name": "Kustbevakningen", "color": "#22c55e", "force": True, "reason": "Nytt läge"},
    )
    # Alla 5 aktörer lägger handling (1 och 2 samordnar).
    gm(
        "POST",
        "/api/scenarios/1/actions",
        {
            "actor_id": 1,
            "description": "Plan 1",
            "supporting_fact_ids": [1],
            "chosen_capability_ids": [1],
            "coordinated_with_actor_id": 2,
        },
    )
    gm(
        "POST",
        "/api/scenarios/1/actions",
        {"actor_id": 2, "description": "Plan 2", "coordinated_with_actor_id": 1},
    )
    for actor_id in (3, 4, 5):
        gm("POST", "/api/scenarios/1/actions", {"actor_id": actor_id, "description": f"Plan {actor_id}"})
    gm("POST", "/api/scenarios/1/reveal-actions")
    assert request("POST", "/api/actions/2/counters", player_codes()[0], {"text": "Motargument"})[0] == 201
    gm("POST", "/api/actions/1/adjudicate", {"strong_pro": 1, "capability_ids": [1], "coordination_bonus": True, "own_roll": 8})
    gm("PUT", "/api/actions/1", {"narrative": "Det gick vägen."})
    gm("POST", "/api/scenarios/1/facts", {"text": "Nytt faktum", "source_action_id": 1})
    gm("POST", "/api/indicators/1/changes", {"delta": 1, "reason": "Bra steg", "action_id": 1})
    gm("PATCH", "/api/scenarios/1", {"status": "finished", "conclusions": "Slutsats A"})
    assert (
        request(
            "PUT",
            "/api/scenarios/1/reflections/1",
            player_codes()[0],
            {"intent": "Hålla ihop", "beliefs": [{"actor_id": 2, "text": "Trodde de dröjde"}]},
        )[0]
        == 200
    )
    gm("POST", "/api/scenarios/1/reveal-goals")
    gm(
        "POST",
        "/api/scenarios/1/action-items",
        {"text": "Uppdatera plan", "owner_role": "Beredskapschef", "priority": "hög", "insight_id": ins["id"]},
    )

    orig_player = player_codes()
    orig_view = view_codes()
    with db.open_db() as connection:
        orig_scribe = connection.execute("SELECT scribe_code FROM scenarios WHERE id = 1").fetchone()["scribe_code"]

    backup = gm("GET", "/api/scenarios/1/backup")
    backup_bytes = json.dumps(backup, ensure_ascii=False).encode("utf-8")
    backup_text = backup_bytes.decode("utf-8")

    # Inga hemliga åtkomstkoder får någonsin finnas i säkerhetskopian.
    for secret in (*[c for c in orig_player if c], *[c for c in orig_view if c], orig_scribe):
        assert secret not in backup_text

    # Återställ som en ny omgång och radera sedan originalet för att verifiera full självständighet.
    restored = gm("POST", "/api/scenarios/restore", backup_bytes)
    new_id = restored["id"]
    assert new_id != 1
    assert restored["status"] == "finished"
    assert restored["conclusions"] == "Slutsats A"
    assert restored["goals_revealed"] is True

    gm("DELETE", "/api/scenarios/1")

    detail = gm("GET", f"/api/scenarios/{new_id}")
    report = gm("GET", f"/api/scenarios/{new_id}/report")
    assert len(detail["actors"]) == 5
    assert detail["actors"][4]["gm_controlled"] is True
    assert len(detail["actions"]) == 5
    assert detail["actions"][0]["narrative"] == "Det gick vägen."
    assert detail["actions"][0]["coordination_modifier"] == 1
    assert detail["actions"][1]["player_counters"][0]["text"] == "Motargument"
    assert detail["notes"][0]["text"] == "Hemlig anteckning"
    assert detail["insights"][0]["text"] == "Viktig insikt"
    assert detail["annotations"][0]["label"] == "Pil"
    assert report["reflections"][0]["intent"] == "Hålla ihop"
    assert report["reflections"][0]["beliefs"][0]["actor_id"] == detail["actors"][1]["id"]
    assert report["action_items"][0]["text"] == "Uppdatera plan"
    assert report["action_items"][0]["insight_id"] == detail["insights"][0]["id"]
    # Kartbilden lever kvar trots att originalomgången raderades.
    assert detail["map_image_id"] is not None
    img_status, img_bytes = raw_request("GET", f"/api/map-images/{detail['map_image_id']}")
    assert img_status == 200 and img_bytes.startswith(b"\x89PNG")

    # Den återställda omgången har helt nya unika koder (och None för gm_controlled).
    new_invites = gm("GET", f"/api/scenarios/{new_id}/invites")
    assert len(new_invites) == 4
    new_player = [inv["path"].removeprefix("/#/spela/") for inv in new_invites]
    new_view = [inv["view_path"].removeprefix("/#/lag/") for inv in new_invites]
    assert set(new_player).isdisjoint(orig_player)
    assert set(new_view).isdisjoint(orig_view)


def test_backup_endpoints_are_gm_only() -> None:
    p_code = player_codes()[0]
    v_code = view_codes()[0]
    with db.open_db() as connection:
        s_code = connection.execute("SELECT scribe_code FROM scenarios WHERE id = 1").fetchone()["scribe_code"]
    for code in (None, p_code, v_code, s_code):
        assert request("GET", "/api/scenarios/1/backup", code)[0] == 403
        assert request("POST", "/api/scenarios/restore", code, {})[0] == 403
    assert request("GET", "/api/scenarios/1/backup", "fel")[0] == 401
    assert request("GET", "/api/scenarios/999/backup", GM)[0] == 404


@pytest.mark.parametrize(
    "payload",
    [
        b"",
        b"inte json",
        json.dumps(db.read_example()).encode("utf-8"),  # mallfil, inte säkerhetskopia
        json.dumps({"format": "krismatris-omgang", "version": 99, "scenario": {"title": "X"}}).encode(),
        json.dumps(
            {
                "format": "krismatris-omgang",
                "version": 1,
                "scenario": {"title": "Trasig bild"},
                "map_image": {"mime_type": "image/png", "data_base64": base64.b64encode(b"ej bild").decode()},
            }
        ).encode(),
        json.dumps(
            {
                "format": "krismatris-omgang",
                "version": 1,
                "scenario": {"title": "Trasig FK"},
                "actors": [],
                "actions": [{"id": 1, "actor_id": 999, "turn": 1, "description": "X"}],
            }
        ).encode(),
    ],
)
def test_invalid_backups_return_422_and_save_nothing(payload: bytes) -> None:
    before = len(gm("GET", "/api/scenarios"))
    status, body = request("POST", "/api/scenarios/restore", GM, payload)
    assert status == 422
    assert isinstance(body["detail"], str) and body["detail"]
    assert len(gm("GET", "/api/scenarios")) == before


def _restore_with_image(data: bytes) -> bytes:
    """Säkerhetskopierar omgång 1 med den här kartbilden, återställer och ger den sparade bilden."""
    with db.open_db() as connection:
        connection.execute(
            "INSERT INTO map_images (id, mime_type, data) VALUES ('test', 'image/png', ?)", (data,)
        )
    gm("PATCH", "/api/scenarios/1", {"map_image_id": "test", "map_overlay": "none"})
    backup = gm("GET", "/api/scenarios/1/backup")
    restored = gm("POST", "/api/scenarios/restore", json.dumps(backup).encode("utf-8"))
    image_id = gm("GET", f"/api/scenarios/{restored['id']}")["map_image_id"]
    status, stored = raw_request("GET", f"/api/map-images/{image_id}")
    assert status == 200
    return stored


def test_backup_with_large_image_restores_as_before() -> None:
    buffer = io.BytesIO()
    Image.new("L", (6100, 10)).save(buffer, format="PNG")
    assert _restore_with_image(buffer.getvalue()) == buffer.getvalue()


def test_restored_photo_loses_its_gps() -> None:
    exif = Image.Exif()
    exif[0x8825] = {1: "N", 2: (59.0, 20.0, 0.0)}
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8)).save(buffer, format="PNG", exif=exif)
    with Image.open(io.BytesIO(_restore_with_image(buffer.getvalue()))) as image:
        assert not image.getexif() and image.size == (8, 8)

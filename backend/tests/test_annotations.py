# agy
"""Tester för taktisk kartritning (pilar, spärrlinjer, områden och kryss)."""

from pathlib import Path

import pytest

import db
import roles
from api_client import player_codes, request
from models import MAX_ANNOTATIONS
from vastero import start_vastero

GM = "spelledarens-kod"


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    db.init_db()
    start_vastero()


def add_annotation(scenario_id: int = 1, **overrides: object) -> tuple[int, dict]:
    body = {
        "kind": "arrow",
        "x1": 20,
        "y1": 30,
        "x2": 70,
        "y2": 55,
        "color": "#ef4444",
        "label": "Framryckning",
        **overrides,
    }
    return request("POST", f"/api/scenarios/{scenario_id}/annotations", GM, body)


def test_create_list_delete_and_clear_annotations() -> None:
    _, before = request("GET", "/api/scenarios/1/revision")
    created_ids = []
    for kind, label in (
        ("arrow", "Evakuering"),
        ("line", "Bron avstängd"),
        ("circle", "Strömlöst"),
        ("cross", "Utslagen mast"),
    ):
        status, item = add_annotation(kind=kind, label=label)
        assert status == 201
        assert item["kind"] == kind
        assert item["label"] == label
        assert item["created_turn"] == 1
        created_ids.append(item["id"])

    _, after = request("GET", "/api/scenarios/1/revision")
    assert after["revision"] > before["revision"]

    # Synliga i spelledarvy, projektor (publik), spelarvy och efterhandsanalys (rapport)
    for code in (GM, None, player_codes()[0]):
        status, detail = request("GET", "/api/scenarios/1", code)
        assert status == 200
        assert [a["kind"] for a in detail["annotations"]] == ["arrow", "line", "circle", "cross"]

    status, report = request("GET", "/api/scenarios/1/report", GM)
    assert status == 200
    assert len(report["annotations"]) == 4

    # Ta bort en enskild ritning
    status, deleted = request("DELETE", f"/api/annotations/{created_ids[0]}", GM)
    assert status == 200
    assert deleted["id"] == created_ids[0]
    assert request("DELETE", f"/api/annotations/{created_ids[0]}", GM)[0] == 404

    _, detail = request("GET", "/api/scenarios/1", None)
    assert len(detail["annotations"]) == 3

    # Rensa alla ritningar
    status, remaining = request("DELETE", "/api/scenarios/1/annotations", GM)
    assert (status, remaining) == (200, [])
    assert request("GET", "/api/scenarios/1", None)[1]["annotations"] == []


def test_annotations_work_in_basic_mode_too() -> None:
    status, run = request("POST", "/api/templates/vastero/start", GM, {"mode": "grund"})
    assert status == 201
    sid = run["id"]
    status, item = add_annotation(scenario_id=sid, kind="cross", label="Avstängt")
    assert status == 201
    assert item["label"] == "Avstängt"
    assert len(request("GET", f"/api/scenarios/{sid}", None)[1]["annotations"]) == 1
    assert len(request("GET", f"/api/scenarios/{sid}/report", GM)[1]["annotations"]) == 1


def test_annotations_enforce_limit_and_require_map() -> None:
    for i in range(MAX_ANNOTATIONS):
        assert add_annotation(label=f"M{i}")[0] == 201
    status, err = add_annotation(label="För många")
    assert status == 400
    assert str(MAX_ANNOTATIONS) in err["detail"]

    # Scenario utan karta i appen nekar kartritning
    status, no_map = request("POST", "/api/templates/vastero/start", GM, {"with_map": False})
    assert status == 201
    status, err = add_annotation(scenario_id=no_map["id"])
    assert status == 400
    assert "utan karta" in err["detail"].lower()


def test_annotations_validation_and_reset() -> None:
    assert add_annotation(kind="freehand")[0] == 422
    assert add_annotation(x1=120)[0] == 422
    assert add_annotation(label="x" * 25)[0] == 422
    assert add_annotation(color="röd")[0] == 422

    assert add_annotation(label="Ska rensas")[0] == 201
    # Exporten tar aldrig med ritningar som gjorts i omgången
    _, package = request("GET", "/api/scenarios/1/package", GM)
    assert "annotations" not in package

    # Nollställning rensar ritningarna
    assert request("POST", "/api/scenarios/1/reset", GM)[0] == 200
    assert request("GET", "/api/scenarios/1", GM)[1]["annotations"] == []

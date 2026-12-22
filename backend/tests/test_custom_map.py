# agy
"""Tester för uppladdning och visning av egen kartbild (PNG, JPG, WebP) med valfritt rutnät."""

import io
from pathlib import Path

import pytest
from PIL import Image

import db
import roles
from api_client import player_codes, raw_request, request, send
from routers.map import MAX_MAP_IMAGE_BYTES
from vastero import start_vastero

GM = "spelledarens-kod"


def _sample_image(fmt: str) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (4, 4), (24, 60, 90)).save(buf, format=fmt)
    return buf.getvalue()


PNG_BYTES = _sample_image("PNG")
JPG_BYTES = _sample_image("JPEG")
WEBP_BYTES = _sample_image("WEBP")
CORRUPT_PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


@pytest.fixture(autouse=True)
def game(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    db.init_db()
    start_vastero()


def gm(method: str, path: str, body: dict | bytes | None = None) -> dict | list:
    status, answer = request(method, path, GM, body)
    assert status in (200, 201), (path, answer)
    return answer


@pytest.mark.parametrize(
    ("data", "mime"),
    [
        (PNG_BYTES, "image/png"),
        (JPG_BYTES, "image/jpeg"),
        (WEBP_BYTES, "image/webp"),
    ],
)
def test_upload_and_read_valid_map_images(data: bytes, mime: str) -> None:
    uploaded = gm("POST", "/api/map-images", data)
    assert uploaded["mime_type"] == mime
    assert uploaded["url"] == f"/api/map-images/{uploaded['id']}"

    # Öppen för alla roller (spelledare, spelare, projektor) med strikta säkerhetshuvuden.
    for code in (GM, player_codes()[0], None):
        status, body = raw_request("GET", uploaded["url"], code)
        assert (status, body) == (200, data)

    headers = {
        k.decode().lower(): v.decode() for k, v in send("GET", uploaded["url"], None, None, "127.0.0.1")[0]["headers"]
    }
    assert headers["content-type"] == mime
    assert headers["x-content-type-options"] == "nosniff"
    assert "default-src 'self'" in headers["content-security-policy"]


@pytest.mark.parametrize(
    ("bad_data", "snippet"),
    [
        (b"", "tom"),
        (b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>", "SVG"),
        (b"<html><body>hej</body></html>", "PNG"),
        (CORRUPT_PNG_BYTES, "läsa"),
        (PNG_BYTES + b"\x00" * MAX_MAP_IMAGE_BYTES, "5 MB"),
    ],
)
def test_invalid_or_oversized_map_images_are_rejected(bad_data: bytes, snippet: str) -> None:
    status, answer = request("POST", "/api/map-images", GM, bad_data)
    assert status == 400
    assert snippet in answer["detail"]


def test_only_gm_can_upload_map_images() -> None:
    assert request("POST", "/api/map-images", None, PNG_BYTES)[0] == 403
    assert request("POST", "/api/map-images", player_codes()[0], PNG_BYTES)[0] == 403
    assert request("POST", "/api/map-images", "fel", PNG_BYTES)[0] == 401
    assert raw_request("GET", "/api/map-images/finns-inte")[0] == 404


@pytest.mark.parametrize(
    ("overlay", "expected_zones"),
    [("blank", 48), ("hex", 48), ("none", 0)],
)
def test_create_scenario_with_custom_map_and_overlays(overlay: str, expected_zones: int) -> None:
    image_id = gm("POST", "/api/map-images", PNG_BYTES)["id"]
    body = {
        "title": f"Egen karta {overlay}",
        "map_image_id": image_id,
        "map_overlay": overlay,
        "actors": [
            {"name": "Kommunen", "color": "#3b82f6"},
            {"name": "Hamnen", "color": "#eab308"},
        ],
    }
    created = gm("POST", "/api/scenarios", body)
    detail = gm("GET", f"/api/scenarios/{created['id']}")
    assert detail["map_image_id"] == image_id
    assert detail["map_overlay"] == overlay
    assert detail["has_map"] is True
    assert len(detail["zones"]) == expected_zones
    assert len(detail["tokens"]) == 2


def test_unknown_map_image_is_rejected() -> None:
    body = {
        "title": "Trasig karta",
        "map_image_id": "saknas123",
        "map_overlay": "blank",
        "actors": [
            {"name": "A", "color": "#3b82f6"},
            {"name": "B", "color": "#eab308"},
        ],
    }
    assert request("POST", "/api/scenarios", GM, body)[0] == 400


def test_custom_map_template_cleanup_and_ongoing_switch() -> None:
    image_id = gm("POST", "/api/map-images", JPG_BYTES)["id"]
    # Spara som egen mall med egen kartbild
    pkg = {
        "title": "Hamnkris med egen bild",
        "map_template": "blank",
        "map_image_id": image_id,
        "map_overlay": "blank",
        "actors": [
            {"name": "Hamnen", "color": "#3b82f6"},
            {"name": "Tullen", "color": "#eab308"},
        ],
        "tokens": [{"label": "Hamnen", "actor": "Hamnen", "zone": "A1"}],
    }
    tpl = gm("POST", "/api/scenarios/import", pkg)
    assert tpl["map_image_id"] == image_id
    assert tpl["map_name"] == "egen karta"

    # Starta med karta -> behåller bilden; starta utan karta -> rensar bilden
    run_with = gm("POST", f"/api/templates/{tpl['key']}/start", {"with_map": True})
    assert run_with["map_image_id"] == image_id
    run_without = gm("POST", f"/api/templates/{tpl['key']}/start", {"with_map": False})
    assert run_without["map_image_id"] is None

    # Lägg till egen bild på en pågående omgång som saknade karta -> skapar markörer
    switched = gm(
        "PATCH",
        f"/api/scenarios/{run_without['id']}",
        {"map_image_id": image_id, "map_overlay": "none"},
    )
    assert switched["map_image_id"] == image_id
    assert gm("GET", f"/api/scenarios/{run_without['id']}")["has_map"] is True
    assert len(gm("GET", f"/api/scenarios/{run_without['id']}")["tokens"]) == 2

    # Ta bort båda omgångarna och mallen -> bilden städas bort
    gm("DELETE", f"/api/scenarios/{run_with['id']}")
    gm("DELETE", f"/api/scenarios/{run_without['id']}")
    assert raw_request("GET", f"/api/map-images/{image_id}")[0] == 200  # används av mallen än
    gm("DELETE", f"/api/templates/{tpl['key']}")
    assert raw_request("GET", f"/api/map-images/{image_id}")[0] == 404


def test_hide_token_requires_hidden_tokens_feature() -> None:
    run = gm("POST", "/api/templates/vastero/start", {"mode": "grund"})
    token_id = gm("GET", f"/api/scenarios/{run['id']}")["tokens"][0]["id"]
    status, _ = request("POST", f"/api/tokens/{token_id}/hide", GM)
    assert status == 409

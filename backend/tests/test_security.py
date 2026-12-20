"""Tester för spärren mot gissade koder, säkerhetshuvudena och AI-brytaren."""

import json
from pathlib import Path

import pytest

import ai_advisor
import ai_settings
import db
import roles
import security
from ai_advisor import AdvisorError, Question
from api_client import player_codes, request, send
from fake_ai import fake_claude
from settings import read_setting, write_setting
from vastero import start_vastero

GM = "spelledarens-kod"
KEY = "sk-ant-" + "a1B2_c3-" * 4
PHONE = "192.168.1.30"
OTHER_PHONE = "192.168.1.31"
GM_COMPUTER = "192.168.1.20"  # samma som server i api_client.py
SETTINGS = "/api/settings/ai"


@pytest.fixture(autouse=True)
def game(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    db.init_db()
    start_vastero()


def try_code(code: str, device: str = PHONE) -> int:
    return request("GET", "/api/me", code, device=device)[0]


# --- Spärren ---


def test_ten_wrong_codes_block_the_device() -> None:
    assert [try_code(f"fel-{n}") for n in range(10)] == [401] * 10
    assert try_code("fel-10") == 429
    assert try_code(GM) == 429  # annars kunde den som gissar fortsätta
    assert try_code(GM, OTHER_PHONE) == 200
    assert request("GET", "/api/me", device=PHONE)[0] == 200  # publiken behöver ingen kod


def test_a_code_that_has_worked_is_not_blocked() -> None:
    own, other = player_codes()[:2]
    assert try_code(own) == 200
    for n in range(10):
        try_code(f"fel-{n}")
    assert try_code(own) == 200
    assert try_code(other) == 429


def test_an_old_tab_does_not_block_anyone() -> None:
    assert {try_code("borttagen-omgång") for _ in range(50)} == {401}
    assert try_code(GM) == 200


@pytest.mark.parametrize("device", ["127.0.0.1", "::1", GM_COMPUTER])
def test_the_gm_computer_is_never_blocked(device: str) -> None:
    assert {try_code(f"fel-{n}", device) for n in range(20)} == {401}
    assert try_code(GM, device) == 200


def test_the_block_ends_after_ten_minutes() -> None:
    guard = security.CodeGuard()
    for n in range(10):
        guard.add_wrong(PHONE, str(n), now=n)
    assert guard.is_blocked(PHONE, GM, now=600)
    assert not guard.is_blocked(PHONE, GM, now=610)


def test_slow_mistakes_are_forgotten() -> None:
    guard = security.CodeGuard()
    for n in range(30):
        guard.add_wrong(PHONE, str(n), now=n * 100)
    assert not guard.is_blocked(PHONE, GM, now=3000)


def test_the_window_shows_attempts_but_never_codes(capsys: pytest.CaptureFixture[str]) -> None:
    for n in range(10):
        try_code(f"hemlig-{n}")
        try_code(f"hemlig-{n}")
    printed = capsys.readouterr().out
    assert printed.count(f"Fel kod från {PHONE} (1 av 10)") == 1
    assert f"Spärrad i tio minuter: {PHONE}" in printed
    assert "hemlig" not in printed


def test_a_short_code_gives_a_warning(monkeypatch: pytest.MonkeyPatch) -> None:
    assert "kort" not in roles.describe_gm_code()
    monkeypatch.setattr(roles, "read_setting", lambda name: "storm")
    assert "Koden är kort" in roles.describe_gm_code()
    assert "storm" not in roles.describe_gm_code()


# --- Huvudena ---


@pytest.mark.parametrize(
    ("path", "code", "status"),
    [
        ("/api/health", None, 200),
        ("/api/me", "fel", 401),
        ("/api/network", None, 403),
        ("/finns-inte", None, 404),
    ],
)
def test_every_answer_has_the_security_headers(path: str, code: str | None, status: int) -> None:
    start = send("GET", path, code, None, PHONE)[0]
    headers = {name.decode().lower(): value.decode() for name, value in start["headers"]}
    assert start["status"] == status
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["referrer-policy"] == "no-referrer"
    policy = headers["content-security-policy"]
    assert "default-src 'self'" in policy and "frame-ancestors 'none'" in policy
    assert "http" not in policy and "unsafe" not in policy
    if path.startswith("/api"):
        assert headers["cache-control"] == "no-store"


# --- AI i hela appen ---


@pytest.mark.parametrize(
    ("name", "value", "reason"),
    [
        ("KRISMATRIS_AI", "av", "AI:n är låst av den som sköter datorn"),
        ("AI_ENABLED", "av", "AI:n är avstängd i hela appen"),
        ("ANTHROPIC_API_KEY", "", "API-nyckel saknas"),
    ],
)
def test_ai_off_stops_the_calls(
    monkeypatch: pytest.MonkeyPatch, name: str, value: str, reason: str
) -> None:
    questions = fake_claude(monkeypatch)
    write_setting(name, value)
    _, action = request("POST", "/api/scenarios/1/actions", GM, {"actor_id": 1, "description": "X"})
    for path, body in (
        (f"/api/actions/{action['id']}/advice", {}),
        ("/api/ai/sketch", {"model": "sonnet", "theme": "Strejk i en hamn", "part": "scenario"}),
        ("/api/ai/map", {"model": "sonnet", "title": "Strejken"}),
    ):
        assert request("POST", path, GM, body) == (409, {"detail": reason}), path
    assert questions == []
    for path in ("/api/scenarios/1/ai", "/api/ai"):
        assert request("GET", path, GM)[1]["off_reason"] == reason


def test_every_paid_endpoint_checks_the_switch() -> None:
    """Varje anrop går genom ask_and_log, och före det ska AI:n kontrolleras."""
    source = (Path(__file__).parents[1] / "routers" / "ai.py").read_text(encoding="utf-8")
    paid = [part for part in source.split("\n@router.") if " = ask_and_log(" in part]
    assert len(paid) == 6
    for part in paid:
        before = part.split(" = ask_and_log(")[0]
        assert any(f"{check}(" in before for check in ("build_question", "require_ai", "require_ai_on"))


def test_the_last_check_is_before_the_call(monkeypatch: pytest.MonkeyPatch) -> None:
    write_setting("KRISMATRIS_AI", "av")
    monkeypatch.setattr(ai_advisor.anthropic, "Anthropic", lambda **settings: pytest.fail("anrop"))
    with pytest.raises(AdvisorError, match="låst"):
        ai_advisor.ask_advisor(Question("claude-sonnet-5-5", "uppdrag", "underlag"))


def test_the_lock_in_the_environment_wins(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("KRISMATRIS_AI", "AV")
    write_setting("KRISMATRIS_AI", "på")
    assert ai_settings.is_locked()
    for change in ({"enabled": True}, {"api_key": KEY}):
        assert request("PATCH", SETTINGS, GM, change)[0] == 409
    assert read_setting("ANTHROPIC_API_KEY") != KEY


def test_the_gm_switches_the_ai(own_settings: Path) -> None:
    assert request("GET", SETTINGS, GM)[1] == {
        "has_key": True,
        "enabled": True,
        "locked": False,
        "off_reason": None,
        "can_save_key": True,
    }
    assert request("PATCH", SETTINGS, GM, {"enabled": False})[1]["enabled"] is False
    assert request("PATCH", SETTINGS, GM, {"enabled": True})[1]["off_reason"] is None
    assert request("PATCH", SETTINGS, player_codes()[0], {"enabled": False})[0] == 403
    assert request("GET", SETTINGS)[0] == 403
    assert "pahittad-nyckel-for-tester" in own_settings.read_text(encoding="utf-8")


def test_the_key_is_saved_but_never_sent_back(capsys: pytest.CaptureFixture[str]) -> None:
    answers = [request("PATCH", SETTINGS, GM, {"api_key": f"  {KEY}\n"})]
    assert read_setting("ANTHROPIC_API_KEY") == KEY
    paths = (SETTINGS, "/api/ai", "/api/scenarios/1/ai", "/api/scenarios/1")
    answers += [request("GET", path, GM) for path in paths]
    assert all(status == 200 for status, _ in answers)
    assert KEY not in json.dumps(answers) and KEY not in capsys.readouterr().out
    assert request("PATCH", SETTINGS, GM, {"api_key": ""})[1]["off_reason"] == "API-nyckel saknas"
    assert read_setting("ANTHROPIC_API_KEY") == ""


@pytest.mark.parametrize("key", ["kort", f"{KEY}\nGM_CODE=stulen", f"{KEY} x", "å" * 30])
def test_a_strange_key_is_refused(own_settings: Path, key: str) -> None:
    before = own_settings.read_text(encoding="utf-8")
    status, answer = request("PATCH", SETTINGS, GM, {"api_key": key})
    assert status == 400 and key not in answer["detail"]
    assert own_settings.read_text(encoding="utf-8") == before


def test_the_key_is_only_saved_from_the_gm_computer() -> None:
    assert request("GET", SETTINGS, GM, device=PHONE)[1]["can_save_key"] is False
    assert request("PATCH", SETTINGS, GM, {"api_key": KEY}, device=PHONE)[0] == 409
    assert request("PATCH", SETTINGS, GM, {"enabled": False}, device=PHONE)[0] == 200
    assert request("PATCH", SETTINGS, GM, {"api_key": KEY}, device=GM_COMPUTER)[0] == 200
    assert read_setting("ANTHROPIC_API_KEY") == KEY


def test_a_setting_is_changed_on_its_own_line(own_settings: Path) -> None:
    own_settings.write_text("# A\nAI_ENABLED = av\n# B\nGM_CODE=storm\n", encoding="utf-8")
    write_setting("AI_ENABLED", "på")
    write_setting("NY", "1")
    lines = own_settings.read_text(encoding="utf-8").splitlines()
    assert lines == ["# A", "AI_ENABLED=på", "# B", "GM_CODE=storm", "NY=1"]
    assert [path.name for path in own_settings.parent.iterdir()] == [".env"]

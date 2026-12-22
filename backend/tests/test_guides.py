# agy
"""Tester för Ditt första spel (FORSTA-SPELET.md) och spelarbladet (SPELARBLAD.md)."""

import json
import re
import sys
from pathlib import Path

import pytest

import db
import roles
from api_client import player_codes, request
from routers.gm import reveal_goals
from vastero import start_vastero

ROOT = Path(__file__).resolve().parents[2]
FRONTEND_SRC = ROOT / "frontend" / "src"
sys.path.append(str(ROOT / "scripts"))
import bygg_release  # noqa: E402

GM = "spelledarens-kod"
SECRETS = [actor["secret_goal"] for actor in db.read_example()["actors"]]

# Fetstil i FORSTA-SPELET.md som inte är knappar i appen (rubriker, betoningar, installationsval).
NON_BUTTON_BOLD = {
    "Stormen över Västerö",
    "Add python.exe to PATH",
    "Ungefärlig tid:",
    "Vad du gör:",
    "Vad spelarna gör:",
    "Vad du kan säga:",
    "Vad överraskade er mest",
    "Var krockade våra bilder av läget",
    "Vad hade gjort störst skillnad",
    "roll eller funktion",
}

# Dynamiska knappar vars fasta prefix finns i frontend/src (t.ex. `Spela exemplet: ${title}`).
DYNAMIC_BUTTON_PREFIXES = {
    "Spela exemplet: Stormen över Västerö": "Spela exemplet:",
    "Starta drag 2": "Starta drag ",
    "Skriv in handling åt …": "Skriv in handling åt ",
}


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    db.init_db()
    start_vastero()


def test_first_game_guide_is_readable_without_html_comments() -> None:
    for code in (None, player_codes()[0], GM):
        status, body = request("GET", "/api/guides/first-game", code)
        assert status == 200
        assert "# Ditt första spel som spelledare" in body["markdown"]
        assert "<!--" not in body["markdown"]


def test_player_sheet_has_no_secret_goals_or_access_codes() -> None:
    codes = [*player_codes(), GM]
    for revealed in (False, True):
        if revealed:
            reveal_goals(1)
        for code in (None, player_codes()[0], GM):
            status, body = request("GET", "/api/scenarios/1/player-sheet", code)
            assert status == 200
            assert "Stormen över Västerö" in body["title"]
            assert body["question"]
            assert "# Spelarblad" in body["markdown"]
            assert "<!--" not in body["markdown"]
            dumped = json.dumps(body, ensure_ascii=False)
            assert not any(secret in dumped for secret in SECRETS)
            assert not any(secret_code in dumped for secret_code in codes)

    assert request("GET", "/api/scenarios/999/player-sheet")[0] == 404


def test_print_sheet_component_never_uses_secrets_and_game_hides_guide() -> None:
    print_sheet = (FRONTEND_SRC / "components" / "PrintSheet.jsx").read_text(encoding="utf-8")
    assert "secret_goal" not in print_sheet
    assert "access_code" not in print_sheet

    scenario_view = (FRONTEND_SRC / "pages" / "ScenarioView.jsx").read_text(encoding="utf-8")
    assert "FirstGame" not in scenario_view
    assert "FORSTA-SPELET" not in scenario_view


def test_every_button_named_in_first_game_guide_exists_in_frontend() -> None:
    """Varje knappnamn som nämns i FORSTA-SPELET.md måste finnas i frontend/src."""
    guide = (ROOT / "FORSTA-SPELET.md").read_text(encoding="utf-8")
    bold_terms = re.findall(r"\*\*([^*]+)\*\*", guide)
    buttons = [
        term
        for term in dict.fromkeys(bold_terms)
        if term not in NON_BUTTON_BOLD and not term.startswith("Fallgrop")
    ]
    assert len(buttons) >= 25  # skydd mot att testet råkar bli tomt

    frontend_text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (*FRONTEND_SRC.rglob("*.jsx"), *FRONTEND_SRC.rglob("*.js"))
    )
    missing = [
        button
        for button in buttons
        if DYNAMIC_BUTTON_PREFIXES.get(button, button) not in frontend_text
    ]
    assert missing == [], f"Knappnamn saknas i frontend/src: {missing}"


def test_guides_are_linked_in_readme_and_included_in_release() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for filename in ("FORSTA-SPELET.md", "SPELARBLAD.md"):
        assert filename in readme
        assert filename in bygg_release.APP_FILES

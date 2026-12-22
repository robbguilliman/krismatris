"""Tester för bildleken och formaten som ritas från den."""

import json
import re
from io import BytesIO
from pathlib import Path

import pytest
from pptx import Presentation

import db
import roles
from api_client import player_codes, raw_request, request
from deck import (
    DEFAULT_METHOD,
    TABLE_HEIGHT,
    Row,
    row_height,
    shorten,
    table_slides,
    text_slides,
)
from fake_ai import assess, fake_claude
from vastero import start_vastero

GM = "spelledarens-kod"
GAME = "/api/scenarios/1"
DECK = GAME + "/deck"
PATHS = (DECK, DECK + ".pptx", DECK + ".md")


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


def raw(path: str) -> bytes:
    status, content = raw_request("GET", path, GM)
    assert status == 200
    return content


def lay_turn(reveal: bool = True) -> list[int]:
    ids = []
    for actor in (1, 2, 3, 4):
        body = {
            "actor_id": actor,
            "description": f"Plan {actor}",
            "pro_arguments": f"Skäl {actor}",
        }
        ids.append(gm("POST", GAME + "/actions", body)["id"])
    if reveal:
        gm("POST", GAME + "/reveal-actions")
    return ids


def play_turn() -> list[int]:
    ids = lay_turn()
    gm("POST", f"/api/actions/{ids[0]}/adjudicate", {"strong_pro": 2})
    gm("POST", f"/api/actions/{ids[1]}/adjudicate", {"strong_counter": 3})
    forced = {"forced_outcome": "success", "decision_reason": "Självklart"}
    gm("POST", f"/api/actions/{ids[2]}/adjudicate", forced)
    gm("POST", f"/api/actions/{ids[3]}/adjudicate")
    return ids


def set_mode(mode: str) -> None:
    with db.open_db() as connection:
        connection.execute("UPDATE scenarios SET mode = ?", (mode,))


def kinds() -> list[str]:
    return [slide["kind"] for slide in gm("GET", DECK)["slides"]]


def slide_of(kind: str) -> dict:
    return next(slide for slide in gm("GET", DECK)["slides"] if slide["kind"] == kind)


def table_of(kind: str) -> list[list[str]]:
    return next(block["rows"] for block in slide_of(kind)["blocks"] if block["type"] == "table")


# --- Vilka bilder som finns ---


def test_full_mode_has_every_slide_in_order() -> None:
    play_turn()
    gm("POST", "/api/indicators/1/changes", {"delta": -1, "reason": "Oro"})
    gm("POST", GAME + "/insights", {"kind": "risk", "text": "Ingen ägde frågan"})
    gm("PATCH", GAME, {"conclusions": "Samverka tidigare"})
    assert kinds() == [
        "title",
        "scenario",
        "actors",
        "turn",
        "map",
        "turning_points",
        "goals",
        "indicators",
        "indicator_changes",
        "interventions",
        "numbers",
        "odds",
        "conclusions",
        "insights",
        "method",
    ]


def test_basic_mode_leaves_out_what_is_off() -> None:
    play_turn()
    gm("POST", "/api/indicators/1/changes", {"delta": -1, "reason": "Oro"})
    gm("POST", GAME + "/insights", {"kind": "risk", "text": "Ingen ägde frågan"})
    set_mode("grund")
    found = kinds()
    assert not {"indicators", "indicator_changes", "insights"} & set(found)
    assert {"turn", "goals", "interventions", "numbers", "method"} <= set(found)


def test_a_game_without_turns_still_has_a_deck() -> None:
    assert kinds()[0] == "title" and "turn" not in kinds()
    assert len(raw(DECK + ".pptx")) > 10_000


def test_every_slide_says_where_it_comes_from() -> None:
    play_turn()
    for slide in gm("GET", DECK + "?include=data")["slides"]:
        assert slide["source"] == "data"
        assert (slide["label"], slide["footer"]) == ("Speldata", "Källa: spelets logg")
    assert request("GET", DECK + "?include=annat", GM)[0] == 422


# --- Innehållet ---


def test_the_turn_shows_outcomes_and_keeps_the_arguments_in_the_notes() -> None:
    ids = play_turn()
    gm("PUT", f"/api/actions/{ids[0]}", {"narrative": "Bron öppnades"})
    slide = slide_of("turn")
    rows = table_of("turn")
    assert [row[1] for row in rows] == ["Plan 1", "Plan 2", "Plan 3", "Plan 4"]
    assert rows[0][3] == "Bron öppnades"
    assert rows[2][2] == "Lyckad. Avgjordes av spelledaren"
    assert "Skäl 1" not in str(rows) and "Argument för: Skäl 1" in slide["notes"]


def test_graded_outcomes_appear_only_in_full_mode() -> None:
    ids = lay_turn()
    gm("POST", f"/api/actions/{ids[0]}/adjudicate", {"own_roll": 10})
    gm("POST", f"/api/actions/{ids[1]}/adjudicate", {"own_roll": 7})
    gm("POST", f"/api/actions/{ids[2]}/adjudicate", {"own_roll": 4})
    gm("POST", f"/api/actions/{ids[3]}/adjudicate", {"own_roll": 8})
    full_rows = [row[2] for row in table_of("turn")]
    assert full_rows[0].startswith("Klar framgång.")
    assert full_rows[1].startswith("Lyckad med förbehåll.")
    assert full_rows[2].startswith("Bakslag.")
    assert full_rows[3].startswith("Lyckad.")
    set_mode("grund")
    basic_rows = [row[2] for row in table_of("turn")]
    assert basic_rows[0].startswith("Lyckad.")
    assert basic_rows[1].startswith("Lyckad.")
    assert basic_rows[2].startswith("Misslyckad.")
    assert basic_rows[3].startswith("Lyckad.")


def test_turning_points_are_forced_outcomes_and_large_modifiers() -> None:
    play_turn()
    rows = table_of("turning_points")
    assert [(row[2], row[3]) for row in rows] == [
        ("Plan 1", "Modifierare +2"),
        ("Plan 2", "Modifierare -3"),
        ("Plan 3", "Avgjord utan tärning"),
    ]


def test_key_numbers() -> None:
    ids = lay_turn()
    gm("PUT", f"/api/actions/{ids[0]}", {"counter_arguments": "Nej"})
    request("POST", f"/api/actions/{ids[0]}/counters", player_codes()[1], {"text": "Går inte"})
    gm("POST", f"/api/actions/{ids[0]}/adjudicate", {"strong_pro": 3, "strong_counter": 1})
    forced = {"forced_outcome": "failure", "decision_reason": "X"}
    gm("POST", f"/api/actions/{ids[1]}/adjudicate", forced)
    rows = table_of("numbers")
    assert rows[0][2:] == ["+2,0", "2"]
    assert rows[1][1:3] == ["0 av 1 (0 %)", "–"]  # inget snitt utan tärning
    assert rows[2][1] == "–"
    assert rows[-1][0] == "Alla" and rows[-1][3] == "2"


def test_agreement_with_the_advisor_is_for_this_game_only(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_claude(monkeypatch, assess(strong_pro=1))
    assert "AI-rådgivaren" not in str(slide_of("numbers"))
    ids = lay_turn()
    for action_id, strong in zip(ids[:2], (1, 0)):
        gm("POST", f"/api/actions/{action_id}/advice")
        gm("POST", f"/api/actions/{action_id}/adjudicate", {"strong_pro": strong})
    assert "som AI-rådgivaren 1 av 2 (50 %)" in str(slide_of("numbers"))
    gm("POST", GAME + "/reset")
    assert "AI-rådgivaren" not in str(slide_of("numbers"))


def test_the_method_text_can_be_changed_and_restored() -> None:
    assert gm("GET", DECK)["method_note"] == DEFAULT_METHOD
    gm("PATCH", GAME, {"method_note": "Vår metod"})
    assert slide_of("method")["blocks"] == [{"type": "text", "text": "Vår metod"}]
    gm("PATCH", GAME, {"method_note": "  "})
    assert gm("GET", DECK)["method_note"] == DEFAULT_METHOD
    assert request("PATCH", GAME, GM, {"method_note": "x" * 3_001})[0] == 422


# --- Det som inte får synas ---


def test_hidden_goals_and_tokens_wait_for_the_reveal() -> None:
    play_turn()
    with db.open_db() as connection:
        goals = [row["secret_goal"] for row in connection.execute("SELECT * FROM actors")]
    hidden = "dolda mål som inte är avslöjade"
    for path in (DECK, DECK + ".md"):
        text = raw(path).decode()
        assert not any(goal in text for goal in goals)
        assert hidden in text
    gm("POST", GAME + "/reveal-goals")
    gm("PATCH", "/api/actors/1", {"goal_result": "delvis"})
    text = raw(DECK + ".md").decode()
    assert all(goal in text for goal in goals)
    assert "Delvis uppnått" in text and hidden not in text


def test_unrevealed_actions_are_left_out() -> None:
    lay_turn(reveal=False)
    assert "Plan 1" not in raw(DECK).decode()
    assert "turn" not in kinds()
    gm("POST", GAME + "/reveal-actions")
    assert "Plan 1" in raw(DECK).decode()


def test_only_the_gm_gets_the_deck() -> None:
    for path in PATHS:
        assert request("GET", path)[0] == 403
        assert request("GET", path, player_codes()[0])[0] == 403
        assert request("GET", path, "fel")[0] == 401
        assert request("GET", path.replace("/1/", "/99/"), GM)[0] == 404


def test_no_codes_or_notes_in_any_export() -> None:
    play_turn()
    gm("POST", GAME + "/notes", {"text": "Min anteckning"})
    texts = [raw(DECK).decode(), raw(DECK + ".md").decode(), pptx_text()]
    for text in texts:
        assert "Plan 1" in text
        assert not any(secret in text for secret in (*player_codes(), GM, "Min anteckning"))


# --- Formaten ---


def open_pptx() -> Presentation:
    return Presentation(BytesIO(raw(DECK + ".pptx")))


def pptx_text() -> str:
    """All text i filen: rubriker, rutor, tabeller och anteckningar."""
    texts = []
    for page in open_pptx().slides:
        for shape in page.shapes:
            if shape.has_text_frame:
                texts.append(shape.text_frame.text)
            if shape.has_table:
                texts += [cell.text for row in shape.table.rows for cell in row.cells]
        if page.has_notes_slide:
            texts.append(page.notes_slide.notes_text_frame.text)
    return "\n".join(texts)


def test_powerpoint_has_the_same_slides() -> None:
    play_turn()
    gm("POST", "/api/indicators/1/changes", {"delta": -1, "reason": "Oro"})
    deck = gm("GET", DECK)["slides"]
    presentation = open_pptx()
    pages = list(presentation.slides)
    assert [page.shapes.title.text for page in pages] == [slide["title"] for slide in deck]
    assert presentation.slide_width / presentation.slide_height == pytest.approx(16 / 9)
    for page, slide in zip(pages, deck, strict=True):
        texts = [shape.text_frame.text for shape in page.shapes if shape.has_text_frame]
        assert slide["label"] in texts and slide["footer"] in texts
        assert page.has_notes_slide == bool(slide["notes"])
    charts = [shape.chart for page in pages for shape in page.shapes if shape.has_chart]
    assert [list(series.values) for series in charts[0].plots[0].series][0] == [6, 5]
    xml = presentation.part.blob.decode()
    assert re.findall(r'section name="([^"]+)"', xml) == ["Speldata"]
    assert xml.count("p14:sldId ") == len(deck)


def test_markdown_has_one_heading_per_slide() -> None:
    ids = play_turn()
    tricky = "## Inte en rubrik\n# Inte heller | <b>fet</b>"
    gm("PUT", f"/api/actions/{ids[0]}", {"narrative": tricky})
    gm("PATCH", GAME, {"conclusions": tricky})
    text = raw(DECK + ".md").decode()
    deck = gm("GET", DECK)["slides"]
    headings = [line for line in text.splitlines() if line.startswith("#")]
    assert headings == [f"## {slide['title']}" for slide in deck]
    assert "<b>" not in text


def test_strange_characters_do_not_break_the_files() -> None:
    ids = play_turn()
    gm("PUT", f"/api/actions/{ids[0]}", {"narrative": "Klipp\x0bklistra \x07 \U0001f30a"})
    gm("PATCH", GAME, {"conclusions": "Rad\x0bbrytning"})
    assert len(open_pptx().slides) == len(gm("GET", DECK)["slides"])


# --- Det som inte får plats ---


def test_long_tables_continue_on_the_next_slide() -> None:
    rows = [Row([f"Namn {i}", "ord " * 60]) for i in range(9)]
    slides = table_slides("turn", "Drag 1", ["Vem", "Vad"], [30, 70], rows)
    assert [slide.title for slide in slides] == [
        f"Drag 1 ({i} av {len(slides)})" for i in range(1, len(slides) + 1)
    ]
    assert sum(len(slide.blocks[0].rows) for slide in slides) == 9
    for slide in slides:
        heights = [row_height(cells, [30, 70]) for cells in slide.blocks[0].rows]
        assert sum(heights) <= TABLE_HEIGHT
        assert "ord " * 59 in slide.notes  # hela texten finns kvar


def test_long_texts_continue_on_the_next_slide() -> None:
    text = "\n".join(["ord " * 400, "", "Slut"])
    slides = text_slides("conclusions", "Slutsatser", text)
    assert len(slides) > 1
    words = " ".join(block.text for slide in slides for block in slide.blocks).split()
    assert words == text.split()
    assert text_slides("conclusions", "Slutsatser", " \n ") == []


def test_shorten_cuts_between_words() -> None:
    assert shorten("ett två tre", 11) == "ett två tre"
    assert shorten("ett två tre", 9) == "ett två…"
    assert shorten("x" * 20, 5) == "xxxx…"


def test_the_deck_is_plain_json() -> None:
    play_turn()
    assert json.loads(raw(DECK))["title"] == gm("GET", GAME)["title"]


def test_map_slide_with_annotations_exports_to_json_pptx_and_markdown() -> None:
    play_turn()
    for kind, label in (
        ("arrow", "Elledning"),
        ("line", "Bron avstängd"),
        ("circle", "Strömlöst"),
        ("cross", "Skadad mast"),
    ):
        gm(
            "POST",
            GAME + "/annotations",
            {"kind": kind, "x1": 25, "y1": 30, "x2": 65, "y2": 55, "color": "#ef4444", "label": label},
        )

    # Före avslöjade mål är dolda markörer dolda på kartbilden i bildleken
    before_tokens = slide_of("map")["blocks"][0]["tokens"]
    assert all(token["confirmed"] for token in before_tokens)

    gm("POST", GAME + "/reveal-goals")
    map_slide = slide_of("map")
    block = map_slide["blocks"][0]
    assert block["type"] == "map"
    assert len(block["annotations"]) == 4
    assert any(not token["confirmed"] for token in block["tokens"])

    # PowerPoint innehåller slutkartan med bild och redigerbara etiketter för ritningar och markörer
    pptx = Presentation(BytesIO(raw(DECK + ".pptx")))
    map_page = next(page for page in pptx.slides if page.shapes.title.text == "Kartans läge")
    texts = [shape.text_frame.text for shape in map_page.shapes if shape.has_text_frame]
    assert "Bron avstängd" in texts
    assert "Strömlöst" in texts
    assert "Elledning" in texts
    assert "Skadad mast" in texts
    assert "Krisledning" in texts

    # Markdown har tabell med markörer och lista med ritningar
    md = raw(DECK + ".md").decode("utf-8")
    assert "## Kartans läge" in md
    assert "**Ritningar på kartan:**" in md
    assert "Spärrlinje: Bron avstängd" in md
    assert "Område: Strömlöst" in md


def test_map_slide_supports_custom_image_and_omits_when_no_map() -> None:
    # Scenario utan karta i appen får ingen tom kartbild i bildleken
    no_map = gm("POST", "/api/templates/vastero/start", {"with_map": False})["id"]
    no_map_kinds = [slide["kind"] for slide in gm("GET", f"/api/scenarios/{no_map}/deck")["slides"]]
    assert "map" not in no_map_kinds

    # Scenario med egen uppladdad PNG-karta och rutnät exporteras rent till PowerPoint
    from PIL import Image

    buf = BytesIO()
    Image.new("RGB", (320, 200), (15, 37, 55)).save(buf, format="PNG")
    status, img = request("POST", "/api/map-images", GM, buf.getvalue())
    assert status == 201
    custom = gm(
        "POST",
        "/api/scenarios",
        {
            "title": "Egen kartexport",
            "map_image_id": img["id"],
            "map_overlay": "blank",
            "actors": [
                {"name": "Hamnen", "color": "#3b82f6"},
                {"name": "Kusten", "color": "#22c55e"},
            ],
        },
    )["id"]
    gm(
        "POST",
        f"/api/scenarios/{custom}/annotations",
        {"kind": "arrow", "x1": 20, "y1": 20, "x2": 70, "y2": 70, "color": "#38bdf8", "label": "Sjöväg"},
    )
    pptx = Presentation(BytesIO(raw(f"/api/scenarios/{custom}/deck.pptx")))
    map_page = next(page for page in pptx.slides if page.shapes.title.text == "Kartans läge")
    texts = [shape.text_frame.text for shape in map_page.shapes if shape.has_text_frame]
    assert "Sjöväg" in texts
    assert "Hamnen" in texts


def test_coast_backdrop_has_sea_left_and_land_right() -> None:
    """Kustkartan i PowerPoint-exporten måste matcha CoastSvg: hav till vänster, inland till höger."""
    from deck_map import render_builtin_backdrop

    img = render_builtin_backdrop("coast", [])
    sea_pixel = img.getpixel((180, 410))
    land_pixel = img.getpixel((780, 410))
    assert sea_pixel == (11, 22, 34, 255)
    assert land_pixel == (22, 52, 68, 255)

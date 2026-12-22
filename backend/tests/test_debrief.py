"""Tester för avslutningen: spelarnas svar, åtgärdslistan och bilderna som bygger på dem."""

import json
from io import BytesIO
from pathlib import Path

import pytest
from pptx import Presentation

import db
import roles
import routers.actions
from ai_advisor import Question
from analysis_ai import AnalysisAnswer, Claim, Reference
from api_client import player_codes, raw_request, request
from fake_ai import fake_claude
from game_logic import success_chance
from vastero import start_vastero

GM = "spelledarens-kod"
GAME = "/api/scenarios/1"
DECK = GAME + "/deck"
ITEMS = GAME + "/action-items"
CSV = GAME + "/action-items.csv"
PLAYERS_FOOTER = "Källa: spelarnas svar efter spelet"


@pytest.fixture(autouse=True)
def asked(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[Question]:
    """Frågorna som har skickats till AI:n, som aldrig anropas på riktigt."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    lesson = Claim(text="Bestäm vem som leder", references=[Reference(turn=1, actor="")])
    reply = AnalysisAnswer(actors=[], lessons=[lesson], answer=[], uncertainties=["Tiden"])
    questions = fake_claude(monkeypatch, answers={"analysis": reply})
    db.init_db()
    start_vastero()
    return questions


def gm(method: str, path: str, body: dict | None = None) -> dict | list:
    status, answer = request(method, path, GM, body)
    assert status in (200, 201), (path, answer)
    return answer


def refuse(method: str, path: str, status: int, body: dict | None = None, code: str = GM) -> str:
    found, answer = request(method, path, code, body)
    assert found == status, answer
    return str(answer["detail"])


def finish() -> None:
    gm("PATCH", GAME, {"status": "finished"})


def reveal() -> None:
    gm("POST", GAME + "/reveal-goals")


def answer_of(actor_id: int) -> dict:
    """Aktörens svar: en text om var och en av de andra."""
    others = [other for other in (1, 2, 3, 4) if other != actor_id]
    return {
        "intent": f"Avsikt {actor_id}",
        "beliefs": [{"actor_id": other, "text": f"{actor_id} om {other}"} for other in others],
        "surprise": f"Överraskning {actor_id}",
    }


def send(actor_id: int, body: dict | None = None, sender: int | None = None) -> tuple[int, dict]:
    code = player_codes()[(sender or actor_id) - 1]
    return request("PUT", f"{GAME}/reflections/{actor_id}", code, body or answer_of(actor_id))


def answer_all() -> None:
    finish()
    for actor_id in (1, 2, 3, 4):
        assert send(actor_id)[0] == 200


def slides(include: str = "data") -> list[dict]:
    return gm("GET", f"{DECK}?include={include}")["slides"]


def rows_of(kind: str, include: str = "data") -> list[list[str]]:
    found = [slide for slide in slides(include) if slide["kind"] == kind]
    tables = [block for slide in found for block in slide["blocks"] if block["type"] == "table"]
    return [row for table in tables for row in table["rows"]]


def decide(plans: list[dict]) -> None:
    """Spelar ett drag där varje aktör avgörs med sitt innehåll, till exempel own_roll."""
    for actor_id in (1, 2, 3, 4):
        gm("POST", GAME + "/actions", {"actor_id": actor_id, "description": f"Plan {actor_id}"})
    gm("POST", GAME + "/reveal-actions")
    for action_id, plan in enumerate(plans, start=1):
        gm("POST", f"/api/actions/{action_id}/adjudicate", plan)


def test_finishing_in_the_middle_of_a_turn_keeps_the_open_actions() -> None:
    """Oavgjorda handlingar utgår inte, så omgången går att öppna igen och spela vidare."""
    decide([{"own_roll": 9}])  # bara den första av fyra
    finish()
    gm("PATCH", GAME, {"status": "active"})
    actions = gm("GET", GAME)["actions"]
    assert [action["success"] for action in actions] == [True, None, None, None]
    assert not any(action["lapsed"] for action in actions)
    assert gm("POST", "/api/actions/2/adjudicate", {"own_roll": 9})["success"] is True


# --- Spelarnas svar: vem får göra vad ---


def test_a_player_answers_only_for_the_own_actor() -> None:
    finish()
    assert send(1)[0] == 200
    assert send(2, sender=1)[0] == 403
    path = GAME + "/reflections/1"
    assert request("PUT", path, None, answer_of(1))[0] == 403
    assert request("PUT", path, GM, answer_of(1))[0] == 403  # spelledaren skriver aldrig svar
    start_vastero()
    other_game = player_codes()[4]
    assert request("PUT", path, other_game, answer_of(1))[0] == 403
    assert request("GET", GAME + "/reflections", other_game)[0] == 403


def test_the_form_is_open_between_the_end_and_the_reveal() -> None:
    status, answer = send(1)
    assert (status, answer["detail"]) == (409, "Omgången är inte avslutad än")
    finish()
    assert send(1)[0] == 200
    changed = answer_of(1) | {"intent": "  Ny\navsikt "}
    assert send(1, changed)[1]["intent"] == "Ny avsikt"
    gm("PATCH", GAME, {"status": "active"})  # en öppnad omgång behåller svaren
    assert send(1)[0] == 409
    finish()
    reveal()
    status, answer = send(1)
    assert (status, answer["detail"]) == (409, "Svaren är låsta")
    reflections = gm("GET", GAME + "/report")["reflections"]
    assert [item["intent"] for item in reflections] == ["Ny avsikt"]  # ett svar per aktör


def test_wrong_answers_are_refused() -> None:
    finish()
    assert send(1, {"intent": "  "})[0] == 422
    assert send(1, {"intent": "x" * 301})[0] == 422
    assert send(1, {"intent": "x" * 300})[0] == 200
    for about in ([1], [99], [2, 2]):  # sig själv, okänd, samma två gånger
        beliefs = [{"actor_id": other, "text": "X"} for other in about]
        assert send(1, {"beliefs": beliefs})[0] == 400


def test_nobody_else_sees_an_answer_before_the_reveal() -> None:
    answer_all()
    kommun, kraftbolag, *_ = player_codes()
    assert request("GET", GAME + "/reflections")[0] == 403
    own = request("GET", GAME + "/reflections", kommun)[1]
    assert own["own"]["intent"] == "Avsikt 1"
    assert (own["expected"], own["answered"]) == ([], [])
    status = gm("GET", GAME + "/reflections")
    assert status == {"expected": [1, 2, 3, 4], "answered": [1, 2, 3, 4], "own": None}
    paths = (GAME, GAME + "/report", GAME + "/reflections", DECK, DECK + ".md")
    for code in (None, kraftbolag, GM):
        for path in paths:
            assert "Avsikt 1" not in raw_request("GET", path, code)[1].decode()
    assert "målen är avslöjade" in refuse("GET", DECK + "?include=players", 400)
    assert refuse("PATCH", "/api/reflections/1", 409, {"excluded": True})

    reveal()
    for code in (None, kraftbolag, GM):
        assert "Avsikt 1" in raw_request("GET", GAME + "/report", code)[1].decode()


def test_the_gm_can_exclude_but_not_change() -> None:
    answer_all()
    reveal()
    path = "/api/reflections/1"
    assert request("PATCH", path, GM, {"intent": "Ändrad"})[0] == 422
    assert request("PATCH", path, GM, {"excluded": True, "intent": "Ändrad"})[0] == 422
    assert request("PATCH", path, player_codes()[0], {"excluded": True})[0] == 403
    changed = gm("PATCH", path, {"excluded": True})
    assert (changed["intent"], changed["excluded"]) == ("Avsikt 1", True)

    content = json.dumps(slides("players"), ensure_ascii=False)
    assert "Avsikt 1" not in content and "1 om 2" not in content
    assert "Avsikt 2" in content
    assert "Avsikt 1" not in raw_request("GET", GAME + "/report")[1].decode()
    with db.open_db() as connection:  # svaret finns kvar
        row = connection.execute("SELECT * FROM reflections WHERE id = 1").fetchone()
    assert (row["intent"], row["excluded"]) == ("Avsikt 1", 1)
    gm("PATCH", path, {"excluded": False})
    assert "Avsikt 1" in json.dumps(slides("players"), ensure_ascii=False)

    for reflection_id in (1, 2, 3, 4):
        gm("PATCH", f"/api/reflections/{reflection_id}", {"excluded": True})
    refuse("GET", DECK + "?include=players", 400)


def test_gm_controlled_actors_are_not_expected_to_answer() -> None:
    with db.open_db() as connection:
        connection.execute("UPDATE actors SET gm_controlled = 1, access_code = NULL WHERE id = 4")
    assert gm("GET", GAME + "/reflections")["expected"] == [1, 2, 3]


def test_both_modes_have_reflections_and_action_items() -> None:
    with db.open_db() as connection:
        connection.execute("UPDATE scenarios SET mode = 'grund'")
    answer_all()
    reveal()
    gm("POST", ITEMS, {"text": "Öva", "owner_role": "Krisledningen"})
    kinds = [slide["kind"] for slide in slides("data,players")]
    assert {"reflection", "beliefs", "odds", "action_items"} <= set(kinds)


# --- Spelarnas bilder ---


def test_the_comparison_shows_the_right_hidden_goals() -> None:
    answer_all()
    reveal()
    actors = gm("GET", GAME)["actors"]
    rows = rows_of("beliefs", "players")
    assert [row[0] for row in rows] == [actor["name"] for actor in actors]
    assert [row[2] for row in rows] == [actor["secret_goal"] for actor in actors]
    for actor, (_, beliefs, _) in zip(actors, rows):
        expected = [
            f"{other['name']}: {other['id']} om {actor['id']}"
            for other in actors
            if other["id"] != actor["id"]
        ]
        assert beliefs.split("\n") == expected


def test_long_answers_are_never_cut() -> None:
    long = "ord " * 74 + "slut"  # 300 tecken
    finish()
    for actor_id in (1, 2, 3, 4):
        body = answer_of(actor_id) | {"intent": long, "surprise": long}
        body["beliefs"] = [{"actor_id": b["actor_id"], "text": long} for b in body["beliefs"]]
        assert send(actor_id, body)[0] == 200
    reveal()
    rows = rows_of("beliefs", "players")
    assert sum(row[1].count(long) for row in rows) == 12
    assert all(row[2] for row in rows)  # målet står även på fortsättningen
    assert sum(row[1].count(long) for row in rows_of("reflection", "players")) == 8
    assert "…" not in json.dumps(slides("players"), ensure_ascii=False)


# --- Åtgärdslistan ---


def test_only_the_gm_handles_action_items() -> None:
    body = {"text": "Öva samverkan", "owner_role": "Beredskapschefen"}
    for code in (None, player_codes()[0]):
        assert request("POST", ITEMS, code, body)[0] == 403
        assert request("GET", CSV, code)[0] == 403
    item = gm("POST", ITEMS, body)
    for code in (None, player_codes()[0]):
        assert request("PATCH", "/api/action-items/1", code, body)[0] == 403
        assert request("DELETE", "/api/action-items/1", code)[0] == 403
        assert request("GET", GAME + "/report", code)[1]["action_items"] == []
    assert gm("GET", GAME + "/report")["action_items"] == [item]
    assert (item["priority"], item["from_ai"], item["turns"]) == ("medel", False, [])


def test_an_insight_becomes_an_action_item() -> None:
    gm("POST", GAME + "/insights", {"kind": "insikt", "text": "Ingen ägde frågan"})
    body = {"text": "Utse en ägare", "owner_role": "Ledningen", "insight_id": 1}
    item = gm("POST", ITEMS, body)
    assert (item["lesson"], item["turns"], item["insight_id"]) == ("Ingen ägde frågan", [1], 1)
    gm("PATCH", "/api/insights/1", {"kind": "insikt", "text": "Ny text"})
    assert rows_of("action_items")[0][3] == "Ny text\nDrag 1"
    gm("DELETE", "/api/insights/1")  # åtgärden finns kvar med lärdomens text
    left = gm("GET", GAME + "/report")["action_items"][0]
    assert (left["insight_id"], left["lesson"]) == (None, "Ingen ägde frågan")


def test_a_lesson_from_the_ai_must_be_approved(asked: list[Question]) -> None:
    decide([{"own_roll": 7}] * 4)
    finish()
    reveal()
    gm("POST", GAME + "/ai-analysis")
    parts = {part["title"]: part for part in gm("GET", GAME + "/ai")["analysis"]}
    part = parts["Lärdomar"]
    lesson = next(line[2:] for line in part["text"].splitlines() if line.startswith("- "))
    body = {"text": "Gör", "owner_role": "Staben", "analysis_id": part["id"], "lesson": lesson}
    assert "inte godkänd" in refuse("POST", ITEMS, 400, body)
    gm("PATCH", f"/api/ai-analyses/{part['id']}", {"status": "godkänd"})
    refuse("POST", ITEMS, 400, body | {"lesson": "Påhittad"})
    item = gm("POST", ITEMS, body)
    assert (item["from_ai"], item["lesson"], item["turns"]) == (True, lesson, [1])
    basis = rows_of("action_items")[0][3].split("\n")
    assert basis[1:] == ["Drag 1", "Förslag från AI-analysen, godkänt av spelledaren"]
    assert "förslag från AI-analysen, godkänt av spelledaren" in raw_request("GET", CSV, GM)[1].decode()


def test_the_owner_is_a_role() -> None:
    def create(role: str) -> int:
        return request("POST", ITEMS, GM, {"text": "X", "owner_role": role})[0]

    for role in ("Region Stockholm", "Svenska Kraftnät", "Grupp 112", "Avdelning 3-4"):
        assert create(role) == 201
    for role in ("chef@kommun.se", "070-123 45 67", "Chefen 0701234567", "+46 70 123 45 67"):
        assert create(role) == 400
    assert create("x" * 61) == create(" ") == 422
    body = {"text": "X", "owner_role": "chef@kommun.se"}
    assert request("PATCH", "/api/action-items/1", GM, body)[0] == 400
    assert request("POST", ITEMS, GM, {"text": "X", "owner_role": "Y", "turns": [2]})[0] == 400
    assert request("POST", ITEMS, GM, {"text": "x" * 201, "owner_role": "Y"})[0] == 422


def test_action_items_are_sorted_changed_and_removed() -> None:
    for text, priority in (("A", "låg"), ("B", "hög"), ("C", "medel"), ("D", "hög")):
        gm("POST", ITEMS, {"text": text, "owner_role": "Staben", "priority": priority})
    assert [row[:2] for row in rows_of("action_items")] == [
        ["Hög", "B"],
        ["Hög", "D"],
        ["Medel", "C"],
        ["Låg", "A"],
    ]
    change = {"text": "A2", "owner_role": "Ledningen", "priority": "hög", "turns": [1]}
    changed = gm("PATCH", "/api/action-items/1", change)
    assert {key: changed[key] for key in change} == change
    gm("DELETE", "/api/action-items/2")
    assert [row[1] for row in rows_of("action_items")] == ["A2", "D", "C"]
    assert request("DELETE", "/api/action-items/2", GM)[0] == 404


def test_the_csv_opens_in_a_spreadsheet_and_has_no_codes() -> None:
    gm("POST", GAME + "/insights", {"kind": "insikt", "text": "Ingen ägde; frågan"})
    body = {"text": "=SUM(A1)", "owner_role": "Öst", "priority": "hög", "insight_id": 1}
    gm("POST", ITEMS, body)
    content = raw_request("GET", CSV, GM)[1]
    assert content.startswith(b"\xef\xbb\xbf")  # annars blir å, ä och ö fel i Excel
    text = content.decode("utf-8-sig")
    assert text.splitlines() == [
        "Prioritet;Åtgärd;Ansvarig roll;Lärdom;Drag;Ursprung",
        "hög;'=SUM(A1);Öst;\"Ingen ägde; frågan\";1;Spelledaren",
    ]
    assert not any(code in text for code in [GM, *player_codes()])


# --- Oddsen ---


@pytest.mark.parametrize(
    ("modifier", "wins"), [(-3, 6), (-2, 10), (-1, 15), (0, 21), (1, 26), (2, 30), (3, 33)]
)
def test_success_chance_is_exact(modifier: int, wins: int) -> None:
    assert success_chance(modifier) == wins / 36


def test_the_odds_slide_shows_what_went_against_the_odds() -> None:
    forced = {"forced_outcome": "failure", "decision_reason": "X", "strong_pro": 3}
    decide(
        [
            {"own_roll": 3, "strong_pro": 2},  # 83 %, misslyckades
            {"own_roll": 12, "strong_counter": 1},  # 42 %, lyckades
            {"own_roll": 3},  # 58 % räknas aldrig som mot oddsen
            forced,
        ]
    )
    slide = next(slide for slide in slides() if slide["kind"] == "odds")
    assert slide["blocks"][0]["text"] == "2 av 3 utfall gick mot oddsen."
    rows = slide["blocks"][1]["rows"]
    assert [(row[2], row[3]) for row in rows] == [("Plan 1", "83 %"), ("Plan 2", "42 %")]
    assert "3" in rows[0][4] and "Misslyckad" in rows[0][4]


def test_the_app_dice_count_too(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(routers.actions, "roll_2d6", lambda: 2)
    decide([{"strong_pro": 1}])
    assert [row[3] for row in rows_of("odds")] == ["72 %"]


def test_the_odds_slide_says_when_there_is_nothing_to_show() -> None:
    decide([{"own_roll": 9, "strong_pro": 1}, {"forced_outcome": "success", "decision_reason": "X"}])
    slide = next(slide for slide in slides() if slide["kind"] == "odds")
    text = " ".join(block["text"] for block in slide["blocks"])
    assert text.startswith("0 av 1 utfall") and "Inget utfall" in text


# --- Leken i sin helhet ---


def build_everything() -> None:
    """Ett spel där alla källor och alla bilder finns."""
    decide([{"own_roll": 3, "strong_pro": 2}] * 4)
    gm("POST", "/api/indicators/1/changes", {"delta": -1, "reason": "Oro"})
    gm("POST", GAME + "/insights", {"kind": "insikt", "text": "Ingen ägde frågan"})
    gm("POST", GAME + "/events", {"text": "Ström", "reason": "Tempo"})
    gm("PATCH", GAME, {"conclusions": "Samverka tidigare"})
    answer_all()
    reveal()


BEFORE = ["title", "scenario", "actors"]
DATA = [
    "turn",
    "map",
    "turning_points",
    "goals",
    "indicators",
    "indicator_changes",
    "interventions",
    "numbers",
    "odds",
]
PLAYERS = ["reflection"] * 4 + ["beliefs"]
ENDING = ["conclusions", "insights", "action_items"]


def test_the_order_follows_the_questions_of_an_aar() -> None:
    build_everything()
    gm("POST", GAME + "/ai-analysis")
    for part in gm("GET", GAME + "/ai")["analysis"]:
        gm("PATCH", f"/api/ai-analyses/{part['id']}", {"status": "godkänd"})
    gm("POST", ITEMS, {"text": "Öva", "owner_role": "Staben"})

    def kinds(include: str) -> list[str]:
        found: list[str] = []
        for slide in slides(include):
            # En lång tabell kan ta flera bilder. Här räcker det med den första.
            if slide["kind"] != (found or [""])[-1] or slide["kind"] == "reflection":
                found.append(slide["kind"])
        return found

    ai = ["divider", "analysis"]
    expected = {
        "data": [*BEFORE, *DATA, *ENDING],
        "players": ["title", *PLAYERS],
        "ai": ["title", *ai],
        "data,players": [*BEFORE, *PLAYERS, *DATA, *ENDING],
        "data,ai": [*BEFORE, *DATA, *ai, *ENDING],
        "players,ai": ["title", *PLAYERS, *ai],
        "data,players,ai": [*BEFORE, *PLAYERS, *DATA, *ai, *ENDING],
    }
    for include, order in expected.items():
        assert kinds(include) == [*order, "method"], include

    # Speldatans och spelarnas bilder är exakt desamma vad som än visas bredvid dem.
    full = slides("data,players,ai")
    assert [slide for slide in full if slide["source"] == "data"] == slides("data")
    players = [slide for slide in full if slide["source"] == "players"]
    assert players == [slide for slide in slides("players") if slide["source"] == "players"]
    assert next(slide["title"] for slide in full if slide["kind"] == "divider").startswith("Del 3")


def test_every_slide_has_the_right_source() -> None:
    build_everything()
    gm("POST", ITEMS, {"text": "Öva", "owner_role": "Staben"})
    for slide in slides("data,players"):
        marks = (slide["source"], slide["label"], slide["footer"])
        if slide["kind"] in ("reflection", "beliefs"):
            assert marks == ("players", "Spelarna", PLAYERS_FOOTER)
        elif slide["kind"] == "action_items":
            assert marks == ("data", "Speldata", "Källa: spelledarens åtgärdslista")
        else:
            assert marks == ("data", "Speldata", "Källa: spelets logg")


def test_every_format_has_the_players() -> None:
    build_everything()
    gm("POST", ITEMS, {"text": "Öva", "owner_role": "Staben"})
    deck = slides("data,players")
    content = raw_request("GET", DECK + ".pptx?include=data,players", GM)[1]
    pages = Presentation(BytesIO(content)).slides
    assert [page.shapes.title.text_frame.text for page in pages] == [s["title"] for s in deck]
    text = raw_request("GET", DECK + ".md?include=data,players", GM)[1].decode()
    headings = [line for line in text.splitlines() if line.startswith("## ")]
    assert headings == [f"## {slide['title']}" for slide in deck]
    assert PLAYERS_FOOTER in text and "Avsikt 1" in text


def test_the_ai_never_reads_the_new_parts(asked: list[Question]) -> None:
    build_everything()
    gm("POST", ITEMS, {"text": "Hemlig åtgärd", "owner_role": "Staben"})
    gm("POST", GAME + "/ai-analysis")
    prompt = asked[-1].prompt
    for text in ("Avsikt", "Överraskning", "1 om 2", "Hemlig åtgärd", "mot oddsen"):
        assert text not in prompt
    assert "Plan 1" in prompt


# --- Nollställning och borttagning ---


@pytest.mark.parametrize(("method", "path"), [("POST", GAME + "/reset"), ("DELETE", GAME)])
def test_reset_and_removal_empty_both_tables(method: str, path: str) -> None:
    build_everything()
    gm("POST", ITEMS, {"text": "Öva", "owner_role": "Staben", "insight_id": 1})
    gm(method, path)
    with db.open_db() as connection:
        for table in ("reflections", "action_items"):
            assert connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0

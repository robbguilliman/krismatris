"""Tester för AI:ns lärdomar efter spelet. Inget test anropar Claude på riktigt."""

from pathlib import Path

import pytest

import ai_cost
import db
import lessons_ai
import roles
from ai_advisor import AdvisorError
from ai_cost import count_tokens
from api_client import player_codes, request
from fake_ai import COST, fake_claude
from lessons_ai import LessonAnswer, LessonsAnswer, TurningPointAnswer
from vastero import start_vastero

GM = "spelledarens-kod"
GAME = "/api/scenarios/1"
LESSONS = GAME + "/lessons"
ANSWER = LessonsAnswer(
    answer="Samverkan avgjorde",
    turning_points=[
        TurningPointAnswer(turn=2, text="Hamnen öppnade"),
        TurningPointAnswer(turn=9, text="Finns inte"),
        TurningPointAnswer(turn=1, text="Bron stängdes"),
    ],
    lessons=[LessonAnswer(turns=[2, 1, 2, 7], text="Dela lägesbild tidigt")],
    limits=["Hur lång tid det tar"],
)


@pytest.fixture(autouse=True)
def game(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    monkeypatch.setattr(ai_cost, "read_setting", lambda name: "")
    db.init_db()
    start_vastero()


def gm(method: str, path: str, body: dict | None = None) -> dict | list:
    status, answer = request(method, path, GM, body)
    assert status in (200, 201), (path, answer)
    return answer


def play_turn() -> None:
    ids = []
    for actor in (1, 2, 3, 4):
        body = {
            "actor_id": actor,
            "description": f"Plan {actor}",
            "pro_arguments": f"Skäl {actor}",
        }
        ids.append(gm("POST", GAME + "/actions", body)["id"])
    gm("POST", GAME + "/reveal-actions")
    for action_id in ids:
        gm("POST", f"/api/actions/{action_id}/adjudicate")


def finish() -> None:
    gm("PATCH", GAME, {"status": "finished"})


def play_and_finish(turns: int = 1) -> None:
    for number in range(turns):
        if number:
            gm("POST", GAME + "/next-turn")
        play_turn()
    finish()


def test_lessons_are_saved_and_paid_once(monkeypatch: pytest.MonkeyPatch) -> None:
    asked = fake_claude(monkeypatch, answers={"lessons": ANSWER})
    play_and_finish(turns=2)
    assert gm("GET", GAME + "/ai")["lessons"] is None
    answer = gm("POST", LESSONS)
    assert [point["turn"] for point in answer["turning_points"]] == [1, 2]  # drag 9 finns inte
    assert answer["lessons"] == [{"text": "Dela lägesbild tidigt", "turns": [1, 2]}]
    assert answer["cost"] == COST * 10
    status = gm("GET", GAME + "/ai")
    assert status["lessons"] == answer
    assert status["run_cost"] == COST * 10
    assert len(asked) == 1
    assert gm("GET", GAME + "/report")["scenario"]["conclusions"] == ""  # spelledaren väljer


def test_lessons_need_a_finished_game(monkeypatch: pytest.MonkeyPatch) -> None:
    asked = fake_claude(monkeypatch)
    play_turn()
    assert request("POST", LESSONS, GM) == (400, {"detail": "Avsluta omgången först"})
    finish()
    gm("PATCH", GAME + "/ai", {"model": "none"})
    assert "avstängd" in request("POST", LESSONS, GM)[1]["detail"]
    gm("PATCH", GAME + "/ai", {"model": "haiku"})
    monkeypatch.setattr(ai_cost, "read_setting", lambda name: "0")
    assert "Månadstaket" in request("POST", LESSONS, GM)[1]["detail"]
    assert asked == []


def test_lessons_need_something_to_learn_from(monkeypatch: pytest.MonkeyPatch) -> None:
    asked = fake_claude(monkeypatch)
    finish()
    assert request("POST", LESSONS, GM) == (400, {"detail": "Ingen handling är avgjord"})
    assert asked == []


def test_hidden_things_are_included_only_when_revealed(monkeypatch: pytest.MonkeyPatch) -> None:
    asked = fake_claude(monkeypatch)
    with db.open_db() as connection:
        secret = connection.execute("SELECT secret_goal FROM actors WHERE id = 1").fetchone()[0]
        connection.execute(
            "UPDATE scenarios SET gm_notes = 'Min anteckning', ai_background = 'Bron är smal'"
        )
    play_and_finish()
    assert gm("POST", LESSONS)["goals_included"] is False
    assert secret and secret not in asked[0].prompt
    assert "Gissa inte" in asked[0].prompt
    gm("POST", GAME + "/reveal-goals")
    gm("PATCH", "/api/actors/1", {"goal_result": "delvis"})
    assert gm("POST", LESSONS)["goals_included"] is True
    assert f"{secret} (spelledarens bedömning: delvis)" in asked[1].prompt
    assert "Gissa inte" not in asked[1].prompt
    assert all("Bron är smal" in question.prompt for question in asked)
    assert not any("Min anteckning" in question.prompt for question in asked)


def test_the_prompt_tells_the_whole_game(monkeypatch: pytest.MonkeyPatch) -> None:
    asked = fake_claude(monkeypatch)
    play_turn()
    gm("POST", GAME + "/facts", {"text": "Bron är stängd"})
    gm("POST", "/api/indicators/1/changes", {"delta": -1, "reason": "Oro"})
    gm("POST", GAME + "/insights", {"kind": "risk", "text": "Ingen ägde frågan"})
    event = {"text": "Stormen kom", "reason": "Hemlig motivering"}
    gm("POST", GAME + "/events", event)
    finish()
    gm("POST", LESSONS)
    prompt = asked[0].prompt
    for text in (
        "### Drag 1",
        "Plan 1",
        "Argument för: Skäl 4",
        "gränsen är 7",
        "Nytt faktum: Bron är stängd",
        "-1: Oro",
        "Spelledarens anteckning (risk): Ingen ägde frågan",
        "Händelse: Stormen kom",
    ):
        assert text in prompt, text
    assert "Hemlig motivering" not in prompt


def test_basic_mode_leaves_out_what_is_off(monkeypatch: pytest.MonkeyPatch) -> None:
    asked = fake_claude(monkeypatch)
    with db.open_db() as connection:
        connection.execute("UPDATE scenarios SET mode = 'grund'")
    play_and_finish()
    gm("POST", LESSONS)
    assert "Indikatorer" not in asked[0].prompt
    assert "Startfakta" not in asked[0].prompt


def test_long_games_are_shortened(monkeypatch: pytest.MonkeyPatch) -> None:
    asked = fake_claude(monkeypatch)
    play_and_finish(turns=3)
    gm("POST", LESSONS)
    game_text = asked[0].prompt.split("## Spelet")[1].split("## Indikatorer")[0]
    monkeypatch.setattr(lessons_ai, "MAX_GAME_TOKENS", count_tokens(game_text) - 40)
    gm("POST", LESSONS)
    monkeypatch.setattr(lessons_ai, "MAX_GAME_TOKENS", 1)
    gm("POST", LESSONS)
    full, compact, last = (question.prompt for question in asked)
    assert "Skäl 1" in full
    assert "Skäl 1" not in compact and "### Drag 1" in compact
    assert "### Drag 1" not in last and "### Drag 3" in last and "äldsta dragen" in last


def test_reset_clears_the_lessons(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_claude(monkeypatch)
    play_and_finish()
    gm("POST", LESSONS)
    gm("POST", GAME + "/reset")
    assert gm("GET", GAME + "/ai")["lessons"] is None


def test_lessons_are_only_for_the_gm(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_claude(monkeypatch, answers={"lessons": ANSWER})
    play_and_finish()
    gm("POST", LESSONS)
    for code in (None, player_codes()[0]):
        assert request("POST", LESSONS, code)[0] == 403
        for path in (GAME, GAME + "/report"):
            assert "Samverkan avgjorde" not in str(request("GET", path, code)[1])


def test_a_game_opened_meanwhile_keeps_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Kostnaden räknas, men lärdomar från ett spel som fortsätter sparas inte."""
    fake_claude(monkeypatch)
    play_and_finish()
    real = lessons_ai.ask_lessons

    def open_again(*args: object) -> object:
        gm("PATCH", GAME, {"status": "active"})
        return real(*args)

    monkeypatch.setattr("routers.ai.ask_lessons", open_again)
    gm("POST", LESSONS)
    status = gm("GET", GAME + "/ai")
    assert status["lessons"] is None and status["run_cost"] > 0


def test_a_failed_answer_keeps_the_old_lessons(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_claude(monkeypatch, answers={"lessons": ANSWER})
    play_and_finish()
    gm("POST", LESSONS)

    def fail(*args: object) -> None:
        raise AdvisorError("Claude avböjde att svara")

    monkeypatch.setattr("routers.ai.ask_lessons", fail)
    assert request("POST", LESSONS, GM)[0] == 503
    assert gm("GET", GAME + "/ai")["lessons"]["answer"] == "Samverkan avgjorde"

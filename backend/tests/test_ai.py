"""Tester för AI:ns underlag, modellval, kostnad och mätdata. Inget test anropar Claude på riktigt."""

from pathlib import Path
from types import SimpleNamespace

import pytest

import ai_cost
import db
import roles
from ai_advisor import AdvisorError, Assessment, Question, build_system
from ai_advisor import ask_claude as real_ask_claude
from ai_cost import MODELS, PRICES, call_cost, count_tokens, estimate, read_budget, read_usage
from api_client import player_codes, request
from fake_ai import COST, assess, fake_claude, fake_client
from packages import ScenarioPackage
from queries import fetch_action
from routers.ai import build_advice_prompt
from vastero import start_vastero

GM = "spelledarens-kod"
GAME = "/api/scenarios/1"
BACKGROUND = "Bron stängs vid stormvind"
CRITERIA = "Starkt när det räknar med tiden"
EMPTY = '{"arguments": [], "question": ""}'


@pytest.fixture(autouse=True)
def game(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Västerö i fullt läge som omgång 1, med det vanliga månadstaket."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    monkeypatch.setattr(ai_cost, "read_setting", lambda name: "")
    db.init_db()
    start_vastero()


def gm(method: str, path: str, body: dict | None = None) -> dict | list:
    status, answer = request(method, path, GM, body)
    assert status in (200, 201), (path, answer)
    return answer


def play_turn(strong_pro: int = 0) -> list[int]:
    """Alla lägger handlingar och de avgörs. Returnerar handlingarnas id."""
    ids = lay_turn()
    for action_id in ids:
        gm("POST", f"/api/actions/{action_id}/adjudicate", {"strong_pro": strong_pro})
    gm("POST", GAME + "/next-turn")
    return ids


def lay_turn() -> list[int]:
    ids = [
        gm("POST", GAME + "/actions", {"actor_id": actor, "description": f"Plan {actor}"})["id"]
        for actor in (1, 2, 3, 4)
    ]
    gm("POST", GAME + "/reveal-actions")
    return ids


def rows(table: str) -> list[dict]:
    with db.open_db() as connection:
        return [dict(row) for row in connection.execute(f"SELECT * FROM {table} ORDER BY id")]


def prompt_for(action_id: int) -> str:
    with db.open_db() as connection:
        return build_advice_prompt(connection, fetch_action(connection, action_id))


# --- Underlaget i prompten ---


def scenario(**fields: str) -> dict:
    return {"mode": "full", "ai_background": "", "ai_criteria": "", **fields}


def test_material_is_in_the_system_prompt_only_when_written() -> None:
    plain = build_system("advice", scenario())
    assert "## Underlag" not in plain and "## Bedömningskriterier" not in plain
    system = build_system(
        "advice", scenario(ai_background=BACKGROUND, ai_criteria=CRITERIA)
    )
    assert f"## Underlag\n{BACKGROUND}" in system
    assert f"## Bedömningskriterier\n{CRITERIA}" in system
    assert "Nämn i motiveringen" in system
    assert "Nämn i motiveringen" not in build_system(
        "narrative", scenario(ai_background=BACKGROUND)
    )


def test_system_prompt_tells_the_mode() -> None:
    full, basic = (build_system("advice", scenario(mode=mode)) for mode in ("full", "grund"))
    assert "fullt läge" in full and "finns inte i läget" not in full
    assert "grundläge" in basic and "önskat resultat" in basic and "fakta" in basic
    assert "Gällande fakta" in full and "Gällande fakta" not in basic


def test_basic_mode_leaves_out_facts_and_cards() -> None:
    with db.open_db() as connection:
        connection.execute("UPDATE scenarios SET mode = 'grund'")
    action_id = gm("POST", GAME + "/actions", {"actor_id": 1, "description": "Plan"})["id"]
    prompt = prompt_for(action_id)
    for title in ("Gällande fakta", "Händelsekort", "Önskat resultat", "Fakta som aktören"):
        assert title not in prompt
    assert "## Handling\nPlan" in prompt


def test_history_has_events_in_order_but_never_the_reasons() -> None:
    gm("POST", GAME + "/events", {"text": "Färjan går", "reason": "Hemlig motivering"})
    extra = {"name": "Medierna", "color": "#111111", "goal": "Svar", "force": True, "reason": "Nytt"}
    gm("POST", GAME + "/actors", extra)
    own = gm("POST", GAME + "/actions", {"actor_id": 5, "description": "Presskonferens"})
    play_turn_with(own["id"])
    gm("POST", GAME + "/events", {"text": "Vinden ökar", "reason": "Hemlig motivering"})
    prompt = prompt_for(lay_turn_for_five()[0])
    earlier = prompt.split("## Tidigare drag\n")[1].split("\n\n## ")[0]
    assert earlier.splitlines()[0] == "Drag 1, händelse: Färjan går"
    assert "Drag 1, Medierna: Presskonferens" in earlier
    assert "Vinden ökar" not in earlier
    assert "## Händelser i det här draget\nVinden ökar" in prompt
    assert "Hemlig motivering" not in prompt


def test_long_games_leave_out_the_oldest_turns() -> None:
    for text in ("Först", "Sist"):
        gm("POST", GAME + "/events", {"text": text, "reason": "X"})
    action_id = lay_turn()[0]
    with db.open_db() as connection:
        connection.execute("UPDATE scenarios SET current_turn = 2")
        connection.execute("UPDATE actions SET turn = 2 WHERE id = ?", (action_id,))
        connection.execute(
            "UPDATE actions SET narrative = ? WHERE id != ?", ("x" * 5_000, action_id)
        )
    earlier = prompt_for(action_id).split("## Tidigare drag\n")[1].split("\n\n## ")[0]
    assert count_tokens(earlier) < ai_cost.MAX_HISTORY_TOKENS + 100
    assert "utelämnat" in earlier.splitlines()[0]
    assert "Först" not in earlier and "Plan 4" in earlier


def play_turn_with(extra_id: int) -> None:
    for action_id in [*lay_turn(), extra_id]:
        gm("POST", f"/api/actions/{action_id}/adjudicate")
    gm("POST", GAME + "/next-turn")


def lay_turn_for_five() -> list[int]:
    return [
        gm("POST", GAME + "/actions", {"actor_id": actor, "description": "Ny"})["id"]
        for actor in (1, 2, 3, 4, 5)
    ]


def test_system_prompt_is_the_same_during_the_whole_run(monkeypatch: pytest.MonkeyPatch) -> None:
    questions = fake_claude(monkeypatch)
    for _ in range(2):
        ids = lay_turn()
        gm("POST", f"/api/actions/{ids[0]}/advice")
        for action_id in ids:
            gm("POST", f"/api/actions/{action_id}/adjudicate")
        gm("POST", GAME + "/next-turn")
    first, second = questions
    assert first.system == second.system and first.prompt != second.prompt
    assert db.read_example()["ai_criteria"] in first.system


def test_vastero_has_material_without_the_hidden_goals() -> None:
    example = db.read_example()
    assert example["ai_background"] and example["ai_criteria"]
    material = example["ai_background"] + example["ai_criteria"]
    assert not any(actor["secret_goal"] in material for actor in example["actors"])


# --- Anropet till Claude ---

QUESTION = Question(MODELS["sonnet"].id, "uppdraget", "frågan")


def test_the_request_is_cached_and_capped(monkeypatch: pytest.MonkeyPatch) -> None:
    sent = fake_client(monkeypatch, EMPTY)
    reply = real_ask_claude("advice", QUESTION, Assessment)
    assert sent[0]["system"] == [
        {"type": "text", "text": "uppdraget", "cache_control": {"type": "ephemeral"}}
    ]
    assert sent[0]["model"] == "claude-sonnet-5-5"
    assert sent[0]["max_tokens"] == ai_cost.CALL_SIZES["advice"].max_output
    assert sent[0]["fallbacks"] == "default"
    # 1 000 x 2 + 2 000 x 2,50 + 500 x 10 dollar per miljon
    assert reply.usage.cost == pytest.approx(0.012)


def test_haiku_is_asked_without_a_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    sent = fake_client(monkeypatch, EMPTY)
    real_ask_claude("advice", QUESTION._replace(model=MODELS["haiku"].id), Assessment)
    assert "fallbacks" not in sent[0] and "betas" not in sent[0]


@pytest.mark.parametrize(
    ("text", "stop_reason", "message"),
    [
        ("inte json", "end_turn", "gick inte att tolka"),
        (EMPTY[:10], "max_tokens", "ofullständigt"),
        ("", "refusal", "avböjde"),
    ],
)
def test_unusable_answers_are_paid_for(
    monkeypatch: pytest.MonkeyPatch, text: str, stop_reason: str, message: str
) -> None:
    fake_client(monkeypatch, text, stop_reason=stop_reason)
    with pytest.raises(AdvisorError, match=message) as error:
        real_ask_claude("advice", QUESTION, Assessment)
    assert error.value.usage.cost > 0

    action_id = lay_turn()[0]
    assert request("POST", f"/api/actions/{action_id}/advice", GM)[0] == 503
    assert len(rows("ai_usage")) == 1
    assert rows("advisor_judgments") == []


def test_all_attempts_are_counted_at_their_own_price() -> None:
    def attempt(model: str) -> SimpleNamespace:
        return SimpleNamespace(model=model, input_tokens=1_000_000, output_tokens=0)

    usage = SimpleNamespace(iterations=[attempt("claude-opus-5-5"), attempt("claude-opus-4-8")])
    result = read_usage(SimpleNamespace(usage=usage), "claude-opus-5-5")
    assert (result.input_tokens, result.cost) == (2_000_000, 9)  # 4 + 5 dollar


# --- Priset och taket ---


def test_prices_and_estimates() -> None:
    assert {model.id for model in MODELS.values()} <= PRICES.keys()
    assert call_cost("claude-sonnet-5-5", 1_000_000, 0) == 2
    assert call_cost("claude-sonnet-5-5", 0, 0, cache_read=1_000_000) == 0.1
    for model in MODELS.values():
        for kind in ai_cost.CALL_SIZES:
            typical, most = estimate(model.id, kind, 1_000)
            assert 0 < typical < most
    assert count_tokens("x" * 12_500) == 5_000


@pytest.mark.parametrize(
    ("text", "budget"),
    [("", 50), ("20", 20), ("12,5", 12.5), ("0", 0), ("-1", 50), ("mycket", 50), ("nan", 50)],
)
def test_budget_is_read_from_env(
    monkeypatch: pytest.MonkeyPatch, text: str, budget: float
) -> None:
    monkeypatch.setattr(ai_cost, "read_setting", lambda name: text)
    assert read_budget() == budget


def test_every_call_is_logged_and_the_budget_stops_the_next(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    questions = fake_claude(monkeypatch, cost=3)  # 30 kr
    action_id = lay_turn()[0]
    advice = f"/api/actions/{action_id}/advice"
    assert gm("POST", advice)["cost"] == 30
    gm("POST", f"/api/actions/{action_id}/adjudicate")
    draft = f"/api/actions/{action_id}/narrative-draft"
    assert gm("POST", draft) == {"narrative": "Utkast", "cost": 30}
    status = gm("GET", GAME + "/ai")
    assert (status["run_cost"], status["month_cost"], status["budget"]) == (60, 60, 50)
    code, answer = request("POST", draft, GM)
    assert (code, "Månadstaket" in answer["detail"]) == (400, True)
    assert len(questions) == 2  # det tredje anropet gjordes aldrig


def test_last_month_does_not_count(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_claude(monkeypatch)
    gm("POST", f"/api/actions/{lay_turn()[0]}/advice")
    with db.open_db() as connection:
        connection.execute("UPDATE ai_usage SET created_at = '2020-01-01 00:00:00'")
    status = gm("GET", GAME + "/ai")
    assert (status["month_cost"], status["run_cost"]) == (0, COST * 10)


def test_price_is_measured_after_three_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_claude(monkeypatch, cost=0.5)
    ids = lay_turn()

    def price() -> float:
        sonnet = next(m for m in gm("GET", GAME + "/ai")["models"] if m["key"] == "sonnet")
        return sonnet["prices"]["advice"]["typical"]

    for action_id in ids[:2]:
        gm("POST", f"/api/actions/{action_id}/advice")
    assert price() != 5
    gm("POST", f"/api/actions/{ids[2]}/advice")
    assert price() == 5


# --- Modellvalet och rollerna ---


def test_gm_chooses_the_model_or_no_ai(monkeypatch: pytest.MonkeyPatch) -> None:
    questions = fake_claude(monkeypatch)
    action_id = lay_turn()[0]
    advice = f"/api/actions/{action_id}/advice"
    gm("POST", advice)
    gm("PATCH", GAME + "/ai", {"model": "haiku"})
    gm("POST", advice)
    assert [question.model for question in questions] == ["claude-sonnet-5-5", "claude-haiku-5-5"]
    gm("PATCH", GAME + "/ai", {"model": "none"})
    status, answer = request("POST", advice, GM)
    assert (status, "avstängd" in answer["detail"]) == (400, True)
    assert len(questions) == 2
    assert request("PATCH", GAME + "/ai", GM, {"model": "gpt"})[0] == 422
    gm("POST", GAME + "/reset")
    assert gm("GET", GAME + "/ai")["model"] == "none"  # nollställningen rör inte valet


def test_material_is_changed_in_the_run_only() -> None:
    before = gm("GET", "/api/templates/vastero/package")
    gm("PATCH", GAME + "/ai", {"background": BACKGROUND})
    status = gm("GET", GAME + "/ai")
    assert status["background"] == BACKGROUND
    assert status["criteria"] == db.read_example()["ai_criteria"]  # rördes inte
    assert gm("GET", "/api/templates/vastero/package") == before
    assert gm("GET", GAME + "/package")["ai_background"] == BACKGROUND


@pytest.mark.parametrize("field", ["background", "criteria"])
def test_limits_are_the_same_as_in_the_package(field: str) -> None:
    limit = ScenarioPackage.model_json_schema()["properties"][f"ai_{field}"]["maxLength"]
    assert request("PATCH", GAME + "/ai", GM, {field: "x" * limit})[0] == 200
    assert request("PATCH", GAME + "/ai", GM, {field: "x" * (limit + 1)})[0] == 422


def test_only_the_gm_sees_material_model_and_cost() -> None:
    gm("PATCH", GAME + "/ai", {"background": BACKGROUND, "criteria": CRITERIA, "model": "opus"})
    codes = player_codes()
    for code in (None, codes[0]):
        assert request("GET", GAME + "/ai", code)[0] == 403
        for path in (GAME, GAME + "/report", "/api/scenarios", "/api/templates"):
            answer = str(request("GET", path, code)[1])
            assert not any(text in answer for text in (BACKGROUND, CRITERIA, "ai_model"))


# --- Mätdata ---


def test_the_decision_is_saved_next_to_the_advice(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_claude(monkeypatch, assess(strong_pro=2))
    ids = lay_turn()
    for action_id in ids[:2]:
        gm("POST", f"/api/actions/{action_id}/advice")
    gm("POST", f"/api/actions/{ids[0]}/advice")  # en ny fråga ersätter den gamla
    body = {"strong_pro": 1, "strong_counter": 1, "advice_reason": "Upprepning"}
    gm("POST", f"/api/actions/{ids[0]}/adjudicate", body)
    forced = {"forced_outcome": "success", "decision_reason": "X"}
    gm("POST", f"/api/actions/{ids[1]}/adjudicate", forced)
    gm("POST", f"/api/actions/{ids[2]}/adjudicate")  # AI:n tillfrågades inte

    saved = {row["action_id"]: row for row in rows("advisor_judgments")}
    assert saved.keys() == set(ids[:2])
    first = saved[ids[0]]
    assert (first["strong_pro"], first["final_pro"], first["final_counter"]) == (2, 1, 1)
    assert (first["reason"], first["mode"], first["template_key"]) == (
        "Upprepning",
        "full",
        "vastero",
    )
    assert (first["forced"], saved[ids[1]]["forced"]) == (0, 1)
    assert "Upprepning" not in str(request("GET", GAME + "/report")[1])


def test_reopening_clears_the_decision(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_claude(monkeypatch)
    action_id = lay_turn()[0]
    gm("POST", f"/api/actions/{action_id}/advice")
    gm("POST", f"/api/actions/{action_id}/adjudicate", {"strong_pro": 1})
    gm("POST", f"/api/actions/{action_id}/reopen", {"reason": "Felklick"})
    assert rows("advisor_judgments")[0]["final_pro"] is None


def test_measurements_survive_a_reset_and_costs_survive_a_removal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_claude(monkeypatch)
    ids = lay_turn()
    for action_id in ids[:2]:
        gm("POST", f"/api/actions/{action_id}/advice")
    gm("POST", f"/api/actions/{ids[0]}/adjudicate")
    gm("POST", GAME + "/reset")
    left = rows("advisor_judgments")
    assert [(row["action_id"], row["action"]) for row in left] == [(None, "Plan 1")]
    month = gm("GET", GAME + "/ai")["month_cost"]

    gm("DELETE", GAME)
    assert rows("advisor_judgments") == []
    assert [row["scenario_id"] for row in rows("ai_usage")] == [None, None]
    start_vastero()
    assert gm("GET", GAME + "/ai")["month_cost"] == month > 0


def test_older_database_gets_the_model(tmp_path: Path) -> None:
    with db.open_db() as connection:
        connection.execute("ALTER TABLE scenarios DROP COLUMN ai_model")
        connection.execute("DROP TABLE ai_usage")
        connection.execute("DROP TABLE advisor_judgments")
    db.init_db()
    status = gm("GET", GAME + "/ai")
    assert (status["model"], status["month_cost"]) == ("sonnet", 0)


# --- Statistik över bedömningarna ---

STATS = "/api/templates/vastero/advisor-stats"
EXPORT = "/api/templates/vastero/advisor-export"


def judge(action_id: int, **decision: object) -> None:
    gm("POST", f"/api/actions/{action_id}/advice")
    gm("POST", f"/api/actions/{action_id}/adjudicate", decision)


def test_agreement_is_counted_per_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_claude(monkeypatch, assess(strong_pro=2, strong_counter=1))
    ids = lay_turn()
    judge(ids[0], strong_pro=2, strong_counter=1)
    judge(ids[1], strong_pro=2, strong_counter=0)  # bara ena sidan stämmer
    same_but_forced = {"strong_pro": 2, "strong_counter": 1, "forced_outcome": "success"}
    judge(ids[2], **same_but_forced, decision_reason="X")
    gm("POST", f"/api/actions/{ids[3]}/advice")  # inte avgjord än
    with db.open_db() as connection:
        connection.execute("UPDATE scenarios SET mode = 'grund'")
    gm("POST", f"/api/actions/{ids[3]}/advice")
    expected = {
        "modes": {"grund": {"judged": 0, "agreed": 0}, "full": {"judged": 2, "agreed": 1}},
        "forced": 1,
    }
    assert gm("GET", STATS) == expected
    gm("POST", f"/api/actions/{ids[3]}/adjudicate", {"strong_pro": 2, "strong_counter": 1})
    assert gm("GET", STATS)["modes"]["grund"] == {"judged": 1, "agreed": 1}
    gm("POST", GAME + "/reset")
    assert gm("GET", STATS)["modes"]["full"] == {"judged": 2, "agreed": 1}


def test_judgments_can_be_exported(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_claude(monkeypatch, assess(strong_pro=1))
    ids = lay_turn()
    judge(ids[0], strong_pro=0, advice_reason="Upprepning")
    gm("POST", f"/api/actions/{ids[1]}/advice")  # inte avgjord, kommer inte med
    (saved,) = gm("GET", EXPORT)
    assert (saved["action"], saved["strong_pro"], saved["final_pro"]) == ("Plan 1", 1, 0)
    assert (saved["reason"], saved["forced"]) == ("Upprepning", False)
    assert saved["arguments"][0]["reason"] == "r"
    with db.open_db() as connection:
        goals = [row["secret_goal"] for row in connection.execute("SELECT * FROM actors")]
    assert not any(text in str(saved) for text in (*player_codes(), *goals))


def test_statistics_are_only_for_the_gm_and_known_templates() -> None:
    for path in (STATS, EXPORT):
        assert request("GET", path)[0] == 403
        assert request("GET", path, player_codes()[0])[0] == 403
        assert request("GET", path.replace("vastero", "finns-inte"), GM)[0] == 404
    assert gm("GET", EXPORT) == []

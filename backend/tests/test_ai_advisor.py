"""Tester för AI-rådgivaren. Inget test anropar Claude på riktigt."""

from pathlib import Path

import pytest

import ai_advisor
from ai_advisor import AdvisorError, AssessedArgument, Assessment, Question
from ai_advisor import ask_advisor, build_prompt, read_api_key, summarize

from fake_ai import fake_claude

QUESTION = Question("claude-sonnet-5-5", "uppdrag", "underlag")


@pytest.fixture(autouse=True)
def no_key_in_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


@pytest.mark.parametrize(
    "content, expected",
    [
        ("ANTHROPIC_API_KEY=abc", "abc"),
        ("# kommentar\nANTHROPIC_API_KEY = 'abc' \n", "abc"),
        ("\ufeffANTHROPIC_API_KEY=abc", "abc"),
        ("ANTHROPIC_API_KEY=", ""),
    ],
)
def test_read_api_key(tmp_path: Path, content: str, expected: str) -> None:
    path = tmp_path / ".env"
    path.write_text(content, encoding="utf-8")
    assert read_api_key(path) == expected


def test_missing_key_gives_clear_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ai_advisor, "read_api_key", lambda: "")
    with pytest.raises(AdvisorError, match="backend/.env"):
        ask_advisor(QUESTION)


@pytest.mark.parametrize(("success", "expected"), [(True, "lyckades"), (False, "misslyckades")])
def test_draft_tells_the_outcome(
    monkeypatch: pytest.MonkeyPatch, success: bool, expected: str
) -> None:
    questions = fake_claude(monkeypatch)
    ai_advisor.draft_narrative(QUESTION, success)
    assert questions[0].prompt == f"underlag\n\n## Utfall\nHandlingen {expected}."


def test_summarize_counts_only_strong_arguments() -> None:
    def argument(side: str, strong: bool) -> AssessedArgument:
        return AssessedArgument(side=side, argument="a", strong=strong, reason="r")

    advice = summarize(
        Assessment(
            arguments=[argument("for", True), argument("for", True), argument("for", False),
                       argument("mot", True), argument("mot", False)],
            question="Vad händer om bron stängs?",
        )
    )
    assert (advice.strong_pro, advice.strong_counter) == (2, 1)


def test_prompt_marks_empty_fields() -> None:
    prompt = build_prompt(
        {"title": "Västerö", "background": "", "question": "Vad krävs?", "mode": "full"},
        {"name": "Kraftbolaget", "goal": "Återställa elen"},
        {"description": "Laga ledningen", "desired_result": "", "pro_arguments": "Laget är nära",
         "counter_arguments": ""},
        earlier=[],
        events=[],
        cards=[],
        tokens=["Reparationslag 1 (Kraftbolaget): Kraftstationen"],
        facts=["Bron är öppen", "Hamnen har ström"],
        supporting_facts=["Hamnen har ström"],
    )
    assert "## Gällande fakta\nBron är öppen\nHamnen har ström" in prompt
    assert "## Fakta som aktören hänvisar till\nHamnen har ström" in prompt
    assert "## Argument för\nLaget är nära" in prompt
    assert "## Motargument\n(tomt)" in prompt
    assert "Reparationslag 1 (Kraftbolaget): Kraftstationen" in prompt

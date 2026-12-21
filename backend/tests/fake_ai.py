"""En låtsas-AI, så att inget test anropar Claude på riktigt."""

from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import BaseModel

import ai_advisor
from ai_advisor import AssessedArgument, Assessment, NarrativeDraft, Question, Reply
from ai_cost import AiKind, Usage
from analysis_ai import AnalysisAnswer
from scenario_ai import EMPTY_DETAILS, MapAnswer, NewActors, Sketch

COST = 0.02  # dollar per anrop


def assess(strong_pro: int = 0, strong_counter: int = 0) -> Assessment:
    sides = ["for"] * strong_pro + ["mot"] * strong_counter
    return Assessment(
        arguments=[
            AssessedArgument(side=side, argument="a", strong=True, reason="r") for side in sides
        ],
        question="Varför?",
    )


def fake_claude(
    monkeypatch: pytest.MonkeyPatch,
    assessment: Assessment | None = None,
    cost: float = COST,
    answers: dict[AiKind, BaseModel] | None = None,
) -> list[Question]:
    """Byter ut anropet till Claude. Frågorna hamnar i listan som returneras.
    answers är egna svar per sorts fråga."""
    questions: list[Question] = []

    def ask(kind: AiKind, question: Question, answer_format: type) -> Reply:
        questions.append(question)
        answer = assessment or assess()
        if kind == "narrative":
            answer = NarrativeDraft(narrative="Utkast")
        elif kind == "analysis":
            answer = AnalysisAnswer(actors=[], lessons=[], answer=[], uncertainties=["Vädret"])
        elif kind == "sketch":
            answer = Sketch(
                title="T", background="B", question="F?", time_scale="Varje drag är ca 6 timmar."
            )
        elif kind == "map":
            answer = MapAnswer(map="ö", reason="R", zones=[])
        elif kind == "actors":
            answer = NewActors(actors=[])
        elif kind in ("details", "part"):
            answer = EMPTY_DETAILS
        answer = (answers or {}).get(kind, answer)
        return Reply(answer, Usage(question.model, 100, 0, 0, 50, cost))

    monkeypatch.setattr(ai_advisor, "ask_claude", ask)
    return questions


def fake_client(monkeypatch: pytest.MonkeyPatch, text: str, **response: Any) -> list[dict]:
    """Byter ut Anthropics klient, ett steg längre ner. Det som skickas hamnar i listan."""
    sent: list[dict] = []
    usage = SimpleNamespace(
        input_tokens=1_000,
        cache_creation_input_tokens=2_000,
        cache_read_input_tokens=0,
        output_tokens=500,
        iterations=None,
    )
    answer = SimpleNamespace(
        **{
            "stop_reason": "end_turn",
            "content": [SimpleNamespace(type="text", text=text)],
            "usage": usage,
        }
        | response
    )

    def create(**request: Any) -> SimpleNamespace:
        sent.append(request)
        return answer

    messages = SimpleNamespace(create=create)
    client = SimpleNamespace(beta=SimpleNamespace(messages=messages))
    monkeypatch.setattr(ai_advisor.anthropic, "Anthropic", lambda **settings: client)
    monkeypatch.setattr(ai_advisor, "read_api_key", lambda: "nyckel")
    return sent

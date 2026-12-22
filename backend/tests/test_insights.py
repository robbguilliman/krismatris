"""Tester för insiktsloggen. Endpoint-funktionerna anropas direkt, med en tillfällig databas."""

from pathlib import Path

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

import db
from models import ActionCreate, AdjudicateRequest, Insight, InsightCreate, ScenarioCreate
from roles import GM
from routers.actions import adjudicate_action, create_action
from routers.gm import reveal_actions
from routers.scenarios import create_scenario, get_report, get_scenario, next_turn, reset
from vastero import start_vastero
from routers.situation import create_insight, delete_insight


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Exempelscenariot i en egen databas, så att det riktiga spelet inte rörs."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.init_db()
    start_vastero()


def add_insight(text: str, kind: str = "insikt", action_id: int | None = None) -> Insight:
    return create_insight(1, InsightCreate(kind=kind, text=text, action_id=action_id), GM)


def add_actions() -> list[int]:
    """Lägger en handling per aktör avslöjar dem och returnerar deras id."""
    action_ids = [
        create_action(1, ActionCreate(actor_id=actor.id, description="Gör något"), GM).id
        for actor in get_scenario(1, GM).actors
    ]
    reveal_actions(1)
    return action_ids


def finish_turn() -> None:
    for action_id in add_actions():
        adjudicate_action(action_id, AdjudicateRequest())
    next_turn(1)


def test_insight_for_the_whole_turn() -> None:
    insight = add_insight("  Reservkraften är sårbar ", kind="risk")
    assert (insight.turn, insight.action_id, insight.kind) == (1, None, "risk")
    assert insight.text == "Reservkraften är sårbar"
    assert insight.created_at
    assert get_scenario(1, GM).insights == [insight]


def test_insight_for_an_action_gets_the_current_turn() -> None:
    action_id = add_actions()[1]
    assert add_insight("Vem beslutar?", "fråga", action_id).action_id == action_id
    for pending in get_scenario(1, GM).actions:
        adjudicate_action(pending.id, AdjudicateRequest())
    next_turn(1)
    # Handlingen hör till drag 1, men insikten skrivs i drag 2.
    assert add_insight("Nu ser vi följden", action_id=action_id).turn == 2


def test_wrong_scenario_is_refused() -> None:
    other = create_scenario(ScenarioCreate(title="Eget"))
    insight = InsightCreate(kind="insikt", text="Fel", action_id=add_actions()[0])
    with pytest.raises(HTTPException, match="annat scenario") as error:
        create_insight(other.id, insight, GM)
    assert error.value.status_code == 400
    for scenario_id, action_id in [(99, None), (1, 999)]:
        with pytest.raises(HTTPException) as error:
            create_insight(
                scenario_id, InsightCreate(kind="insikt", text="Fel", action_id=action_id), GM
            )
        assert error.value.status_code == 404
    assert get_scenario(1, GM).insights == []


@pytest.mark.parametrize(
    "wrong", [{"text": ""}, {"text": "   "}, {"text": "x" * 201}, {"kind": "annat"}]
)
def test_invalid_insight_is_refused(wrong: dict[str, str]) -> None:
    valid = {"kind": "insikt", "text": "x" * 200}
    InsightCreate(**valid)
    with pytest.raises(ValidationError):
        InsightCreate(**{**valid, **wrong})


def test_delete_insight() -> None:
    first, second = add_insight("Första"), add_insight("Andra")
    assert delete_insight(first.id, GM) == first
    assert get_scenario(1, GM).insights == [second]
    with pytest.raises(HTTPException) as error:
        delete_insight(first.id, GM)
    assert error.value.status_code == 404


def test_reset_clears_only_this_scenario() -> None:
    other = create_scenario(ScenarioCreate(title="Eget"))
    kept = create_insight(other.id, InsightCreate(kind="risk", text="Kvar"), GM)
    add_insight("Bort", action_id=add_actions()[0])
    reset(1)
    assert get_scenario(1, GM).insights == []
    assert get_scenario(other.id, GM).insights == [kept]


def test_report_has_insights_per_turn() -> None:
    first = add_insight("Drag ett")
    finish_turn()
    second = add_insight("Drag två")  # draget har inga handlingar än, men ska ändå med
    turns = get_report(1, GM).turns
    assert [(turn.turn, turn.insights) for turn in turns] == [(1, [first]), (2, [second])]


def test_older_database_gets_the_table() -> None:
    with db.open_db() as connection:
        connection.execute("DROP TABLE insights")
    db.init_db()
    assert add_insight("Fungerar").turn == 1

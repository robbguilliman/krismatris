"""Tester för insiktsloggen. Endpoint-funktionerna anropas direkt, med en tillfällig databas."""

from pathlib import Path

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

import db
import main
from roles import GM


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Exempelscenariot i en egen databas, så att det riktiga spelet inte rörs."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.init_db()
    db.seed_db()


def add_insight(text: str, kind: str = "insikt", action_id: int | None = None) -> main.Insight:
    return main.create_insight(1, main.InsightCreate(kind=kind, text=text, action_id=action_id))


def add_actions() -> list[int]:
    """Lägger en handling per aktör avslöjar dem och returnerar deras id."""
    action_ids = [
        main.create_action(1, main.ActionCreate(actor_id=actor.id, description="Gör något"), GM).id
        for actor in main.get_scenario(1, GM).actors
    ]
    main.reveal_actions(1)
    return action_ids


def finish_turn() -> None:
    for action_id in add_actions():
        main.adjudicate_action(action_id, main.AdjudicateRequest())
    main.next_turn(1)


def test_insight_for_the_whole_turn() -> None:
    insight = add_insight("  Reservkraften är sårbar ", kind="risk")
    assert (insight.turn, insight.action_id, insight.kind) == (1, None, "risk")
    assert insight.text == "Reservkraften är sårbar"
    assert insight.created_at
    assert main.get_scenario(1, GM).insights == [insight]


def test_insight_for_an_action_gets_the_current_turn() -> None:
    action_id = add_actions()[1]
    assert add_insight("Vem beslutar?", "fråga", action_id).action_id == action_id
    for pending in main.get_scenario(1, GM).actions:
        main.adjudicate_action(pending.id, main.AdjudicateRequest())
    main.next_turn(1)
    # Handlingen hör till drag 1, men insikten skrivs i drag 2.
    assert add_insight("Nu ser vi följden", action_id=action_id).turn == 2


def test_wrong_scenario_is_refused() -> None:
    other = main.create_scenario(main.ScenarioCreate(title="Eget"))
    insight = main.InsightCreate(kind="insikt", text="Fel", action_id=add_actions()[0])
    with pytest.raises(HTTPException, match="annat scenario") as error:
        main.create_insight(other.id, insight)
    assert error.value.status_code == 400
    for scenario_id, action_id in [(99, None), (1, 999)]:
        with pytest.raises(HTTPException) as error:
            main.create_insight(
                scenario_id, main.InsightCreate(kind="insikt", text="Fel", action_id=action_id)
            )
        assert error.value.status_code == 404
    assert main.get_scenario(1, GM).insights == []


@pytest.mark.parametrize(
    "wrong", [{"text": ""}, {"text": "   "}, {"text": "x" * 201}, {"kind": "annat"}]
)
def test_invalid_insight_is_refused(wrong: dict[str, str]) -> None:
    valid = {"kind": "insikt", "text": "x" * 200}
    main.InsightCreate(**valid)
    with pytest.raises(ValidationError):
        main.InsightCreate(**{**valid, **wrong})


def test_delete_insight() -> None:
    first, second = add_insight("Första"), add_insight("Andra")
    assert main.delete_insight(first.id) == first
    assert main.get_scenario(1, GM).insights == [second]
    with pytest.raises(HTTPException) as error:
        main.delete_insight(first.id)
    assert error.value.status_code == 404


def test_reset_clears_only_this_scenario() -> None:
    other = main.create_scenario(main.ScenarioCreate(title="Eget"))
    kept = main.create_insight(other.id, main.InsightCreate(kind="risk", text="Kvar"))
    add_insight("Bort", action_id=add_actions()[0])
    main.reset(1)
    assert main.get_scenario(1, GM).insights == []
    assert main.get_scenario(other.id, GM).insights == [kept]


def test_report_has_insights_per_turn() -> None:
    first = add_insight("Drag ett")
    finish_turn()
    second = add_insight("Drag två")  # draget har inga handlingar än, men ska ändå med
    turns = main.get_report(1, GM).turns
    assert [(turn.turn, turn.insights) for turn in turns] == [(1, [first]), (2, [second])]


def test_older_database_gets_the_table() -> None:
    with db.open_db() as connection:
        connection.execute("DROP TABLE insights")
    db.init_db()
    assert add_insight("Fungerar").turn == 1

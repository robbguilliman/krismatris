"""Tester för lägesfakta. Endpoint-funktionerna anropas direkt, med en tillfällig databas."""

from pathlib import Path

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

import db
from models import (
    ActionCreate,
    ActionUpdate,
    AdjudicateRequest,
    Fact,
    FactCreate,
    FactRevoke,
    ScenarioCreate,
)
from queries import fetch_action
from roles import GM
from routers.actions import adjudicate_action, create_action, update_action
from routers.ai import build_advice_prompt
from routers.gm import reveal_actions
from routers.scenarios import create_scenario, get_report, get_scenario, next_turn, reset
from routers.situation import create_fact, delete_fact, revoke_fact
from vastero import start_vastero, use_old_title

START_FACTS = db.read_example()["start_facts"]


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Exempelscenariot i en egen databas, så att det riktiga spelet inte rörs."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.init_db()
    start_vastero()


def facts() -> list[Fact]:
    return get_scenario(1, GM).facts


def add_fact(text: str, action_id: int | None = None) -> Fact:
    return create_fact(1, FactCreate(text=text, source_action_id=action_id), GM)


def add_actions(fact_ids: list[int] | None = None) -> list[int]:
    """Lägger och avslöjar en handling per aktör, med samma hänvisningar. Ger deras id."""
    action_ids = [
        create_action(
            1,
            ActionCreate(
                actor_id=actor.id, description="Gör något", supporting_fact_ids=fact_ids or []
            ), GM,
        ).id
        for actor in get_scenario(1, GM).actors
    ]
    reveal_actions(1)
    return action_ids


def decide(monkeypatch: pytest.MonkeyPatch, action_id: int, roll: int) -> int:
    """Avgör handlingen med ett bestämt slag."""
    monkeypatch.setattr("routers.actions.roll_2d6", lambda: roll)
    adjudicate_action(action_id, AdjudicateRequest())
    return action_id


def play_turn(monkeypatch: pytest.MonkeyPatch) -> None:
    for action_id in add_actions():
        decide(monkeypatch, action_id, 12)
    next_turn(1)


def assert_refused(call, text: str, status_code: int = 400) -> None:
    before = facts()
    with pytest.raises(HTTPException) as error:
        call()
    assert error.value.status_code == status_code
    assert text in error.value.detail
    assert facts() == before


def test_seed_has_start_facts() -> None:
    assert [fact.text for fact in facts()] == START_FACTS
    assert all(
        (fact.created_turn, fact.revoked_turn, fact.source_action_id) == (0, None, None)
        for fact in facts()
    )


def test_fact_from_a_successful_action(monkeypatch: pytest.MonkeyPatch) -> None:
    won, lost, pending, _ = add_actions()
    decide(monkeypatch, won, 12)
    decide(monkeypatch, lost, 2)
    fact = add_fact("  Hamnen har ström ", won)
    assert (fact.text, fact.source_action_id, fact.created_turn) == ("Hamnen har ström", won, 1)
    assert_refused(lambda: add_fact("Nej", lost), "lyckad handling", 409)
    assert_refused(lambda: add_fact("Nej", pending), "inte avgjord")
    assert_refused(lambda: add_fact("Nej", 999), "finns inte", 404)
    other = create_scenario(ScenarioCreate(title="Eget"))
    wrong = FactCreate(text="Nej", source_action_id=won)
    assert_refused(lambda: create_fact(other.id, wrong, GM), "annat scenario")


@pytest.mark.parametrize("text", ["", "   ", "x" * 121])
def test_invalid_text_is_refused(text: str) -> None:
    FactCreate(text="x" * 120)
    with pytest.raises(ValidationError):
        FactCreate(text=text)


def test_revoke_and_reset(monkeypatch: pytest.MonkeyPatch) -> None:
    won, lost, *_ = add_actions()
    decide(monkeypatch, won, 12)
    decide(monkeypatch, lost, 2)
    start = facts()[0]
    add_fact("Elen är tillbaka", won)
    assert_refused(
        lambda: revoke_fact(start.id, GM, FactRevoke(action_id=lost)), "lyckad handling", 409
    )
    revoked = revoke_fact(start.id, GM, FactRevoke(action_id=won))
    assert (revoked.revoked_turn, revoked.revoked_by_action_id) == (1, won)
    assert_refused(lambda: revoke_fact(start.id, GM), "redan upphävt")
    assert revoke_fact(facts()[1].id, GM).revoked_by_action_id is None  # av spelledaren
    reset(1)
    assert [(fact.text, fact.revoked_turn, fact.revoked_by_action_id) for fact in facts()] == [
        (text, None, None) for text in START_FACTS
    ]


def test_supporting_facts_must_be_valid() -> None:
    power, bridge, _ = facts()
    revoke_fact(power.id, GM)
    assert_refused(lambda: add_actions([power.id]), "upphävt")
    assert_refused(lambda: add_actions([999]), "finns inte i scenariot")
    action_id = add_actions([bridge.id])[0]
    assert get_scenario(1, GM).actions[0].supporting_fact_ids == [bridge.id]
    assert_refused(
        lambda: update_action(action_id, ActionUpdate(supporting_fact_ids=[power.id]), GM),
        "upphävt",
    )
    # Upphävs faktumet senare finns hänvisningen kvar, och andra fält går att ändra.
    revoke_fact(bridge.id, GM)
    changed = update_action(action_id, ActionUpdate(counter_arguments="Nej"), GM)
    assert changed.supporting_fact_ids == [bridge.id]
    changed = update_action(action_id, ActionUpdate(supporting_fact_ids=[]), GM)
    assert changed.supporting_fact_ids == []


def test_facts_from_another_scenario_are_refused() -> None:
    other = create_scenario(ScenarioCreate(title="Eget"))
    foreign = create_fact(other.id, FactCreate(text="Annat spel"), GM)
    assert_refused(lambda: add_actions([foreign.id]), "finns inte i scenariot")


def test_delete_only_in_the_current_turn(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_refused(lambda: delete_fact(facts()[0].id, GM), "aktuella draget")
    old, typo, used = add_fact("Gammalt"), add_fact("Felskrivt"), add_fact("Används")
    assert delete_fact(typo.id, GM) == typo
    assert typo not in facts()
    for action_id in add_actions([used.id]):
        decide(monkeypatch, action_id, 12)
    assert_refused(lambda: delete_fact(used.id, GM), "hänvisar till")
    next_turn(1)
    assert_refused(lambda: delete_fact(old.id, GM), "aktuella draget")


def test_report_has_new_and_revoked_facts_per_turn(monkeypatch: pytest.MonkeyPatch) -> None:
    first = add_fact("Nytt i drag 1")
    play_turn(monkeypatch)
    revoked = revoke_fact(first.id, GM)
    second = add_fact("Nytt i drag 2")
    report = get_report(1, GM)
    assert [(turn.turn, turn.new_facts, turn.revoked_facts) for turn in report.turns] == [
        (1, [revoked], []),
        (2, [second], [revoked]),
    ]
    assert report.facts == facts()


def test_advisor_gets_the_facts_of_the_turn(monkeypatch: pytest.MonkeyPatch) -> None:
    bridge = facts()[1]
    action_id = add_actions([bridge.id])[0]
    for pending in get_scenario(1, GM).actions:
        decide(monkeypatch, pending.id, 12)
    next_turn(1)
    revoke_fact(bridge.id, GM)
    add_fact("Hamnen har ström")
    with db.open_db() as connection:
        action = fetch_action(connection, action_id)
        prompt = build_advice_prompt(connection, action)
    assert "## Gällande fakta\n" + "\n".join(START_FACTS) in prompt
    assert "## Fakta som aktören hänvisar till\nBron är öppen\n" in prompt
    assert "Hamnen har ström" not in prompt


def test_older_database_is_migrated(monkeypatch: pytest.MonkeyPatch) -> None:
    add_actions()
    own = create_scenario(ScenarioCreate(title=db.read_example()["title"]))
    with db.open_db() as connection:
        connection.execute("ALTER TABLE scenarios DROP COLUMN map_template")
        connection.execute("DROP TABLE facts")
        connection.execute("ALTER TABLE actions DROP COLUMN supporting_fact_ids")
    use_old_title()
    db.init_db()
    db.init_db()  # ska inte ge dubbla startfakta
    assert [fact.text for fact in facts()] == START_FACTS
    assert get_scenario(1, GM).actions[0].supporting_fact_ids == []
    assert get_scenario(own.id, GM).facts == []

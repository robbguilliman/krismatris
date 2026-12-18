"""Tester för lägesindikatorer. Endpoint-funktionerna anropas direkt, med tillfällig databas."""

from pathlib import Path

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

import db
import main
from roles import GM

TRUST, POWER, WORRY = 1, 2, 3  # indikatorernas id i exempelscenariot


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Exempelscenariot i en egen databas, så att det riktiga spelet inte rörs."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.init_db()
    db.seed_db()


def values() -> list[int]:
    return [indicator.value for indicator in main.get_scenario(1, GM).indicators]


def change(indicator_id: int, delta: int, action_id: int | None = None) -> main.IndicatorChange:
    return main.create_indicator_change(
        indicator_id,
        main.IndicatorChangeCreate(delta=delta, reason="Därför", action_id=action_id),
    )


def add_actions() -> list[int]:
    """Lägger en handling per aktör avslöjar dem och returnerar deras id."""
    action_ids = [
        main.create_action(1, main.ActionCreate(actor_id=actor.id, description="Gör något"), GM).id
        for actor in main.get_scenario(1, GM).actors
    ]
    main.reveal_actions(1)
    return action_ids


def decide(monkeypatch: pytest.MonkeyPatch, action_id: int, roll: int = 12) -> None:
    monkeypatch.setattr(main, "roll_2d6", lambda: roll)
    main.adjudicate_action(action_id, main.AdjudicateRequest())


def finish_turn(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    action_ids = add_actions()
    for action_id in action_ids:
        decide(monkeypatch, action_id)
    main.next_turn(1)
    return action_ids


def assert_refused(call, text: str, status_code: int = 400) -> None:
    before = main.get_scenario(1, GM).indicators
    with pytest.raises(HTTPException) as error:
        call()
    assert error.value.status_code == status_code
    assert text in error.value.detail
    assert main.get_scenario(1, GM).indicators == before


def test_seed_has_three_indicators() -> None:
    assert [
        (item.name, item.value, item.higher_is_better)
        for item in main.get_scenario(1, GM).indicators
    ] == [
        ("Förtroende för kommunen", 6, True),
        ("Elförsörjning", 4, True),
        ("Oro bland invånarna", 5, False),
    ]


def test_change_within_the_limits() -> None:
    first = change(POWER, 2)
    second = change(POWER, -1)
    indicator = main.get_scenario(1, GM).indicators[1]
    assert (indicator.value, indicator.start_value) == (5, 4)
    assert indicator.changes == [first, second]
    assert (first.turn, first.action_id, first.reason) == (1, None, "Därför")


def test_change_outside_the_limits_is_refused() -> None:
    for delta in (2, 2):
        change(TRUST, delta)
        change(POWER, -delta)
    assert values() == [10, 0, 5]  # gränserna själva går bra
    assert_refused(lambda: change(TRUST, 1), "mellan 0 och 10")
    assert_refused(lambda: change(POWER, -1), "mellan 0 och 10")


@pytest.mark.parametrize("delta", [0, 3, -3])
def test_invalid_delta_is_refused(delta: int) -> None:
    with pytest.raises(ValidationError):
        main.IndicatorChangeCreate(delta=delta, reason="Därför")


@pytest.mark.parametrize("reason", ["", "   ", "x" * 121])
def test_invalid_reason_is_refused(reason: str) -> None:
    main.IndicatorChangeCreate(delta=1, reason="x" * 120)
    with pytest.raises(ValidationError):
        main.IndicatorChangeCreate(delta=1, reason=reason)


def test_action_must_be_decided_and_from_this_turn(monkeypatch: pytest.MonkeyPatch) -> None:
    failed, pending, *rest = add_actions()
    decide(monkeypatch, failed, roll=2)
    assert change(WORRY, 1, failed).action_id == failed  # även ett misslyckande påverkar
    assert_refused(lambda: change(WORRY, 1, pending), "inte avgjord")
    assert_refused(lambda: change(WORRY, 1, 999), "finns inte", 404)
    assert_refused(lambda: change(999, 1), "finns inte", 404)
    other = main.create_scenario(main.ScenarioCreate(title="Eget"))
    own = main.create_indicator(other.id, main.IndicatorCreate(name="Eget"))
    assert_refused(lambda: change(own.id, 1, failed), "annat scenario")
    for action_id in (pending, *rest):
        decide(monkeypatch, action_id)
    main.next_turn(1)
    assert_refused(lambda: change(WORRY, 1, failed), "aktuella draget")


def test_delete_only_in_the_current_turn(monkeypatch: pytest.MonkeyPatch) -> None:
    old = change(POWER, 2)
    finish_turn(monkeypatch)
    typo = change(POWER, 1)
    assert main.delete_indicator_change(typo.id) == typo
    assert values() == [6, 6, 5]
    assert_refused(lambda: main.delete_indicator_change(old.id), "aktuella draget")
    assert_refused(lambda: main.delete_indicator_change(typo.id), "finns inte", 404)


def test_delete_may_not_leave_the_scale() -> None:
    down = change(POWER, -2)
    for delta in (2, 2, 2, 2):
        change(POWER, delta)
    assert_refused(lambda: main.delete_indicator_change(down.id), "senaste ändringen först")


def test_reset_restores_start_values(monkeypatch: pytest.MonkeyPatch) -> None:
    first, *_ = add_actions()
    decide(monkeypatch, first)
    change(TRUST, -2, first)
    change(WORRY, 2)
    main.reset(1)
    assert values() == [6, 4, 5]
    assert all(indicator.changes == [] for indicator in main.get_scenario(1, GM).indicators)


def test_report_has_the_value_after_each_turn(monkeypatch: pytest.MonkeyPatch) -> None:
    def history() -> list[list[int]]:
        return [[point.value for point in item.values] for item in main.get_report(1, GM).indicators]

    assert history() == [[6], [4], [5]]  # bara startläget
    change(POWER, 2)
    change(POWER, -1)
    finish_turn(monkeypatch)
    finish_turn(monkeypatch)  # inget ändras i drag 2
    change(WORRY, -2)
    assert history() == [[6, 6, 6, 6], [4, 5, 5, 5], [5, 5, 5, 3]]
    report = main.get_report(1, GM)
    assert [point.turn for point in report.indicators[0].values] == [0, 1, 2, 3]
    assert [turn.turn for turn in report.turns] == [1, 2, 3]


def test_own_scenario_gets_at_most_three_before_the_first_action() -> None:
    own = main.create_scenario(main.ScenarioCreate(title="Eget")).id
    assert main.get_scenario(own, GM).indicators == []
    for name in ("A", "B", "C"):
        created = main.create_indicator(own, main.IndicatorCreate(name=name, start_value=8))
        assert (created.name, created.value, created.max_value) == (name, 8, 10)
    with pytest.raises(HTTPException, match="högst 3"):
        main.create_indicator(own, main.IndicatorCreate(name="D"))

    late = main.create_scenario(main.ScenarioCreate(title="Sent")).id
    actor = main.create_actor(late, main.ActorCreate(name="A", color="#ffffff"))
    main.create_action(late, main.ActionCreate(actor_id=actor.id, description="Gör något"), GM)
    with pytest.raises(HTTPException, match="första handlingen"):
        main.create_indicator(late, main.IndicatorCreate(name="För sent"))
    for wrong in ({"name": "x" * 31}, {"name": " "}, {"name": "A", "start_value": 11}):
        with pytest.raises(ValidationError):
            main.IndicatorCreate(**wrong)


def test_older_database_is_migrated() -> None:
    own = main.create_scenario(main.ScenarioCreate(title=db.SEED_SCENARIO["title"])).id
    with db.open_db() as connection:
        connection.execute("DROP TABLE indicator_changes")
        connection.execute("DROP TABLE indicators")
    db.init_db()
    db.init_db()  # ska inte ge dubbla indikatorer
    assert values() == [6, 4, 5]
    assert main.get_scenario(own, GM).indicators == []

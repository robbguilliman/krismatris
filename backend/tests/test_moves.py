"""Tester för förflyttningar. Endpoint-funktionerna anropas direkt, med en tillfällig databas."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import HTTPException

import db
from models import ActionCreate, ActorCreate, AdjudicateRequest, ScenarioCreate, Token, TokenUpdate
from roles import GM
from routers.actions import adjudicate_action, create_action
from routers.actors import create_actor
from routers.gm import reveal_actions
from routers.map import update_token
from routers.scenarios import create_scenario, get_report, get_scenario, next_turn, reset
from vastero import start_vastero

NORTH = {"x": 50, "y": 20}  # Norra byarna
HARBOUR = {"x": 50, "y": 85}  # Hamnen
OUTSIDE = {"x": 2, "y": 2}


@pytest.fixture(autouse=True)
def scenario_id(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[int]:
    """Exempelscenariot i en egen databas, så att det riktiga spelet inte rörs."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.init_db()
    start_vastero()
    yield 1


def token_id(label: str = "Reparationslag 1") -> int:
    return next(token.id for token in get_scenario(1, GM).tokens if token.label == label)


def move(position: dict[str, float], action_id: int | None = None) -> Token:
    return update_token(token_id(), TokenUpdate(**position, action_id=action_id), GM)


def add_actions(scenario_id: int = 1) -> list[int]:
    """Lägger en handling per aktör, avslöjar dem och returnerar deras id."""
    action_ids = [
        create_action(
            scenario_id, ActionCreate(actor_id=actor.id, description="Gör något"), GM
        ).id
        for actor in get_scenario(scenario_id, GM).actors
    ]
    if len(action_ids) > 1:  # ett scenario med en aktör går inte att spela
        reveal_actions(scenario_id)
    return action_ids


def decide(action_id: int) -> None:
    adjudicate_action(action_id, AdjudicateRequest())


def assert_refused(
    position: dict[str, float], action_id: int | None, text: str, status_code: int = 400
) -> None:
    """Flytten nekas, markören står kvar och inget loggas."""
    before = get_scenario(1, GM)
    with pytest.raises(HTTPException) as error:
        move(position, action_id)
    assert error.value.status_code == status_code
    assert text in error.value.detail
    after = get_scenario(1, GM)
    assert (after.tokens, after.moves) == (before.tokens, before.moves)


def test_setup_is_free_and_not_logged() -> None:
    assert move(NORTH).y == 20
    assert get_scenario(1, GM).moves == []


def test_move_before_decision_is_refused() -> None:
    add_actions()
    assert_refused(NORTH, None, "efter att en handling har avgjorts", 409)


def test_neutral_tokens_follow_the_same_rule() -> None:
    add_actions()
    with pytest.raises(HTTPException):
        update_token(token_id("Strömavbrott (norr)"), TokenUpdate(**NORTH), GM)


def test_move_after_decision_is_logged_with_zones() -> None:
    action_id = add_actions()[0]
    decide(action_id)
    move(NORTH, action_id)
    move(OUTSIDE)
    moves = get_scenario(1, GM).moves
    assert [(m.action_id, m.turn, m.from_zone, m.to_zone) for m in moves] == [
        (action_id, 1, "Kraftstationen", "Norra byarna"),
        (None, 1, "Norra byarna", "utanför zonerna"),
    ]
    assert get_report(1, GM).turns[0].moves == moves


def test_move_within_a_zone_is_not_logged() -> None:
    action_id = add_actions()[0]
    decide(action_id)
    move(NORTH, action_id)
    move({"x": 55, "y": 22}, action_id)
    assert len(get_scenario(1, GM).moves) == 1


def test_undecided_action_is_refused() -> None:
    first, second, *_ = add_actions()
    decide(first)
    assert_refused(NORTH, second, "avgjord handling")


def test_unknown_action_is_refused() -> None:
    assert_refused(NORTH, 999, "avgjord handling")  # även under uppställningen
    decide(add_actions()[0])
    assert_refused(NORTH, 999, "avgjord handling")


def test_action_from_another_scenario_is_refused() -> None:
    other = create_scenario(ScenarioCreate(title="Annat")).id
    for name in ("A", "B"):
        create_actor(other, ActorCreate(name=name, color="#3b82f6"))
    other_action = add_actions(other)[0]
    decide(other_action)
    decide(add_actions()[0])
    assert_refused(NORTH, other_action, "avgjord handling")


def test_next_turn_locks_the_tokens_again() -> None:
    action_ids = add_actions()
    for action_id in action_ids:
        decide(action_id)
    next_turn(1)
    assert_refused(NORTH, None, "efter att en handling har avgjorts", 409)
    decide(add_actions()[0])
    assert_refused(NORTH, action_ids[0], "i det här draget")


def test_reset_clears_moves_and_opens_setup() -> None:
    action_id = add_actions()[0]
    decide(action_id)
    move(NORTH, action_id)
    reset(1)
    assert get_scenario(1, GM).moves == []
    assert move(HARBOUR).y == 85


def test_neutral_token_can_move_in_step_1_of_next_turn() -> None:
    """I steg 1 (Läget) av drag 2+ får neutrala markörer flyttas utan regelbrott, t.ex. vid händelsekort."""
    for action_id in add_actions():
        decide(action_id)
    next_turn(1)
    # Aktörsmarkörer är fortfarande låsta, men neutral markör får flyttas och loggas i drag 2.
    assert_refused(NORTH, None, "efter att en handling har avgjorts", 409)
    moved = update_token(token_id("Strömavbrott (norr)"), TokenUpdate(**HARBOUR), GM)
    assert moved.y == 85
    moves = get_scenario(1, GM).moves
    assert len(moves) == 1 and moves[0].turn == 2 and moves[0].action_id is None
    # Så snart dragets handlingar börjat läggas följer neutrala markörer vanliga flyttregeln igen.
    add_actions()
    with pytest.raises(HTTPException):
        update_token(token_id("Strömavbrott (norr)"), TokenUpdate(**NORTH), GM)

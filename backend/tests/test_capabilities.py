"""Tester för förmågekorten. Endpoint-funktionerna anropas direkt, med en tillfällig databas."""

from pathlib import Path

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

import db
from models import (
    MAX_CAPABILITIES,
    Action,
    ActionCreate,
    ActorCreate,
    AdjudicateRequest,
    Capability,
    CapabilityCreate,
    ScenarioCreate,
)
from roles import GM
from routers.actions import adjudicate_action, create_action
from routers.actors import create_actor
from routers.cards import create_capability
from routers.gm import reveal_actions
from vastero import start_vastero
from routers.scenarios import create_scenario, get_report, get_scenario, next_turn, reset


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Exempelscenariot i en egen databas, så att det riktiga spelet inte rörs."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.init_db()
    start_vastero()


def card(name: str) -> Capability:
    actors = get_scenario(1, GM).actors
    return next(card for actor in actors for card in actor.capabilities if card.name == name)


def add_actions() -> dict[str, int]:
    """Lägger och avslöjar en handling per aktör. Nyckeln är namnet, värdet handlingens id."""
    action_ids = {
        actor.name: create_action(
            1, ActionCreate(actor_id=actor.id, description="Gör något"), GM
        ).id
        for actor in get_scenario(1, GM).actors
    }
    reveal_actions(1)
    return action_ids


def decide(
    action_id: int, *names: str, strong_pro: int = 0, strong_counter: int = 0
) -> Action:
    request = AdjudicateRequest(
        strong_pro=strong_pro,
        strong_counter=strong_counter,
        capability_ids=[card(name).id for name in names],
    )
    return adjudicate_action(action_id, request)


def assert_refused(
    action_id: int, request: AdjudicateRequest, text: str, status_code: int = 400
) -> None:
    """Avgörandet nekas, och varken handlingen eller korten ändras."""
    before = get_scenario(1, GM)
    with pytest.raises(HTTPException) as error:
        adjudicate_action(action_id, request)
    assert error.value.status_code == status_code
    assert text in error.value.detail
    assert get_scenario(1, GM) == before


def next_turn_for_kraftbolaget() -> int:
    """Avgör resten av draget, går vidare och lägger nya handlingar."""
    for action in get_scenario(1, GM).actions:
        if action.roll is None:
            decide(action.id)
    next_turn(1)
    return add_actions()["Kraftbolaget"]


def test_seed_gives_three_cards_per_actor() -> None:
    actors = get_scenario(1, GM).actors
    assert [len(actor.capabilities) for actor in actors] == [3, 3, 3, 3]
    for actor in actors:
        assert sorted((c.kind, c.value, c.uses, c.uses_left) for c in actor.capabilities) == [
            ("bonus", 1, 1, 1),
            ("bonus", 2, 1, 1),
            ("privileged", 1, None, None),
        ]
        assert all(c.in_hand and c.deck == "core" and c.text for c in actor.capabilities)


def test_two_cards_are_added_and_logged() -> None:
    action = decide(add_actions()["Kraftbolaget"], "Nätägare", "Reservaggregat", strong_counter=1)
    assert (action.argument_modifier, action.ability_modifier, action.modifier) == (-1, 3, 2)
    assert [(c.name, c.value) for c in action.capabilities] == [
        ("Nätägare", 1),
        ("Reservaggregat", 2),
    ]
    assert get_report(1, GM).turns[0].actions[1] == action
    with db.open_db() as connection:  # den gamla kolumnen skrivs inte längre
        row = connection.execute("SELECT * FROM actions WHERE id = ?", (action.id,)).fetchone()
        assert row["ability_modifier"] is None


def test_bonus_card_is_spent_after_one_use() -> None:
    decide(add_actions()["Kraftbolaget"], "Reservaggregat")
    assert card("Reservaggregat").uses_left == 0
    request = AdjudicateRequest(capability_ids=[card("Reservaggregat").id])
    assert_refused(next_turn_for_kraftbolaget(), request, "Reservaggregat är förbrukat", 409)


def test_privileged_card_can_be_used_again() -> None:
    decide(add_actions()["Kraftbolaget"], "Nätägare")
    assert card("Nätägare").uses_left is None
    assert decide(next_turn_for_kraftbolaget(), "Nätägare").modifier == 1


def test_cards_that_may_not_be_used_are_refused() -> None:
    action_id = add_actions()["Kraftbolaget"]
    own = card("Nätägare").id
    for capability_ids, text in [
        ([card("Förstasida").id], "Förstasida tillhör en annan aktör"),
        ([999], "finns inte"),
        ([own, own], "valt två gånger"),
    ]:
        request = AdjudicateRequest(capability_ids=capability_ids)
        assert_refused(action_id, request, text)


def test_card_not_in_hand_is_refused() -> None:
    with db.open_db() as connection:
        connection.execute("UPDATE capabilities SET in_hand = 0 WHERE name = 'Nätägare'")
    request = AdjudicateRequest(capability_ids=[card("Nätägare").id])
    assert_refused(add_actions()["Kraftbolaget"], request, "inte kortet Nätägare på handen")


def test_card_without_effect_is_refused() -> None:
    action_id = add_actions()["Kraftbolaget"]
    both = [card("Nätägare").id, card("Reservaggregat").id]
    for strong_pro, capability_ids in [(3, both[:1]), (2, both)]:
        request = AdjudicateRequest(strong_pro=strong_pro, capability_ids=capability_ids)
        assert_refused(action_id, request, "ingen effekt")


def test_total_is_capped_once() -> None:
    # 5 motargument och +3 från korten blir -2. Begränsning i två steg skulle ge 0.
    action = decide(add_actions()["Kraftbolaget"], "Nätägare", "Reservaggregat", strong_counter=5)
    assert (action.argument_modifier, action.ability_modifier, action.modifier) == (-5, 3, -2)


def test_reset_makes_the_cards_unused() -> None:
    decide(add_actions()["Kraftbolaget"], "Reservaggregat")
    reset(1)
    assert card("Reservaggregat").uses_left == 1
    decide(add_actions()["Kraftbolaget"], "Reservaggregat")


def test_create_capability_for_own_scenario() -> None:
    scenario = create_scenario(ScenarioCreate(title="Eget"))
    actor = create_actor(
        scenario.id, ActorCreate(name="Regionen", color="#123456", ability="Helikopter")
    )
    # Texten i fältet Förmåga blir ett bonuskort.
    assert [(c.name, c.kind, c.value, c.uses) for c in actor.capabilities] == [
        ("Helikopter", "bonus", 1, 1)
    ]
    new = CapabilityCreate(name="Expert", text="Vård", kind="privileged", value=2)
    for _ in range(MAX_CAPABILITIES - 1):
        created = create_capability(scenario.id, actor.id, new)
    assert (created.name, created.value, created.uses_left) == ("Expert", 2, None)
    with pytest.raises(HTTPException, match="högst 4"):
        create_capability(scenario.id, actor.id, new)
    with pytest.raises(HTTPException, match="finns inte i scenariot"):
        create_capability(1, actor.id, new)


@pytest.mark.parametrize(
    "wrong",
    [
        {"name": "x" * 31},
        {"name": "  "},
        {"text": "x" * 121},
        {"value": 0},
        {"value": 4},
        {"kind": "annat"},
        {"kind": "privileged", "uses": 2},
    ],
)
def test_invalid_capability_is_refused(wrong: dict[str, str | int]) -> None:
    valid = {"name": "x" * 30, "text": "x" * 120, "kind": "bonus", "value": 3}
    assert CapabilityCreate(**valid).uses == 1
    with pytest.raises(ValidationError):
        CapabilityCreate(**{**valid, **wrong})


@pytest.mark.parametrize(
    ("ability", "expected"),
    [
        ("Krisstab: samlar resurser", ("Krisstab", "samlar resurser")),
        ("Helikopter", ("Helikopter", "")),
        (
            "Kan snabbt ta in experter från andra regioner",
            ("Kan snabbt ta in experter…", "Kan snabbt ta in experter från andra regioner"),
        ),
        ("x" * 40, ("x" * 29 + "…", "x" * 40)),
    ],
)
def test_split_ability(ability: str, expected: tuple[str, str]) -> None:
    assert db.split_ability(ability) == expected


def test_old_ability_becomes_a_card() -> None:
    """Gör exempelscenariot till en äldre databas, med en använd och en oanvänd förmåga."""
    action_ids = add_actions()
    for action_id in action_ids.values():
        decide(action_id)
    with db.open_db() as connection:
        connection.execute("DROP TABLE action_capabilities")
        connection.execute("DROP TABLE capabilities")
        connection.execute("UPDATE actors SET ability = 'Krisstab: samlar resurser' WHERE id = 1")
        connection.execute("UPDATE actors SET ability = 'Reservaggregat' WHERE id = 2")
        connection.execute(
            "UPDATE actions SET ability_modifier = 1, modifier = 1 WHERE id = ?",
            (action_ids["Västerö kommun"],),
        )
    db.init_db()
    db.init_db()  # ska inte ge dubbla kort
    actors = get_scenario(1, GM).actors
    cards = [[(c.name, c.text, c.value, c.uses_left) for c in a.capabilities] for a in actors]
    assert cards == [
        [("Krisstab", "samlar resurser", 1, 0)],  # redan använd
        [("Reservaggregat", "", 1, 1)],
        [],
        [],
    ]
    # Den gamla handlingen visas som förut: +1 räknas en gång.
    old = get_report(1, GM).turns[0].actions[0]
    assert (old.modifier, old.ability_modifier) == (1, 1)
    assert [(c.name, c.value) for c in old.capabilities] == [("Krisstab", 0)]

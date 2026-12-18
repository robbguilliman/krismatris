"""Tester för spelreglerna. Utfallet testas alltid med ett bestämt slag."""

import random

import pytest

from game_logic import Modifier, ability_has_effect, adjudicate, roll_2d6, total_modifier


@pytest.mark.parametrize(
    ("roll", "modifier", "expected"),
    [
        (7, 0, True),  # precis på gränsen
        (6, 0, False),  # precis under gränsen
        (5, 2, True),  # bra argument räddar ett lågt slag
        (8, -2, False),  # motargument fäller ett bra slag
        (8, 0, True),  # Kraftbolaget i exempelscenariot
        (9, 1, True),  # Påverkansaktören i exempelscenariot
    ],
)
def test_adjudicate(roll: int, modifier: int, expected: bool) -> None:
    assert adjudicate(roll, modifier) is expected


@pytest.mark.parametrize(
    ("strong_pro", "strong_counter", "card_effect", "use_ability", "uncapped", "total"),
    [
        (0, 0, 0, False, 0, 0),
        (2, 1, 0, False, 1, 1),
        (1, 2, 0, False, -1, -1),
        (6, 5, 0, False, 1, 1),  # skillnaden räknas, inte antalet argument
        (1, 0, 1, True, 3, 3),  # alla delar räknas
        (5, 0, 0, False, 5, 3),  # begränsas uppåt
        (0, 5, 0, False, -5, -3),  # begränsas nedåt
        (5, 0, -2, True, 4, 3),  # begränsas bara en gång, på slutet
        (5, 0, -2, False, 3, 3),
        (0, 5, 2, True, -2, -2),  # samma sak nedåt
    ],
)
def test_total_modifier(
    strong_pro: int,
    strong_counter: int,
    card_effect: int,
    use_ability: bool,
    uncapped: int,
    total: int,
) -> None:
    result = total_modifier(strong_pro, strong_counter, card_effect, use_ability)
    assert (result.uncapped, result.total) == (uncapped, total)


def test_total_modifier_returns_the_parts() -> None:
    assert total_modifier(5, 0, -2, use_ability=True) == Modifier(
        argument=5, card=-2, ability=1, uncapped=4, total=3
    )


@pytest.mark.parametrize(
    ("strong_pro", "strong_counter", "card_effect", "expected"),
    [
        (2, 0, 0, True),  # +2 blir +3
        (3, 0, 0, False),  # redan +3
        (5, 0, -2, False),  # redan +3 efter kortet
        (5, 0, -3, True),
        (0, 3, 0, True),  # -3 blir -2
        (0, 4, 0, False),  # -4 blir -3, som begränsningen ändå ger
    ],
)
def test_ability_has_effect(
    strong_pro: int, strong_counter: int, card_effect: int, expected: bool
) -> None:
    assert ability_has_effect(strong_pro, strong_counter, card_effect) is expected


def test_card_can_change_the_outcome() -> None:
    assert adjudicate(6, total_modifier(0, 0, 0, use_ability=False).total) is False
    assert adjudicate(6, total_modifier(0, 0, 1, use_ability=False).total) is True


def test_roll_2d6_stays_between_2_and_12() -> None:
    rng = random.Random(1)  # fast startvärde: samma slag varje gång
    rolls = {roll_2d6(rng) for _ in range(1000)}
    assert rolls == set(range(2, 13))


def test_roll_2d6_can_be_controlled() -> None:
    assert roll_2d6(random.Random(42)) == roll_2d6(random.Random(42))


def test_roll_2d6_works_without_rng() -> None:
    assert 2 <= roll_2d6() <= 12

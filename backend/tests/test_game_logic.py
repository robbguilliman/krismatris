"""Tester för spelreglerna. Utfallet testas alltid med ett bestämt slag."""

import random

import pytest

from game_logic import adjudicate, calculate_modifier, roll_2d6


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
    ("strong_pro", "strong_counter", "expected"),
    [
        (0, 0, 0),
        (2, 1, 1),
        (1, 2, -1),
        (3, 0, 3),
        (5, 0, 3),  # begränsas uppåt
        (0, 5, -3),  # begränsas nedåt
        (6, 5, 1),  # begränsningen gäller skillnaden, inte antalet argument
    ],
)
def test_calculate_modifier(strong_pro: int, strong_counter: int, expected: int) -> None:
    assert calculate_modifier(strong_pro, strong_counter) == expected


def test_roll_2d6_stays_between_2_and_12() -> None:
    rng = random.Random(1)  # fast startvärde: samma slag varje gång
    rolls = {roll_2d6(rng) for _ in range(1000)}
    assert rolls == set(range(2, 13))


def test_roll_2d6_can_be_controlled() -> None:
    assert roll_2d6(random.Random(42)) == roll_2d6(random.Random(42))


def test_roll_2d6_works_without_rng() -> None:
    assert 2 <= roll_2d6() <= 12

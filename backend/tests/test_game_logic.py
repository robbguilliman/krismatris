"""Tester för spelreglerna. Utfallet testas alltid med ett bestämt slag."""

import random

import pytest

from game_logic import (
    Modifier,
    adjudicate,
    capability_has_effect,
    outcome_grade,
    roll_2d6,
    total_modifier,
)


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
    ("strong_pro", "strong_counter", "card_effect", "capabilities", "uncapped", "total"),
    [
        (0, 0, 0, 0, 0, 0),
        (2, 1, 0, 0, 1, 1),
        (1, 2, 0, 0, -1, -1),
        (6, 5, 0, 0, 1, 1),  # skillnaden räknas, inte antalet argument
        (1, 0, 1, 1, 3, 3),  # alla delar räknas
        (0, 1, 0, 3, 2, 2),  # två förmågekort, +2 och +1
        (5, 0, 0, 0, 5, 3),  # begränsas uppåt
        (0, 5, 0, 0, -5, -3),  # begränsas nedåt
        (5, 0, -2, 1, 4, 3),  # begränsas bara en gång, på slutet
        (0, 5, 0, 3, -2, -2),  # samma sak nedåt
    ],
)
def test_total_modifier(
    strong_pro: int,
    strong_counter: int,
    card_effect: int,
    capabilities: int,
    uncapped: int,
    total: int,
) -> None:
    result = total_modifier(strong_pro, strong_counter, card_effect, capabilities)
    assert (result.uncapped, result.total) == (uncapped, total)


def test_total_modifier_returns_the_parts() -> None:
    assert total_modifier(5, 0, -2, 1) == Modifier(
        argument=5, card=-2, capabilities=1, uncapped=4, total=3
    )


@pytest.mark.parametrize(
    ("strong_pro", "strong_counter", "card_effect", "capabilities", "value", "expected"),
    [
        (2, 0, 0, 1, 1, True),  # +2 blir +3
        (2, 0, 0, 2, 2, True),  # +2 blir +3, fast kortet är värt +2
        (3, 0, 0, 1, 1, False),  # redan +3
        (5, 0, -2, 1, 1, False),  # redan +3 efter händelsekortet
        (0, 3, 0, 1, 1, True),  # -3 blir -2
        (0, 4, 0, 1, 1, False),  # -4 blir -3, som begränsningen ändå ger
        (0, 4, 0, 2, 2, True),  # -4 blir -2
        (0, 0, 0, 3, 1, True),  # två kort, +2 och +1: båda behövs för +3
        (2, 0, 0, 3, 1, False),  # +2-kortet räcker ensamt till +3
        (2, 0, 0, 3, 2, False),  # och +1-kortet räcker också ensamt
    ],
)
def test_capability_has_effect(
    strong_pro: int,
    strong_counter: int,
    card_effect: int,
    capabilities: int,
    value: int,
    expected: bool,
) -> None:
    result = capability_has_effect(strong_pro, strong_counter, card_effect, capabilities, value)
    assert result is expected


@pytest.mark.parametrize(
    ("strong_pro", "strong_counter", "gm", "uncapped", "total"),
    [(0, 0, 1, 1, 1), (0, 1, -3, -4, -3), (3, 0, 2, 5, 3), (5, 0, -3, 2, 2)],
)
def test_gm_adjustment_is_part_of_the_capped_sum(
    strong_pro: int, strong_counter: int, gm: int, uncapped: int, total: int
) -> None:
    result = total_modifier(strong_pro, strong_counter, 0, 0, gm)
    assert (result.gm, result.uncapped, result.total) == (gm, uncapped, total)


def test_gm_adjustment_can_make_a_card_pointless() -> None:
    assert capability_has_effect(0, 0, 0, 1, 1, gm=2) is True
    assert capability_has_effect(0, 0, 0, 1, 1, gm=3) is False


def test_card_can_change_the_outcome() -> None:
    assert adjudicate(6, total_modifier(0, 0, 0, 0).total) is False
    assert adjudicate(6, total_modifier(0, 0, 1, 0).total) is True


def test_roll_2d6_stays_between_2_and_12() -> None:
    rng = random.Random(1)  # fast startvärde: samma slag varje gång
    rolls = {roll_2d6(rng) for _ in range(1000)}
    assert rolls == set(range(2, 13))


def test_roll_2d6_can_be_controlled() -> None:
    assert roll_2d6(random.Random(42)) == roll_2d6(random.Random(42))


@pytest.mark.parametrize(
    ("roll", "modifier", "expected"),
    [
        (10, 0, "strong_success"),
        (8, 2, "strong_success"),
        (9, 0, "success"),
        (8, 0, "success"),
        (7, 0, "partial_success"),
        (5, 2, "partial_success"),
        (6, 0, "failure"),
        (5, 0, "failure"),
        (4, 0, "setback"),
        (6, -3, "setback"),
    ],
)
def test_outcome_grade(roll: int, modifier: int, expected: str) -> None:
    assert outcome_grade(roll, modifier) == expected
    assert adjudicate(roll, modifier) is (expected in {"strong_success", "success", "partial_success"})


def test_roll_2d6_works_without_rng() -> None:
    assert 2 <= roll_2d6() <= 12

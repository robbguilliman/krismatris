"""Spelregler för matrisspelet. Rena funktioner utan databas."""

import random

MAX_MODIFIER = 3
SUCCESS_THRESHOLD = 7
ABILITY_BONUS = 1


def limit_modifier(modifier: int) -> int:
    """Håller en modifierare inom -3..+3."""
    return max(-MAX_MODIFIER, min(MAX_MODIFIER, modifier))


def calculate_modifier(strong_pro: int, strong_counter: int) -> int:
    """Starka argument för minus starka motargument, begränsat till -3..+3."""
    return limit_modifier(strong_pro - strong_counter)


def add_card_modifier(argument_modifier: int, card_modifier: int) -> int:
    """Lägger till händelsekortens effekt. Summan hålls också inom -3..+3."""
    return limit_modifier(argument_modifier + card_modifier)


def add_ability(modifier: int) -> int:
    """Lägger till aktörens förmåga, +1. Summan hålls också inom -3..+3."""
    return limit_modifier(modifier + ABILITY_BONUS)


def roll_2d6(rng: random.Random | None = None) -> int:
    """Slår två sexsidiga tärningar. Skicka in rng för att styra slaget i tester."""
    if rng is None:
        rng = random.Random()
    return rng.randint(1, 6) + rng.randint(1, 6)


def adjudicate(roll: int, modifier: int) -> bool:
    """Avgör en handling: lyckas om slag + modifierare är minst 7."""
    return roll + modifier >= SUCCESS_THRESHOLD

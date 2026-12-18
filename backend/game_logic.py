"""Spelregler för matrisspelet. Rena funktioner utan databas."""

import random
from dataclasses import dataclass

MAX_MODIFIER = 3
SUCCESS_THRESHOLD = 7
ABILITY_BONUS = 1


@dataclass(frozen=True)
class Modifier:
    """Det som läggs till slaget, med varje del för sig så att den kan visas."""

    argument: int
    card: int
    ability: int
    uncapped: int  # summan före begränsning
    total: int  # summan som läggs till slaget, -3..+3


def limit_modifier(modifier: int) -> int:
    """Håller en modifierare inom -3..+3."""
    return max(-MAX_MODIFIER, min(MAX_MODIFIER, modifier))


def total_modifier(
    strong_pro: int, strong_counter: int, card_effect: int, use_ability: bool
) -> Modifier:
    """Summerar argument, kort och förmåga och begränsar summan en enda gång."""
    argument = strong_pro - strong_counter
    ability = ABILITY_BONUS if use_ability else 0
    uncapped = argument + card_effect + ability
    return Modifier(argument, card_effect, ability, uncapped, limit_modifier(uncapped))


def ability_has_effect(strong_pro: int, strong_counter: int, card_effect: int) -> bool:
    """False när begränsningen gör att slutsumman blir densamma med och utan förmågan."""
    without = total_modifier(strong_pro, strong_counter, card_effect, use_ability=False)
    with_ability = total_modifier(strong_pro, strong_counter, card_effect, use_ability=True)
    return with_ability.total != without.total


def roll_2d6(rng: random.Random | None = None) -> int:
    """Slår två sexsidiga tärningar. Skicka in rng för att styra slaget i tester."""
    if rng is None:
        rng = random.Random()
    return rng.randint(1, 6) + rng.randint(1, 6)


def adjudicate(roll: int, modifier: int) -> bool:
    """Avgör en handling: lyckas om slag + modifierare är minst 7."""
    return roll + modifier >= SUCCESS_THRESHOLD

"""Spelregler för matrisspelet. Rena funktioner utan databas."""

import random
from dataclasses import dataclass
from typing import Literal

MAX_MODIFIER = 3
SUCCESS_THRESHOLD = 7

OutcomeGrade = Literal["strong_success", "success", "partial_success", "failure", "setback"]


@dataclass(frozen=True)
class Modifier:
    """Det som läggs till slaget, med varje del för sig så att den kan visas."""

    argument: int
    card: int  # händelsekortens effekt
    capabilities: int  # summan av de valda förmågekorten
    uncapped: int  # summan före begränsning
    total: int  # summan som läggs till slaget, -3..+3
    gm: int = 0  # spelledarens justering
    coordination: int = 0  # agy: +1 vid godkänd ömsesidig samordning


def limit_modifier(modifier: int) -> int:
    """Håller en modifierare inom -3..+3."""
    return max(-MAX_MODIFIER, min(MAX_MODIFIER, modifier))


def total_modifier(
    strong_pro: int,
    strong_counter: int,
    card_effect: int,
    capabilities: int,
    gm: int = 0,
    coordination: int = 0,
) -> Modifier:
    """Summerar argument, kort, samordning och spelledarens justering (gm). Summan begränsas en enda gång."""
    argument = strong_pro - strong_counter
    uncapped = argument + card_effect + capabilities + gm + coordination
    return Modifier(
        argument, card_effect, capabilities, uncapped, limit_modifier(uncapped), gm, coordination
    )


def capability_has_effect(
    strong_pro: int,
    strong_counter: int,
    card_effect: int,
    capabilities: int,
    value: int,
    gm: int = 0,
    coordination: int = 0,
) -> bool:
    """False när slutsumman blir densamma utan kortet. value är kortets del av capabilities."""
    chosen = total_modifier(
        strong_pro, strong_counter, card_effect, capabilities, gm, coordination
    )
    without = total_modifier(
        strong_pro, strong_counter, card_effect, capabilities - value, gm, coordination
    )
    return chosen.total != without.total


def roll_2d6(rng: random.Random | None = None) -> int:
    """Slår två sexsidiga tärningar. Skicka in rng för att styra slaget i tester."""
    if rng is None:
        rng = random.Random()
    return rng.randint(1, 6) + rng.randint(1, 6)


def success_chance(modifier: int) -> float:
    """Sannolikheten att 2T6 + modifierare blir minst 7. Räknar alla 36 utfall av två tärningar."""
    wins = sum(
        adjudicate(first + second, modifier) for first in range(1, 7) for second in range(1, 7)
    )
    return wins / 36


def adjudicate(roll: int, modifier: int) -> bool:
    """Avgör en handling: lyckas om slag + modifierare är minst 7."""
    return roll + modifier >= SUCCESS_THRESHOLD


def outcome_grade(roll: int, modifier: int) -> OutcomeGrade:
    """agy: Graderat utfall i fullt läge utifrån 2T6 + modifierare.

    10 eller mer = klar framgång, 8–9 = lyckad, 7 = lyckad med förbehåll,
    5–6 = misslyckad, 4 eller mindre = bakslag.
    """
    total = roll + modifier
    if total >= 10:
        return "strong_success"
    if total >= 8:
        return "success"
    if total == SUCCESS_THRESHOLD:
        return "partial_success"
    if total >= 5:
        return "failure"
    return "setback"

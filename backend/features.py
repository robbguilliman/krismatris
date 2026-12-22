"""Vilka funktioner som är på i varje läge. Reglerna är desamma, grundläget visar bara mindre.

Flytta en funktion genom att ändra listan här och på samma sätt i frontend/src/features.js.
Handlingar, avslöjande, motargument, tärning, berättelse, dolda mål och karta finns alltid.
"""

from typing import Literal

Mode = Literal["grund", "full"]

FEATURES: dict[str, list[Mode]] = {
    "desired_result": ["full"],  # fältet Önskat resultat på handlingen
    "graded_outcome": ["full"],  # agy: fem nivåer på tärningsslaget i fullt läge
    "coordination": ["full"],  # agy: samordnade handlingar (+1 vid godkänd ömsesidig samordning)
    "capabilities": ["full"],  # förmågekort
    "facts": ["full"],  # Läget: fakta och stödjande fakta
    "indicators": ["full"],
    "insights": ["full"],
    "event_deck": ["full"],  # händelsekorten
    "hidden_tokens": ["full"],  # ägaren ser sina obekräftade markörer
    "radar": ["full"],  # radarn på kartan och "Nära"
    "reflections": ["grund", "full"],  # spelarnas svar efter spelet
    "action_items": ["grund", "full"],  # åtgärdslistan
    "odds": ["grund", "full"],  # bilden Gick mot oddsen
    "turn_steps": ["full"],  # stegraden. Utan den visas en enda rad om draget
    "public_timeline": ["grund", "full"],  # tidslinjen på projektorn och hos spelarna
}

# Vad funktionen heter när ett anrop nekas. Bara de som har egna adresser eller fält.
LABELS = {
    "desired_result": "Önskat resultat",
    "coordination": "Samordning",
    "capabilities": "Förmågekort",
    "facts": "Fakta",
    "indicators": "Indikatorer",
    "insights": "Insikter",
    "event_deck": "Händelsekort",
    "hidden_tokens": "Dolda markörer",
    "reflections": "Spelarnas svar",
    "action_items": "Åtgärder",
}


MODE_NAMES: dict[Mode, str] = {"grund": "grundläge", "full": "fullt läge"}


def is_on(mode: Mode, feature: str) -> bool:
    return mode in FEATURES[feature]


def names_of_off(mode: Mode) -> list[str]:
    """Det som saknas i läget, till exempel Fakta. Tom i fullt läge."""
    return [name for feature, name in LABELS.items() if not is_on(mode, feature)]

"""API-adresserna, en fil per område. En ny router läggs till i ROUTERS."""

from routers import (
    actions,
    actors,
    ai,
    cards,
    debrief,
    deck,
    gm,
    guides,
    packages,
    scenarios,
    situation,
    templates,
)
from routers import map as game_map  # map är en inbyggd funktion i Python

ROUTERS = [
    templates.router,
    packages.router,
    scenarios.router,
    gm.router,
    guides.router,
    actors.router,
    actions.router,
    situation.router,
    cards.router,
    game_map.router,
    ai.router,
    deck.router,
    debrief.router,
]

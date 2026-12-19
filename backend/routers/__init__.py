"""API-adresserna, en fil per område. En ny router läggs till i ROUTERS."""

from routers import actions, actors, ai, cards, gm, scenarios, situation
from routers import map as game_map  # map är en inbyggd funktion i Python

ROUTERS = [
    scenarios.router,
    gm.router,
    actors.router,
    actions.router,
    situation.router,
    cards.router,
    game_map.router,
    ai.router,
]

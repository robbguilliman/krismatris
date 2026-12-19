"""AI-rådgivaren: förslag som spelledaren kan använda. Inget sparas."""

import json
import sqlite3

from fastapi import APIRouter, HTTPException

from ai_advisor import (
    Advice,
    AdvisorError,
    NarrativeDraft,
    ask_advisor,
    build_prompt,
    draft_narrative,
)
from db import open_db
from features import is_on
from queries import (
    fetch_action,
    fetch_actions,
    fetch_actors,
    fetch_counters,
    fetch_drawn_cards,
    fetch_facts,
    fetch_scenario,
    fetch_tokens,
    fetch_zones,
    is_adjudicated,
    outcome_name,
)
from roles import GM_ONLY
from zones import zone_name

router = APIRouter()


def build_advice_prompt(connection: sqlite3.Connection, action: sqlite3.Row) -> str:
    """Samlar det som AI-rådgivaren behöver: scenariot, tidigare utfall och dragets kort."""
    scenario = fetch_scenario(connection, action["scenario_id"])
    actors = {row["id"]: row for row in fetch_actors(connection, scenario["id"])}
    earlier = [
        f"Drag {row['turn']}, {actors[row['actor_id']]['name']}: {row['description']} "
        f"({outcome_name(row)}). {row['narrative']}"
        for row in fetch_actions(connection, scenario["id"])
        if row["turn"] < action["turn"]
    ]
    cards = [
        f"{card['title']}: {card['text']}"
        for card in fetch_drawn_cards(connection, scenario["id"])
        if card["drawn_turn"] == action["turn"] and is_on(scenario["mode"], "event_deck")
    ]
    zones = fetch_zones(connection, scenario["id"])
    tokens = []
    for token in fetch_tokens(connection, scenario["id"]):
        if not token["confirmed"]:
            continue  # berättelsen visas på projektorn, så AI:n ska inte känna till markören
        owner = actors[token["actor_id"]]["name"] if token["actor_id"] else "neutral"
        tokens.append(f"{token['label']} ({owner}): {zone_name(zones, token['x'], token['y'])}")
    all_facts = (
        fetch_facts(connection, scenario["id"]) if is_on(scenario["mode"], "facts") else []
    )
    # Läget i handlingens drag, även om berättelsen skrivs senare.
    facts = [
        fact["text"]
        for fact in all_facts
        if fact["created_turn"] <= action["turn"]
        and (fact["revoked_turn"] is None or fact["revoked_turn"] > action["turn"])
    ]
    supporting_ids = json.loads(action["supporting_fact_ids"])
    supporting_facts = [fact["text"] for fact in all_facts if fact["id"] in supporting_ids]
    # Spelledarens fält först, sedan det som spelarna har skrivit själva.
    counters = [action["counter_arguments"]] if action["counter_arguments"] else []
    counters += [
        f"{counter.actor_name}: {counter.text}"
        for counter in fetch_counters(connection, action["id"])
    ]
    return build_prompt(
        scenario,
        actors[action["actor_id"]],
        dict(action) | {"counter_arguments": "\n".join(counters)},
        earlier,
        cards,
        tokens,
        facts,
        supporting_facts,
    )


@router.post("/api/actions/{action_id}/advice", dependencies=GM_ONLY)
def advise_action(action_id: int) -> Advice:
    """Frågar AI-rådgivaren vilka argument som är starka. Inget sparas eller avgörs."""
    with open_db() as connection:
        action = fetch_action(connection, action_id)
        if is_adjudicated(action):
            raise HTTPException(status_code=400, detail="Handlingen är redan avgjord")
        prompt = build_advice_prompt(connection, action)
    # Databasen är stängd här, så att den inte är upptagen medan Claude svarar.
    try:
        return ask_advisor(prompt)
    except AdvisorError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@router.post("/api/actions/{action_id}/narrative-draft", dependencies=GM_ONLY)
def draft_action_narrative(action_id: int) -> NarrativeDraft:
    """Ber AI:n om ett utkast till berättelse. Inget sparas."""
    with open_db() as connection:
        action = fetch_action(connection, action_id)
        if not is_adjudicated(action):
            raise HTTPException(status_code=400, detail="Handlingen är inte avgjord än")
        prompt = build_advice_prompt(connection, action)
    try:
        return draft_narrative(prompt, bool(action["success"]))
    except AdvisorError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

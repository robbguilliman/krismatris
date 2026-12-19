"""AI-rådgivaren: förslag som spelledaren kan använda, modellvalet och vad det har kostat."""

import json
import sqlite3
from collections.abc import Callable

from fastapi import APIRouter, HTTPException

from ai_advisor import (
    Advice,
    AdvisorError,
    NarrativeDraft,
    Question,
    Reply,
    ask_advisor,
    build_prompt,
    build_system,
    draft_narrative,
    read_api_key,
)
from ai_cost import (
    CALL_SIZES,
    MAX_HISTORY_TOKENS,
    MODELS,
    AiKind,
    count_tokens,
    estimate,
    read_budget,
    to_sek,
)
from ai_log import measured_cost, save_judgment, save_usage, spent_in_run, spent_this_month
from db import mark_changed, open_db
from features import is_on
from models import AiModelOption, AiPrice, AiStatus, AiUpdate
from queries import (
    fetch_action,
    fetch_actions,
    fetch_actors,
    fetch_counters,
    fetch_drawn_cards,
    fetch_events,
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


class AdviceAnswer(Advice):
    cost: float  # kronor


class NarrativeAnswer(NarrativeDraft):
    cost: float


def build_advice_prompt(connection: sqlite3.Connection, action: sqlite3.Row) -> str:
    """Samlar det som AI-rådgivaren behöver: scenariot, tidigare drag, och dragets kort och
    händelser. Motiveringarna till spelledarens ingrepp skickas aldrig."""
    scenario = fetch_scenario(connection, action["scenario_id"])
    actors = {row["id"]: row for row in fetch_actors(connection, scenario["id"])}
    all_events = fetch_events(connection, scenario["id"])
    # (drag, text). Inom ett drag kommer händelserna först, sedan handlingarna.
    history = [(event.turn, f"Drag {event.turn}, händelse: {event.text}") for event in all_events]
    history += [
        (
            row["turn"],
            f"Drag {row['turn']}, {actors[row['actor_id']]['name']}: {row['description']} "
            f"({outcome_name(row)}). {row['narrative']}",
        )
        for row in fetch_actions(connection, scenario["id"])
    ]
    history.sort(key=lambda item: item[0])  # behåller ordningen inom ett drag
    earlier = [text for turn, text in history if turn < action["turn"]]
    if count_tokens("\n".join(earlier)) > MAX_HISTORY_TOKENS:
        while earlier and count_tokens("\n".join(earlier)) > MAX_HISTORY_TOKENS:
            earlier.pop(0)  # det äldsta
        earlier.insert(0, "(Det som hände ännu tidigare är utelämnat.)")
    events = [event.text for event in all_events if event.turn == action["turn"]]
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
        events,
        cards,
        tokens,
        facts,
        supporting_facts,
    )


def build_question(connection: sqlite3.Connection, action: sqlite3.Row, kind: AiKind) -> Question:
    """Frågan till modellen som spelledaren har valt. Nekar om AI:n är av eller taket är nått."""
    scenario = fetch_scenario(connection, action["scenario_id"])
    if scenario["ai_model"] == "none":
        raise HTTPException(status_code=400, detail="AI:n är avstängd i den här omgången")
    budget = read_budget()
    if spent_this_month(connection) >= budget:
        raise HTTPException(
            status_code=400,
            detail=f"Månadstaket för AI på {budget:g} kr är nått. Det ändras i backend/.env",
        )
    return Question(
        model=MODELS[scenario["ai_model"]].id,
        system=build_system(kind, scenario),
        prompt=build_advice_prompt(connection, action),
    )


def ask_and_log[Answer](
    scenario_id: int, kind: AiKind, ask: Callable[[], Reply[Answer]]
) -> Reply[Answer]:
    """Frågar AI:n och sparar kostnaden, även för ett svar som inte gick att använda."""
    try:
        reply = ask()
    except AdvisorError as error:
        if error.usage:
            with open_db() as connection:
                save_usage(connection, scenario_id, kind, error.usage)
        raise HTTPException(status_code=503, detail=str(error)) from error
    with open_db() as connection:
        save_usage(connection, scenario_id, kind, reply.usage)
    return reply


@router.post("/api/actions/{action_id}/advice", dependencies=GM_ONLY)
def advise_action(action_id: int) -> AdviceAnswer:
    """Frågar AI-rådgivaren vilka argument som är starka. Inget avgörs. Förslaget sparas bara som
    mätdata, se advisor_judgments."""
    with open_db() as connection:
        action = fetch_action(connection, action_id)
        if is_adjudicated(action):
            raise HTTPException(status_code=400, detail="Handlingen är redan avgjord")
        scenario = fetch_scenario(connection, action["scenario_id"])
        question = build_question(connection, action, "advice")
    # Databasen är stängd här, så att den inte är upptagen medan Claude svarar.
    advice, usage = ask_and_log(scenario["id"], "advice", lambda: ask_advisor(question))
    with open_db() as connection:
        save_judgment(connection, scenario, action, question.model, advice)
    return AdviceAnswer(**advice.model_dump(), cost=to_sek(usage.cost))


@router.post("/api/actions/{action_id}/narrative-draft", dependencies=GM_ONLY)
def draft_action_narrative(action_id: int) -> NarrativeAnswer:
    """Ber AI:n om ett utkast till berättelse. Utkastet sparas inte."""
    with open_db() as connection:
        action = fetch_action(connection, action_id)
        if not is_adjudicated(action):
            raise HTTPException(status_code=400, detail="Handlingen är inte avgjord än")
        question = build_question(connection, action, "narrative")
    draft, usage = ask_and_log(
        action["scenario_id"],
        "narrative",
        lambda: draft_narrative(question, bool(action["success"])),
    )
    return NarrativeAnswer(narrative=draft.narrative, cost=to_sek(usage.cost))


def build_status(connection: sqlite3.Connection, scenario: sqlite3.Row) -> AiStatus:
    """Priset är snittet av de senaste anropen när det finns några, annars ett antagande."""
    material = count_tokens(scenario["ai_background"] + scenario["ai_criteria"])
    options = []
    for key, model in MODELS.items():
        prices = {}
        for kind in CALL_SIZES:
            typical, most = estimate(model.id, kind, material)
            measured = measured_cost(connection, kind, model.id)
            prices[kind] = AiPrice(
                typical=to_sek(typical if measured is None else measured), most=to_sek(most)
            )
        options.append(AiModelOption(key=key, name=model.name, prices=prices))
    return AiStatus(
        model=scenario["ai_model"],
        models=options,
        background=scenario["ai_background"],
        criteria=scenario["ai_criteria"],
        run_cost=spent_in_run(connection, scenario["id"]),
        month_cost=spent_this_month(connection),
        budget=read_budget(),
        has_key=bool(read_api_key()),
    )


@router.get("/api/scenarios/{scenario_id}/ai", dependencies=GM_ONLY)
def get_ai_status(scenario_id: int) -> AiStatus:
    """Modellen, underlaget och kostnaden i omgången."""
    with open_db() as connection:
        return build_status(connection, fetch_scenario(connection, scenario_id))


@router.patch("/api/scenarios/{scenario_id}/ai", dependencies=GM_ONLY)
def update_ai(scenario_id: int, update: AiUpdate) -> AiStatus:
    """Byter modell eller ändrar underlaget i omgången. Mallen påverkas inte."""
    with open_db() as connection:
        fetch_scenario(connection, scenario_id)
        # Kolumnnamnen kommer från AiUpdate, aldrig direkt från användaren.
        for field, value in update.model_dump(exclude_unset=True).items():
            connection.execute(
                f"UPDATE scenarios SET ai_{field} = ? WHERE id = ?", (value, scenario_id)
            )
        mark_changed(connection, scenario_id)
        return build_status(connection, fetch_scenario(connection, scenario_id))

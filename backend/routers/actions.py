"""Handlingar: lägga, ändra, invända mot, avgöra och återöppna."""

import json
import sqlite3

from fastapi import APIRouter, HTTPException

from ai_log import decide_judgment, reopen_judgment
from db import mark_changed, open_db
from game_logic import adjudicate, capability_has_effect, roll_2d6, total_modifier
from models import (
    Action,
    ActionCreate,
    ActionUpdate,
    AdjudicateRequest,
    Motivation,
    PlayerCounter,
    PlayerCounterCreate,
)
from queries import (
    build_action,
    fetch_action,
    fetch_actors,
    fetch_card_effect,
    fetch_counter,
    fetch_counters,
    fetch_scenario,
    fetch_turn_actions,
    is_adjudicated,
    is_revealed,
    is_spent,
    outcome_name,
)
from roles import (
    GM_ONLY,
    PARTICIPANTS,
    PLAYERS_ONLY,
    CurrentRole,
    owns_actor,
    require_own_actor,
    require_own_scenario,
)
from rules import (
    RuleCheck,
    choose_capabilities,
    log_intervention,
    require_all_actors_ready,
    require_counters_open,
    require_facts_valid,
    require_feature,
    require_gm_fields,
    require_not_lapsed,
    require_not_revealed,
    require_revealed,
    require_turn_open,
)

router = APIRouter()

# Fälten på en handling som hör till en funktion, se features.py.
FIELD_FEATURES = {
    "desired_result": "desired_result",
    "supporting_fact_ids": "facts",
    "chosen_capability_ids": "capabilities",
}


def require_fields_on(scenario: sqlite3.Row, fields: dict[str, object]) -> None:
    """Nekar ifyllda fält som är avslagna i omgångens läge."""
    for field, feature in FIELD_FEATURES.items():
        if fields.get(field):
            require_feature(scenario, feature)


@router.post("/api/scenarios/{scenario_id}/actions", status_code=201, dependencies=PARTICIPANTS)
def create_action(scenario_id: int, action: ActionCreate, role: CurrentRole) -> Action:
    """Lägger en handling i scenariots aktuella drag. En spelare bara för sin egen aktör."""
    require_own_scenario(role, scenario_id)
    require_own_actor(role, action.actor_id)
    rules = RuleCheck(action, role)
    if action.counter_arguments:
        require_gm_fields(role, {"counter_arguments"})
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        require_fields_on(scenario, action.model_dump())
        actor_ids = {actor["id"] for actor in fetch_actors(connection, scenario_id)}
        if action.actor_id not in actor_ids:
            raise HTTPException(status_code=400, detail="Aktören finns inte i scenariot")
        require_not_revealed(scenario, role)
        # Avgörs en handling före avslöjandet får de som inte har lagt sin ändå göra det.
        earlier = fetch_turn_actions(connection, scenario_id, scenario["current_turn"])
        is_first = all(row["actor_id"] != action.actor_id for row in earlier)
        if is_revealed(scenario) or not is_first:
            rules.check(require_turn_open, connection, scenario)
        rules.enforce()
        require_facts_valid(connection, scenario_id, action.supporting_fact_ids)
        choose_capabilities(
            connection, scenario_id, action.actor_id, action.chosen_capability_ids
        )
        cursor = connection.execute(
            """INSERT INTO actions (scenario_id, actor_id, turn, description, desired_result,
                                    pro_arguments, counter_arguments, supporting_fact_ids,
                                    chosen_capability_ids)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                scenario_id,
                action.actor_id,
                scenario["current_turn"],
                action.description,
                action.desired_result,
                action.pro_arguments,
                action.counter_arguments,
                json.dumps(action.supporting_fact_ids),
                json.dumps(action.chosen_capability_ids),
            ),
        )
        rules.log(connection, scenario, cursor.lastrowid)
        mark_changed(connection, scenario_id)
        return build_action(connection, fetch_action(connection, cursor.lastrowid))


@router.put("/api/actions/{action_id}", dependencies=PARTICIPANTS)
def update_action(action_id: int, update: ActionUpdate, role: CurrentRole) -> Action:
    """Före avgörandet ändras handlingen, efter avgörandet bara berättelsen."""
    changes = update.model_dump(exclude_unset=True)  # bara fälten som skickades in
    with open_db() as connection:
        action = fetch_action(connection, action_id)
        require_own_actor(role, action["actor_id"])
        require_gm_fields(role, changes.keys())
        require_not_lapsed(action)
        if is_adjudicated(action) and changes.keys() - {"narrative"}:
            raise HTTPException(
                status_code=400, detail="Handlingen är avgjord. Bara berättelsen kan ändras"
            )
        if not is_adjudicated(action) and "narrative" in changes:
            raise HTTPException(
                status_code=400, detail="Berättelsen skrivs när handlingen är avgjord"
            )
        scenario = fetch_scenario(connection, action["scenario_id"])
        if not is_adjudicated(action):
            require_not_revealed(scenario, role)
        require_fields_on(scenario, changes)
        if "supporting_fact_ids" in changes:
            fact_ids = changes["supporting_fact_ids"]
            require_facts_valid(connection, action["scenario_id"], fact_ids)
            changes["supporting_fact_ids"] = json.dumps(fact_ids)
        if "chosen_capability_ids" in changes:
            card_ids = changes["chosen_capability_ids"]
            choose_capabilities(connection, action["scenario_id"], action["actor_id"], card_ids)
            changes["chosen_capability_ids"] = json.dumps(card_ids)
        # Kolumnnamnen kommer från ActionUpdate, aldrig direkt från användaren.
        for column, value in changes.items():
            connection.execute(
                f"UPDATE actions SET {column} = ? WHERE id = ?", (value, action_id)
            )
        mark_changed(connection, action["scenario_id"])
        return build_action(connection, fetch_action(connection, action_id))


@router.post("/api/actions/{action_id}/counters", status_code=201, dependencies=PLAYERS_ONLY)
def create_counter(
    action_id: int, counter: PlayerCounterCreate, role: CurrentRole
) -> PlayerCounter:
    """En spelare skriver ett motargument mot en annan aktörs handling i det aktuella draget."""
    with open_db() as connection:
        action = fetch_action(connection, action_id)
        require_own_scenario(role, action["scenario_id"])
        if role.actor_id == action["actor_id"]:
            raise HTTPException(
                status_code=403, detail="Motargument skrivs mot de andras handlingar"
            )
        scenario = fetch_scenario(connection, action["scenario_id"])
        require_counters_open(connection, scenario, action)
        cursor = connection.execute(
            "INSERT INTO player_counters (action_id, actor_id, text) VALUES (?, ?, ?)",
            (action_id, role.actor_id, counter.text),
        )
        mark_changed(connection, scenario["id"])
        counters = fetch_counters(connection, action_id)
        return next(item for item in counters if item.id == cursor.lastrowid)


@router.delete("/api/counters/{counter_id}", dependencies=PARTICIPANTS)
def delete_counter(counter_id: int, role: CurrentRole) -> PlayerCounter:
    """Den som skrev eller spelledaren tar bort ett motargument innan handlingen är avgjord."""
    with open_db() as connection:
        row = fetch_counter(connection, counter_id)
        if not owns_actor(role, row["actor_id"]):
            raise HTTPException(status_code=403, detail="Motargumentet är skrivet av någon annan")
        action = fetch_action(connection, row["action_id"])
        if is_adjudicated(action):
            raise HTTPException(status_code=400, detail="Handlingen är redan avgjord")
        counters = fetch_counters(connection, action["id"])
        connection.execute("DELETE FROM player_counters WHERE id = ?", (counter_id,))
        mark_changed(connection, action["scenario_id"])
        return next(item for item in counters if item.id == counter_id)


@router.post("/api/actions/{action_id}/adjudicate", dependencies=GM_ONLY)
def adjudicate_action(action_id: int, request: AdjudicateRequest) -> Action:
    """Slår 2T6 + modifierare från argument, händelsekort och förmågekort. Handlingen låses.

    Spelledaren kan justera summan, eller bestämma utfallet utan att något slag görs."""
    with open_db() as connection:
        action = fetch_action(connection, action_id)
        if is_adjudicated(action):
            raise HTTPException(status_code=400, detail="Handlingen är redan avgjord")
        require_not_lapsed(action)
        scenario = fetch_scenario(connection, action["scenario_id"])
        if request.capability_ids:
            require_feature(scenario, "capabilities")
        rules = RuleCheck(request)
        rules.check(require_all_actors_ready, connection, scenario["id"], action["turn"])
        rules.check(require_revealed, scenario)
        adjustment = request.gm_adjustment or 0
        forced = request.forced_outcome
        strong = (request.strong_pro, request.strong_counter)
        card_effect = fetch_card_effect(connection, action)
        chosen = choose_capabilities(
            connection, scenario["id"], action["actor_id"], request.capability_ids, rules
        )
        capability_sum = sum(card.value for card in chosen)
        for card in chosen:
            has_effect = capability_has_effect(
                *strong, card_effect, capability_sum, card.value, adjustment
            )
            if not has_effect and not forced:  # utan slag finns ingen summa att påverka
                raise HTTPException(
                    status_code=400,
                    detail=f"Kortet {card.name} ger ingen effekt: summan blir densamma utan det",
                )

        rules.enforce()

        modifier = total_modifier(*strong, card_effect, capability_sum, adjustment)
        roll = None if forced else roll_2d6()
        success = forced == "success" if forced else adjudicate(roll, modifier.total)
        connection.execute(
            """UPDATE actions SET modifier = ?, argument_modifier = ?, card_modifier = ?,
                                  gm_modifier = ?, roll = ?, success = ?, forced_outcome = ?
               WHERE id = ?""",
            (
                modifier.total,
                modifier.argument,
                modifier.card,
                modifier.gm,
                roll,
                success,
                forced,
                action_id,
            ),
        )
        connection.executemany(
            """INSERT INTO action_capabilities (action_id, capability_id, value, free)
               VALUES (?, ?, ?, ?)""",
            [(action_id, card.id, card.value, is_spent(card)) for card in chosen],
        )
        rules.log(connection, scenario, action_id)
        if adjustment:
            log_intervention(
                connection,
                scenario,
                "justering",
                request.decision_reason,
                f"Justerade summan med {adjustment:+d}",
                action_id,
                adjustment=adjustment,
            )
        if forced:
            log_intervention(
                connection,
                scenario,
                "utan tärning",
                request.decision_reason,
                f"Avgjorde handlingen som {'lyckad' if success else 'misslyckad'} utan tärning",
                action_id,
                forced_outcome=forced,
            )
        decide_judgment(connection, action_id, request)
        mark_changed(connection, scenario["id"])
        return build_action(connection, fetch_action(connection, action_id))


def describe_links(connection: sqlite3.Connection, action_id: int) -> list[str]:
    """Fakta och indikatorändringar som följde av handlingen."""
    facts = connection.execute(
        "SELECT text FROM facts WHERE source_action_id = ?", (action_id,)
    ).fetchall()
    revoked = connection.execute(
        "SELECT text FROM facts WHERE revoked_by_action_id = ?", (action_id,)
    ).fetchall()
    changes = connection.execute(
        """SELECT name FROM indicator_changes JOIN indicators ON indicators.id = indicator_id
           WHERE action_id = ?""",
        (action_id,),
    ).fetchall()
    return (
        [f"faktumet {row['text']}" for row in facts]
        + [f"upphävandet av {row['text']}" for row in revoked]
        + [f"ändringen av {row['name']}" for row in changes]
    )


@router.post("/api/actions/{action_id}/reopen", dependencies=GM_ONLY)
def reopen_action(action_id: int, motivation: Motivation) -> Action:
    """Tar bort ett avgörande i det aktuella draget och ger tillbaka korten som användes."""
    with open_db() as connection:
        action = fetch_action(connection, action_id)
        scenario = fetch_scenario(connection, action["scenario_id"])
        if not is_adjudicated(action):
            raise HTTPException(status_code=400, detail="Handlingen är inte avgjord än")
        if action["turn"] != scenario["current_turn"]:
            raise HTTPException(
                status_code=400, detail="Bara avgöranden i det aktuella draget går att återöppna"
            )
        links = describe_links(connection, action_id)
        if links:
            raise HTTPException(
                status_code=400,
                detail=f"Ångra först det som följde av handlingen: {', '.join(links)}",
            )
        before = build_action(connection, action)
        roll = "utan tärning" if before.roll is None else f"slag {before.roll} {before.modifier:+d}"
        log_intervention(
            connection,
            scenario,
            "återöppnat",
            motivation.reason,
            f"Tog tillbaka avgörandet ({outcome_name(action)}, {roll})",
            action_id,
            roll=before.roll,
            modifier=before.modifier,
            success=before.success,
            narrative=before.narrative,
            capability_ids=[card.id for card in before.capabilities],
        )
        connection.execute("DELETE FROM action_capabilities WHERE action_id = ?", (action_id,))
        reopen_judgment(connection, action_id)
        connection.execute(
            """UPDATE actions SET modifier = NULL, argument_modifier = NULL, card_modifier = NULL,
                                  gm_modifier = 0, roll = NULL, success = NULL,
                                  forced_outcome = NULL, narrative = ''
               WHERE id = ?""",
            (action_id,),
        )
        mark_changed(connection, scenario["id"])
        return build_action(connection, fetch_action(connection, action_id))

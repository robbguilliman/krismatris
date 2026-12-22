"""Handlingar: lägga, ändra, invända mot, avgöra och återöppna."""

import json
import sqlite3

from fastapi import APIRouter, HTTPException

from ai_log import decide_judgment, reopen_judgment
from db import mark_changed, open_db
from game_logic import Modifier, adjudicate, capability_has_effect, roll_2d6, total_modifier
from models import (
    Action,
    ActionCreate,
    ActionUpdate,
    AdjudicateRequest,
    Assessment,
    Capability,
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
    "coordinated_with_actor_id": "coordination",
}


def require_fields_on(scenario: sqlite3.Row, fields: dict[str, object]) -> None:
    """Nekar ifyllda fält som är avslagna i omgångens läge."""
    for field, feature in FIELD_FEATURES.items():
        if fields.get(field):
            require_feature(scenario, feature)


def require_coordination_target(
    actor_ids: set[int], actor_id: int, target_id: int | None
) -> None:
    """agy: Kontrollerar att vald samordningspartner finns i scenariot och är en annan aktör."""
    if target_id is None:
        return
    if target_id == actor_id:
        raise HTTPException(status_code=400, detail="En aktör kan inte samordna med sig själv")
    if target_id not in actor_ids:
        raise HTTPException(status_code=400, detail="Samordningspartnern finns inte i scenariot")


def is_mutual_coordination(connection: sqlite3.Connection, action: sqlite3.Row) -> bool:
    """agy: True när båda aktörerna har valt varandra i samma drag."""
    target_id = action["coordinated_with_actor_id"]
    if target_id is None:
        return False
    row = connection.execute(
        """SELECT 1 FROM actions
           WHERE scenario_id = ? AND turn = ? AND actor_id = ?
             AND coordinated_with_actor_id = ?""",
        (action["scenario_id"], action["turn"], target_id, action["actor_id"]),
    ).fetchone()
    return row is not None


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
        require_coordination_target(actor_ids, action.actor_id, action.coordinated_with_actor_id)
        require_not_revealed(scenario, role)
        # Avgörs en handling före avslöjandet får de som inte har lagt sin ändå göra det.
        earlier = fetch_turn_actions(connection, scenario_id, scenario["current_turn"])
        is_first = all(row["actor_id"] != action.actor_id for row in earlier)
        if is_revealed(scenario) or not is_first:
            rules.check(require_turn_open, connection, scenario)
        rules.enforce()
        if role.name == "player" and not is_first:
            raise HTTPException(
                status_code=409,
                detail="Aktören har redan lämnat in en handling i det här draget. Ladda om sidan för att ändra den",
            )
        require_facts_valid(connection, scenario_id, action.supporting_fact_ids)
        choose_capabilities(
            connection, scenario_id, action.actor_id, action.chosen_capability_ids
        )
        cursor = connection.execute(
            """INSERT INTO actions (scenario_id, actor_id, turn, description, desired_result,
                                    pro_arguments, counter_arguments, supporting_fact_ids,
                                    chosen_capability_ids, coordinated_with_actor_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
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
                action.coordinated_with_actor_id,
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
        require_own_scenario(role, action["scenario_id"])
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
        if "coordinated_with_actor_id" in changes:
            actor_ids = {row["id"] for row in fetch_actors(connection, action["scenario_id"])}
            require_coordination_target(
                actor_ids, action["actor_id"], changes["coordinated_with_actor_id"]
            )
        # Kolumnnamnen kommer från ActionUpdate, aldrig direkt från användaren.
        for column, value in changes.items():
            connection.execute(
                f"UPDATE actions SET {column} = ? WHERE id = ?", (value, action_id)
            )
        if "coordinated_with_actor_id" in changes:
            # Om en samordning bryts får ingen låst bedömning i draget stå kvar med ogiltig +1.
            locked_rows = connection.execute(
                """SELECT * FROM actions
                   WHERE scenario_id = ? AND turn = ? AND assessment IS NOT NULL""",
                (action["scenario_id"], action["turn"]),
            ).fetchall()
            for locked in locked_rows:
                saved = json.loads(locked["assessment"])
                if saved.get("coordination_bonus") and not is_mutual_coordination(
                    connection, locked
                ):
                    connection.execute(
                        "UPDATE actions SET assessment = NULL WHERE id = ?", (locked["id"],)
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
        action = fetch_action(connection, row["action_id"])
        require_own_scenario(role, action["scenario_id"])
        if not owns_actor(role, row["actor_id"]):
            raise HTTPException(status_code=403, detail="Motargumentet är skrivet av någon annan")
        if is_adjudicated(action):
            raise HTTPException(status_code=400, detail="Handlingen är redan avgjord")
        counters = fetch_counters(connection, action["id"])
        connection.execute("DELETE FROM player_counters WHERE id = ?", (counter_id,))
        mark_changed(connection, action["scenario_id"])
        return next(item for item in counters if item.id == counter_id)


def assess(
    connection: sqlite3.Connection,
    scenario: sqlite3.Row,
    action: sqlite3.Row,
    request: Assessment,
    rules: RuleCheck,
    forced: bool = False,
) -> tuple[list[Capability], Modifier]:
    """Prövar bedömningen mot reglerna och räknar ut modifieraren. Sparar inget.

    forced = handlingen avgörs utan slag."""
    if request.capability_ids:
        require_feature(scenario, "capabilities")
    if request.coordination_bonus:
        require_feature(scenario, "coordination")
        if not is_mutual_coordination(connection, action):
            raise HTTPException(
                status_code=400,
                detail="Samordning +1 kräver att båda aktörerna har valt varandra i samma drag",
            )
    rules.check(require_all_actors_ready, connection, scenario["id"], action["turn"])
    rules.check(require_revealed, scenario)
    adjustment = request.gm_adjustment or 0
    coordination = 1 if request.coordination_bonus else 0
    strong = (request.strong_pro, request.strong_counter)
    card_effect = fetch_card_effect(connection, action)
    chosen = choose_capabilities(
        connection, scenario["id"], action["actor_id"], request.capability_ids, rules
    )
    capability_sum = sum(card.value for card in chosen)
    for card in chosen:
        has_effect = capability_has_effect(
            *strong, card_effect, capability_sum, card.value, adjustment, coordination
        )
        if not has_effect and not forced:  # utan slag finns ingen summa att påverka
            raise HTTPException(
                status_code=400,
                detail=f"Kortet {card.name} ger ingen effekt: summan blir densamma utan det",
            )
    rules.enforce()
    return chosen, total_modifier(*strong, card_effect, capability_sum, adjustment, coordination)


def fetch_open_action(connection: sqlite3.Connection, action_id: int) -> sqlite3.Row:
    """Hämtar en handling som går att avgöra, eller svarar 400."""
    action = fetch_action(connection, action_id)
    if is_adjudicated(action):
        raise HTTPException(status_code=400, detail="Handlingen är redan avgjord")
    require_not_lapsed(action)
    return action


def save_assessment(
    connection: sqlite3.Connection, action: sqlite3.Row, assessment: str | None
) -> Action:
    connection.execute(
        "UPDATE actions SET assessment = ? WHERE id = ?", (assessment, action["id"])
    )
    mark_changed(connection, action["scenario_id"])
    return build_action(connection, fetch_action(connection, action["id"]))


@router.post("/api/actions/{action_id}/assessment", dependencies=GM_ONLY)
def lock_assessment(action_id: int, assessment: Assessment) -> Action:
    """Låser bedömningen och visar siffran för alla, innan någon slår.

    Ett ingrepp loggas först när handlingen avgörs. Till dess går bedömningen att låsa upp."""
    with open_db() as connection:
        action = fetch_open_action(connection, action_id)
        scenario = fetch_scenario(connection, action["scenario_id"])
        assess(connection, scenario, action, assessment, RuleCheck(assessment))
        return save_assessment(connection, action, assessment.model_dump_json())


@router.delete("/api/actions/{action_id}/assessment", dependencies=GM_ONLY)
def unlock_assessment(action_id: int) -> Action:
    """Låser upp bedömningen, så att den går att ändra. Siffran visas inte längre."""
    with open_db() as connection:
        return save_assessment(connection, fetch_open_action(connection, action_id), None)


def use_locked(action: sqlite3.Row, request: AdjudicateRequest) -> AdjudicateRequest:
    """Byter till den låsta bedömningen om det finns en. Bara slaget tas från anropet."""
    if action["assessment"] is None or request.forced_outcome:
        return request
    locked = json.loads(action["assessment"])
    return AdjudicateRequest(
        **locked
        | {
            "own_roll": request.own_roll,
            "force": request.force or locked["force"],
            "reason": request.reason or locked["reason"],
        }
    )


@router.post("/api/actions/{action_id}/adjudicate", dependencies=GM_ONLY)
def adjudicate_action(action_id: int, request: AdjudicateRequest) -> Action:
    """Slår 2T6 + modifierare från argument, händelsekort och förmågekort. Handlingen låses.

    Med own_roll har gruppen slagit egna tärningar. Är bedömningen låst gäller den.
    Spelledaren kan justera summan, eller bestämma utfallet utan att något slag görs."""
    with open_db() as connection:
        action = fetch_open_action(connection, action_id)
        request = use_locked(action, request)
        scenario = fetch_scenario(connection, action["scenario_id"])
        rules = RuleCheck(request)
        adjustment = request.gm_adjustment or 0
        forced = request.forced_outcome
        chosen, modifier = assess(
            connection, scenario, action, request, rules, forced is not None
        )
        roll = None if forced else request.own_roll or roll_2d6()
        success = forced == "success" if forced else adjudicate(roll, modifier.total)
        connection.execute(
            """UPDATE actions SET modifier = ?, argument_modifier = ?, card_modifier = ?,
                                  gm_modifier = ?, coordination_modifier = ?, roll = ?,
                                  success = ?, forced_outcome = ?, own_dice = ?
               WHERE id = ?""",
            (
                modifier.total,
                modifier.argument,
                modifier.card,
                modifier.gm,
                modifier.coordination,
                roll,
                success,
                forced,
                request.own_roll is not None,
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
    """Tar bort ett avgörande i det aktuella draget och ger tillbaka korten som användes.

    Var bedömningen låst före slaget är den det igen, och skriven berättelse behålls så att ett
    felskrivet slag går att rätta utan att texten förloras."""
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
                                  gm_modifier = 0, coordination_modifier = 0, roll = NULL,
                                  success = NULL, forced_outcome = NULL, own_dice = 0
               WHERE id = ?""",
            (action_id,),
        )
        mark_changed(connection, scenario["id"])
        return build_action(connection, fetch_action(connection, action_id))

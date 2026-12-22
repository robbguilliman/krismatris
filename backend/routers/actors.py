"""Aktörer: skapa dem och bedöm deras dolda mål."""

from fastapi import APIRouter, HTTPException

from db import insert_ability_card, insert_token, mark_changed, new_access_code, open_db
from models import MAX_TOKEN_LABEL, Actor, ActorCreate, ActorUpdate
from queries import (
    build_actors,
    fetch_actor,
    fetch_actors,
    fetch_decided_ids,
    fetch_scenario,
    fetch_zones,
    has_map,
    is_revealed,
)
from roles import GM, GM_ONLY
from rules import (
    RuleCheck,
    log_intervention,
    require_actors_open,
    require_feature,
    require_turn_open,
)
from zones import pick_start, place_in_zone

router = APIRouter()


@router.patch("/api/actors/{actor_id}", dependencies=GM_ONLY)
def update_actor(actor_id: int, update: ActorUpdate) -> Actor:
    """Sparar spelledarens bedömning av aktörens dolda mål."""
    with open_db() as connection:
        row = connection.execute("SELECT * FROM actors WHERE id = ?", (actor_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Aktören finns inte")
        scenario = fetch_scenario(connection, row["scenario_id"])
        if not scenario["goals_revealed"]:
            raise HTTPException(status_code=400, detail="De dolda målen är inte avslöjade än")
        if not row["secret_goal"]:
            raise HTTPException(status_code=400, detail="Aktören har inget dolt mål")
        connection.execute(
            "UPDATE actors SET goal_result = ? WHERE id = ?", (update.goal_result, actor_id)
        )
        mark_changed(connection, scenario["id"])
        actors = build_actors(connection, scenario["id"], GM)
        return next(actor for actor in actors if actor.id == actor_id)


@router.post("/api/scenarios/{scenario_id}/actors", status_code=201, dependencies=GM_ONLY)
def create_actor(scenario_id: int, actor: ActorCreate) -> Actor:
    """Lägger till en aktör. Äldre scenarier kan ha för få, och då får den en spelarlänk och en
    markör. Annars är aktörerna låsta. Med force improviserar spelledaren en aktör som hör till
    omgången: spelledaren styr den, och den får ingen kod och ingen markör."""
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        if actor.ability.strip():
            require_feature(scenario, "capabilities")
        count = len(fetch_actors(connection, scenario_id))
        shows_map = has_map(connection, scenario_id)
        rules = RuleCheck(actor)
        rules.check(require_actors_open, count)
        rules.check(require_turn_open, connection, scenario)
        rules.enforce()
        improvised = bool(rules.broken)
        improvised_turn = scenario["current_turn"] if improvised else None
        cursor = connection.execute(
            """INSERT INTO actors (scenario_id, name, goal, color, secret_goal, access_code,
                                   view_code, gm_controlled, improvised_turn)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                scenario_id,
                actor.name,
                actor.goal,
                actor.color,
                actor.secret_goal,
                None if improvised else new_access_code(),
                None if improvised else new_access_code(),
                improvised,
                improvised_turn,
            ),
        )
        if actor.ability.strip():
            row = fetch_actor(connection, scenario_id, cursor.lastrowid)
            insert_ability_card(connection, row, actor.ability.strip())
        zones = fetch_zones(connection, scenario_id)
        if improvised:
            # Är draget redan avslöjat deltar aktören från nästa drag, så att inget väntar på den.
            started = is_revealed(scenario) or fetch_decided_ids(connection, scenario)
            log_intervention(
                connection,
                scenario,
                "improviserat",
                actor.reason,
                rules.describe(f"Ny aktör: {actor.name}"),
                actor_id=cursor.lastrowid,
                skipped_actor_ids=[cursor.lastrowid] if started else [],
            )
        elif shows_map and zones:
            x, y = place_in_zone(pick_start(zones, count), count // len(zones))
            label = actor.name[:MAX_TOKEN_LABEL]
            insert_token(connection, scenario_id, cursor.lastrowid, label, x, y)
        mark_changed(connection, scenario_id)
        return build_actors(connection, scenario_id, GM)[-1]  # den senast tillagda

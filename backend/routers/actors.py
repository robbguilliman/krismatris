"""Aktörer: skapa dem och bedöm deras dolda mål."""

from fastapi import APIRouter, HTTPException

from db import insert_ability_card, mark_changed, new_access_code, open_db
from models import MAX_ACTORS, Actor, ActorCreate, ActorUpdate
from queries import build_actors, fetch_actor, fetch_actors, fetch_scenario
from roles import GM, GM_ONLY
from rules import require_turn_open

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
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        require_turn_open(connection, scenario)
        if len(fetch_actors(connection, scenario_id)) >= MAX_ACTORS:
            raise HTTPException(
                status_code=400, detail=f"Ett scenario kan ha högst {MAX_ACTORS} aktörer"
            )
        cursor = connection.execute(
            """INSERT INTO actors (scenario_id, name, goal, color, secret_goal, access_code)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                scenario_id,
                actor.name,
                actor.goal,
                actor.color,
                actor.secret_goal,
                new_access_code(),
            ),
        )
        if actor.ability.strip():
            row = fetch_actor(connection, scenario_id, cursor.lastrowid)
            insert_ability_card(connection, row, actor.ability.strip())
        mark_changed(connection, scenario_id)
        return build_actors(connection, scenario_id, GM)[-1]  # den senast tillagda

"""Efter spelet: spelarnas svar och åtgärdslistan."""

import csv
import io
import json
import re
import sqlite3

from fastapi import APIRouter, HTTPException, Response

from analysis_ai import read_turns
from db import mark_changed, open_db
from deck import AI_ORIGIN, read_claims
from models import (
    ActionItem,
    ActionItemCreate,
    ActionItemFields,
    Reflection,
    ReflectionFields,
    ReflectionStatus,
    ReflectionUpdate,
)
from queries import (
    build_action_item,
    build_reflection,
    fetch_action_items,
    fetch_actors,
    fetch_analysis,
    fetch_insight,
    fetch_scenario,
)
from roles import (
    FACILITATORS,
    GM_ONLY,
    PARTICIPANTS,
    PLAYERS_ONLY,
    CurrentRole,
    require_own_actor,
    require_own_scenario,
)
from rules import require_feature

router = APIRouter()


# --- Spelarnas svar ---


@router.get("/api/scenarios/{scenario_id}/reflections", dependencies=PARTICIPANTS)
def get_reflections(scenario_id: int, role: CurrentRole) -> ReflectionStatus:
    """Spelledaren får veta vilka som har svarat. En spelare får bara sitt eget svar."""
    require_own_scenario(role, scenario_id)
    with open_db() as connection:
        fetch_scenario(connection, scenario_id)
        rows = connection.execute(
            "SELECT * FROM reflections WHERE scenario_id = ?", (scenario_id,)
        ).fetchall()
        if role.name == "player":
            own = [build_reflection(row) for row in rows if row["actor_id"] == role.actor_id]
            return ReflectionStatus(expected=[], answered=[], own=own[0] if own else None)
        players = [
            actor["id"]
            for actor in fetch_actors(connection, scenario_id)
            if not actor["gm_controlled"]
        ]
        answered = [row["actor_id"] for row in rows]
        return ReflectionStatus(expected=players, answered=answered, own=None)


@router.put("/api/scenarios/{scenario_id}/reflections/{actor_id}", dependencies=PLAYERS_ONLY)
def save_reflection(
    scenario_id: int, actor_id: int, fields: ReflectionFields, role: CurrentRole
) -> Reflection:
    """Sparar spelarens svar för den egna aktören. Går från att omgången är avslutad tills målen
    avslöjas."""
    require_own_scenario(role, scenario_id)
    require_own_actor(role, actor_id)
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        require_feature(scenario, "reflections")
        if scenario["goals_revealed"]:
            raise HTTPException(status_code=409, detail="Svaren är låsta")
        if scenario["status"] != "finished":
            raise HTTPException(status_code=409, detail="Omgången är inte avslutad än")
        others = {actor["id"] for actor in fetch_actors(connection, scenario_id)} - {actor_id}
        about = [belief.actor_id for belief in fields.beliefs]
        if len(about) != len(set(about)) or not set(about) <= others:
            raise HTTPException(status_code=400, detail="Skriv en text per annan aktör")
        connection.execute(
            """INSERT INTO reflections (scenario_id, actor_id, intent, beliefs, surprise)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT (actor_id) DO UPDATE SET
                   intent = excluded.intent, beliefs = excluded.beliefs,
                   surprise = excluded.surprise, updated_at = CURRENT_TIMESTAMP""",
            (
                scenario_id,
                actor_id,
                fields.intent,
                json.dumps([belief.model_dump() for belief in fields.beliefs if belief.text]),
                fields.surprise,
            ),
        )
        mark_changed(connection, scenario_id)
        row = connection.execute(
            "SELECT * FROM reflections WHERE actor_id = ?", (actor_id,)
        ).fetchone()
        return build_reflection(row)


@router.patch("/api/reflections/{reflection_id}", dependencies=GM_ONLY)
def exclude_reflection(reflection_id: int, update: ReflectionUpdate) -> Reflection:
    """Tar bort ett svar ur presentationen, eller lägger tillbaka det. Texten ändras aldrig."""
    find = "SELECT * FROM reflections WHERE id = ?"
    with open_db() as connection:
        row = connection.execute(find, (reflection_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Svaret finns inte")
        scenario = fetch_scenario(connection, row["scenario_id"])
        require_feature(scenario, "reflections")
        if not scenario["goals_revealed"]:
            raise HTTPException(status_code=409, detail="Svaren visas när målen är avslöjade")
        connection.execute(
            "UPDATE reflections SET excluded = ? WHERE id = ?", (update.excluded, reflection_id)
        )
        mark_changed(connection, row["scenario_id"])
        return build_reflection(connection.execute(find, (reflection_id,)).fetchone())


# --- Åtgärdslistan ---


def fetch_action_item(connection: sqlite3.Connection, item_id: int) -> ActionItem:
    row = connection.execute("SELECT * FROM action_items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Åtgärden finns inte")
    return build_action_item(row)


def check_owner(role: str) -> None:
    """Ett namn går inte att känna igen säkert, så formuläret varnar bara. Kontaktuppgifter nekas."""
    if "@" in role or re.search(r"\d(?:[\s/-]*\d){5,}", role):
        detail = "Skriv en roll eller funktion, inte en e-postadress eller ett telefonnummer"
        raise HTTPException(status_code=400, detail=detail)


def check_turns(turns: list[int], scenario: sqlite3.Row) -> list[int]:
    if any(not 1 <= turn <= scenario["current_turn"] for turn in turns):
        raise HTTPException(status_code=400, detail="Draget är inte spelat")
    return sorted(set(turns))


def find_lesson(
    connection: sqlite3.Connection, scenario_id: int, item: ActionItemCreate
) -> tuple[str, list[int]]:
    """Lärdomens text och drag. Den kontrolleras här, så att åtgärden bygger på något som finns."""
    if item.insight_id is not None:
        insight = fetch_insight(connection, item.insight_id)
        if insight["scenario_id"] != scenario_id:
            raise HTTPException(status_code=400, detail="Insikten hör till en annan omgång")
        return insight["text"], [insight["turn"]]
    if item.analysis_id is None:
        return "", []
    lesson = item.lesson.strip()
    for part in fetch_analysis(connection, scenario_id):
        if (part.id, part.part, part.status) == (item.analysis_id, "lärdomar", "godkänd"):
            if lesson in [claim for _, claim in read_claims(part.text)]:
                return lesson, read_turns(lesson)
    raise HTTPException(status_code=400, detail="Lärdomen finns inte, eller är inte godkänd")


@router.post(
    "/api/scenarios/{scenario_id}/action-items", status_code=201, dependencies=FACILITATORS
)
def create_action_item(
    scenario_id: int, item: ActionItemCreate, role: CurrentRole
) -> ActionItem:
    """Sparar en åtgärd, med eller utan en lärdom som grund."""
    require_own_scenario(role, scenario_id)
    check_owner(item.owner_role)
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        require_feature(scenario, "action_items")
        if item.insight_id is not None and item.analysis_id is not None:
            raise HTTPException(status_code=400, detail="Välj bara en lärdom")
        lesson, turns = find_lesson(connection, scenario_id, item)
        turns = check_turns(turns if item.turns is None else item.turns, scenario)
        new_id = connection.execute(
            """INSERT INTO action_items
                   (scenario_id, text, owner_role, priority, insight_id, lesson, from_ai, turns)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                scenario_id,
                item.text,
                item.owner_role,
                item.priority,
                item.insight_id,
                lesson,
                item.analysis_id is not None,
                json.dumps(turns),
            ),
        ).lastrowid
        mark_changed(connection, scenario_id)
        return fetch_action_item(connection, new_id)


@router.patch("/api/action-items/{item_id}", dependencies=FACILITATORS)
def update_action_item(
    item_id: int, fields: ActionItemFields, role: CurrentRole
) -> ActionItem:
    """Ändrar åtgärden. Lärdomen den bygger på står kvar."""
    check_owner(fields.owner_role)
    with open_db() as connection:
        item = fetch_action_item(connection, item_id)
        require_own_scenario(role, item.scenario_id)
        scenario = fetch_scenario(connection, item.scenario_id)
        require_feature(scenario, "action_items")
        turns = item.turns if fields.turns is None else check_turns(fields.turns, scenario)
        connection.execute(
            "UPDATE action_items SET text = ?, owner_role = ?, priority = ?, turns = ? WHERE id = ?",
            (fields.text, fields.owner_role, fields.priority, json.dumps(turns), item_id),
        )
        mark_changed(connection, item.scenario_id)
        return fetch_action_item(connection, item_id)


@router.delete("/api/action-items/{item_id}", dependencies=FACILITATORS)
def delete_action_item(item_id: int, role: CurrentRole) -> ActionItem:
    """Tar bort en åtgärd och returnerar den."""
    with open_db() as connection:
        item = fetch_action_item(connection, item_id)
        require_own_scenario(role, item.scenario_id)
        require_feature(fetch_scenario(connection, item.scenario_id), "action_items")
        connection.execute("DELETE FROM action_items WHERE id = ?", (item_id,))
        mark_changed(connection, item.scenario_id)
        return item


@router.get("/api/scenarios/{scenario_id}/action-items.csv", dependencies=GM_ONLY)
def get_action_items_as_csv(scenario_id: int) -> Response:
    """Åtgärderna till ett kalkylark. Semikolon och BOM gör att svenska Excel läser filen rätt."""
    with open_db() as connection:
        fetch_scenario(connection, scenario_id)
        items = fetch_action_items(connection, scenario_id)
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow(["Prioritet", "Åtgärd", "Ansvarig roll", "Lärdom", "Drag", "Ursprung"])
    for item in items:
        origin = AI_ORIGIN if item.from_ai else "Spelledaren"
        turns = ", ".join(str(turn) for turn in item.turns)
        cells = [item.priority, item.text, item.owner_role, item.lesson, turns, origin]
        writer.writerow([as_text(cell) for cell in cells])
    headers = {"Content-Disposition": "attachment; filename=atgarder.csv"}
    content = output.getvalue().encode("utf-8-sig")
    return Response(content, media_type="text/csv; charset=utf-8", headers=headers)


def as_text(cell: str) -> str:
    """En text som börjar som en formel får en apostrof före, så att kalkylarket inte kör den."""
    return f"'{cell}" if re.match(r"\s*[=+@-]", cell) else cell

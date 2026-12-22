"""Läget: fakta, indikatorer, anteckningar, insikter och spelledarhändelser."""

import json
import sqlite3

from fastapi import APIRouter, HTTPException

from db import insert_indicator, mark_changed, open_db
from models import (
    MAX_INDICATORS,
    Fact,
    FactCreate,
    FactRevoke,
    GmEvent,
    GmEventCreate,
    GmNote,
    GmNoteFields,
    Indicator,
    IndicatorChange,
    IndicatorChangeCreate,
    IndicatorCreate,
    Insight,
    InsightCreate,
    InsightUpdate,
)
from queries import (
    build_indicators,
    fetch_action,
    fetch_actions,
    fetch_fact,
    fetch_indicator,
    fetch_indicator_change,
    fetch_insight,
    fetch_note,
    fetch_scenario,
)
from roles import FACILITATORS, GM_ONLY, CurrentRole, require_own_scenario
from rules import (
    RuleCheck,
    log_intervention,
    require_decided_action,
    require_feature,
    require_no_actions,
    require_success,
)

router = APIRouter()

MAX_CHANGE_REASON = 120  # tecken, samma gräns som i databasen


def set_indicator_value(
    connection: sqlite3.Connection, indicator: sqlite3.Row, value: int, advice: str = ""
) -> None:
    """Sparar ett nytt värde, men bara om det ryms på skalan."""
    if not indicator["min_value"] <= value <= indicator["max_value"]:
        raise HTTPException(
            status_code=400,
            detail=f"{indicator['name']} måste vara mellan {indicator['min_value']} "
            f"och {indicator['max_value']}{advice}",
        )
    connection.execute(
        "UPDATE indicators SET value = ? WHERE id = ?", (value, indicator["id"])
    )


def insert_fact(
    connection: sqlite3.Connection,
    scenario: sqlite3.Row,
    text: str,
    source_action_id: int | None = None,
) -> int:
    """Skapar ett faktum i det aktuella draget och returnerar dess id."""
    return connection.execute(
        """INSERT INTO facts (scenario_id, text, source_action_id, created_turn)
           VALUES (?, ?, ?, ?)""",
        (scenario["id"], text, source_action_id, scenario["current_turn"]),
    ).lastrowid


def insert_indicator_change(
    connection: sqlite3.Connection,
    scenario: sqlite3.Row,
    indicator: sqlite3.Row,
    delta: int,
    reason: str,
    action_id: int | None = None,
) -> int:
    """Flyttar indikatorn i det aktuella draget och returnerar ändringens id."""
    set_indicator_value(connection, indicator, indicator["value"] + delta)
    return connection.execute(
        """INSERT INTO indicator_changes (indicator_id, turn, action_id, delta, reason)
           VALUES (?, ?, ?, ?, ?)""",
        (indicator["id"], scenario["current_turn"], action_id, delta, reason),
    ).lastrowid


@router.post("/api/scenarios/{scenario_id}/events", status_code=201, dependencies=GM_ONLY)
def create_event(scenario_id: int, event: GmEventCreate) -> GmEvent:
    """Berättar en händelse som inte hör till någon handling. Den kan också skapa ett faktum och
    ändra en indikator. Går något fel sparas ingenting."""
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        if event.fact is not None:
            require_feature(scenario, "facts")
            insert_fact(connection, scenario, event.fact)
        if event.indicator_id is not None:
            require_feature(scenario, "indicators")
            indicator = fetch_indicator(connection, event.indicator_id)
            if indicator["scenario_id"] != scenario_id:
                raise HTTPException(
                    status_code=400, detail="Indikatorn hör till ett annat scenario"
                )
            reason = event.text
            if len(reason) > MAX_CHANGE_REASON:
                reason = reason[: MAX_CHANGE_REASON - 1] + "…"
            insert_indicator_change(connection, scenario, indicator, event.delta, reason)
        event_id = log_intervention(connection, scenario, "händelse", event.reason, event.text)
        mark_changed(connection, scenario_id)
        return GmEvent(id=event_id, turn=scenario["current_turn"], text=event.text)


@router.post("/api/scenarios/{scenario_id}/insights", status_code=201, dependencies=FACILITATORS)
def create_insight(scenario_id: int, insight: InsightCreate, role: CurrentRole) -> Insight:
    """Sparar en lärdom i det aktuella draget."""
    require_own_scenario(role, scenario_id)
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        require_feature(scenario, "insights")
        if insight.action_id is not None:
            action = fetch_action(connection, insight.action_id)
            if action["scenario_id"] != scenario_id:
                raise HTTPException(
                    status_code=400, detail="Handlingen hör till ett annat scenario"
                )
        new_id = connection.execute(
            """INSERT INTO insights (scenario_id, turn, action_id, kind, text)
               VALUES (?, ?, ?, ?, ?)""",
            (scenario_id, scenario["current_turn"], insight.action_id, insight.kind, insight.text),
        ).lastrowid
        mark_changed(connection, scenario_id)
        return Insight(**fetch_insight(connection, new_id))


@router.patch("/api/insights/{insight_id}", dependencies=FACILITATORS)
def update_insight(insight_id: int, update: InsightUpdate, role: CurrentRole) -> Insight:
    """Ändrar texten eller typen på en insikt."""
    with open_db() as connection:
        insight = fetch_insight(connection, insight_id)
        require_own_scenario(role, insight["scenario_id"])
        require_feature(fetch_scenario(connection, insight["scenario_id"]), "insights")
        connection.execute(
            "UPDATE insights SET kind = ?, text = ? WHERE id = ?",
            (update.kind, update.text, insight_id),
        )
        mark_changed(connection, insight["scenario_id"])
        return Insight(**fetch_insight(connection, insight_id))


@router.delete("/api/insights/{insight_id}", dependencies=FACILITATORS)
def delete_insight(insight_id: int, role: CurrentRole) -> Insight:
    """Tar bort en insikt och returnerar den."""
    with open_db() as connection:
        insight = Insight(**fetch_insight(connection, insight_id))
        require_own_scenario(role, insight.scenario_id)
        require_feature(fetch_scenario(connection, insight.scenario_id), "insights")
        connection.execute("DELETE FROM insights WHERE id = ?", (insight_id,))
        mark_changed(connection, insight.scenario_id)
        return insight


@router.post("/api/scenarios/{scenario_id}/notes", status_code=201, dependencies=FACILITATORS)
def create_note(scenario_id: int, note: GmNoteFields, role: CurrentRole) -> GmNote:
    """Sparar en anteckning i det aktuella draget. Bara spelledaren och sekreteraren ser den."""
    require_own_scenario(role, scenario_id)
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        new_id = connection.execute(
            "INSERT INTO gm_notes (scenario_id, turn, text) VALUES (?, ?, ?)",
            (scenario_id, scenario["current_turn"], note.text),
        ).lastrowid
        mark_changed(connection, scenario_id)
        return GmNote(**fetch_note(connection, new_id))


@router.patch("/api/notes/{note_id}", dependencies=FACILITATORS)
def update_note(note_id: int, note: GmNoteFields, role: CurrentRole) -> GmNote:
    """Ändrar texten i en anteckning. Draget den skrevs i står kvar."""
    with open_db() as connection:
        scenario_id = fetch_note(connection, note_id)["scenario_id"]
        require_own_scenario(role, scenario_id)
        connection.execute("UPDATE gm_notes SET text = ? WHERE id = ?", (note.text, note_id))
        mark_changed(connection, scenario_id)
        return GmNote(**fetch_note(connection, note_id))


@router.delete("/api/notes/{note_id}", dependencies=FACILITATORS)
def delete_note(note_id: int, role: CurrentRole) -> GmNote:
    """Tar bort en anteckning och returnerar den."""
    with open_db() as connection:
        note = GmNote(**fetch_note(connection, note_id))
        require_own_scenario(role, note.scenario_id)
        connection.execute("DELETE FROM gm_notes WHERE id = ?", (note_id,))
        mark_changed(connection, note.scenario_id)
        return note


@router.post("/api/scenarios/{scenario_id}/facts", status_code=201, dependencies=FACILITATORS)
def create_fact(scenario_id: int, fact: FactCreate, role: CurrentRole) -> Fact:
    """Lägger till ett faktum i det aktuella draget."""
    require_own_scenario(role, scenario_id)
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        require_feature(scenario, "facts")
        rules = RuleCheck(fact, role)
        if fact.source_action_id is not None:
            action = require_decided_action(connection, scenario_id, fact.source_action_id)
            rules.check(require_success, action)
        rules.enforce()
        rules.log(connection, scenario, fact.source_action_id)
        new_id = insert_fact(connection, scenario, fact.text, fact.source_action_id)
        mark_changed(connection, scenario_id)
        return Fact(**fetch_fact(connection, new_id))


@router.post("/api/facts/{fact_id}/revoke", dependencies=FACILITATORS)
def revoke_fact(fact_id: int, role: CurrentRole, revoke: FactRevoke = FactRevoke()) -> Fact:
    """Upphäver ett faktum som inte stämmer längre. Det finns kvar i historiken."""
    with open_db() as connection:
        fact = fetch_fact(connection, fact_id)
        require_own_scenario(role, fact["scenario_id"])
        scenario = fetch_scenario(connection, fact["scenario_id"])
        require_feature(scenario, "facts")
        if fact["revoked_turn"] is not None:
            raise HTTPException(status_code=400, detail="Faktumet är redan upphävt")
        rules = RuleCheck(revoke, role)
        if revoke.action_id is not None:
            action = require_decided_action(connection, scenario["id"], revoke.action_id)
            rules.check(require_success, action)
        rules.enforce()
        rules.log(connection, scenario, revoke.action_id)
        connection.execute(
            "UPDATE facts SET revoked_turn = ?, revoked_by_action_id = ? WHERE id = ?",
            (scenario["current_turn"], revoke.action_id, fact_id),
        )
        mark_changed(connection, scenario["id"])
        return Fact(**fetch_fact(connection, fact_id))


@router.post("/api/facts/{fact_id}/restore", dependencies=FACILITATORS)
def restore_fact(fact_id: int, role: CurrentRole) -> Fact:
    """Ångrar ett upphävande från det aktuella draget, så att faktumet gäller igen."""
    with open_db() as connection:
        fact = fetch_fact(connection, fact_id)
        require_own_scenario(role, fact["scenario_id"])
        scenario = fetch_scenario(connection, fact["scenario_id"])
        require_feature(scenario, "facts")
        if fact["revoked_turn"] != scenario["current_turn"]:
            raise HTTPException(
                status_code=400, detail="Bara det som upphävts i det aktuella draget går att ångra"
            )
        connection.execute(
            "UPDATE facts SET revoked_turn = NULL, revoked_by_action_id = NULL WHERE id = ?",
            (fact_id,),
        )
        mark_changed(connection, scenario["id"])
        return Fact(**fetch_fact(connection, fact_id))


@router.delete("/api/facts/{fact_id}", dependencies=FACILITATORS)
def delete_fact(fact_id: int, role: CurrentRole) -> Fact:
    """Tar bort ett felskrivet faktum från det aktuella draget och returnerar det."""
    with open_db() as connection:
        fact = Fact(**fetch_fact(connection, fact_id))
        require_own_scenario(role, fact.scenario_id)
        scenario = fetch_scenario(connection, fact.scenario_id)
        require_feature(scenario, "facts")
        if fact.created_turn != scenario["current_turn"]:
            raise HTTPException(
                status_code=400,
                detail="Bara fakta från det aktuella draget kan tas bort. Upphäv det i stället",
            )
        if any(
            fact_id in json.loads(action["supporting_fact_ids"])
            for action in fetch_actions(connection, fact.scenario_id)
        ):
            raise HTTPException(
                status_code=400,
                detail="En handling hänvisar till faktumet. Upphäv det i stället",
            )
        connection.execute("DELETE FROM facts WHERE id = ?", (fact_id,))
        mark_changed(connection, fact.scenario_id)
        return fact


@router.post("/api/scenarios/{scenario_id}/indicators", status_code=201, dependencies=GM_ONLY)
def create_indicator(scenario_id: int, indicator: IndicatorCreate) -> Indicator:
    """Lägger till en indikator, innan spelets första handling är sparad."""
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        require_feature(scenario, "indicators")
        if len(build_indicators(connection, scenario_id)) >= MAX_INDICATORS:
            raise HTTPException(
                status_code=400,
                detail=f"Ett scenario kan ha högst {MAX_INDICATORS} indikatorer",
            )
        rules = RuleCheck(indicator)
        rules.check(require_no_actions, connection, scenario_id)
        rules.enforce()
        rules.log(connection, scenario)
        insert_indicator(
            connection, scenario_id, **indicator.model_dump(exclude={"force", "reason"})
        )
        mark_changed(connection, scenario_id)
        return build_indicators(connection, scenario_id)[-1]  # den senast tillagda


@router.post(
    "/api/indicators/{indicator_id}/changes", status_code=201, dependencies=FACILITATORS
)
def create_indicator_change(
    indicator_id: int, change: IndicatorChangeCreate, role: CurrentRole
) -> IndicatorChange:
    """Flyttar indikatorn ett eller två steg i det aktuella draget."""
    with open_db() as connection:
        indicator = fetch_indicator(connection, indicator_id)
        require_own_scenario(role, indicator["scenario_id"])
        scenario = fetch_scenario(connection, indicator["scenario_id"])
        require_feature(scenario, "indicators")
        if change.action_id is not None:
            action = require_decided_action(connection, scenario["id"], change.action_id)
            if action["turn"] != scenario["current_turn"]:
                raise HTTPException(
                    status_code=400, detail="Handlingen hör inte till det aktuella draget"
                )
        new_id = insert_indicator_change(
            connection, scenario, indicator, change.delta, change.reason, change.action_id
        )
        mark_changed(connection, scenario["id"])
        return IndicatorChange(**fetch_indicator_change(connection, new_id))


@router.delete("/api/indicator-changes/{change_id}", dependencies=FACILITATORS)
def delete_indicator_change(change_id: int, role: CurrentRole) -> IndicatorChange:
    """Tar bort en felklickad ändring från det aktuella draget och returnerar den."""
    with open_db() as connection:
        change = IndicatorChange(**fetch_indicator_change(connection, change_id))
        indicator = fetch_indicator(connection, change.indicator_id)
        require_own_scenario(role, indicator["scenario_id"])
        scenario = fetch_scenario(connection, indicator["scenario_id"])
        require_feature(scenario, "indicators")
        if change.turn != scenario["current_turn"]:
            raise HTTPException(
                status_code=400,
                detail="Bara ändringar från det aktuella draget kan tas bort",
            )
        set_indicator_value(
            connection,
            indicator,
            indicator["value"] - change.delta,
            advice=". Ta bort den senaste ändringen först",
        )
        connection.execute("DELETE FROM indicator_changes WHERE id = ?", (change_id,))
        mark_changed(connection, scenario["id"])
        return change

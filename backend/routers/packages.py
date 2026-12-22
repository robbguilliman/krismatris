"""Paket: importera ett underlag som mall, exportera en omgång och lägga till händelsekort."""

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from db import mark_changed, open_db
from models import MAX_CARDS, Card, CardCreate, Scenario, Template
from package_map import preview_package
from packages import (
    MAX_PACKAGE_BYTES,
    PackageError,
    PackagePreview,
    ScenarioPackage,
    export_package,
    parse_package,
)
from queries import build_template, fetch_actor, fetch_card, fetch_scenario, fetch_template
from roles import GM_ONLY
from routers.cards import require_no_locked_assessment
from rules import RuleCheck, log_intervention, require_feature, require_turn_open
from run_backup import (
    MAX_BACKUP_BYTES,
    BackupError,
    export_run_backup,
    restore_run_backup,
)
from templates import BuiltInTemplateExists, require_own_title, save_template

router = APIRouter()


async def read_package_body(request: Request) -> bytes:
    """Läser den skickade filen, men slutar så fort den är för stor."""
    content = b""
    async for part in request.stream():
        content += part
        if len(content) > MAX_PACKAGE_BYTES:
            break
    return content


async def read_backup_body(request: Request) -> bytes:
    """Läser en säkerhetskopia av en omgång, med tak på 10 MB."""
    content = b""
    async for part in request.stream():
        content += part
        if len(content) > MAX_BACKUP_BYTES:
            break
    return content


@router.post("/api/scenarios/import", status_code=201, dependencies=GM_ONLY)
def import_scenario(content: Annotated[bytes, Depends(read_package_body)]) -> Template:
    """Skapar en mall från ett ifyllt underlag (text) eller en exporterad fil (JSON)."""
    try:
        package = parse_package(content)
    except PackageError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    with open_db() as connection:
        try:
            key = save_template(connection, package)
        except BuiltInTemplateExists as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
        return build_template(fetch_template(connection, key))


@router.post("/api/scenarios/import/preview", dependencies=GM_ONLY)
def preview_import(
    content: Annotated[bytes, Depends(read_package_body)],
    map_choice: Annotated[str | None, Query(alias="map")] = None,
) -> PackagePreview:
    """Visar hur ett underlag tolkas, utan att spara något. map byter karta, "ingen" tar bort den."""
    try:
        preview = preview_package(content, map_choice)
    except PackageError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    with open_db() as connection:
        try:
            require_own_title(connection, preview.package.title)
        except BuiltInTemplateExists as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
    return preview


@router.get("/api/scenarios/{scenario_id}/package", dependencies=GM_ONLY)
def get_package(scenario_id: int) -> ScenarioPackage:
    """Scenariots startläge som en fil att dela. Innehåller de dolda målen."""
    with open_db() as connection:
        try:
            return export_package(connection, scenario_id)
        except PackageError as error:
            raise HTTPException(
                status_code=400, detail=f"Scenariot går inte att exportera än.\n{error}"
            ) from error


@router.get("/api/scenarios/{scenario_id}/backup", dependencies=GM_ONLY)
def get_run_backup(scenario_id: int) -> dict:
    """Säkerhetskopia av hela den spelade omgången, utan åtkomstkoder."""
    with open_db() as connection:
        return export_run_backup(connection, scenario_id)


@router.post("/api/scenarios/restore", status_code=201, dependencies=GM_ONLY)
def restore_run(content: Annotated[bytes, Depends(read_backup_body)]) -> Scenario:
    """Återställer en säkerhetskopia som en ny omgång med färska åtkomstkoder."""
    with open_db() as connection:
        try:
            scenario_id = restore_run_backup(connection, content)
        except BackupError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        return Scenario(**fetch_scenario(connection, scenario_id))


@router.post("/api/scenarios/{scenario_id}/cards", status_code=201, dependencies=GM_ONLY)
def create_card(scenario_id: int, card: CardCreate) -> Card:
    """Lägger ett händelsekort i leken. Med draw improviseras kortet: det dras direkt i det
    aktuella draget, hör bara till omgången och räknas inte mot gränsen."""
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        require_feature(scenario, "event_deck")
        if card.actor_id is not None:
            actor = fetch_actor(connection, scenario_id, card.actor_id)
            if actor["improvised_turn"] is not None and not card.draw:
                raise HTTPException(
                    status_code=400,
                    detail="Ett kort i leken kan inte gälla en aktör som bara finns i omgången",
                )
        rules = RuleCheck(card)
        if card.draw:
            require_no_locked_assessment(connection, scenario)
            rules.check(require_turn_open, connection, scenario)
        else:
            require_room_in_deck(connection, scenario_id)
        rules.enforce()
        turn = scenario["current_turn"] if card.draw else None
        card_id = connection.execute(
            """INSERT INTO cards
                   (scenario_id, title, text, modifier, actor_id, drawn_turn, improvised_turn)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (scenario_id, card.title, card.text, card.modifier, card.actor_id, turn, turn),
        ).lastrowid
        if card.draw:
            log_intervention(
                connection,
                scenario,
                "improviserat",
                card.reason,
                rules.describe(f"Nytt händelsekort: {card.title}"),
                card_id=card_id,
            )
        mark_changed(connection, scenario_id)
        return Card(**fetch_card(connection, card_id))


def require_room_in_deck(connection: sqlite3.Connection, scenario_id: int) -> None:
    (count,) = connection.execute(
        "SELECT COUNT(*) FROM cards WHERE scenario_id = ? AND improvised_turn IS NULL",
        (scenario_id,),
    ).fetchone()
    if count >= MAX_CARDS:
        raise HTTPException(
            status_code=400, detail=f"Ett scenario kan ha högst {MAX_CARDS} händelsekort"
        )

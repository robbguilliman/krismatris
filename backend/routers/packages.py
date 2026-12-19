"""Paket: importera ett underlag som mall, exportera en omgång och lägga till händelsekort."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from db import mark_changed, open_db
from models import MAX_CARDS, Card, CardCreate, Template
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


@router.post("/api/scenarios/{scenario_id}/cards", status_code=201, dependencies=GM_ONLY)
def create_card(scenario_id: int, card: CardCreate) -> Card:
    """Lägger ett händelsekort i leken."""
    with open_db() as connection:
        fetch_scenario(connection, scenario_id)
        if card.actor_id is not None:
            fetch_actor(connection, scenario_id, card.actor_id)
        (count,) = connection.execute(
            "SELECT COUNT(*) FROM cards WHERE scenario_id = ?", (scenario_id,)
        ).fetchone()
        if count >= MAX_CARDS:
            raise HTTPException(
                status_code=400, detail=f"Ett scenario kan ha högst {MAX_CARDS} händelsekort"
            )
        card_id = connection.execute(
            """INSERT INTO cards (scenario_id, title, text, modifier, actor_id)
               VALUES (?, ?, ?, ?, ?)""",
            (scenario_id, card.title, card.text, card.modifier, card.actor_id),
        ).lastrowid
        mark_changed(connection, scenario_id)
        return Card(**fetch_card(connection, card_id))

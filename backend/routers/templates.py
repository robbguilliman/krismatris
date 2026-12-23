"""Mallar: lista dem, starta en omgång, exportera, ändra och ta bort."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from ai_log import count_agreement, fetch_judgments
from db import cleanup_unused_map_images, open_db
from models import AdvisorJudgment, AdvisorStats, Scenario, Template, TemplateStart
from packages import PackageError, ScenarioPackage, parse_package
from queries import build_template, fetch_scenario, fetch_template
from roles import GM_ONLY
from routers.packages import read_package_body
from templates import (
    BuiltInTemplateExists,
    read_template_package,
    start_run,
    update_template,
)

router = APIRouter()


@router.get("/api/templates")
def list_templates() -> list[Template]:
    """Alla får se vilka mallar som finns, men aldrig paketet med de dolda målen."""
    with open_db() as connection:
        rows = connection.execute(
            """SELECT * FROM scenario_templates
               ORDER BY intro DESC, built_in DESC, created_at, title"""
        ).fetchall()
        return [build_template(row) for row in rows]


@router.post("/api/templates/{key}/start", status_code=201, dependencies=GM_ONLY)
def start_template(key: str, choice: TemplateStart = TemplateStart()) -> Scenario:
    """Startar en ny omgång. Mallen ändras inte av det som händer i omgången."""
    with open_db() as connection:
        template = fetch_template(connection, key)
        try:
            scenario_id = start_run(connection, template, choice.with_map, choice.mode)
        except PackageError as error:
            raise HTTPException(
                status_code=400, detail=f"Mallen går inte att starta.\n{error}"
            ) from error
        return Scenario(**fetch_scenario(connection, scenario_id))


@router.get("/api/templates/{key}/package", dependencies=GM_ONLY)
def get_template_package(key: str) -> ScenarioPackage:
    """Mallen som en fil att dela. Innehåller de dolda målen."""
    with open_db() as connection:
        try:
            return read_template_package(fetch_template(connection, key))
        except PackageError as error:
            raise HTTPException(
                status_code=400, detail=f"Mallen går inte att exportera.\n{error}"
            ) from error


@router.get("/api/templates/{key}/advisor-stats", dependencies=GM_ONLY)
def get_advisor_stats(key: str) -> AdvisorStats:
    """Hur ofta spelledaren höll med AI-rådgivaren i mallens omgångar."""
    with open_db() as connection:
        fetch_template(connection, key)
        return count_agreement(fetch_judgments(connection, key))


@router.get("/api/templates/{key}/advisor-export", dependencies=GM_ONLY)
def export_judgments(key: str) -> list[AdvisorJudgment]:
    """Bedömningarna bakom statistiken, med AI:ns motiveringar och spelledarens ändringar."""
    with open_db() as connection:
        fetch_template(connection, key)
        return fetch_judgments(connection, key)


@router.put("/api/templates/{key}", dependencies=GM_ONLY)
def replace_template(key: str, content: Annotated[bytes, Depends(read_package_body)]) -> Template:
    """Ändrar en egen mall med samma kontroller som en import. Bara nya omgångar får ändringen."""
    with open_db() as connection:
        template = fetch_template(connection, key)
        if template["built_in"]:
            raise HTTPException(
                status_code=400,
                detail="Inbyggda mallar går inte att ändra. Använd Anpassa som eget scenario",
            )
        try:
            package = parse_package(content)
        except PackageError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        try:
            update_template(connection, key, package)
        except BuiltInTemplateExists as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
        cleanup_unused_map_images(connection)  # en bytt kartbild som ingen använder längre
        return build_template(fetch_template(connection, key))


@router.delete("/api/templates/{key}", dependencies=GM_ONLY)
def delete_template(key: str) -> Template:
    """Tar bort en egen mall. Omgångar som redan är startade finns kvar."""
    with open_db() as connection:
        template = fetch_template(connection, key)
        if template["built_in"]:
            raise HTTPException(status_code=400, detail="En inbyggd mall går inte att ta bort")
        connection.execute("DELETE FROM scenario_templates WHERE key = ?", (key,))
        cleanup_unused_map_images(connection)
        return build_template(template)

"""Mallar: lista dem, starta en omgång, exportera och ta bort."""

from fastapi import APIRouter, HTTPException

from ai_log import count_agreement, fetch_judgments
from db import cleanup_unused_map_images, open_db
from models import AdvisorJudgment, AdvisorStats, Scenario, Template, TemplateStart
from packages import PackageError, ScenarioPackage
from queries import build_template, fetch_scenario, fetch_template
from roles import GM_ONLY
from templates import read_template_package, start_run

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

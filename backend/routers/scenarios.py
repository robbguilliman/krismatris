"""Scenarier: skapa, importera, exportera, läsa och ändra, nästa drag, nollställning, rapport."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from db import mark_changed, open_db, reset_scenario
from models import (
    ActorLabel,
    ActorResult,
    Card,
    Fact,
    HealthResponse,
    IndicatorResult,
    Override,
    Report,
    ReportTurn,
    Revision,
    Scenario,
    ScenarioCreate,
    ScenarioDetail,
    ScenarioSummary,
    ScenarioUpdate,
)
from packages import (
    MAX_PACKAGE_BYTES,
    PackageError,
    ScenarioPackage,
    create_scenario_from_package,
    export_package,
    parse_package,
)
from queries import (
    build_action,
    build_actors,
    build_indicators,
    fetch_actions,
    fetch_actors,
    fetch_deck,
    fetch_drawn_cards,
    fetch_facts,
    fetch_scenario,
    fetch_skipped_actor_ids,
    fetch_turn_actions,
    fetch_zones,
    filter_actions,
    is_adjudicated,
    values_per_turn,
    visible_insights,
    visible_interventions,
    visible_moves,
    visible_tokens,
)
from roles import GM, GM_ONLY, PUBLIC, CurrentRole, require_own_scenario
from rules import RuleCheck, require_all_actors_ready, require_all_decided

router = APIRouter()


@router.get("/api/health")
def get_health() -> HealthResponse:
    """Visar att backend är igång."""
    return HealthResponse(status="ok")


@router.get("/api/scenarios")
def list_scenarios() -> list[ScenarioSummary]:
    with open_db() as connection:
        rows = connection.execute("SELECT * FROM scenarios ORDER BY id").fetchall()
        return [
            ScenarioSummary(
                **row,
                actors=[
                    ActorLabel(name=actor["name"], color=actor["color"])
                    for actor in fetch_actors(connection, row["id"])
                ],
            )
            for row in rows
        ]


@router.post("/api/scenarios", status_code=201, dependencies=GM_ONLY)
def create_scenario(scenario: ScenarioCreate) -> Scenario:
    with open_db() as connection:
        cursor = connection.execute(
            "INSERT INTO scenarios (title, background, question) VALUES (?, ?, ?)",
            (scenario.title, scenario.background, scenario.question),
        )
        return Scenario(**fetch_scenario(connection, cursor.lastrowid))


async def read_package_body(request: Request) -> bytes:
    """Läser den skickade filen, men slutar så fort den är för stor."""
    content = b""
    async for part in request.stream():
        content += part
        if len(content) > MAX_PACKAGE_BYTES:
            break
    return content


@router.post("/api/scenarios/import", status_code=201, dependencies=GM_ONLY)
def import_scenario(content: Annotated[bytes, Depends(read_package_body)]) -> Scenario:
    """Skapar ett scenario från ett ifyllt underlag (text) eller en exporterad fil (JSON)."""
    try:
        package = parse_package(content)
    except PackageError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    with open_db() as connection:
        scenario_id = create_scenario_from_package(connection, package)
        return Scenario(**fetch_scenario(connection, scenario_id))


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


@router.get("/api/scenarios/{scenario_id}")
def get_scenario(scenario_id: int, role: CurrentRole) -> ScenarioDetail:
    """Scenariot som rollen får se det. Utan kod blir det projektorns gemensamma läge."""
    require_own_scenario(role, scenario_id)
    with open_db() as connection:
        # Scenariot hämtas först. Ändras något under tiden är revision för låg, aldrig för hög,
        # så projektorvyn hämtar en gång till i stället för att missa ändringen.
        scenario = dict(fetch_scenario(connection, scenario_id))
        if role.name != "gm":
            scenario["gm_notes"] = None
        actors = build_actors(connection, scenario_id, role, bool(scenario["goals_revealed"]))
        actions = [build_action(connection, row) for row in fetch_actions(connection, scenario_id)]
        tokens = visible_tokens(connection, scenario_id, role)
        return ScenarioDetail(
            **scenario,
            actors=actors,
            actions=filter_actions(
                actions, scenario["current_turn"], scenario["revealed_turn"], role
            ),
            tokens=tokens,
            moves=visible_moves(connection, scenario_id, tokens),
            insights=visible_insights(connection, scenario_id, role),
            facts=[Fact(**row) for row in fetch_facts(connection, scenario_id)],
            indicators=build_indicators(connection, scenario_id),
            cards=[Card(**row) for row in fetch_drawn_cards(connection, scenario_id)],
            cards_left=len(fetch_deck(connection, scenario_id)),
            zones=fetch_zones(connection, scenario_id),
            interventions=visible_interventions(connection, scenario_id, tokens),
            skipped_actor_ids=fetch_skipped_actor_ids(
                connection, scenario_id, scenario["current_turn"]
            ),
        )


@router.get("/api/scenarios/{scenario_id}/revision")
def get_revision(scenario_id: int) -> Revision:
    """Billig fråga för projektorvyn: har något ändrats?"""
    with open_db() as connection:
        return Revision(revision=fetch_scenario(connection, scenario_id)["revision"])


@router.patch("/api/scenarios/{scenario_id}", dependencies=GM_ONLY)
def update_scenario(scenario_id: int, update: ScenarioUpdate) -> Scenario:
    """Sparar spelledarens slutsatser eller anteckningar."""
    with open_db() as connection:
        fetch_scenario(connection, scenario_id)
        # Kolumnnamnen kommer från ScenarioUpdate, aldrig direkt från användaren.
        for column, value in update.model_dump(exclude_unset=True).items():
            connection.execute(
                f"UPDATE scenarios SET {column} = ? WHERE id = ?", (value, scenario_id)
            )
        mark_changed(connection, scenario_id)
        return Scenario(**fetch_scenario(connection, scenario_id))


@router.post("/api/scenarios/{scenario_id}/next-turn", dependencies=GM_ONLY)
def next_turn(scenario_id: int, override: Override = Override()) -> Scenario:
    """Går till nästa drag när alla handlingar är avgjorda. Går spelledaren vidare ändå
    markeras de oavgjorda som utgångna."""
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        actions = fetch_turn_actions(connection, scenario_id, scenario["current_turn"])
        rules = RuleCheck(override)
        rules.check(require_all_decided, actions)
        if actions:
            rules.check(
                require_all_actors_ready, connection, scenario_id, scenario["current_turn"]
            )
        rules.enforce()
        lapsed_ids = [action["id"] for action in actions if not is_adjudicated(action)]
        connection.executemany(
            "UPDATE actions SET lapsed = 1 WHERE id = ?", [(action_id,) for action_id in lapsed_ids]
        )
        rules.log(connection, scenario, lapsed_action_ids=lapsed_ids)
        connection.execute(
            "UPDATE scenarios SET current_turn = current_turn + 1 WHERE id = ?",
            (scenario_id,),
        )
        mark_changed(connection, scenario_id)
        return Scenario(**fetch_scenario(connection, scenario_id))


@router.post("/api/scenarios/{scenario_id}/reset", dependencies=GM_ONLY)
def reset(scenario_id: int) -> Scenario:
    """Börjar om spelet från drag 1. Scenariot och aktörerna finns kvar."""
    with open_db() as connection:
        fetch_scenario(connection, scenario_id)
        reset_scenario(connection, scenario_id)
        mark_changed(connection, scenario_id)
        return Scenario(**fetch_scenario(connection, scenario_id))


@router.get("/api/scenarios/{scenario_id}/report")
def get_report(scenario_id: int, role: CurrentRole) -> Report:
    """Efterhandsanalysen, med samma filter som get_scenario."""
    require_own_scenario(role, scenario_id)
    with open_db() as connection:
        scenario = Scenario(**fetch_scenario(connection, scenario_id))
        actors = build_actors(connection, scenario_id, role, scenario.goals_revealed)
        if role.name == "gm" and not scenario.goals_revealed:
            # Spelledaren visar ofta analysen på projektorn, så målen hålls dolda även här.
            actors = [actor.model_copy(update={"secret_goal": None}) for actor in actors]
        has_secret_goals = any(row["secret_goal"] for row in fetch_actors(connection, scenario_id))
        actions = [build_action(connection, row) for row in fetch_actions(connection, scenario_id)]
        actions = filter_actions(actions, scenario.current_turn, scenario.revealed_turn, role)
        # Spelledaren visar ofta analysen på projektorn. Därför ser spelledaren bara det som alla
        # ser, tills de dolda målen avslöjas. Sedan visas även obekräftade markörer för alla.
        viewer = PUBLIC if role.name == "gm" else role
        tokens = visible_tokens(connection, scenario_id, GM if scenario.goals_revealed else viewer)
        moves = visible_moves(connection, scenario_id, tokens)
        cards = [Card(**row) for row in fetch_drawn_cards(connection, scenario_id)]
        insights = visible_insights(connection, scenario_id, role)
        facts = [Fact(**row) for row in fetch_facts(connection, scenario_id)]
        indicators = build_indicators(connection, scenario_id)
        interventions = visible_interventions(connection, scenario_id, tokens)
        zones = fetch_zones(connection, scenario_id)

    actor_results = []
    for actor in actors:
        outcomes = [action.success for action in actions if action.actor_id == actor.id]
        actor_results.append(
            ActorResult(
                **actor.model_dump(),
                successes=outcomes.count(True),
                failures=outcomes.count(False),
            )
        )

    turn_numbers = (
        {action.turn for action in actions}
        | {card.drawn_turn for card in cards}
        | {insight.turn for insight in insights}
        | {fact.created_turn for fact in facts if fact.created_turn > 0}
        | {fact.revoked_turn for fact in facts if fact.revoked_turn is not None}
        | {change.turn for indicator in indicators for change in indicator.changes}
    )
    turns = [
        ReportTurn(
            turn=number,
            cards=[card for card in cards if card.drawn_turn == number],
            actions=[action for action in actions if action.turn == number],
            moves=[move for move in moves if move.turn == number],
            insights=[insight for insight in insights if insight.turn == number],
            new_facts=[fact for fact in facts if fact.created_turn == number],
            revoked_facts=[fact for fact in facts if fact.revoked_turn == number],
        )
        for number in sorted(turn_numbers)
    ]
    last_turn = max(turn_numbers, default=0)
    return Report(
        has_secret_goals=has_secret_goals,
        scenario=scenario,
        actors=actor_results,
        turns=turns,
        tokens=tokens,
        zones=zones,
        facts=facts,
        indicators=[
            IndicatorResult(
                **indicator.model_dump(), values=values_per_turn(indicator, last_turn)
            )
            for indicator in indicators
        ],
        interventions=interventions,
    )

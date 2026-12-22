"""Scenarier: skapa, läsa och ändra, nästa drag, nollställning och rapporten."""

import json
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException
from pydantic import ValidationError

from db import (
    cleanup_unused_map_images,
    delete_scenario,
    insert_token,
    insert_zones,
    mark_changed,
    new_access_code,
    open_db,
    reset_scenario,
)
from features import is_on
from models import (
    MAX_TOKEN_LABEL,
    ActorLabel,
    ActorResult,
    HealthResponse,
    IndicatorResult,
    NextTurnRequest,
    Report,
    ReportTurn,
    Revision,
    Scenario,
    ScenarioCreate,
    ScenarioDetail,
    ScenarioSummary,
    ScenarioUpdate,
)
from packages import ScenarioPackage, create_scenario_from_package, describe_errors
from queries import (
    build_action,
    build_actors,
    count_deck,
    fetch_action_items,
    fetch_actions,
    fetch_actors,
    fetch_annotations,
    fetch_events,
    fetch_scenario,
    fetch_skipped_actor_ids,
    fetch_turn_actions,
    fetch_zones,
    filter_actions,
    has_map,
    is_adjudicated,
    values_per_turn,
    visible_cards,
    visible_facts,
    visible_indicators,
    visible_insights,
    visible_interventions,
    visible_moves,
    visible_notes,
    visible_reflections,
    visible_tokens,
)
from roles import (
    FACILITATORS,
    GM,
    GM_ONLY,
    PUBLIC,
    CurrentRole,
    is_facilitator,
    require_own_scenario,
)
from rules import RuleCheck, require_all_actors_ready, require_all_decided
from zones import DEFAULT_MAP, MAP_TEMPLATES, Zone, check_zones, pick_start, place_zones, zone_at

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


def require_map_image(connection, image_id: str | None) -> None:
    """agy: Kontrollerar att den angivna uppladdade kartbilden finns."""
    if image_id is None:
        return
    row = connection.execute("SELECT 1 FROM map_images WHERE id = ?", (image_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=400, detail="Kartbilden finns inte")


@router.post("/api/scenarios", status_code=201, dependencies=GM_ONLY)
def create_scenario(scenario: ScenarioCreate) -> Scenario:
    """Ett scenario utan mall, med den valda kartan och alla aktörer på en gång. Är något fel
    sparas ingenting."""
    zones = choose_zones(scenario)
    if scenario.actors:
        package = build_package(scenario, zones)
        with open_db() as connection:
            require_map_image(connection, package.map_image_id)
            scenario_id = create_scenario_from_package(connection, package)
            return Scenario(**fetch_scenario(connection, scenario_id))
    with open_db() as connection:
        require_map_image(connection, scenario.map_image_id)
        map_template = (
            scenario.map_overlay
            if scenario.map_image_id and scenario.map_overlay in ("blank", "hex")
            else scenario.map_template or DEFAULT_MAP
        )
        scenario_id = connection.execute(
            """INSERT INTO scenarios
                   (title, background, question, time_scale, map_template,
                    map_image_id, map_overlay, mode, start_mode, scribe_code)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                scenario.title,
                scenario.background,
                scenario.question,
                scenario.time_scale.strip()[:300],
                map_template,
                scenario.map_image_id,
                scenario.map_overlay if scenario.map_image_id else "none",
                scenario.mode,
                scenario.mode,
                new_access_code(),
            ),
        ).lastrowid
        insert_zones(connection, scenario_id, zones)
        return Scenario(**fetch_scenario(connection, scenario_id))


def build_package(scenario: ScenarioCreate, zones: list[Zone]) -> ScenarioPackage:
    """Scenariot som ett paket, så att samma kontroller gäller som vid import. Finns det en
    karta men inga markörer får varje aktör en."""
    details = scenario.model_dump(
        include={"event_cards", "indicators", "start_facts", "ai_background", "ai_criteria"}
    )
    map_template = (
        scenario.map_overlay
        if scenario.map_image_id and scenario.map_overlay in ("blank", "hex")
        else scenario.map_template or DEFAULT_MAP
    )
    tokens = scenario.tokens if scenario.tokens is not None else start_tokens(scenario, zones)
    content = {
        "title": scenario.title,
        "background": scenario.background,
        "question": scenario.question,
        "time_scale": scenario.time_scale,
        "default_mode": scenario.mode,
        "map_template": map_template,
        "map_image_id": scenario.map_image_id,
        "map_overlay": scenario.map_overlay if scenario.map_image_id else "none",
        "zones": [] if scenario.map_image_id else [zone.model_dump() for zone in scenario.zones],
        "actors": [actor.model_dump(exclude={"x", "y"}) for actor in scenario.actors],
        "tokens": tokens,
        **details,
    }
    try:
        return ScenarioPackage.model_validate(content)
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=describe_errors(error)) from error


def start_tokens(scenario: ScenarioCreate, zones: list[Zone]) -> list[dict]:
    """En markör per aktör, där den har valt att börja."""
    has_free_custom = bool(scenario.map_image_id and scenario.map_overlay == "none")
    if not zones and not has_free_custom:
        return []
    tokens = []
    for index, actor in enumerate(scenario.actors):
        name = actor.name.strip()
        token = {"label": name[:MAX_TOKEN_LABEL], "actor": name}
        if actor.x is not None and actor.y is not None:
            found = zone_at(zones, actor.x, actor.y)
            token |= {"x": actor.x, "y": actor.y, "zone": found.name if found else None}
        elif has_free_custom:
            token |= {"x": float(18 + index * 12), "y": 32.0 if index % 2 == 0 else 64.0, "zone": None}
        else:
            token["zone"] = pick_start(zones, index).name
        tokens.append(token)
    return tokens


def choose_zones(scenario: ScenarioCreate) -> list[Zone]:
    """Zonerna på den valda kartan, eller 400 om de inte passar den."""
    if scenario.map_image_id:
        if scenario.map_overlay in ("blank", "hex"):
            return place_zones(scenario.map_overlay, [])
        return []
    chosen = [zone.model_dump() for zone in scenario.zones]
    if scenario.map_template is None:
        problems = ["Välj en karta till zonerna"] if chosen else []
    elif scenario.map_template not in MAP_TEMPLATES:
        problems = ["Kartan finns inte"]
    elif MAP_TEMPLATES[scenario.map_template].fixed and not chosen:
        problems = []
    else:
        pairs = [(zone["slot"], zone["name"]) for zone in chosen]
        problems = check_zones(scenario.map_template, pairs)
    if problems:
        raise HTTPException(status_code=400, detail="\n".join(problems))
    return place_zones(scenario.map_template, chosen) if scenario.map_template else []


@router.get("/api/scenarios/{scenario_id}")
def get_scenario(scenario_id: int, role: CurrentRole) -> ScenarioDetail:
    """Scenariot som rollen får se det. Utan kod blir det projektorns gemensamma läge."""
    require_own_scenario(role, scenario_id)
    with open_db() as connection:
        # Scenariot hämtas först. Ändras något under tiden är revision för låg, aldrig för hög,
        # så projektorvyn hämtar en gång till i stället för att missa ändringen.
        scenario = dict(fetch_scenario(connection, scenario_id))
        mode = scenario["mode"]
        actors = build_actors(
            connection, scenario_id, role, bool(scenario["goals_revealed"]), mode
        )
        actions = [build_action(connection, row) for row in fetch_actions(connection, scenario_id)]
        tokens = visible_tokens(connection, scenario_id, role, mode)
        return ScenarioDetail(
            **scenario,
            actors=actors,
            actions=filter_actions(
                actions, scenario["current_turn"], scenario["revealed_turn"], role
            ),
            tokens=tokens,
            moves=visible_moves(connection, scenario_id, tokens),
            annotations=fetch_annotations(connection, scenario_id),
            notes=visible_notes(connection, scenario_id, role),
            insights=visible_insights(connection, scenario_id, role, mode),
            facts=visible_facts(connection, scenario_id, mode),
            indicators=visible_indicators(connection, scenario_id, mode),
            cards=visible_cards(connection, scenario_id, mode),
            cards_left=count_deck(connection, scenario_id, mode),
            zones=fetch_zones(connection, scenario_id),
            has_map=has_map(connection, scenario_id),
            interventions=visible_interventions(connection, scenario_id, tokens),
            events=fetch_events(connection, scenario_id),
            skipped_actor_ids=fetch_skipped_actor_ids(
                connection, scenario_id, scenario["current_turn"]
            ),
        )


@router.get("/api/scenarios/{scenario_id}/revision")
def get_revision(scenario_id: int) -> Revision:
    """Billig fråga för projektorvyn: har något ändrats?"""
    with open_db() as connection:
        return Revision(revision=fetch_scenario(connection, scenario_id)["revision"])


def apply_timer_action(
    scenario: dict, action: str | None, seconds: int | None
) -> dict[str, object]:
    """agy: Räknar ut timer_ends_at och timer_paused_left utifrån spelledarens val."""
    if action is None:
        return {}
    now = datetime.now(UTC)
    if action == "start":
        ends = now + timedelta(seconds=seconds or 0)
        return {"timer_ends_at": ends.strftime("%Y-%m-%dT%H:%M:%SZ"), "timer_paused_left": None}
    if action == "pause":
        ends_raw = scenario["timer_ends_at"]
        if not ends_raw:
            return {}
        ends = datetime.fromisoformat(ends_raw.replace("Z", "+00:00"))
        left = max(0, int((ends - now).total_seconds()))
        return {"timer_ends_at": None, "timer_paused_left": left}
    if action == "resume":
        left = scenario["timer_paused_left"]
        if left is None or left <= 0:
            return {}
        ends = now + timedelta(seconds=left)
        return {"timer_ends_at": ends.strftime("%Y-%m-%dT%H:%M:%SZ"), "timer_paused_left": None}
    return {"timer_ends_at": None, "timer_paused_left": None}


@router.patch("/api/scenarios/{scenario_id}", dependencies=FACILITATORS)
def update_scenario(scenario_id: int, update: ScenarioUpdate, role: CurrentRole) -> Scenario:
    """Sparar slutsatser, metodtext, tidsram, tidsetikett och timer, samt avslutar/öppnar.
    Sekreteraren får bara spara slutsatser."""
    require_own_scenario(role, scenario_id)
    with open_db() as connection:
        scenario = dict(fetch_scenario(connection, scenario_id))
        changes = update.model_dump(exclude_unset=True)
        if role.name == "scribe" and (not changes or set(changes.keys()) - {"conclusions"}):
            raise HTTPException(
                status_code=403, detail="Bara spelledaren får ändra status, timer eller inställningar"
            )
        if "turn_label" in changes:
            labels = json.loads(scenario["turn_labels"] or "{}")
            key = str(scenario["current_turn"])
            label = changes.pop("turn_label") or ""
            if label:
                labels[key] = label
            else:
                labels.pop(key, None)
            changes["turn_labels"] = json.dumps(labels, ensure_ascii=False)
        timer_action = changes.pop("timer_action", None)
        timer_seconds = changes.pop("timer_seconds", None)
        changes |= apply_timer_action(scenario, timer_action, timer_seconds)
        map_changed = "map_image_id" in changes or "map_overlay" in changes
        if "map_image_id" in changes:
            require_map_image(connection, changes["map_image_id"])
            if changes["map_image_id"] is None:
                changes["map_overlay"] = "none"
        if map_changed:
            next_image = changes.get("map_image_id", scenario["map_image_id"])
            next_overlay = changes.get("map_overlay", scenario["map_overlay"]) or "none"
            if next_image is None:
                changes["map_overlay"] = "none"
            else:
                changes["map_overlay"] = next_overlay
                if next_overlay in ("blank", "hex"):
                    changes["map_template"] = next_overlay
        # Kolumnnamnen kommer från ScenarioUpdate/apply_timer_action, aldrig direkt från användaren.
        for column, value in changes.items():
            connection.execute(
                f"UPDATE scenarios SET {column} = ? WHERE id = ?", (value, scenario_id)
            )
        if map_changed:
            next_image = changes.get("map_image_id", scenario["map_image_id"])
            next_overlay = changes.get("map_overlay", scenario["map_overlay"]) or "none"
            setup = not fetch_actions(connection, scenario_id)
            if next_image is not None:
                if setup:
                    connection.execute("DELETE FROM zones WHERE scenario_id = ?", (scenario_id,))
                    if next_overlay in ("blank", "hex"):
                        insert_zones(connection, scenario_id, place_zones(next_overlay, []))
                existing_tokens = connection.execute(
                    "SELECT 1 FROM tokens WHERE scenario_id = ?", (scenario_id,)
                ).fetchone()
                if not existing_tokens:
                    for index, actor in enumerate(fetch_actors(connection, scenario_id)):
                        insert_token(
                            connection,
                            scenario_id,
                            actor["id"],
                            actor["name"][:MAX_TOKEN_LABEL],
                            float(18 + index * 12),
                            32.0 if index % 2 == 0 else 64.0,
                            True,
                        )
            cleanup_unused_map_images(connection)
        mark_changed(connection, scenario_id)
        return Scenario(**fetch_scenario(connection, scenario_id))


@router.delete("/api/scenarios/{scenario_id}", dependencies=GM_ONLY)
def remove_scenario(scenario_id: int) -> Scenario:
    """Tar bort omgången för gott, med spelarlänkar och efterhandsanalys. Mallen finns kvar."""
    with open_db() as connection:
        scenario = Scenario(**fetch_scenario(connection, scenario_id))
        delete_scenario(connection, scenario_id)
        return scenario


@router.post("/api/scenarios/{scenario_id}/next-turn", dependencies=GM_ONLY)
def next_turn(scenario_id: int, override: NextTurnRequest = NextTurnRequest()) -> Scenario:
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
        next_number = scenario["current_turn"] + 1
        labels = json.loads(scenario["turn_labels"] or "{}")
        if override.turn_label:
            labels[str(next_number)] = override.turn_label
        connection.execute(
            """UPDATE scenarios
               SET current_turn = ?, turn_labels = ?, timer_ends_at = NULL, timer_paused_left = NULL
               WHERE id = ?""",
            (next_number, json.dumps(labels, ensure_ascii=False), scenario_id),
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
        mode = scenario.mode
        actors = build_actors(connection, scenario_id, role, scenario.goals_revealed, mode)
        if is_facilitator(role) and not scenario.goals_revealed:
            # Spelledaren/sekreteraren visar ofta analysen på projektorn, så målen hålls dolda även här.
            actors = [actor.model_copy(update={"secret_goal": None}) for actor in actors]
        has_secret_goals = any(row["secret_goal"] for row in fetch_actors(connection, scenario_id))
        actions = [build_action(connection, row) for row in fetch_actions(connection, scenario_id)]
        actions = filter_actions(actions, scenario.current_turn, scenario.revealed_turn, role)
        # Spelledaren visar ofta analysen på projektorn. Därför ser spelledaren bara det som alla
        # ser, tills de dolda målen avslöjas. Sedan visas även obekräftade markörer för alla, om
        # dolda markörer är på i läget.
        viewer = PUBLIC if is_facilitator(role) else role
        if scenario.goals_revealed and is_on(mode, "hidden_tokens"):
            viewer = GM
        tokens = visible_tokens(connection, scenario_id, viewer, mode)
        moves = visible_moves(connection, scenario_id, tokens)
        annotations = fetch_annotations(connection, scenario_id)
        cards = visible_cards(connection, scenario_id, mode)
        insights = visible_insights(connection, scenario_id, role, mode)
        facts = visible_facts(connection, scenario_id, mode)
        indicators = visible_indicators(connection, scenario_id, mode)
        interventions = visible_interventions(connection, scenario_id, tokens)
        events = fetch_events(connection, scenario_id)
        zones = fetch_zones(connection, scenario_id)
        reflections = visible_reflections(connection, scenario_id, role, scenario.goals_revealed)
        action_items = (
            fetch_action_items(connection, scenario_id) if is_facilitator(role) else []
        )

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
        | {event.turn for event in events}
        | {move.turn for move in moves}  # agy: ta även med drag som bara har en markörflytt
        | {insight.turn for insight in insights}
        | {fact.created_turn for fact in facts if fact.created_turn > 0}
        | {fact.revoked_turn for fact in facts if fact.revoked_turn is not None}
        | {change.turn for indicator in indicators for change in indicator.changes}
    )
    turns = [
        ReportTurn(
            turn=number,
            events=[event for event in events if event.turn == number],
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
        annotations=annotations,
        zones=zones,
        facts=facts,
        indicators=[
            IndicatorResult(
                **indicator.model_dump(), values=values_per_turn(indicator, last_turn)
            )
            for indicator in indicators
        ],
        interventions=interventions,
        reflections=reflections,
        action_items=action_items,
    )

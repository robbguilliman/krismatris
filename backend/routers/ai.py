"""AI-rådgivaren: förslag som spelledaren kan använda, modellvalet och vad det har kostat."""

import json
import sqlite3
from collections.abc import Callable

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from ai_advisor import (
    Advice,
    AdvisorError,
    NarrativeDraft,
    Question,
    Reply,
    ask_advisor,
    build_prompt,
    build_system,
    draft_narrative,
)
from ai_cost import (
    MAX_HISTORY_TOKENS,
    MODELS,
    RUN_KINDS,
    SETUP_KINDS,
    AiKind,
    count_tokens,
    estimate,
    read_budget,
    to_sek,
)
from ai_log import measured_cost, save_judgment, save_usage, spent_in_run, spent_this_month
from ai_settings import (
    AiSettings,
    AiSettingsUpdate,
    describe,
    is_locked,
    is_valid_key,
    save,
    why_off,
)
from analysis_ai import ask_analysis, bad_turns, build_parts, read_turns
from db import mark_changed, open_db
from features import is_on
from game_logic import outcome_grade
from models import (
    AiModelOption,
    AiPrice,
    AiSetup,
    AiStatus,
    AiUpdate,
    AnalysisPart,
    AnalysisUpdate,
    Lessons,
)
from packages import PackageError, ScenarioPackage
from queries import (
    fetch_action,
    fetch_actions,
    fetch_actors,
    fetch_analysis,
    fetch_counters,
    fetch_drawn_cards,
    fetch_events,
    fetch_facts,
    fetch_scenario,
    fetch_tokens,
    fetch_zones,
    is_adjudicated,
    outcome_name,
)
from roles import GM, GM_ONLY, from_this_computer
from routers.deck import get_deck
from routers.scenarios import get_report
from scenario_ai import (
    EMPTY_DETAILS,
    DetailPart,
    DetailsDraft,
    MapSuggestion,
    ScenarioDraft,
    SketchDraft,
    SketchResult,
    ask_details,
    ask_map,
    ask_sketch,
    build_details,
    build_map_question,
    build_sketch_question,
    details_kind,
    has_content,
    is_map_complete,
    is_sketch_complete,
    merge_sketch,
    missing_parts,
    sketch_kind,
    suggest_zones,
)
from zones import zone_name

router = APIRouter()


class AdviceAnswer(Advice):
    cost: float  # kronor


class NarrativeAnswer(NarrativeDraft):
    cost: float


def build_advice_prompt(connection: sqlite3.Connection, action: sqlite3.Row) -> str:
    """Samlar det som AI-rådgivaren behöver: scenariot, tidigare drag, och dragets kort och
    händelser. Motiveringarna till spelledarens ingrepp skickas aldrig."""
    scenario = fetch_scenario(connection, action["scenario_id"])
    actors = {row["id"]: row for row in fetch_actors(connection, scenario["id"])}
    all_events = fetch_events(connection, scenario["id"])
    # (drag, text). Inom ett drag kommer händelserna först, sedan handlingarna.
    history = [(event.turn, f"Drag {event.turn}, händelse: {event.text}") for event in all_events]
    history += [
        (
            row["turn"],
            f"Drag {row['turn']}, {actors[row['actor_id']]['name']}: {row['description']} "
            f"({outcome_name(row)}). {row['narrative']}",
        )
        for row in fetch_actions(connection, scenario["id"])
    ]
    history.sort(key=lambda item: item[0])  # behåller ordningen inom ett drag
    earlier = [text for turn, text in history if turn < action["turn"]]
    if count_tokens("\n".join(earlier)) > MAX_HISTORY_TOKENS:
        while earlier and count_tokens("\n".join(earlier)) > MAX_HISTORY_TOKENS:
            earlier.pop(0)  # det äldsta
        earlier.insert(0, "(Det som hände ännu tidigare är utelämnat.)")
    events = [event.text for event in all_events if event.turn == action["turn"]]
    cards = [
        f"{card['title']}: {card['text']}"
        for card in fetch_drawn_cards(connection, scenario["id"])
        if card["drawn_turn"] == action["turn"] and is_on(scenario["mode"], "event_deck")
    ]
    zones = fetch_zones(connection, scenario["id"])
    tokens = []
    for token in fetch_tokens(connection, scenario["id"]):
        if not token["confirmed"]:
            continue  # berättelsen visas på projektorn, så AI:n ska inte känna till markören
        owner = actors[token["actor_id"]]["name"] if token["actor_id"] else "neutral"
        tokens.append(f"{token['label']} ({owner}): {zone_name(zones, token['x'], token['y'])}")
    all_facts = (
        fetch_facts(connection, scenario["id"]) if is_on(scenario["mode"], "facts") else []
    )
    # Läget i handlingens drag, även om berättelsen skrivs senare.
    facts = [
        fact["text"]
        for fact in all_facts
        if fact["created_turn"] <= action["turn"]
        and (fact["revoked_turn"] is None or fact["revoked_turn"] > action["turn"])
    ]
    supporting_ids = json.loads(action["supporting_fact_ids"])
    supporting_facts = [fact["text"] for fact in all_facts if fact["id"] in supporting_ids]
    # Spelledarens fält först, sedan det som spelarna har skrivit själva.
    counters = [action["counter_arguments"]] if action["counter_arguments"] else []
    counters += [
        f"{counter.actor_name}: {counter.text}"
        for counter in fetch_counters(connection, action["id"])
    ]
    coordination = ""
    partner_id = action["coordinated_with_actor_id"]
    if partner_id is not None and is_on(scenario["mode"], "coordination") and partner_id in actors:
        partner_name = actors[partner_id]["name"]
        partner_row = connection.execute(
            """SELECT description, coordinated_with_actor_id FROM actions
               WHERE scenario_id = ? AND turn = ? AND actor_id = ?
               ORDER BY id DESC LIMIT 1""",
            (scenario["id"], action["turn"], partner_id),
        ).fetchone()
        mutual = (
            partner_row is not None
            and partner_row["coordinated_with_actor_id"] == action["actor_id"]
        )
        if mutual:
            coordination = f"Ömsesidig samordning med {partner_name}: {partner_row['description']}"
        else:
            coordination = f"Aktören angav samordning med {partner_name} (inte ömsesidigt bekräftad)."
    return build_prompt(
        scenario,
        actors[action["actor_id"]],
        dict(action) | {"counter_arguments": "\n".join(counters)},
        earlier,
        events,
        cards,
        tokens,
        facts,
        supporting_facts,
        coordination=coordination,
    )


def build_question(connection: sqlite3.Connection, action: sqlite3.Row, kind: AiKind) -> Question:
    """Frågan till modellen som spelledaren har valt. Nekar om AI:n är av eller taket är nått."""
    scenario = fetch_scenario(connection, action["scenario_id"])
    require_ai(connection, scenario)
    return Question(
        model=MODELS[scenario["ai_model"]].id,
        system=build_system(kind, scenario),
        prompt=build_advice_prompt(connection, action),
    )


def require_ai(connection: sqlite3.Connection, scenario: sqlite3.Row) -> None:
    if scenario["ai_model"] == "none":
        raise HTTPException(status_code=400, detail="AI:n är avstängd i den här omgången")
    require_ai_on(connection)


def require_ai_on(connection: sqlite3.Connection) -> None:
    """Nekar om AI:n är av i hela appen eller om månadstaket är nått. 409 och inte 403, för 403 får
    webbläsaren att fråga efter spelledarkoden."""
    if reason := why_off():
        raise HTTPException(status_code=409, detail=reason)
    budget = read_budget()
    if spent_this_month(connection) >= budget:
        raise HTTPException(
            status_code=400,
            detail=f"Månadstaket för AI på {budget:g} kr är nått. Det ändras i backend/.env",
        )


def ask_and_log[Answer](
    scenario_id: int | None, kind: AiKind, ask: Callable[[], Reply[Answer]]
) -> Reply[Answer]:
    """Frågar AI:n och sparar kostnaden. scenario_id är None innan scenariot finns. Sparar även för ett svar som inte gick att använda."""
    try:
        reply = ask()
    except AdvisorError as error:
        if error.usage:
            with open_db() as connection:
                save_usage(connection, scenario_id, kind, error.usage)
        raise HTTPException(status_code=503, detail=str(error)) from error
    with open_db() as connection:
        save_usage(connection, scenario_id, kind, reply.usage)
    return reply


@router.post("/api/actions/{action_id}/advice", dependencies=GM_ONLY)
def advise_action(action_id: int) -> AdviceAnswer:
    """Frågar AI-rådgivaren vilka argument som är starka. Inget avgörs. Förslaget sparas bara som
    mätdata, se advisor_judgments."""
    with open_db() as connection:
        action = fetch_action(connection, action_id)
        if is_adjudicated(action):
            raise HTTPException(status_code=400, detail="Handlingen är redan avgjord")
        scenario = fetch_scenario(connection, action["scenario_id"])
        question = build_question(connection, action, "advice")
    # Databasen är stängd här, så att den inte är upptagen medan Claude svarar.
    advice, usage = ask_and_log(scenario["id"], "advice", lambda: ask_advisor(question))
    with open_db() as connection:
        save_judgment(connection, scenario, action, question.model, advice)
    return AdviceAnswer(**advice.model_dump(), cost=to_sek(usage.cost))


@router.post("/api/actions/{action_id}/narrative-draft", dependencies=GM_ONLY)
def draft_action_narrative(action_id: int) -> NarrativeAnswer:
    """Ber AI:n om ett utkast till berättelse. Utkastet sparas inte."""
    with open_db() as connection:
        action = fetch_action(connection, action_id)
        if not is_adjudicated(action):
            raise HTTPException(status_code=400, detail="Handlingen är inte avgjord än")
        scenario = fetch_scenario(connection, action["scenario_id"])
        question = build_question(connection, action, "narrative")
        grade = (
            outcome_grade(action["roll"], action["modifier"])
            if action["roll"] is not None and is_on(scenario["mode"], "graded_outcome")
            else None
        )
    draft, usage = ask_and_log(
        action["scenario_id"],
        "narrative",
        lambda: draft_narrative(question, bool(action["success"]), grade=grade),
    )
    return NarrativeAnswer(narrative=draft.narrative, cost=to_sek(usage.cost))


@router.post("/api/scenarios/{scenario_id}/ai-analysis", dependencies=GM_ONLY)
def create_analysis(scenario_id: int) -> list[AnalysisPart]:
    """Ber AI:n om en analys av en avslutad omgång och sparar den som utkast. En äldre analys ersätts.
    Speldatan ändras aldrig."""
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        if scenario["status"] != "finished":
            raise HTTPException(status_code=400, detail="Avsluta omgången först")
        if not any(is_adjudicated(row) for row in fetch_actions(connection, scenario_id)):
            raise HTTPException(status_code=400, detail="Ingen handling är avgjord")
        require_ai(connection, scenario)
    report = get_report(scenario_id, GM)
    if report.has_secret_goals and not report.scenario.goals_revealed:
        raise HTTPException(status_code=400, detail="Avslöja de dolda målen först")
    deck = get_deck(scenario_id)
    model = MODELS[scenario["ai_model"]]
    background = scenario["ai_background"]
    answer, usage = ask_and_log(
        scenario_id,
        "analysis",
        lambda: ask_analysis(model.id, deck, background, scenario["ai_criteria"]),
    )
    parts = build_parts(answer, report, background)
    with open_db() as connection:
        # Omgången kan ha öppnats, nollställts eller tagits bort medan AI:n svarade.
        unchanged = connection.execute(
            """SELECT 1 FROM scenarios
               WHERE id = ? AND status = 'finished' AND goals_revealed = ?""",
            (scenario_id, report.scenario.goals_revealed),
        ).fetchone()
        if unchanged is None:
            detail = "Omgången ändrades medan AI:n skrev. Analysen sparades inte"
            raise HTTPException(status_code=409, detail=detail)
        connection.execute("DELETE FROM ai_analyses WHERE scenario_id = ?", (scenario_id,))
        connection.executemany(
            """INSERT INTO ai_analyses
                   (scenario_id, part, actor_id, text, turns, removed, model, cost)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            [
                (
                    scenario_id,
                    part.part,
                    part.actor_id,
                    part.text,
                    json.dumps(read_turns(part.text)),
                    part.removed,
                    model.name,
                    to_sek(usage.cost),
                )
                for part in parts
            ],
        )
        mark_changed(connection, scenario_id)
        return fetch_analysis(connection, scenario_id)


@router.patch("/api/ai-analyses/{part_id}", dependencies=GM_ONLY)
def update_analysis(part_id: int, update: AnalysisUpdate) -> AnalysisPart:
    """Godkänner, stryker eller redigerar en del. En ändrad text blir ett utkast igen."""
    with open_db() as connection:
        row = connection.execute("SELECT * FROM ai_analyses WHERE id = ?", (part_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Delen finns inte längre")
        status = update.status or row["status"]
        edited = row["edited"]
        text = update.text or row["text"]
        if text != row["text"]:
            require_played_turns(connection, row["scenario_id"], text)
            status, edited = "utkast", 1
        connection.execute(
            "UPDATE ai_analyses SET text = ?, turns = ?, status = ?, edited = ? WHERE id = ?",
            (text, json.dumps(read_turns(text)), status, edited, part_id),
        )
        mark_changed(connection, row["scenario_id"])
        parts = fetch_analysis(connection, row["scenario_id"])
    return next(part for part in parts if part.id == part_id)


def require_played_turns(connection: sqlite3.Connection, scenario_id: int, text: str) -> None:
    turns = {row["turn"] for row in fetch_actions(connection, scenario_id)}
    wrong = bad_turns(text, turns)
    if wrong:
        detail = f"Drag {wrong[0]} finns inte i spelet. Rätta hänvisningen"
        raise HTTPException(status_code=400, detail=detail)


def build_options(
    connection: sqlite3.Connection, kinds: tuple[AiKind, ...], material: int = 0
) -> list[AiModelOption]:
    """Modellerna och vad ett klick kostar. Priset är snittet av de senaste anropen när det finns
    några, annars ett antagande. material är antalet tokens i omgångens underlag."""
    options = []
    for key, model in MODELS.items():
        prices = {}
        for kind in kinds:
            typical, most = estimate(model.id, kind, material)
            measured = measured_cost(connection, kind, model.id)
            prices[kind] = AiPrice(
                typical=to_sek(typical if measured is None else measured), most=to_sek(most)
            )
        options.append(AiModelOption(key=key, name=model.name, prices=prices))
    return options


def build_status(connection: sqlite3.Connection, scenario: sqlite3.Row) -> AiStatus:
    saved = scenario["ai_summary"]
    material = count_tokens(scenario["ai_background"] + scenario["ai_criteria"])
    return AiStatus(
        model=scenario["ai_model"],
        models=build_options(connection, RUN_KINDS, material),
        background=scenario["ai_background"],
        criteria=scenario["ai_criteria"],
        lessons=Lessons.model_validate_json(saved) if saved else None,
        analysis=fetch_analysis(connection, scenario["id"]),
        run_cost=spent_in_run(connection, scenario["id"]),
        month_cost=spent_this_month(connection),
        budget=read_budget(),
        off_reason=why_off(),
    )


@router.get("/api/scenarios/{scenario_id}/ai", dependencies=GM_ONLY)
def get_ai_status(scenario_id: int) -> AiStatus:
    """Modellen, underlaget och kostnaden i omgången."""
    with open_db() as connection:
        return build_status(connection, fetch_scenario(connection, scenario_id))


@router.patch("/api/scenarios/{scenario_id}/ai", dependencies=GM_ONLY)
def update_ai(scenario_id: int, update: AiUpdate) -> AiStatus:
    """Byter modell eller ändrar underlaget i omgången. Mallen påverkas inte."""
    with open_db() as connection:
        fetch_scenario(connection, scenario_id)
        # Kolumnnamnen kommer från AiUpdate, aldrig direkt från användaren.
        for field, value in update.model_dump(exclude_unset=True).items():
            connection.execute(
                f"UPDATE scenarios SET ai_{field} = ? WHERE id = ?", (value, scenario_id)
            )
        mark_changed(connection, scenario_id)
        return build_status(connection, fetch_scenario(connection, scenario_id))


# --- Hela appen ---


@router.get("/api/settings/ai", dependencies=GM_ONLY)
def get_ai_settings(request: Request) -> AiSettings:
    """Är AI:n på, och finns det en nyckel? Nyckeln själv skickas aldrig."""
    return describe(from_this_computer(request))


@router.patch("/api/settings/ai", dependencies=GM_ONLY)
def update_ai_settings(update: AiSettingsUpdate, request: Request) -> AiSettings:
    """Slår på eller av AI:n, eller byter nyckel. Sparas i backend/.env."""
    is_local = from_this_computer(request)
    if is_locked():
        raise HTTPException(status_code=409, detail="AI:n är låst av den som sköter datorn")
    if update.api_key is not None:
        if not is_local:
            detail = "Nyckeln kan bara bytas på datorn som kör appen. Nätverket är inte krypterat"
            raise HTTPException(status_code=409, detail=detail)
        update.api_key = update.api_key.strip()
        if update.api_key and not is_valid_key(update.api_key):
            detail = "Det ser inte ut som en API-nyckel. Kopiera hela nyckeln, utan mellanslag"
            raise HTTPException(status_code=400, detail=detail)
    save(update)
    return describe(is_local)


# --- Nytt scenario ---


class SketchAnswer(SketchResult):
    cost: float  # kronor


class MapSuggestionAnswer(MapSuggestion):
    cost: float  # kronor


class DetailsAnswer(BaseModel):
    """Hela scenariot som ett paket, och delarna i det som AI:n har skapat."""

    package: ScenarioPackage
    created: list[DetailPart]
    cost: float


@router.get("/api/ai", dependencies=GM_ONLY)
def get_ai_setup() -> AiSetup:
    """Modellerna och priserna för Nytt scenario."""
    with open_db() as connection:
        return AiSetup(
            models=build_options(connection, SETUP_KINDS),
            month_cost=spent_this_month(connection),
            budget=read_budget(),
            off_reason=why_off(),
        )


@router.post("/api/ai/sketch", dependencies=GM_ONLY)
def fill_sketch(draft: SketchDraft) -> SketchAnswer:
    """Fyller i det som är tomt i steg 1 eller 3. Det som är skrivet ändras aldrig. Sparar inget."""
    if not has_content(draft):
        raise HTTPException(status_code=400, detail="Skriv ett tema först, gärna bara en mening")
    if is_sketch_complete(draft):
        raise HTTPException(status_code=400, detail="Allt är redan ifyllt")
    try:
        build_sketch_question(draft)  # fel i utkastet ska synas innan något kostar pengar
    except PackageError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    with open_db() as connection:
        require_ai_on(connection)
    answer, usage = ask_and_log(None, sketch_kind(draft), lambda: ask_sketch(draft))
    return SketchAnswer(**merge_sketch(draft, answer).model_dump(), cost=to_sek(usage.cost))


@router.post("/api/ai/map", dependencies=GM_ONLY)
def suggest_map(draft: ScenarioDraft) -> MapSuggestionAnswer:
    """Föreslår karta, och vad zonerna heter och stöder. Det som är valt eller skrivet ändras aldrig.
    Sparar inget."""
    if not has_content(draft):
        raise HTTPException(status_code=400, detail="Skriv om scenariot i steg 1 först")
    # Allt som kan vara fel i utkastet kontrolleras först, innan något kostar pengar.
    try:
        build_map_question(draft)
        if is_map_complete(draft):
            raise HTTPException(status_code=400, detail="Kartan är redan klar")
    except PackageError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    with open_db() as connection:
        require_ai_on(connection)
    answer, usage = ask_and_log(None, "map", lambda: ask_map(draft))
    try:
        suggestion = suggest_zones(draft, answer)
    except PackageError as error:
        detail = f"AI:ns svar gick inte att använda. Försök igen.\n{error}"
        raise HTTPException(status_code=503, detail=detail) from error
    return MapSuggestionAnswer(**suggestion.model_dump(), cost=to_sek(usage.cost))


@router.post("/api/ai/details", dependencies=GM_ONLY)
def create_details(draft: DetailsDraft) -> DetailsAnswer:
    """Skapar delarna i steg 4 som är tomma. De andra ändras aldrig. Sparar inget."""
    wanted = missing_parts(draft)
    if not wanted:
        raise HTTPException(status_code=400, detail="Allt är redan ifyllt")
    # Allt som kan vara fel i utkastet kontrolleras först, innan något kostar pengar.
    try:
        build_details(draft, EMPTY_DETAILS)
    except PackageError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    with open_db() as connection:
        require_ai_on(connection)
    details, usage = ask_and_log(None, details_kind(draft), lambda: ask_details(draft))
    try:
        package = build_details(draft, details)
    except PackageError as error:
        detail = f"AI:ns svar gick inte att använda. Försök igen.\n{error}"
        raise HTTPException(status_code=503, detail=detail) from error
    return DetailsAnswer(package=package, created=wanted, cost=to_sek(usage.cost))

"""Krigsspelsledaren – API:ets startpunkt."""

import json
import random
import sqlite3
from collections.abc import AsyncIterator, Callable, Set
from contextlib import asynccontextmanager
from typing import Annotated, Literal, Self

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, StringConstraints, model_validator

from ai_advisor import (
    Advice,
    AdvisorError,
    NarrativeDraft,
    ask_advisor,
    build_prompt,
    draft_narrative,
)
from db import (
    MAX_CAPABILITY_NAME,
    init_db,
    insert_ability_card,
    insert_capability,
    insert_indicator,
    mark_changed,
    new_access_code,
    open_db,
    reset_scenario,
    seed_db,
)
from game_logic import (
    adjudicate,
    capability_has_effect,
    roll_2d6,
    total_modifier,
)
from roles import (
    GM,
    GM_ONLY,
    PARTICIPANTS,
    PLAYERS_ONLY,
    PUBLIC,
    CurrentRole,
    Role,
    describe_gm_code,
    local_addresses,
    owns_actor,
    require_own_actor,
    require_own_scenario,
)
from zones import ZONES, Zone, zone_name

MIN_ACTORS = 2
MAX_ACTORS = 4
MAX_INDICATORS = 3
MAX_CAPABILITIES = 4  # per aktör

# Text som måste fyllas i. Mellanslag i början och slutet tas bort.
RequiredText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
# Varför spelledaren gjorde ett ingrepp. Syns för alla i rapporten.
Reason = Annotated[RequiredText, StringConstraints(max_length=200)]
# Färg som #rrggbb, samma format som webbläsarens färgväljare ger.
HexColor = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Det före yield körs när servern startar."""
    init_db()
    seed_db()
    print(describe_gm_code(), flush=True)
    yield


app = FastAPI(title="Krigsspelsledaren", lifespan=lifespan)

# Reserv om Vite-proxyn inte används: låt frontend anropa backend direkt.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Modeller: vad API:et tar emot och skickar tillbaka ---


class Override(BaseModel):
    """Spelledaren får gå förbi en regel (svar 409) med force, om det finns en motivering."""

    force: bool = False
    reason: Reason | None = None

    @model_validator(mode="after")
    def check_reason(self) -> Self:
        if self.force and self.reason is None:
            raise ValueError("Det krävs en motivering för att gå förbi en regel")
        return self


class Motivation(BaseModel):
    """Till ingrepp som alltid kräver en motivering."""

    reason: Reason


InterventionKind = Literal["justering", "utan tärning", "regel", "återöppnat", "kort tillbaka"]


class InterventionMark(BaseModel):
    """Att spelledaren har ingripit. Motiveringen visas först i rapporten."""

    id: int
    turn: int
    kind: InterventionKind
    action_id: int | None  # None = hör inte till en handling


class Intervention(InterventionMark):
    description: str  # vad som gjordes
    reason: str
    created_at: str


class ActorName(BaseModel):
    id: int
    name: str
    color: str


class ScenarioName(BaseModel):
    id: int
    title: str


class Me(BaseModel):
    """Vem koden hör till. Bara en spelare har aktör och scenario."""

    role: Literal["gm", "player", "public"]
    actor: ActorName | None = None
    scenario: ScenarioName | None = None


class Invite(BaseModel):
    actor_id: int
    name: str
    color: str
    path: str  # spelarlänken utan adress, till exempel /#/spela/kod


class Network(BaseModel):
    addresses: list[str]


class HealthResponse(BaseModel):
    status: str


class ScenarioCreate(BaseModel):
    title: RequiredText
    background: str = ""
    question: str = ""


class Scenario(BaseModel):
    id: int
    title: str
    background: str
    question: str
    current_turn: int
    status: str
    conclusions: str
    goals_revealed: bool
    revealed_turn: int  # handlingarna är avslöjade till och med det här draget
    revision: int  # ökar vid varje ändring i scenariot


class ActorLabel(BaseModel):
    """Det som startsidan visar om en aktör."""

    name: str
    color: str


class ScenarioSummary(Scenario):
    """Ett scenario i listan på startsidan."""

    actors: list[ActorLabel]


class ScenarioUpdate(BaseModel):
    """Skicka bara de fält som ska ändras."""

    conclusions: str = ""
    gm_notes: str = ""


class Revision(BaseModel):
    revision: int


class ActorCreate(BaseModel):
    name: RequiredText
    goal: str = ""
    color: HexColor
    ability: str = ""  # blir ett bonuskort, +1 en gång per spel
    secret_goal: Annotated[str, StringConstraints(strip_whitespace=True)] = ""


GoalResult = Literal["uppnått", "delvis", "inte"]


class ActorUpdate(BaseModel):
    """Spelledarens bedömning av det dolda målet. None = inte bedömt."""

    goal_result: GoalResult | None


class CapabilityCreate(BaseModel):
    """Ett nytt förmågekort. Bonuskort förbrukas, privilegierade kort är obegränsade."""

    name: Annotated[RequiredText, StringConstraints(max_length=MAX_CAPABILITY_NAME)]
    text: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] = ""
    kind: Literal["bonus", "privileged"]
    value: int = Field(ge=1, le=3)
    uses: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def check_uses(self) -> Self:
        if self.kind == "privileged" and self.uses is not None:
            raise ValueError("Ett privilegierat kort har inget antal")
        if self.kind == "bonus" and self.uses is None:
            self.uses = 1
        return self


class Capability(BaseModel):
    """Ett förmågekort på en aktörs hand."""

    id: int
    actor_id: int
    name: str
    text: str
    kind: Literal["bonus", "privileged"]
    value: int
    uses: int | None  # None = obegränsat
    uses_left: int | None  # None = obegränsat
    deck: Literal["core", "pool"]
    in_hand: bool


class UsedCapability(BaseModel):
    """Ett förmågekort som användes när en handling avgjordes."""

    id: int
    name: str
    value: int  # 0 = en gammal förmåga, som redan räknas i ability_modifier


class Actor(BaseModel):
    id: int
    scenario_id: int
    name: str
    goal: str
    color: str
    ability: str = ""  # alltid tom: ersatt av capabilities, men spelvyn läser den än
    capabilities: list[Capability] = []  # tom om korten är dolda för den som frågar
    capability_count: int = 0  # kort som går att använda, syns för alla
    secret_goal: str | None = None  # None = dolt för den som frågar
    goal_result: GoalResult | None = None


class ActionCreate(Override):
    actor_id: int
    description: RequiredText
    desired_result: str = ""
    pro_arguments: str = ""
    counter_arguments: str = ""
    supporting_fact_ids: list[int] = []  # fakta som argumenten bygger på
    chosen_capability_ids: list[int] = []  # en önskan, spelledaren väljer vid avgörandet


class ActionUpdate(BaseModel):
    """Skicka bara de fält som ska ändras. Övriga lämnas som de är."""

    description: RequiredText = ""
    desired_result: str = ""
    pro_arguments: str = ""
    counter_arguments: str = ""
    supporting_fact_ids: list[int] = []
    chosen_capability_ids: list[int] = []
    narrative: str = ""


class AdjudicateRequest(Override):
    """Antal starka argument enligt spelledarens bedömning, och valda förmågekort.

    Spelledaren kan också justera summan eller avgöra utan tärning. Då krävs decision_reason.
    reason hör till force, se Override."""

    strong_pro: int = Field(default=0, ge=0)
    strong_counter: int = Field(default=0, ge=0)
    capability_ids: list[int] = []
    gm_adjustment: Literal[-3, -2, -1, 1, 2, 3] | None = None
    forced_outcome: Literal["success", "failure"] | None = None
    decision_reason: Reason | None = None

    @model_validator(mode="after")
    def check_decision(self) -> Self:
        if self.gm_adjustment and self.forced_outcome:
            raise ValueError("En justering har ingen effekt utan tärning")
        if (self.gm_adjustment or self.forced_outcome) and self.decision_reason is None:
            raise ValueError("Ingreppet kräver en motivering")
        return self


class PlayerCounterCreate(BaseModel):
    text: Annotated[RequiredText, StringConstraints(max_length=200)]


class PlayerCounter(BaseModel):
    """Ett motargument som en spelare har skrivit mot någon annans handling."""

    id: int
    action_id: int
    actor_id: int  # den som skrev
    actor_name: str
    text: str
    created_at: str


class Action(BaseModel):
    id: int
    scenario_id: int
    actor_id: int
    turn: int
    description: str
    desired_result: str
    pro_arguments: str
    counter_arguments: str
    supporting_fact_ids: list[int]
    chosen_capability_ids: list[int]  # tom om den som frågar inte får se den
    # None tills handlingen är avgjord. modifier är summan, begränsad till -3..+3.
    # De tre andra och gm_modifier är delarna före begränsningen.
    modifier: int | None
    argument_modifier: int | None
    card_modifier: int | None
    ability_modifier: int | None  # förmågekortens summa, eller en gammal förmåga
    capabilities: list[UsedCapability]
    player_counters: list[PlayerCounter]  # bara de som den som frågar får se
    counter_count: int  # antalet syns för alla
    gm_modifier: int  # spelledarens justering, 0 = ingen
    roll: int | None  # None även om handlingen avgjordes utan tärning
    success: bool | None  # None = inte avgjord
    forced_outcome: Literal["success", "failure"] | None  # None = avgjordes inte av spelledaren
    lapsed: bool  # True = utgick, draget slutade utan avgörande
    narrative: str


class Token(BaseModel):
    """En markör på kartan. x och y är procent av kartans storlek."""

    id: int
    scenario_id: int
    actor_id: int | None
    label: str
    x: float
    y: float
    confirmed: bool  # False = syns bara för spelledaren och ägaren


class TokenUpdate(Override):
    x: float = Field(ge=0, le=100)
    y: float = Field(ge=0, le=100)
    action_id: int | None = None  # handlingen som flytten följer av


class Move(BaseModel):
    """En markör som har bytt zon."""

    id: int
    scenario_id: int
    token_id: int
    action_id: int | None
    turn: int
    from_zone: str
    to_zone: str


class Card(BaseModel):
    """Ett händelsekort."""

    id: int
    scenario_id: int
    title: str
    text: str
    modifier: int  # 0 = kortet påverkar inga slag
    actor_id: int | None  # None = gäller alla aktörer
    drawn_turn: int | None  # None = ligger i leken


class InsightCreate(BaseModel):
    """En lärdom som ska sparas. Draget sätts av servern."""

    kind: Literal["insikt", "risk", "fråga"]
    text: Annotated[RequiredText, StringConstraints(max_length=200)]
    action_id: int | None = None  # None = gäller hela draget


class Insight(InsightCreate):
    """En sparad lärdom. turn är draget då den skrevs."""

    id: int
    scenario_id: int
    turn: int
    created_at: str


class FactFields(BaseModel):
    """Något som har blivit sant i spelet. Draget sätts av servern."""

    text: Annotated[RequiredText, StringConstraints(max_length=120)]
    source_action_id: int | None = None  # None = lagt av spelledaren


class FactCreate(FactFields, Override):
    pass


class FactRevoke(Override):
    action_id: int | None = None  # handlingen som gjorde att faktumet inte gäller längre


class Fact(FactFields):
    """Ett lägesfaktum. created_turn 0 = startläget, revoked_turn None = gäller."""

    id: int
    scenario_id: int
    created_turn: int
    revoked_turn: int | None
    revoked_by_action_id: int | None


class IndicatorFields(BaseModel):
    """En mätare från 0 till 10 som visar hur läget utvecklas."""

    name: Annotated[RequiredText, StringConstraints(max_length=30)]
    description: str = ""
    start_value: int = Field(default=5, ge=0, le=10)
    higher_is_better: bool = True


class IndicatorCreate(IndicatorFields, Override):
    pass


class IndicatorChangeCreate(BaseModel):
    """Ett steg upp eller ned på en indikator. Draget sätts av servern."""

    delta: Literal[-2, -1, 1, 2]
    reason: Annotated[RequiredText, StringConstraints(max_length=120)]
    action_id: int | None = None  # None = till exempel ett händelsekort


class IndicatorChange(IndicatorChangeCreate):
    id: int
    indicator_id: int
    turn: int


class Indicator(IndicatorFields):
    """En indikator med värdet just nu och alla ändringar, den äldsta först."""

    id: int
    scenario_id: int
    min_value: int
    max_value: int
    value: int
    changes: list[IndicatorChange]


class TurnValue(BaseModel):
    turn: int  # 0 = start
    value: int


class IndicatorResult(Indicator):
    """En indikator i rapporten, med värdet efter varje drag."""

    values: list[TurnValue]


class ScenarioDetail(Scenario):
    """Ett scenario med allt som spelvyn behöver. Det som rollen inte får se saknas."""

    gm_notes: str | None  # None för alla utom spelledaren
    actors: list[Actor]
    actions: list[Action]
    tokens: list[Token]
    moves: list[Move]
    insights: list[Insight]
    facts: list[Fact]  # även upphävda
    indicators: list[Indicator]
    cards: list[Card]  # bara dragna kort, så att leken förblir hemlig
    cards_left: int
    zones: list[Zone]  # tom om scenariot saknar karta
    interventions: list[InterventionMark]
    skipped_actor_ids: list[int]  # saknade handling när spelledaren avslöjade draget ändå


class ActorResult(Actor):
    successes: int
    failures: int


class ReportTurn(BaseModel):
    turn: int
    cards: list[Card]
    actions: list[Action]
    moves: list[Move]
    insights: list[Insight]
    new_facts: list[Fact]
    revoked_facts: list[Fact]


class Report(BaseModel):
    """Underlag för efterhandsanalysen (AAR). De dolda målen är med först när de avslöjats."""

    has_secret_goals: bool
    scenario: Scenario
    actors: list[ActorResult]
    turns: list[ReportTurn]
    tokens: list[Token]
    facts: list[Fact]  # alla, även startläget
    indicators: list[IndicatorResult]
    interventions: list[Intervention]


# --- Regler som spelledaren får gå förbi ---


class BrokenRule(HTTPException):
    """En regel säger nej. RuleCheck låter spelledaren gå förbi den."""

    def __init__(self, detail: str) -> None:
        super().__init__(status_code=400, detail=detail)


class RuleCheck:
    """Samlar de regler som säger nej till ett anrop.

    Svaret 409 betyder att spelledaren får skicka anropet igen med force och en motivering.
    Andra fel (400) går inte att gå förbi."""

    def __init__(self, override: Override, role: Role = GM) -> None:
        self.override = override
        self.role = role
        self.broken: list[str] = []
        if override.force and role.name != "gm":
            raise HTTPException(status_code=403, detail="Bara spelledaren får gå förbi en regel")

    def check(self, rule: Callable[..., None], *args: object) -> None:
        """Prövar en regel, till exempel check(require_revealed, scenario)."""
        try:
            rule(*args)
        except BrokenRule as error:
            self.broken.append(error.detail)

    def enforce(self) -> None:
        """Stoppar anropet om någon regel bröts och spelledaren inte går förbi den."""
        if self.broken and not self.override.force:
            status = 409 if self.role.name == "gm" else 400
            raise HTTPException(status_code=status, detail=". ".join(self.broken))

    def log(
        self,
        connection: sqlite3.Connection,
        scenario: sqlite3.Row,
        action_id: int | None = None,
        **payload: object,
    ) -> None:
        """Sparar ingreppet, men bara om en regel verkligen bröts."""
        if self.broken:
            log_intervention(
                connection,
                scenario,
                "regel",
                self.override.reason,
                ". ".join(self.broken),
                action_id,
                **payload,
            )


def log_intervention(
    connection: sqlite3.Connection,
    scenario: sqlite3.Row,
    kind: InterventionKind,
    reason: str,
    description: str,
    action_id: int | None = None,
    **payload: object,
) -> None:
    """Sparar ett ingrepp i det aktuella draget."""
    connection.execute(
        """INSERT INTO gm_interventions (scenario_id, turn, kind, action_id, payload, reason)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (
            scenario["id"],
            scenario["current_turn"],
            kind,
            action_id,
            json.dumps({"description": description, **payload}, ensure_ascii=False),
            reason,
        ),
    )


def visible_interventions(
    connection: sqlite3.Connection, scenario_id: int, tokens: list[Token]
) -> list[Intervention]:
    """Ingreppen, utom de som gäller en markör som inte finns i tokens."""
    shown_ids = {None} | {token.id for token in tokens}
    interventions = []
    for row in connection.execute(
        "SELECT * FROM gm_interventions WHERE scenario_id = ? ORDER BY id", (scenario_id,)
    ):
        payload = json.loads(row["payload"])
        if payload.get("token_id") in shown_ids:
            interventions.append(Intervention(**row, description=payload["description"]))
    return interventions


def fetch_skipped_actor_ids(
    connection: sqlite3.Connection, scenario_id: int, turn: int
) -> list[int]:
    """Aktörerna som saknade handling när spelledaren avslöjade draget ändå."""
    rows = connection.execute(
        "SELECT payload FROM gm_interventions WHERE scenario_id = ? AND turn = ?",
        (scenario_id, turn),
    )
    return [
        actor_id
        for row in rows
        for actor_id in json.loads(row["payload"]).get("skipped_actor_ids", [])
    ]


# --- Hjälpfunktioner ---


def fetch_scenario(connection: sqlite3.Connection, scenario_id: int) -> sqlite3.Row:
    """Hämtar ett scenario, eller svarar 404 om det inte finns."""
    row = connection.execute(
        "SELECT * FROM scenarios WHERE id = ?", (scenario_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Scenariot finns inte")
    return row


def fetch_actors(connection: sqlite3.Connection, scenario_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM actors WHERE scenario_id = ? ORDER BY id", (scenario_id,)
    ).fetchall()


def fetch_actor(
    connection: sqlite3.Connection, scenario_id: int, actor_id: int
) -> sqlite3.Row:
    """Hämtar en aktör i scenariot, eller svarar 404 om den inte finns."""
    row = connection.execute(
        "SELECT * FROM actors WHERE id = ? AND scenario_id = ?", (actor_id, scenario_id)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Aktören finns inte i scenariot")
    return row


def fetch_actions(connection: sqlite3.Connection, scenario_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM actions WHERE scenario_id = ? ORDER BY turn, id", (scenario_id,)
    ).fetchall()


def fetch_tokens(connection: sqlite3.Connection, scenario_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM tokens WHERE scenario_id = ? ORDER BY id", (scenario_id,)
    ).fetchall()


def fetch_token(connection: sqlite3.Connection, token_id: int) -> sqlite3.Row:
    """Hämtar en markör, eller svarar 404 om den inte finns."""
    row = connection.execute("SELECT * FROM tokens WHERE id = ?", (token_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Markören finns inte")
    return row


def fetch_moves(connection: sqlite3.Connection, scenario_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM moves WHERE scenario_id = ? ORDER BY id", (scenario_id,)
    ).fetchall()


def fetch_insights(connection: sqlite3.Connection, scenario_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM insights WHERE scenario_id = ? ORDER BY id", (scenario_id,)
    ).fetchall()


def fetch_insight(connection: sqlite3.Connection, insight_id: int) -> sqlite3.Row:
    """Hämtar en insikt, eller svarar 404 om den inte finns."""
    row = connection.execute("SELECT * FROM insights WHERE id = ?", (insight_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Insikten finns inte")
    return row


def fetch_facts(connection: sqlite3.Connection, scenario_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM facts WHERE scenario_id = ? ORDER BY id", (scenario_id,)
    ).fetchall()


def fetch_fact(connection: sqlite3.Connection, fact_id: int) -> sqlite3.Row:
    """Hämtar ett faktum, eller svarar 404 om det inte finns."""
    row = connection.execute("SELECT * FROM facts WHERE id = ?", (fact_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Faktumet finns inte")
    return row


def fetch_indicator(connection: sqlite3.Connection, indicator_id: int) -> sqlite3.Row:
    """Hämtar en indikator, eller svarar 404 om den inte finns."""
    row = connection.execute("SELECT * FROM indicators WHERE id = ?", (indicator_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Indikatorn finns inte")
    return row


def fetch_indicator_change(connection: sqlite3.Connection, change_id: int) -> sqlite3.Row:
    """Hämtar en ändring, eller svarar 404 om den inte finns."""
    row = connection.execute(
        "SELECT * FROM indicator_changes WHERE id = ?", (change_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Ändringen finns inte")
    return row


def build_indicators(connection: sqlite3.Connection, scenario_id: int) -> list[Indicator]:
    """Scenariots indikatorer, var och en med sina ändringar."""
    indicators = connection.execute(
        "SELECT * FROM indicators WHERE scenario_id = ? ORDER BY id", (scenario_id,)
    ).fetchall()
    return [
        Indicator(
            **indicator,
            changes=[
                IndicatorChange(**change)
                for change in connection.execute(
                    "SELECT * FROM indicator_changes WHERE indicator_id = ? ORDER BY id",
                    (indicator["id"],),
                )
            ],
        )
        for indicator in indicators
    ]


def values_per_turn(indicator: Indicator, last_turn: int) -> list[TurnValue]:
    """Värdet vid start (drag 0) och efter varje drag."""
    return [
        TurnValue(
            turn=turn,
            value=indicator.start_value
            + sum(change.delta for change in indicator.changes if change.turn <= turn),
        )
        for turn in range(last_turn + 1)
    ]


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


def fetch_drawn_cards(connection: sqlite3.Connection, scenario_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        """SELECT * FROM cards WHERE scenario_id = ? AND drawn_turn IS NOT NULL
           ORDER BY drawn_turn, id""",
        (scenario_id,),
    ).fetchall()


def fetch_card_effect(connection: sqlite3.Connection, action: sqlite3.Row) -> int:
    """Summan av effekterna från dragets kort för den aktör som utför handlingen."""
    return connection.execute(
        """SELECT COALESCE(SUM(modifier), 0) FROM cards
           WHERE scenario_id = ? AND drawn_turn = ? AND (actor_id IS NULL OR actor_id = ?)""",
        (action["scenario_id"], action["turn"], action["actor_id"]),
    ).fetchone()[0]


def fetch_deck(connection: sqlite3.Connection, scenario_id: int) -> list[sqlite3.Row]:
    """Korten som ligger kvar i leken."""
    return connection.execute(
        "SELECT * FROM cards WHERE scenario_id = ? AND drawn_turn IS NULL", (scenario_id,)
    ).fetchall()


def fetch_card(connection: sqlite3.Connection, card_id: int) -> sqlite3.Row:
    """Hämtar ett kort, eller svarar 404 om det inte finns."""
    row = connection.execute("SELECT * FROM cards WHERE id = ?", (card_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Kortet finns inte")
    return row


def fetch_action(connection: sqlite3.Connection, action_id: int) -> sqlite3.Row:
    """Hämtar en handling, eller svarar 404 om den inte finns."""
    row = connection.execute("SELECT * FROM actions WHERE id = ?", (action_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Handlingen finns inte")
    return row


def fetch_turn_actions(
    connection: sqlite3.Connection, scenario_id: int, turn: int
) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM actions WHERE scenario_id = ? AND turn = ? ORDER BY id",
        (scenario_id, turn),
    ).fetchall()


def build_advice_prompt(connection: sqlite3.Connection, action: sqlite3.Row) -> str:
    """Samlar det som AI-rådgivaren behöver: scenariot, tidigare utfall och dragets kort."""
    scenario = fetch_scenario(connection, action["scenario_id"])
    actors = {row["id"]: row for row in fetch_actors(connection, scenario["id"])}
    earlier = [
        f"Drag {row['turn']}, {actors[row['actor_id']]['name']}: {row['description']} "
        f"({outcome_name(row)}). {row['narrative']}"
        for row in fetch_actions(connection, scenario["id"])
        if row["turn"] < action["turn"]
    ]
    cards = [
        f"{card['title']}: {card['text']}"
        for card in fetch_drawn_cards(connection, scenario["id"])
        if card["drawn_turn"] == action["turn"]
    ]
    tokens = []
    for token in fetch_tokens(connection, scenario["id"]):
        if not token["confirmed"]:
            continue  # berättelsen visas på projektorn, så AI:n ska inte känna till markören
        owner = actors[token["actor_id"]]["name"] if token["actor_id"] else "neutral"
        tokens.append(f"{token['label']} ({owner}): {zone_name(token['x'], token['y'])}")
    all_facts = fetch_facts(connection, scenario["id"])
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
    return build_prompt(
        scenario,
        actors[action["actor_id"]],
        dict(action) | {"counter_arguments": "\n".join(counters)},
        earlier,
        cards,
        tokens,
        facts,
        supporting_facts,
    )


def is_adjudicated(action: sqlite3.Row) -> bool:
    """roll duger inte, för den saknas när spelledaren avgör utan tärning."""
    return action["success"] is not None


def outcome_name(action: sqlite3.Row) -> str:
    if not is_adjudicated(action):
        return "utgick"
    return "lyckad" if action["success"] else "misslyckad"


def require_not_lapsed(action: sqlite3.Row) -> None:
    if action["lapsed"]:
        raise HTTPException(status_code=400, detail="Handlingen utgick när draget avslutades")


def fetch_capabilities(connection: sqlite3.Connection, scenario_id: int) -> list[Capability]:
    """Alla förmågekort i scenariot. En rad i action_capabilities är en användning. Rader med
    free = 1 räknas inte."""
    rows = connection.execute(
        """SELECT capabilities.*,
                  uses - (SELECT COUNT(*) FROM action_capabilities
                          WHERE capability_id = capabilities.id AND free = 0) AS uses_left
           FROM capabilities WHERE scenario_id = ? ORDER BY id""",
        (scenario_id,),
    )
    return [Capability(**row) for row in rows]  # NULL minus ett antal är NULL: obegränsat


def build_actors(
    connection: sqlite3.Connection, scenario_id: int, role: Role, goals_revealed: bool = False
) -> list[Actor]:
    """Aktörerna som rollen får se dem: av andra syns bara antalet kort, inte målet."""
    cards = fetch_capabilities(connection, scenario_id)
    actors = []
    for row in fetch_actors(connection, scenario_id):
        own_cards = [card for card in cards if card.actor_id == row["id"]]
        is_own = owns_actor(role, row["id"])
        show_goal = is_own or goals_revealed
        actors.append(
            Actor(
                id=row["id"],
                scenario_id=row["scenario_id"],
                name=row["name"],
                goal=row["goal"],
                color=row["color"],
                capabilities=own_cards if is_own else [],
                capability_count=sum(is_usable(card) for card in own_cards),
                secret_goal=row["secret_goal"] if show_goal else None,
                goal_result=row["goal_result"] if show_goal else None,
            )
        )
    return actors


def is_spent(card: Capability) -> bool:
    return card.uses_left is not None and card.uses_left <= 0


def is_usable(card: Capability) -> bool:
    """Kortet är på handen och inte förbrukat."""
    return card.in_hand and not is_spent(card)


def build_action(connection: sqlite3.Connection, row: sqlite3.Row) -> Action:
    """En handling med förmågekorten som användes och spelarnas motargument."""
    used = [
        UsedCapability(**card)
        for card in connection.execute(
            """SELECT capabilities.id, capabilities.name, action_capabilities.value
               FROM action_capabilities
               JOIN capabilities ON capabilities.id = capability_id
               WHERE action_id = ? ORDER BY capabilities.id""",
            (row["id"],),
        )
    ]
    fields = dict(row)
    fields["supporting_fact_ids"] = json.loads(row["supporting_fact_ids"])
    fields["chosen_capability_ids"] = json.loads(row["chosen_capability_ids"])
    if is_adjudicated(row):
        # Antingen en gammal förmåga eller nya förmågekort, aldrig båda.
        fields["ability_modifier"] = (row["ability_modifier"] or 0) + sum(
            card.value for card in used
        )
    counters = fetch_counters(connection, row["id"])
    return Action(
        **fields, capabilities=used, player_counters=counters, counter_count=len(counters)
    )


def fetch_counters(connection: sqlite3.Connection, action_id: int) -> list[PlayerCounter]:
    rows = connection.execute(
        """SELECT player_counters.*, actors.name AS actor_name
           FROM player_counters JOIN actors ON actors.id = player_counters.actor_id
           WHERE action_id = ? ORDER BY player_counters.id""",
        (action_id,),
    )
    return [PlayerCounter(**row) for row in rows]


def fetch_counter(connection: sqlite3.Connection, counter_id: int) -> sqlite3.Row:
    """Hämtar ett motargument, eller svarar 404 om det inte finns."""
    row = connection.execute(
        "SELECT * FROM player_counters WHERE id = ?", (counter_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Motargumentet finns inte")
    return row


def filter_actions(
    actions: list[Action], turn: int, revealed_turn: int, role: Role
) -> list[Action]:
    """Handlingarna som rollen får se dem.

    Dragen är simultana: andras handlingar har tomma texter tills spelledaren avslöjar draget,
    eller avgör just den handlingen i förväg.
    Vilka kort en aktör önskar använda syns bara för aktören själv och spelledaren.
    Spelarnas motargument syns för alla när handlingen är avgjord, innan dess bara för den som
    skrev och spelledaren."""
    if role.name == "gm":
        return actions
    hidden = {
        "description": "",
        "desired_result": "",
        "pro_arguments": "",
        "counter_arguments": "",
        "supporting_fact_ids": [],
    }
    visible = []
    for action in actions:
        changes = {}
        if not owns_actor(role, action.actor_id):
            changes["chosen_capability_ids"] = []
            if action.turn == turn and revealed_turn < turn and action.success is None:
                changes |= hidden
        if action.success is None and not action.lapsed:
            changes["player_counters"] = [
                counter for counter in action.player_counters if counter.actor_id == role.actor_id
            ]
        visible.append(action.model_copy(update=changes))
    return visible


def visible_tokens(connection: sqlite3.Connection, scenario_id: int, role: Role) -> list[Token]:
    """Obekräftade markörer syns bara för spelledaren och aktören som äger dem."""
    return [
        Token(**row)
        for row in fetch_tokens(connection, scenario_id)
        if row["confirmed"] or owns_actor(role, row["actor_id"])
    ]


def visible_moves(
    connection: sqlite3.Connection, scenario_id: int, tokens: list[Token]
) -> list[Move]:
    """Förflyttningarna för de markörer som syns, annars avslöjar listan en dold markör."""
    shown_ids = {token.id for token in tokens}
    return [
        Move(**row)
        for row in fetch_moves(connection, scenario_id)
        if row["token_id"] in shown_ids
    ]


def visible_insights(
    connection: sqlite3.Connection, scenario_id: int, role: Role
) -> list[Insight]:
    """Insikterna är spelledarens egna."""
    if role.name != "gm":
        return []
    return [Insight(**row) for row in fetch_insights(connection, scenario_id)]


def choose_capabilities(
    connection: sqlite3.Connection,
    scenario_id: int,
    actor_id: int,
    capability_ids: list[int],
    rules: RuleCheck | None = None,
) -> list[Capability]:
    """Hämtar de valda korten, eller svarar 400 om något av dem inte får användas.

    Med rules får spelledaren gå förbi att ett kort är förbrukat."""
    cards = {card.id: card for card in fetch_capabilities(connection, scenario_id)}
    chosen = []
    for capability_id in capability_ids:
        card = cards.get(capability_id)
        if card is None:
            problem = "Förmågekortet finns inte i det här scenariot"
        elif card.actor_id != actor_id:
            problem = f"Kortet {card.name} tillhör en annan aktör"
        elif not card.in_hand:
            problem = f"Aktören har inte kortet {card.name} på handen"
        elif card in chosen:
            problem = f"Kortet {card.name} är valt två gånger"
        elif is_spent(card) and rules is None:
            problem = f"Kortet {card.name} är förbrukat"
        else:
            if is_spent(card):
                rules.broken.append(f"Kortet {card.name} är förbrukat")
            chosen.append(card)
            continue
        raise HTTPException(status_code=400, detail=problem)
    return chosen


def require_counters_open(
    connection: sqlite3.Connection, scenario: sqlite3.Row, action: sqlite3.Row
) -> None:
    """Motargument skrivs mellan avslöjandet och avgörandet."""
    if is_adjudicated(action):
        raise HTTPException(status_code=400, detail="Handlingen är redan avgjord")
    if action["turn"] != scenario["current_turn"] or not is_revealed(scenario):
        raise HTTPException(status_code=400, detail="Handlingen är inte avslöjad än")


def require_gm_fields(role: Role, fields: Set[str]) -> None:
    """Motargumenten kommer från de andra aktörerna, och berättelsen är spelledarens."""
    if role.name != "gm" and fields & {"counter_arguments", "narrative"}:
        raise HTTPException(
            status_code=403, detail="Motargument och berättelse skrivs av spelledaren"
        )


def require_facts_valid(
    connection: sqlite3.Connection, scenario_id: int, fact_ids: list[int]
) -> None:
    """Argument får bara bygga på fakta som finns i scenariot och fortfarande gäller."""
    facts = {fact["id"]: fact for fact in fetch_facts(connection, scenario_id)}
    for fact_id in fact_ids:
        if fact_id not in facts:
            raise HTTPException(status_code=400, detail="Faktumet finns inte i scenariot")
        if facts[fact_id]["revoked_turn"] is not None:
            raise HTTPException(
                status_code=400, detail=f"Faktumet är upphävt: {facts[fact_id]['text']}"
            )


def require_decided_action(
    connection: sqlite3.Connection, scenario_id: int, action_id: int
) -> sqlite3.Row:
    """Hämtar en handling som måste vara avgjord och höra till scenariot."""
    action = fetch_action(connection, action_id)
    if action["scenario_id"] != scenario_id:
        raise HTTPException(status_code=400, detail="Handlingen hör till ett annat scenario")
    if not is_adjudicated(action):
        raise HTTPException(status_code=400, detail="Handlingen är inte avgjord än")
    return action


def require_success(action: sqlite3.Row) -> None:
    """Bara en lyckad handling kan skapa eller upphäva fakta."""
    if not action["success"]:
        raise BrokenRule("Bara en lyckad handling kan ändra läget")


def is_revealed(scenario: sqlite3.Row) -> bool:
    """Spelledaren bestämmer när dragets handlingar avslöjas, se reveal_actions."""
    return scenario["revealed_turn"] >= scenario["current_turn"]


def require_not_revealed(scenario: sqlite3.Row, role: Role) -> None:
    """Simultana drag: en spelare får inte ändra sig efter att ha sett de andras handlingar."""
    if role.name != "gm" and is_revealed(scenario):
        raise HTTPException(
            status_code=400,
            detail="Handlingarna är avslöjade. Be spelledaren om något måste rättas",
        )


def require_turn_open(connection: sqlite3.Connection, scenario: sqlite3.Row) -> None:
    """Simultana drag: inget får läggas till när draget har börjat avgöras."""
    actions = fetch_turn_actions(connection, scenario["id"], scenario["current_turn"])
    if any(is_adjudicated(action) for action in actions):
        raise BrokenRule("Draget har börjat avgöras. Vänta till nästa drag")


def fetch_decided_ids(connection: sqlite3.Connection, scenario: sqlite3.Row) -> set[int]:
    """De avgjorda handlingarna i det aktuella draget."""
    return {
        action["id"]
        for action in fetch_turn_actions(connection, scenario["id"], scenario["current_turn"])
        if is_adjudicated(action)
    }


def require_move_allowed(decided_ids: set[int]) -> None:
    """En förflyttning är en följd av något som har avgjorts i draget, inte ett eget drag."""
    if not decided_ids:
        raise BrokenRule("Flytta markörer efter att en handling har avgjorts")


def require_move_action(decided_ids: set[int], action_id: int | None) -> None:
    if action_id is not None and action_id not in decided_ids:
        raise HTTPException(
            status_code=400,
            detail="Förflyttningen måste höra till en avgjord handling i det här draget",
        )


def require_revealed(scenario: sqlite3.Row) -> None:
    """Alla ska ha fått se handlingen, och kunnat invända, innan den avgörs."""
    if not is_revealed(scenario):
        raise BrokenRule("Avslöja handlingarna innan ni avgör dem")


def fetch_missing_actors(
    connection: sqlite3.Connection, scenario_id: int, turn: int
) -> list[sqlite3.Row]:
    """Aktörerna som inte har lagt en handling, utom dem som spelledaren har gått vidare utan."""
    actions = fetch_turn_actions(connection, scenario_id, turn)
    done_ids = {action["actor_id"] for action in actions}
    done_ids.update(fetch_skipped_actor_ids(connection, scenario_id, turn))
    return [
        actor for actor in fetch_actors(connection, scenario_id) if actor["id"] not in done_ids
    ]


def require_all_actors_ready(
    connection: sqlite3.Connection, scenario_id: int, turn: int
) -> None:
    """Simultana drag: alla aktörer måste ha lagt en handling innan något avgörs."""
    if len(fetch_actors(connection, scenario_id)) < MIN_ACTORS:
        raise BrokenRule(f"Det behövs minst {MIN_ACTORS} aktörer")
    missing = [actor["name"] for actor in fetch_missing_actors(connection, scenario_id, turn)]
    if missing:
        raise BrokenRule(f"Handling saknas från: {', '.join(missing)}")


def require_all_decided(actions: list[sqlite3.Row]) -> None:
    """Draget är klart när det har handlingar och alla är avgjorda."""
    if not actions:
        raise BrokenRule("Draget har inga handlingar")
    if not all(is_adjudicated(action) for action in actions):
        raise BrokenRule("Alla handlingar är inte avgjorda")


def require_no_actions(connection: sqlite3.Connection, scenario_id: int) -> None:
    if fetch_actions(connection, scenario_id):
        raise BrokenRule("Indikatorer läggs till före den första handlingen")


# --- Endpoints ---


@app.get("/api/health")
def get_health() -> HealthResponse:
    """Visar att backend är igång."""
    return HealthResponse(status="ok")


@app.get("/api/me")
def get_me(role: CurrentRole) -> Me:
    """Vem är jag? Svaret beror på koden i X-Access-Code."""
    if role.name != "player":
        return Me(role=role.name)
    with open_db() as connection:
        return Me(
            role=role.name,
            actor=ActorName(**fetch_actor(connection, role.scenario_id, role.actor_id)),
            scenario=ScenarioName(**fetch_scenario(connection, role.scenario_id)),
        )


@app.get("/api/network", dependencies=GM_ONLY)
def get_network() -> Network:
    """Datorns adresser i lokala nätverket, till spelarlänkarna."""
    return Network(addresses=local_addresses())


@app.get("/api/scenarios/{scenario_id}/invites", dependencies=GM_ONLY)
def list_invites(scenario_id: int) -> list[Invite]:
    """En spelarlänk per aktör. Det här är enda svaret som innehåller spelarnas koder."""
    with open_db() as connection:
        fetch_scenario(connection, scenario_id)
        return [
            Invite(
                actor_id=actor["id"],
                name=actor["name"],
                color=actor["color"],
                path=f"/#/spela/{actor['access_code']}",
            )
            for actor in fetch_actors(connection, scenario_id)
        ]


@app.get("/api/scenarios")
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


@app.post("/api/scenarios", status_code=201, dependencies=GM_ONLY)
def create_scenario(scenario: ScenarioCreate) -> Scenario:
    with open_db() as connection:
        cursor = connection.execute(
            "INSERT INTO scenarios (title, background, question) VALUES (?, ?, ?)",
            (scenario.title, scenario.background, scenario.question),
        )
        return Scenario(**fetch_scenario(connection, cursor.lastrowid))


@app.get("/api/scenarios/{scenario_id}")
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
            zones=ZONES if tokens else [],
            interventions=visible_interventions(connection, scenario_id, tokens),
            skipped_actor_ids=fetch_skipped_actor_ids(
                connection, scenario_id, scenario["current_turn"]
            ),
        )


@app.get("/api/scenarios/{scenario_id}/revision")
def get_revision(scenario_id: int) -> Revision:
    """Billig fråga för projektorvyn: har något ändrats?"""
    with open_db() as connection:
        return Revision(revision=fetch_scenario(connection, scenario_id)["revision"])


@app.post("/api/scenarios/{scenario_id}/reveal-actions", dependencies=GM_ONLY)
def reveal_actions(scenario_id: int, override: Override = Override()) -> Scenario:
    """Avslöjar dragets handlingar för alla samtidigt, när alla aktörer har lagt sina."""
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        turn = scenario["current_turn"]
        rules = RuleCheck(override)
        rules.check(require_all_actors_ready, connection, scenario_id, turn)
        rules.enforce()
        missing = fetch_missing_actors(connection, scenario_id, turn)
        rules.log(connection, scenario, skipped_actor_ids=[actor["id"] for actor in missing])
        connection.execute(
            "UPDATE scenarios SET revealed_turn = current_turn WHERE id = ?", (scenario_id,)
        )
        mark_changed(connection, scenario_id)
        return Scenario(**fetch_scenario(connection, scenario_id))


@app.post("/api/scenarios/{scenario_id}/reveal-goals", dependencies=GM_ONLY)
def reveal_goals(scenario_id: int) -> Scenario:
    """Avslöjar de dolda målen. Bara en nollställning döljer dem igen."""
    with open_db() as connection:
        fetch_scenario(connection, scenario_id)
        connection.execute(
            "UPDATE scenarios SET goals_revealed = 1 WHERE id = ?", (scenario_id,)
        )
        mark_changed(connection, scenario_id)
        return Scenario(**fetch_scenario(connection, scenario_id))


@app.patch("/api/actors/{actor_id}", dependencies=GM_ONLY)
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


@app.post("/api/scenarios/{scenario_id}/actors", status_code=201, dependencies=GM_ONLY)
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


@app.post(
    "/api/scenarios/{scenario_id}/actors/{actor_id}/capabilities",
    status_code=201,
    dependencies=GM_ONLY,
)
def create_capability(scenario_id: int, actor_id: int, capability: CapabilityCreate) -> Capability:
    """Ger en aktör ett förmågekort."""
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        actor = fetch_actor(connection, scenario_id, actor_id)
        require_turn_open(connection, scenario)
        existing = [
            card
            for card in fetch_capabilities(connection, scenario_id)
            if card.actor_id == actor_id
        ]
        if len(existing) >= MAX_CAPABILITIES:
            raise HTTPException(
                status_code=400,
                detail=f"En aktör kan ha högst {MAX_CAPABILITIES} förmågekort",
            )
        new_id = insert_capability(connection, actor, **capability.model_dump())
        mark_changed(connection, scenario_id)
        return next(
            card for card in fetch_capabilities(connection, scenario_id) if card.id == new_id
        )


@app.patch("/api/scenarios/{scenario_id}", dependencies=GM_ONLY)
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


@app.post("/api/scenarios/{scenario_id}/actions", status_code=201, dependencies=PARTICIPANTS)
def create_action(scenario_id: int, action: ActionCreate, role: CurrentRole) -> Action:
    """Lägger en handling i scenariots aktuella drag. En spelare bara för sin egen aktör."""
    require_own_scenario(role, scenario_id)
    require_own_actor(role, action.actor_id)
    rules = RuleCheck(action, role)
    if action.counter_arguments:
        require_gm_fields(role, {"counter_arguments"})
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        actor_ids = {actor["id"] for actor in fetch_actors(connection, scenario_id)}
        if action.actor_id not in actor_ids:
            raise HTTPException(status_code=400, detail="Aktören finns inte i scenariot")
        require_not_revealed(scenario, role)
        # Avgörs en handling före avslöjandet får de som inte har lagt sin ändå göra det.
        earlier = fetch_turn_actions(connection, scenario_id, scenario["current_turn"])
        is_first = all(row["actor_id"] != action.actor_id for row in earlier)
        if is_revealed(scenario) or not is_first:
            rules.check(require_turn_open, connection, scenario)
        rules.enforce()
        require_facts_valid(connection, scenario_id, action.supporting_fact_ids)
        choose_capabilities(
            connection, scenario_id, action.actor_id, action.chosen_capability_ids
        )
        cursor = connection.execute(
            """INSERT INTO actions (scenario_id, actor_id, turn, description, desired_result,
                                    pro_arguments, counter_arguments, supporting_fact_ids,
                                    chosen_capability_ids)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                scenario_id,
                action.actor_id,
                scenario["current_turn"],
                action.description,
                action.desired_result,
                action.pro_arguments,
                action.counter_arguments,
                json.dumps(action.supporting_fact_ids),
                json.dumps(action.chosen_capability_ids),
            ),
        )
        rules.log(connection, scenario, cursor.lastrowid)
        mark_changed(connection, scenario_id)
        return build_action(connection, fetch_action(connection, cursor.lastrowid))


@app.put("/api/actions/{action_id}", dependencies=PARTICIPANTS)
def update_action(action_id: int, update: ActionUpdate, role: CurrentRole) -> Action:
    """Före avgörandet ändras handlingen, efter avgörandet bara berättelsen."""
    changes = update.model_dump(exclude_unset=True)  # bara fälten som skickades in
    with open_db() as connection:
        action = fetch_action(connection, action_id)
        require_own_actor(role, action["actor_id"])
        require_gm_fields(role, changes.keys())
        require_not_lapsed(action)
        if is_adjudicated(action) and changes.keys() - {"narrative"}:
            raise HTTPException(
                status_code=400, detail="Handlingen är avgjord. Bara berättelsen kan ändras"
            )
        if not is_adjudicated(action) and "narrative" in changes:
            raise HTTPException(
                status_code=400, detail="Berättelsen skrivs när handlingen är avgjord"
            )
        if not is_adjudicated(action):
            scenario = fetch_scenario(connection, action["scenario_id"])
            require_not_revealed(scenario, role)
        if "supporting_fact_ids" in changes:
            fact_ids = changes["supporting_fact_ids"]
            require_facts_valid(connection, action["scenario_id"], fact_ids)
            changes["supporting_fact_ids"] = json.dumps(fact_ids)
        if "chosen_capability_ids" in changes:
            card_ids = changes["chosen_capability_ids"]
            choose_capabilities(connection, action["scenario_id"], action["actor_id"], card_ids)
            changes["chosen_capability_ids"] = json.dumps(card_ids)
        # Kolumnnamnen kommer från ActionUpdate, aldrig direkt från användaren.
        for column, value in changes.items():
            connection.execute(
                f"UPDATE actions SET {column} = ? WHERE id = ?", (value, action_id)
            )
        mark_changed(connection, action["scenario_id"])
        return build_action(connection, fetch_action(connection, action_id))


@app.post("/api/actions/{action_id}/counters", status_code=201, dependencies=PLAYERS_ONLY)
def create_counter(
    action_id: int, counter: PlayerCounterCreate, role: CurrentRole
) -> PlayerCounter:
    """En spelare skriver ett motargument mot en annan aktörs handling i det aktuella draget."""
    with open_db() as connection:
        action = fetch_action(connection, action_id)
        require_own_scenario(role, action["scenario_id"])
        if role.actor_id == action["actor_id"]:
            raise HTTPException(
                status_code=403, detail="Motargument skrivs mot de andras handlingar"
            )
        scenario = fetch_scenario(connection, action["scenario_id"])
        require_counters_open(connection, scenario, action)
        cursor = connection.execute(
            "INSERT INTO player_counters (action_id, actor_id, text) VALUES (?, ?, ?)",
            (action_id, role.actor_id, counter.text),
        )
        mark_changed(connection, scenario["id"])
        counters = fetch_counters(connection, action_id)
        return next(item for item in counters if item.id == cursor.lastrowid)


@app.delete("/api/counters/{counter_id}", dependencies=PARTICIPANTS)
def delete_counter(counter_id: int, role: CurrentRole) -> PlayerCounter:
    """Den som skrev eller spelledaren tar bort ett motargument innan handlingen är avgjord."""
    with open_db() as connection:
        row = fetch_counter(connection, counter_id)
        if not owns_actor(role, row["actor_id"]):
            raise HTTPException(status_code=403, detail="Motargumentet är skrivet av någon annan")
        action = fetch_action(connection, row["action_id"])
        if is_adjudicated(action):
            raise HTTPException(status_code=400, detail="Handlingen är redan avgjord")
        counters = fetch_counters(connection, action["id"])
        connection.execute("DELETE FROM player_counters WHERE id = ?", (counter_id,))
        mark_changed(connection, action["scenario_id"])
        return next(item for item in counters if item.id == counter_id)


@app.post("/api/actions/{action_id}/advice", dependencies=GM_ONLY)
def advise_action(action_id: int) -> Advice:
    """Frågar AI-rådgivaren vilka argument som är starka. Inget sparas eller avgörs."""
    with open_db() as connection:
        action = fetch_action(connection, action_id)
        if is_adjudicated(action):
            raise HTTPException(status_code=400, detail="Handlingen är redan avgjord")
        prompt = build_advice_prompt(connection, action)
    # Databasen är stängd här, så att den inte är upptagen medan Claude svarar.
    try:
        return ask_advisor(prompt)
    except AdvisorError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@app.post("/api/actions/{action_id}/narrative-draft", dependencies=GM_ONLY)
def draft_action_narrative(action_id: int) -> NarrativeDraft:
    """Ber AI:n om ett utkast till berättelse. Inget sparas."""
    with open_db() as connection:
        action = fetch_action(connection, action_id)
        if not is_adjudicated(action):
            raise HTTPException(status_code=400, detail="Handlingen är inte avgjord än")
        prompt = build_advice_prompt(connection, action)
    try:
        return draft_narrative(prompt, bool(action["success"]))
    except AdvisorError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@app.post("/api/actions/{action_id}/adjudicate", dependencies=GM_ONLY)
def adjudicate_action(action_id: int, request: AdjudicateRequest) -> Action:
    """Slår 2T6 + modifierare från argument, händelsekort och förmågekort. Handlingen låses.

    Spelledaren kan justera summan, eller bestämma utfallet utan att något slag görs."""
    with open_db() as connection:
        action = fetch_action(connection, action_id)
        if is_adjudicated(action):
            raise HTTPException(status_code=400, detail="Handlingen är redan avgjord")
        require_not_lapsed(action)
        scenario = fetch_scenario(connection, action["scenario_id"])
        rules = RuleCheck(request)
        rules.check(require_all_actors_ready, connection, scenario["id"], action["turn"])
        rules.check(require_revealed, scenario)
        adjustment = request.gm_adjustment or 0
        forced = request.forced_outcome
        strong = (request.strong_pro, request.strong_counter)
        card_effect = fetch_card_effect(connection, action)
        chosen = choose_capabilities(
            connection, scenario["id"], action["actor_id"], request.capability_ids, rules
        )
        capability_sum = sum(card.value for card in chosen)
        for card in chosen:
            has_effect = capability_has_effect(
                *strong, card_effect, capability_sum, card.value, adjustment
            )
            if not has_effect and not forced:  # utan slag finns ingen summa att påverka
                raise HTTPException(
                    status_code=400,
                    detail=f"Kortet {card.name} ger ingen effekt: summan blir densamma utan det",
                )

        rules.enforce()

        modifier = total_modifier(*strong, card_effect, capability_sum, adjustment)
        roll = None if forced else roll_2d6()
        success = forced == "success" if forced else adjudicate(roll, modifier.total)
        connection.execute(
            """UPDATE actions SET modifier = ?, argument_modifier = ?, card_modifier = ?,
                                  gm_modifier = ?, roll = ?, success = ?, forced_outcome = ?
               WHERE id = ?""",
            (
                modifier.total,
                modifier.argument,
                modifier.card,
                modifier.gm,
                roll,
                success,
                forced,
                action_id,
            ),
        )
        connection.executemany(
            """INSERT INTO action_capabilities (action_id, capability_id, value, free)
               VALUES (?, ?, ?, ?)""",
            [(action_id, card.id, card.value, is_spent(card)) for card in chosen],
        )
        rules.log(connection, scenario, action_id)
        if adjustment:
            log_intervention(
                connection,
                scenario,
                "justering",
                request.decision_reason,
                f"Justerade summan med {adjustment:+d}",
                action_id,
                adjustment=adjustment,
            )
        if forced:
            log_intervention(
                connection,
                scenario,
                "utan tärning",
                request.decision_reason,
                f"Avgjorde handlingen som {'lyckad' if success else 'misslyckad'} utan tärning",
                action_id,
                forced_outcome=forced,
            )
        mark_changed(connection, scenario["id"])
        return build_action(connection, fetch_action(connection, action_id))


def describe_links(connection: sqlite3.Connection, action_id: int) -> list[str]:
    """Fakta och indikatorändringar som följde av handlingen."""
    facts = connection.execute(
        "SELECT text FROM facts WHERE source_action_id = ?", (action_id,)
    ).fetchall()
    revoked = connection.execute(
        "SELECT text FROM facts WHERE revoked_by_action_id = ?", (action_id,)
    ).fetchall()
    changes = connection.execute(
        """SELECT name FROM indicator_changes JOIN indicators ON indicators.id = indicator_id
           WHERE action_id = ?""",
        (action_id,),
    ).fetchall()
    return (
        [f"faktumet {row['text']}" for row in facts]
        + [f"upphävandet av {row['text']}" for row in revoked]
        + [f"ändringen av {row['name']}" for row in changes]
    )


@app.post("/api/actions/{action_id}/reopen", dependencies=GM_ONLY)
def reopen_action(action_id: int, motivation: Motivation) -> Action:
    """Tar bort ett avgörande i det aktuella draget och ger tillbaka korten som användes."""
    with open_db() as connection:
        action = fetch_action(connection, action_id)
        scenario = fetch_scenario(connection, action["scenario_id"])
        if not is_adjudicated(action):
            raise HTTPException(status_code=400, detail="Handlingen är inte avgjord än")
        if action["turn"] != scenario["current_turn"]:
            raise HTTPException(
                status_code=400, detail="Bara avgöranden i det aktuella draget går att återöppna"
            )
        links = describe_links(connection, action_id)
        if links:
            raise HTTPException(
                status_code=400,
                detail=f"Ångra först det som följde av handlingen: {', '.join(links)}",
            )
        before = build_action(connection, action)
        roll = "utan tärning" if before.roll is None else f"slag {before.roll} {before.modifier:+d}"
        log_intervention(
            connection,
            scenario,
            "återöppnat",
            motivation.reason,
            f"Tog tillbaka avgörandet ({outcome_name(action)}, {roll})",
            action_id,
            roll=before.roll,
            modifier=before.modifier,
            success=before.success,
            narrative=before.narrative,
            capability_ids=[card.id for card in before.capabilities],
        )
        connection.execute("DELETE FROM action_capabilities WHERE action_id = ?", (action_id,))
        connection.execute(
            """UPDATE actions SET modifier = NULL, argument_modifier = NULL, card_modifier = NULL,
                                  gm_modifier = 0, roll = NULL, success = NULL,
                                  forced_outcome = NULL, narrative = ''
               WHERE id = ?""",
            (action_id,),
        )
        mark_changed(connection, scenario["id"])
        return build_action(connection, fetch_action(connection, action_id))


@app.post("/api/capabilities/{capability_id}/restore-use", dependencies=GM_ONLY)
def restore_capability_use(capability_id: int, motivation: Motivation) -> Capability:
    """Ger tillbaka den senaste användningen av ett förmågekort. Utfallet ändras inte."""
    with open_db() as connection:
        row = connection.execute(
            "SELECT scenario_id FROM capabilities WHERE id = ?", (capability_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Förmågekortet finns inte")
        scenario = fetch_scenario(connection, row["scenario_id"])
        cards = {card.id: card for card in fetch_capabilities(connection, scenario["id"])}
        card = cards[capability_id]
        if card.uses is None or card.uses_left == card.uses:
            raise HTTPException(
                status_code=400, detail=f"Kortet {card.name} har ingen användning att ge tillbaka"
            )
        used_id = connection.execute(
            """SELECT MAX(action_id) FROM action_capabilities
               WHERE capability_id = ? AND free = 0""",
            (capability_id,),
        ).fetchone()[0]
        connection.execute(
            "UPDATE action_capabilities SET free = 1 WHERE capability_id = ? AND action_id = ?",
            (capability_id, used_id),
        )
        owner = fetch_actor(connection, scenario["id"], card.actor_id)
        log_intervention(
            connection,
            scenario,
            "kort tillbaka",
            motivation.reason,
            f"Gav tillbaka kortet {card.name} till {owner['name']}",
            capability_id=capability_id,
            used_in_action_id=used_id,
        )
        mark_changed(connection, scenario["id"])
        cards = fetch_capabilities(connection, scenario["id"])
        return next(card for card in cards if card.id == capability_id)


@app.post("/api/scenarios/{scenario_id}/next-turn", dependencies=GM_ONLY)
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


@app.post("/api/scenarios/{scenario_id}/insights", status_code=201, dependencies=GM_ONLY)
def create_insight(scenario_id: int, insight: InsightCreate) -> Insight:
    """Sparar en lärdom i det aktuella draget."""
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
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


@app.delete("/api/insights/{insight_id}", dependencies=GM_ONLY)
def delete_insight(insight_id: int) -> Insight:
    """Tar bort en insikt och returnerar den."""
    with open_db() as connection:
        insight = Insight(**fetch_insight(connection, insight_id))
        connection.execute("DELETE FROM insights WHERE id = ?", (insight_id,))
        mark_changed(connection, insight.scenario_id)
        return insight


@app.post("/api/scenarios/{scenario_id}/facts", status_code=201, dependencies=GM_ONLY)
def create_fact(scenario_id: int, fact: FactCreate) -> Fact:
    """Lägger till ett faktum i det aktuella draget."""
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        rules = RuleCheck(fact)
        if fact.source_action_id is not None:
            action = require_decided_action(connection, scenario_id, fact.source_action_id)
            rules.check(require_success, action)
        rules.enforce()
        rules.log(connection, scenario, fact.source_action_id)
        new_id = connection.execute(
            """INSERT INTO facts (scenario_id, text, source_action_id, created_turn)
               VALUES (?, ?, ?, ?)""",
            (scenario_id, fact.text, fact.source_action_id, scenario["current_turn"]),
        ).lastrowid
        mark_changed(connection, scenario_id)
        return Fact(**fetch_fact(connection, new_id))


@app.post("/api/facts/{fact_id}/revoke", dependencies=GM_ONLY)
def revoke_fact(fact_id: int, revoke: FactRevoke = FactRevoke()) -> Fact:
    """Upphäver ett faktum som inte stämmer längre. Det finns kvar i historiken."""
    with open_db() as connection:
        fact = fetch_fact(connection, fact_id)
        if fact["revoked_turn"] is not None:
            raise HTTPException(status_code=400, detail="Faktumet är redan upphävt")
        scenario = fetch_scenario(connection, fact["scenario_id"])
        rules = RuleCheck(revoke)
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


@app.post("/api/facts/{fact_id}/restore", dependencies=GM_ONLY)
def restore_fact(fact_id: int) -> Fact:
    """Ångrar ett upphävande från det aktuella draget, så att faktumet gäller igen."""
    with open_db() as connection:
        fact = fetch_fact(connection, fact_id)
        scenario = fetch_scenario(connection, fact["scenario_id"])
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


@app.delete("/api/facts/{fact_id}", dependencies=GM_ONLY)
def delete_fact(fact_id: int) -> Fact:
    """Tar bort ett felskrivet faktum från det aktuella draget och returnerar det."""
    with open_db() as connection:
        fact = Fact(**fetch_fact(connection, fact_id))
        scenario = fetch_scenario(connection, fact.scenario_id)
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


@app.post("/api/scenarios/{scenario_id}/indicators", status_code=201, dependencies=GM_ONLY)
def create_indicator(scenario_id: int, indicator: IndicatorCreate) -> Indicator:
    """Lägger till en indikator, innan spelets första handling är sparad."""
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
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


@app.post("/api/indicators/{indicator_id}/changes", status_code=201, dependencies=GM_ONLY)
def create_indicator_change(indicator_id: int, change: IndicatorChangeCreate) -> IndicatorChange:
    """Flyttar indikatorn ett eller två steg i det aktuella draget."""
    with open_db() as connection:
        indicator = fetch_indicator(connection, indicator_id)
        scenario = fetch_scenario(connection, indicator["scenario_id"])
        if change.action_id is not None:
            action = require_decided_action(connection, scenario["id"], change.action_id)
            if action["turn"] != scenario["current_turn"]:
                raise HTTPException(
                    status_code=400, detail="Handlingen hör inte till det aktuella draget"
                )
        set_indicator_value(connection, indicator, indicator["value"] + change.delta)
        new_id = connection.execute(
            """INSERT INTO indicator_changes (indicator_id, turn, action_id, delta, reason)
               VALUES (?, ?, ?, ?, ?)""",
            (
                indicator_id,
                scenario["current_turn"],
                change.action_id,
                change.delta,
                change.reason,
            ),
        ).lastrowid
        mark_changed(connection, scenario["id"])
        return IndicatorChange(**fetch_indicator_change(connection, new_id))


@app.delete("/api/indicator-changes/{change_id}", dependencies=GM_ONLY)
def delete_indicator_change(change_id: int) -> IndicatorChange:
    """Tar bort en felklickad ändring från det aktuella draget och returnerar den."""
    with open_db() as connection:
        change = IndicatorChange(**fetch_indicator_change(connection, change_id))
        indicator = fetch_indicator(connection, change.indicator_id)
        scenario = fetch_scenario(connection, indicator["scenario_id"])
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


@app.post("/api/scenarios/{scenario_id}/reset", dependencies=GM_ONLY)
def reset(scenario_id: int) -> Scenario:
    """Börjar om spelet från drag 1. Scenariot och aktörerna finns kvar."""
    with open_db() as connection:
        fetch_scenario(connection, scenario_id)
        reset_scenario(connection, scenario_id)
        mark_changed(connection, scenario_id)
        return Scenario(**fetch_scenario(connection, scenario_id))


@app.get("/api/scenarios/{scenario_id}/report")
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
        facts=facts,
        indicators=[
            IndicatorResult(
                **indicator.model_dump(), values=values_per_turn(indicator, last_turn)
            )
            for indicator in indicators
        ],
        interventions=interventions,
    )


@app.patch("/api/tokens/{token_id}", dependencies=GM_ONLY)
def update_token(token_id: int, update: TokenUpdate) -> Token:
    """Flyttar en markör på kartan. Byter den zon efter uppställningen loggas det."""
    with open_db() as connection:
        token = fetch_token(connection, token_id)
        scenario = fetch_scenario(connection, token["scenario_id"])
        # Uppställning: innan spelets första handling är sparad får allt flyttas fritt.
        setup = not fetch_actions(connection, scenario["id"])
        rules = RuleCheck(update)
        if not setup or update.action_id is not None:
            decided_ids = fetch_decided_ids(connection, scenario)
            require_move_action(decided_ids, update.action_id)
            rules.check(require_move_allowed, decided_ids)
        rules.enforce()
        rules.log(connection, scenario, update.action_id, token_id=token_id)

        connection.execute(
            "UPDATE tokens SET x = ?, y = ? WHERE id = ?", (update.x, update.y, token_id)
        )
        from_zone = zone_name(token["x"], token["y"])
        to_zone = zone_name(update.x, update.y)
        if not setup and from_zone != to_zone:
            connection.execute(
                """INSERT INTO moves (scenario_id, token_id, action_id, turn, from_zone, to_zone)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    scenario["id"],
                    token_id,
                    update.action_id,
                    scenario["current_turn"],
                    from_zone,
                    to_zone,
                ),
            )
        mark_changed(connection, scenario["id"])
        return Token(**fetch_token(connection, token_id))


@app.post("/api/tokens/{token_id}/confirm", dependencies=GM_ONLY)
def confirm_token(token_id: int) -> Token:
    """Visar markören, och dess tidigare förflyttningar, för alla."""
    return set_confirmed(token_id, True)


@app.post("/api/tokens/{token_id}/hide", dependencies=GM_ONLY)
def hide_token(token_id: int) -> Token:
    """Döljer markören för alla utom spelledaren och ägaren."""
    return set_confirmed(token_id, False)


def set_confirmed(token_id: int, confirmed: bool) -> Token:
    with open_db() as connection:
        token = fetch_token(connection, token_id)
        connection.execute("UPDATE tokens SET confirmed = ? WHERE id = ?", (confirmed, token_id))
        mark_changed(connection, token["scenario_id"])
        return Token(**fetch_token(connection, token_id))


@app.post("/api/scenarios/{scenario_id}/draw-card", dependencies=GM_ONLY)
def draw_card(scenario_id: int, override: Override = Override()) -> Card:
    """Drar ett slumpat händelsekort ur leken och loggar det i aktuellt drag."""
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        rules = RuleCheck(override)
        rules.check(require_turn_open, connection, scenario)  # kortet ska gälla lika för alla
        deck = fetch_deck(connection, scenario_id)
        if not deck:
            raise HTTPException(status_code=400, detail="Kortleken är tom")
        rules.enforce()
        rules.log(connection, scenario)
        card_id = random.choice(deck)["id"]
        connection.execute(
            "UPDATE cards SET drawn_turn = ? WHERE id = ?", (scenario["current_turn"], card_id)
        )
        mark_changed(connection, scenario["id"])
        return Card(**fetch_card(connection, card_id))


@app.post("/api/cards/{card_id}/return", dependencies=GM_ONLY)
def return_card(card_id: int, override: Override = Override()) -> Card:
    """Lägger tillbaka ett kort i leken, så länge inget i draget är avgjort."""
    with open_db() as connection:
        card = fetch_card(connection, card_id)
        scenario = fetch_scenario(connection, card["scenario_id"])
        if card["drawn_turn"] != scenario["current_turn"]:
            raise HTTPException(status_code=400, detail="Kortet är inte draget i det här draget")
        rules = RuleCheck(override)
        rules.check(require_turn_open, connection, scenario)
        rules.enforce()
        rules.log(connection, scenario)
        connection.execute("UPDATE cards SET drawn_turn = NULL WHERE id = ?", (card_id,))
        mark_changed(connection, scenario["id"])
        return Card(**fetch_card(connection, card_id))

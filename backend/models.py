"""Pydantic-modeller: vad API:et tar emot och skickar tillbaka. Här finns också gränsvärdena."""

import json
from typing import Annotated, Literal, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from db import MAX_CAPABILITY_NAME
from ai_cost import DEFAULT_MODEL, AiKind, ModelChoice
from features import Mode
from zones import Zone

MIN_ACTORS = 2
MAX_ACTORS = 6  # agy: stöd för upp till sex aktörer
MAX_TOKEN_LABEL = 40  # tecken
MAX_INDICATORS = 3
MAX_CAPABILITIES = 4  # per aktör
MAX_CARDS = 15  # händelsekort per scenario

# Text som måste fyllas i. Mellanslag i början och slutet tas bort.
RequiredText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
# Varför spelledaren gjorde ett ingrepp. Syns för alla i rapporten.
Reason = Annotated[RequiredText, StringConstraints(max_length=200)]
# Färg som #rrggbb, samma format som webbläsarens färgväljare ger.
HexColor = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]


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


InterventionKind = Literal[
    "justering",
    "utan tärning",
    "regel",
    "återöppnat",
    "kort tillbaka",
    "improviserat",  # nytt kort, ny markör eller ny aktör
    "händelse",  # spelledarhändelse
    "läge",  # bytet till fullt läge
]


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
    """Vem koden hör till. Spelare och lagmedlem har aktör och scenario; sekreterare har scenario."""

    role: Literal["gm", "scribe", "player", "viewer", "public"]
    actor: ActorName | None = None
    scenario: ScenarioName | None = None


class Invite(BaseModel):
    actor_id: int
    name: str
    color: str
    path: str  # spelarlänken utan adress, till exempel /#/spela/kod
    view_path: str  # läslänk för övriga i laget, till exempel /#/lag/kod


class ScribeInvite(BaseModel):
    path: str  # sekreterarens länk utan adress, till exempel /#/sekreterare/kod


class Network(BaseModel):
    addresses: list[str]
    local_only: bool  # appen är startad så att bara den här datorn når den


class QrRequest(BaseModel):
    text: Annotated[RequiredText, StringConstraints(max_length=300)]


class QrCode(BaseModel):
    """En QR-kod som en SVG-bana. Varje ruta är 1 x 1, och kanten runt om är med i size."""

    size: int
    path: str


class HealthResponse(BaseModel):
    status: str


ScenarioStatus = Literal["active", "finished"]
MapOverlay = Literal["none", "blank", "hex"]


class MapImage(BaseModel):
    """agy: En uppladdad egen kartbild (PNG, JPG eller WebP)."""

    id: str
    url: str
    mime_type: str
    warning: str | None = None  # mycket stor bild, den sparas ändå


class ZoneCreate(BaseModel):
    slot: str  # platsen på kartmallen, se MAP_TEMPLATES
    name: Annotated[RequiredText, StringConstraints(max_length=30)]
    supports: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] = ""


class ActorSetup(BaseModel):
    """En aktör i ett nytt scenario. Innehållet kontrolleras i ScenarioPackage."""

    name: str
    goal: str = ""
    secret_goal: str = ""
    color: str
    capabilities: list[dict] = []
    # Var aktörens markör börjar, i procent. None = appen väljer, om scenariot har en karta.
    x: float | None = None
    y: float | None = None


class ScenarioCreate(BaseModel):
    title: RequiredText
    background: str = ""
    question: str = ""
    time_scale: str = ""  # agy: valfri tidsram för scenariot
    map_template: str | None = None  # None = ingen karta i appen
    map_image_id: str | None = None  # agy: uppladdad egen kartbild
    map_overlay: MapOverlay = "none"  # agy: rutnät/hexagonnät ovanpå egen bild
    zones: list[ZoneCreate] = []
    mode: Mode = "full"
    actors: list[ActorSetup] = []  # tom = läggs till efteråt
    # Detaljerna, i samma format som i ScenarioPackage, där de också kontrolleras.
    event_cards: list[dict] = []
    indicators: list[dict] = []
    start_facts: list[str] = []
    tokens: list[dict] | None = None  # None = en markör per aktör, om scenariot har en karta
    ai_background: str = ""
    ai_criteria: str = ""


class Scenario(BaseModel):
    id: int
    title: str
    background: str
    question: str
    current_turn: int
    status: ScenarioStatus
    conclusions: str
    goals_revealed: bool
    revealed_turn: int  # handlingarna är avslöjade till och med det här draget
    revision: int  # ökar vid varje ändring i scenariot
    map_template: str  # vilken karta som ritas, se MAP_TEMPLATES i zones.py
    map_image_id: str | None = None  # agy: uppladdad egen kartbild
    map_overlay: MapOverlay = "none"  # agy: rutnät/hexagonnät ovanpå egen bild
    mode: Mode  # vilka funktioner som är på, se features.py
    start_mode: Mode  # dit nollställningen går tillbaka
    time_scale: str = ""  # agy: valfri grundtidsram för scenariot
    turn_labels: dict[str, str] = {}  # agy: dragnummer (str) -> kort tidsetikett
    timer_ends_at: str | None = None  # agy: UTC ISO-tidpunkt när en mjuk timer slutar
    timer_paused_left: int | None = None  # agy: återstående sekunder när timern är pausad
    template_key: str | None  # None = skapad utan mall
    run_number: int | None

    @field_validator("turn_labels", mode="before")
    @classmethod
    def parse_turn_labels(cls, value: object) -> dict[str, str]:
        if isinstance(value, str):
            return json.loads(value or "{}")
        return value or {}


class ActorLabel(BaseModel):
    """Det som startsidan visar om en aktör."""

    name: str
    color: str


class Template(BaseModel):
    """En mall i listan på startsidan. Paketet skickas aldrig, för det innehåller dolda mål."""

    key: str
    title: str
    description: str
    built_in: bool
    intro: bool  # passar första gången
    default_mode: Mode  # förvalet när en omgång startas
    created_at: str
    actors: list[ActorLabel]
    map_template: str
    map_name: str | None  # None = mallen saknar karta, eftersom den inte har några markörer
    map_image_id: str | None = None  # agy: egen kartbild i mallen
    map_overlay: MapOverlay = "none"
    zones: list[Zone]  # till bilden av kartan


class AdvisorAgreement(BaseModel):
    """Hur ofta spelledaren höll med AI-rådgivaren i ett läge."""

    judged: int  # handlingar där AI:n tillfrågades och tärningen avgjorde
    agreed: int  # båda antalen starka argument var desamma


class AdvisorStats(BaseModel):
    modes: dict[Mode, AdvisorAgreement]
    forced: int  # avgjorda utan tärning, räknas inte i modes


class AdvisorJudgment(BaseModel):
    """En bedömning att ladda ner. Inga koder och inga dolda mål, men spelarnas egna texter."""

    template_key: str
    mode: Mode
    turn: int
    model: str
    action: str
    arguments: list[dict]  # AI:ns bedömning av varje argument
    question: str
    strong_pro: int  # AI:ns antal
    strong_counter: int
    final_pro: int  # spelledarens antal
    final_counter: int
    forced: bool
    reason: str  # varför spelledaren ändrade
    created_at: str


class TemplateStart(BaseModel):
    """Valen när en omgång startas."""

    with_map: bool = True  # False = gruppen har en egen karta i rummet
    mode: Mode | None = None  # None = mallens förval


class ScenarioSummary(Scenario):
    """Ett scenario i listan på startsidan."""

    actors: list[ActorLabel]


class ScenarioUpdate(BaseModel):
    """Skicka bara de fält som ska ändras."""

    conclusions: str = ""
    method_note: Annotated[str, StringConstraints(max_length=3_000)] = ""  # tom = standardtexten
    status: ScenarioStatus = "active"
    time_scale: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""
    turn_label: Annotated[str, StringConstraints(strip_whitespace=True, max_length=60)] | None = None
    timer_action: Literal["start", "pause", "resume", "clear"] | None = None
    timer_seconds: int | None = Field(default=None, ge=10, le=7_200)
    map_image_id: str | None = None
    map_overlay: MapOverlay | None = None

    @model_validator(mode="after")
    def check_timer(self) -> Self:
        if self.timer_action == "start" and self.timer_seconds is None:
            raise ValueError("Ange antal sekunder för att starta timern")
        return self


class NextTurnRequest(Override):
    """agy: Nästa drag kan valfritt ta en kort tidsetikett för det nya draget."""

    turn_label: Annotated[str, StringConstraints(strip_whitespace=True, max_length=60)] | None = None


class AiUpdate(BaseModel):
    """Skicka bara de fält som ska ändras. Gränserna är samma som i ScenarioPackage."""

    model: ModelChoice = DEFAULT_MODEL
    background: Annotated[str, StringConstraints(strip_whitespace=True, max_length=20_000)] = ""
    criteria: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2_000)] = ""


class AiPrice(BaseModel):
    """Vad ett klick kostar, i kronor."""

    typical: float
    most: float  # om hela taket för svaret används


class AiModelOption(BaseModel):
    key: ModelChoice
    name: str
    prices: dict[AiKind, AiPrice]


class TurningPoint(BaseModel):
    turn: int
    text: str


class Lesson(BaseModel):
    text: str
    turns: list[int]  # dragen som lärdomen bygger på


class Lessons(BaseModel):
    """Äldre förslag på lärdomar, från före AI-analysen. Går att läsa men inte att skapa."""

    answer: str  # på analysfrågan
    turning_points: list[TurningPoint]
    lessons: list[Lesson]
    limits: list[str]  # vad spelet inte visar
    model: str
    cost: float  # kronor
    goals_included: bool  # False = de dolda målen var inte avslöjade då


AnalysisPartKind = Literal["aktör", "lärdomar", "analysfrågan"]
AnalysisStatus = Literal["utkast", "godkänd", "struken"]


class AnalysisPart(BaseModel):
    """En del av AI-analysen. Bara godkända delar kommer med i presentationen."""

    id: int
    part: AnalysisPartKind
    actor_id: int | None
    title: str
    text: str
    turns: list[int]  # dragen som texten hänvisar till
    status: AnalysisStatus
    edited: bool
    removed: int  # påståenden som togs bort, för att hänvisningen inte stämde
    model: str
    cost: float  # kronor för hela analysen
    created_at: str


class AnalysisUpdate(BaseModel):
    """Skicka bara det som ska ändras. En ändrad text måste godkännas igen."""

    text: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=6_000)
    ] | None = None
    status: AnalysisStatus | None = None


class AiStatus(BaseModel):
    """AI:ns inställningar och kostnad i omgången. Bara för spelledaren."""

    model: ModelChoice
    models: list[AiModelOption]  # utan 'none'
    background: str
    criteria: str
    lessons: Lessons | None  # None = inga äldre förslag
    analysis: list[AnalysisPart]  # tom = ingen analys än
    run_cost: float  # kronor
    month_cost: float
    budget: float
    off_reason: str | None  # varför AI:n är av i hela appen, None = den är på


class AiSetup(BaseModel):
    """Det som Nytt scenario behöver veta om AI:n."""

    models: list[AiModelOption]
    month_cost: float  # kronor
    budget: float
    off_reason: str | None  # varför AI:n är av i hela appen, None = den är på


class Revision(BaseModel):
    revision: int


class ActorCreate(Override):
    """Med force läggs aktören till mitt i spelet, och då styrs den av spelledaren."""

    name: RequiredText
    goal: str = ""
    color: HexColor
    ability: str = ""  # blir ett bonuskort, +1 en gång per spel
    secret_goal: Annotated[str, StringConstraints(strip_whitespace=True)] = ""


GoalResult = Literal["uppnått", "delvis", "inte"]


class ActorUpdate(BaseModel):
    """Spelledarens bedömning av det dolda målet. None = inte bedömt."""

    goal_result: GoalResult | None


class CapabilityFields(BaseModel):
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


class CapabilityCreate(CapabilityFields, Override):
    pass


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
    gm_controlled: bool = False  # spelledaren lägger aktörens handlingar


class ActionCreate(Override):
    actor_id: int
    description: RequiredText
    desired_result: str = ""
    pro_arguments: str = ""
    counter_arguments: str = ""
    supporting_fact_ids: list[int] = []  # fakta som argumenten bygger på
    chosen_capability_ids: list[int] = []  # en önskan, spelledaren väljer vid avgörandet
    coordinated_with_actor_id: int | None = None  # agy: valfri samordningspartner i draget


class ActionUpdate(BaseModel):
    """Skicka bara de fält som ska ändras. Övriga lämnas som de är."""

    description: RequiredText = ""
    desired_result: str = ""
    pro_arguments: str = ""
    counter_arguments: str = ""
    supporting_fact_ids: list[int] = []
    chosen_capability_ids: list[int] = []
    coordinated_with_actor_id: int | None = None  # agy
    narrative: str = ""


class Assessment(Override):
    """Spelledarens bedömning före slaget: antal starka argument, förmågekort, samordning och justering.

    En justering kräver decision_reason. reason hör till force, se Override."""

    strong_pro: int = Field(default=0, ge=0)
    strong_counter: int = Field(default=0, ge=0)
    capability_ids: list[int] = []
    coordination_bonus: bool = False  # agy: +1 vid godkänd ömsesidig samordning
    gm_adjustment: Literal[-3, -2, -1, 1, 2, 3] | None = None
    decision_reason: Reason | None = None
    # Varför spelledaren ändrade AI:ns förslag. Bara mätdata, visas inte i rapporten.
    advice_reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] = ""

    @model_validator(mode="after")
    def check_adjustment(self) -> Self:
        if self.gm_adjustment and self.decision_reason is None:
            raise ValueError("Ingreppet kräver en motivering")
        return self


class AdjudicateRequest(Assessment):
    """Bedömningen och slaget. Utan own_roll slår appen tärningarna.

    Spelledaren kan också avgöra utan tärning. Då krävs decision_reason."""

    forced_outcome: Literal["success", "failure"] | None = None
    own_roll: int | None = Field(default=None, ge=2, le=12)  # summan av gruppens egna tärningar

    @model_validator(mode="after")
    def check_decision(self) -> Self:
        if self.gm_adjustment and self.forced_outcome:
            raise ValueError("En justering har ingen effekt utan tärning")
        if self.forced_outcome and self.decision_reason is None:
            raise ValueError("Ingreppet kräver en motivering")
        if self.forced_outcome and self.own_roll:
            raise ValueError("Ett slag har ingen effekt när utfallet bestäms utan tärning")
        return self


class AnnouncedModifier(BaseModel):
    """Siffran som visas för alla före slaget. Delarna är före begränsningen, total är summan."""

    argument: int
    card: int
    capabilities: int
    gm: int
    coordination: int = 0  # agy: +1 vid godkänd ömsesidig samordning
    total: int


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
    coordinated_with_actor_id: int | None = None  # agy: None före avslöjande för andra
    coordination_modifier: int = 0  # agy: +1 vid godkänd ömsesidig samordning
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
    own_dice: bool  # True = gruppen slog egna tärningar
    assessment: Assessment | None  # den låsta bedömningen, bara för spelledaren
    announced: AnnouncedModifier | None  # siffran när bedömningen är låst, None när den är avgjord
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


class TokenCreate(Motivation):
    """En ny markör mitt i spelet. Zonen följer av platsen på kartan."""

    label: Annotated[RequiredText, StringConstraints(max_length=MAX_TOKEN_LABEL)]
    actor_id: int | None = None  # None = neutral
    x: float = Field(ge=0, le=100)
    y: float = Field(ge=0, le=100)
    confirmed: bool = True  # False = syns bara för spelledaren och ägaren


class Move(BaseModel):
    """En markör som har bytt zon."""

    id: int
    scenario_id: int
    token_id: int
    action_id: int | None
    turn: int
    from_zone: str
    to_zone: str


# agy: Taktiska ritningar på kartan (pilar, spärrlinjer, områden och kryss).
MAX_ANNOTATIONS = 15
MAX_ANNOTATION_LABEL = 24
AnnotationKind = Literal["arrow", "line", "circle", "cross"]


class MapAnnotationCreate(BaseModel):
    """En ny markering ritad av spelledaren på kartan. Koordinaterna är procent (0–100)."""

    kind: AnnotationKind
    x1: float = Field(ge=0, le=100)
    y1: float = Field(ge=0, le=100)
    x2: float = Field(ge=0, le=100)
    y2: float = Field(ge=0, le=100)
    color: HexColor = "#ef4444"
    label: Annotated[
        str, StringConstraints(strip_whitespace=True, max_length=MAX_ANNOTATION_LABEL)
    ] = ""


class MapAnnotation(BaseModel):
    """En sparad kartritning som visas på spelledarvyn, projektorn, spelarvyn och i rapporten."""

    id: int
    scenario_id: int
    kind: AnnotationKind
    x1: float
    y1: float
    x2: float
    y2: float
    color: str
    label: str
    created_turn: int


class CardFields(BaseModel):
    """Det som går att välja på ett händelsekort."""

    title: Annotated[RequiredText, StringConstraints(max_length=60)]
    text: Annotated[RequiredText, StringConstraints(max_length=200)]
    modifier: int = Field(default=0, ge=-2, le=2)


class CardCreate(CardFields, Override):
    """Ett nytt kort i leken, eller med draw ett improviserat kort som dras direkt."""

    actor_id: int | None = None  # None = gäller alla aktörer
    draw: bool = False

    @model_validator(mode="after")
    def check_draw(self) -> Self:
        if self.draw and self.reason is None:
            raise ValueError("Det krävs en motivering för att improvisera")
        return self


class Card(BaseModel):
    """Ett händelsekort."""

    id: int
    scenario_id: int
    title: str
    text: str
    modifier: int  # 0 = kortet påverkar inga slag
    actor_id: int | None  # None = gäller alla aktörer
    drawn_turn: int | None  # None = ligger i leken
    improvised_turn: int | None = None  # None = kortet hör till startläget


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


class InsightUpdate(BaseModel):
    """En ändrad lärdom. Draget och handlingen ändras aldrig."""

    kind: Literal["insikt", "risk", "fråga"]
    text: Annotated[RequiredText, StringConstraints(max_length=200)]


class GmNoteFields(BaseModel):
    """Spelledarens egen anteckning. Draget sätts av servern."""

    text: Annotated[RequiredText, StringConstraints(max_length=20_000)]


class GmNote(BaseModel):
    """En sparad anteckning."""

    id: int
    scenario_id: int
    turn: int | None  # None = från före en nollställning eller en äldre version
    text: str
    created_at: str


# Radbrytningar blir mellanslag när svaret sparas, så att bilderna visar det exakt som det är sparat.
ReflectionText = Annotated[
    str, AfterValidator(lambda text: " ".join(text.split())), StringConstraints(max_length=300)
]


class Belief(BaseModel):
    """Vad en aktör trodde att en annan aktör ville."""

    actor_id: int
    text: ReflectionText


class ReflectionFields(BaseModel):
    """Spelarnas svar efter spelet, per aktör."""

    intent: ReflectionText = ""
    beliefs: list[Belief] = []
    surprise: ReflectionText = ""

    @model_validator(mode="after")
    def check_answer(self) -> Self:
        if not (self.intent or self.surprise or any(belief.text for belief in self.beliefs)):
            raise ValueError("Svara på minst en fråga")
        return self


class Reflection(BaseModel):
    """Ett sparat svar."""

    id: int
    scenario_id: int
    actor_id: int
    intent: str
    beliefs: list[Belief]
    surprise: str
    excluded: bool  # visas inte i presentationen
    updated_at: str


class ReflectionUpdate(BaseModel):
    """Det enda spelledaren kan ändra. Texten är spelarnas, och andra fält ger 422."""

    model_config = ConfigDict(extra="forbid")

    excluded: bool


class ReflectionStatus(BaseModel):
    """Vem som har svarat, och spelarens eget svar. Spelledaren får aldrig texterna här."""

    expected: list[int]  # aktörerna som ska svara, tom för en spelare
    answered: list[int]
    own: Reflection | None


Priority = Literal["hög", "medel", "låg"]


class ActionItemFields(BaseModel):
    text: Annotated[RequiredText, StringConstraints(max_length=200)]
    owner_role: Annotated[RequiredText, StringConstraints(max_length=60)]
    priority: Priority = "medel"
    turns: list[int] | None = None  # None = dragen i lärdomen


class ActionItemCreate(ActionItemFields):
    """Bygger på en insikt, på en rad i en godkänd del av AI-analysen, eller på ingenting."""

    insight_id: int | None = None
    analysis_id: int | None = None
    lesson: str = ""  # raden i AI-analysen


class ActionItem(BaseModel):
    id: int
    scenario_id: int
    text: str
    owner_role: str
    priority: Priority
    insight_id: int | None
    lesson: str  # tom = bygger inte på någon lärdom
    from_ai: bool
    turns: list[int]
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


class GmEventCreate(Motivation):
    """En berättad händelse, som också kan skapa ett faktum och ändra en indikator."""

    text: Annotated[RequiredText, StringConstraints(max_length=300)]
    fact: Annotated[RequiredText, StringConstraints(max_length=120)] | None = None
    indicator_id: int | None = None
    delta: Literal[-2, -1, 1, 2] | None = None

    @model_validator(mode="after")
    def check_indicator(self) -> Self:
        if (self.indicator_id is None) != (self.delta is None):
            raise ValueError("Välj både indikator och steg")
        return self


class GmEvent(BaseModel):
    """En spelledarhändelse. Motiveringen visas först i rapporten."""

    id: int
    turn: int
    text: str


class TurnValue(BaseModel):
    turn: int  # 0 = start
    value: int


class IndicatorResult(Indicator):
    """En indikator i rapporten, med värdet efter varje drag."""

    values: list[TurnValue]


class ScenarioDetail(Scenario):
    """Ett scenario med allt som spelvyn behöver. Det som rollen inte får se saknas."""

    actors: list[Actor]
    actions: list[Action]
    tokens: list[Token]
    moves: list[Move]
    annotations: list[MapAnnotation] = []  # agy: ritningar på kartan
    notes: list[GmNote]  # tom för alla utom spelledaren
    insights: list[Insight]
    facts: list[Fact]  # även upphävda
    indicators: list[Indicator]
    cards: list[Card]  # bara dragna kort, så att leken förblir hemlig
    cards_left: int
    zones: list[Zone]  # tom om scenariot saknar karta
    has_map: bool  # False med zoner = gruppen spelar på en egen karta
    interventions: list[InterventionMark]
    events: list[GmEvent]
    skipped_actor_ids: list[int]  # saknade handling när spelledaren avslöjade draget ändå


class ActorResult(Actor):
    successes: int
    failures: int


class ReportTurn(BaseModel):
    turn: int
    events: list[GmEvent]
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
    annotations: list[MapAnnotation] = []  # agy: ritningar på slutkartan
    zones: list[Zone]
    facts: list[Fact]  # alla, även startläget
    indicators: list[IndicatorResult]
    interventions: list[Intervention]
    reflections: list[Reflection]  # tom tills målen är avslöjade
    action_items: list[ActionItem]  # tom för alla utom spelledaren


# --- Bildleken, se deck.py ---

SlideSource = Literal["data", "players", "ai"]  # varifrån innehållet kommer


class TextBlock(BaseModel):
    type: Literal["text"] = "text"
    text: str


class ListBlock(BaseModel):
    type: Literal["list"] = "list"
    items: list[str]


class TableBlock(BaseModel):
    type: Literal["table"] = "table"
    columns: list[str]
    widths: list[int]  # procent av bredden
    rows: list[list[str]]
    colors: list[str]  # aktörens färg per rad, tom = ingen aktör
    color_column: int  # kolumnen där färgen visas


class ChartSeries(BaseModel):
    name: str
    values: list[int]


class ChartBlock(BaseModel):
    """Ett linjediagram. Varje serie har ett värde per kategori."""

    type: Literal["chart"] = "chart"
    categories: list[str]
    series: list[ChartSeries]
    min: int
    max: int


class MapBlockActor(BaseModel):
    """agy: Aktörens id, namn och färg för slutkartan i bildleken."""

    id: int
    name: str
    color: str


class MapBlock(BaseModel):
    """agy: Slutkartan med zoner, synliga markörer och taktiska ritningar."""

    type: Literal["map"] = "map"
    map_template: str
    map_image_id: str | None = None
    map_overlay: MapOverlay = "none"
    zones: list[Zone] = []
    tokens: list[Token] = []
    annotations: list[MapAnnotation] = []
    actors: list[MapBlockActor] = []


Block = Annotated[
    TextBlock | ListBlock | TableBlock | ChartBlock | MapBlock, Field(discriminator="type")
]


class Slide(BaseModel):
    kind: str  # vad bilden visar, till exempel turn eller goals
    title: str
    blocks: list[Block]
    notes: str  # det som inte får plats på bilden
    source: SlideSource
    label: str  # källan i ord, syns på varje bild
    footer: str


class Deck(BaseModel):
    """Efterhandsanalysen som bilder. Alla format ritas från den här."""

    title: str
    method_note: str  # texten på metodbilden, standardtexten om spelledaren inte har ändrat
    slides: list[Slide]

"""Scenariopaket: ett scenarios startläge, som går att importera och exportera."""

import codecs
import sqlite3
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError
from pydantic import model_validator

from db import (
    insert_capability,
    insert_indicator,
    insert_start_facts,
    insert_token,
    insert_zones,
    mark_changed,
    new_access_code,
)
from features import Mode
from models import (
    MAX_ACTORS,
    MAX_CAPABILITIES,
    MAX_CARDS,
    MAX_INDICATORS,
    MAX_TOKEN_LABEL,
    MIN_ACTORS,
    CapabilityFields,
    CardFields,
    HexColor,
    MapOverlay,
    RequiredText,
    ZoneCreate,
)
from package_text import TextError, find_map_choice, parse_text
from queries import (
    fetch_actors,
    fetch_capabilities,
    fetch_facts,
    fetch_scenario,
    fetch_tokens,
    fetch_zones,
)
from zones import (
    DEFAULT_MAP,
    MAP_TEMPLATES,
    Zone,
    check_zones,
    place_in_zone,
    place_zones,
    zone_at,
)

MAX_PACKAGE_BYTES = 200_000
MAX_ERRORS = 10  # så många fel visas åt gången


def text(max_length: int) -> type[str]:
    """Text som får vara tom, med en övre gräns."""
    return Annotated[str, StringConstraints(strip_whitespace=True, max_length=max_length)]


def required(max_length: int) -> type[str]:
    return Annotated[RequiredText, StringConstraints(max_length=max_length)]


class PackagePart(BaseModel):
    """Okända fält nekas, så att ett felstavat fält upptäcks."""

    model_config = ConfigDict(extra="forbid")


class PackageZone(PackagePart, ZoneCreate):
    pass


class PackageCapability(PackagePart, CapabilityFields):
    pass


class PackageActor(PackagePart):
    name: required(60)
    goal: text(500) = ""
    secret_goal: text(500) = ""
    color: HexColor
    capabilities: list[PackageCapability] = Field(default=[], max_length=MAX_CAPABILITIES)


class PackageCard(PackagePart, CardFields):
    actor: str | None = None  # aktörens namn, None = gäller alla


class PackageIndicator(PackagePart):
    name: required(30)
    description: text(200) = ""
    # Diagrammet och formulären är byggda för skalan 0 till 10.
    min_value: Literal[0] = 0
    max_value: Literal[10] = 10
    start_value: int = Field(default=5, ge=0, le=10)
    higher_is_better: bool = True


class PackageToken(PackagePart):
    """En markör. Utan x och y ställs den i zonens mitt."""

    label: required(MAX_TOKEN_LABEL)
    actor: str | None = None  # aktörens namn, None = neutral
    zone: str | None = None  # zonens namn, None = utanför zonerna
    x: float | None = Field(default=None, ge=0, le=100, allow_inf_nan=False)
    y: float | None = Field(default=None, ge=0, le=100, allow_inf_nan=False)
    confirmed: bool = True

    @model_validator(mode="after")
    def check_position(self) -> Self:
        if (self.x is None) != (self.y is None):
            raise ValueError("x och y måste anges tillsammans")
        if self.zone is None and self.x is None:
            raise ValueError("ange en zon, eller x och y")
        return self


class ScenarioPackage(PackagePart):
    """Ett scenarios startläge. Innehåller dolda mål, så det är bara för spelledaren."""

    title: required(120)
    background: text(5_000) = ""
    question: text(500) = ""
    time_scale: text(300) = ""  # agy: valfri tidsram för scenariot
    ai_background: text(20_000) = ""
    ai_criteria: text(2_000) = ""
    default_mode: Mode = "full"  # läget som är förvalt när en omgång startas
    map_template: str = DEFAULT_MAP
    map_image_id: str | None = None  # agy: uppladdad egen kartbild
    map_overlay: MapOverlay = "none"  # agy: rutnät/hexagonnät ovanpå egen bild
    zones: list[PackageZone] = []
    actors: list[PackageActor] = Field(min_length=MIN_ACTORS, max_length=MAX_ACTORS)
    event_cards: list[PackageCard] = Field(default=[], max_length=MAX_CARDS)
    indicators: list[PackageIndicator] = Field(default=[], max_length=MAX_INDICATORS)
    start_facts: list[required(120)] = Field(default=[], max_length=6)
    tokens: list[PackageToken] = Field(default=[], max_length=20)

    @model_validator(mode="after")
    def check_references(self) -> Self:
        """Det som pekar på något annat i paketet måste finnas där."""
        template = MAP_TEMPLATES.get(self.map_template)
        if template is None:
            raise ValueError(
                f"Kartmallen {self.map_template} finns inte. Välj {', '.join(MAP_TEMPLATES)}"
            )
        problems = []
        free_custom = bool(self.map_image_id and self.map_overlay == "none")
        if self.zones:
            zones = [(zone.slot, zone.name) for zone in self.zones]
            problems += check_zones(self.map_template, zones)
        if self.tokens and not self.zones and not template.fixed and not free_custom:
            problems.append("Markörer: scenariot måste ha zoner")
        names = [actor.name for actor in self.actors]
        repeated = sorted({name for name in names if names.count(name) > 1})
        problems += [f"Aktörer, namn: {name} finns flera gånger" for name in repeated]

        actor_names = {None, *names}
        for index, card in enumerate(self.event_cards, start=1):
            if card.actor not in actor_names:
                problems.append(f"Händelsekort {index}: aktören {card.actor} finns inte i paketet")
        zone_names = {None} | (
            set()
            if free_custom
            else (
                {place.label for place in template.slots}
                if template.fixed
                else {zone.name for zone in self.zones}
            )
        )
        for index, token in enumerate(self.tokens, start=1):
            if token.actor not in actor_names:
                problems.append(f"Markör {index}: aktören {token.actor} finns inte i paketet")
            if token.zone not in zone_names:
                problems.append(f"Markör {index}: zonen {token.zone} finns inte i paketet")
        if problems:
            raise ValueError("\n".join(problems))

        zones = self.placed_zones()
        for index, token in enumerate(self.tokens, start=1):
            if token.x is None:
                continue
            found = zone_at(zones, token.x, token.y)
            if token.zone != (found.name if found else None):
                where = f"i {found.name}" if found else "utanför zonerna"
                problems.append(f"Markör {index}: x och y ligger {where}, men zonen säger annat")
        if problems:
            raise ValueError("\n".join(problems))
        return self

    def placed_zones(self) -> list[Zone]:
        """Zonerna med koordinater från kartmallen."""
        if self.map_image_id and self.map_overlay == "none":
            return []
        return place_zones(self.map_template, [zone.model_dump() for zone in self.zones])


class Place(BaseModel):
    """Var en markör står, i procent av kartan."""

    x: float
    y: float


class PackagePreview(BaseModel):
    """Hur ett underlag har tolkats, innan det sparas. Bara för spelledaren."""

    package: ScenarioPackage
    text: str  # samma innehåll som ett underlag i vanlig text, att ladda ner och ändra i
    zones: list[Zone]
    places: list[Place]  # en per markör, i samma ordning
    map_chosen: bool  # False = underlaget säger inte vilken karta, så spelledaren måste välja
    suggested_map: str | None  # kartan som platserna i underlaget passar på
    moved_zones: list[str]  # zoner som fick en annan plats när kartan byttes


# --- Begripliga fel på svenska ---

# Listorna i paketet: (en av dem, alla).
PART_NAMES = {
    "zones": ("Zon", "Zoner"),
    "actors": ("Aktör", "Aktörer"),
    "capabilities": ("förmågekort", "förmågekort"),
    "event_cards": ("Händelsekort", "Händelsekort"),
    "indicators": ("Indikator", "Indikatorer"),
    "start_facts": ("Startfaktum", "Startfakta"),
    "tokens": ("Markör", "Markörer"),
}
FIELD_NAMES = {
    "title": "titel",
    "background": "bakgrund",
    "question": "analysfråga",
    "time_scale": "tidsram",
    "ai_background": "AI-bakgrund",
    "ai_criteria": "AI-kriterier",
    "map_template": "kartmall",
    "slot": "plats",
    "name": "namn",
    "supports": "stöder",
    "goal": "mål",
    "secret_goal": "dolt mål",
    "color": "färg",
    "text": "text",
    "kind": "typ",
    "value": "värde",
    "uses": "antal",
    "modifier": "modifierare",
    "actor": "aktör",
    "description": "beskrivning",
    "min_value": "lägsta värde",
    "max_value": "högsta värde",
    "start_value": "startvärde",
    "higher_is_better": "högt är bra",
    "label": "namn",
    "zone": "zon",
    "confirmed": "bekräftad",
}
# Pydantics feltyper. {…} fylls i med värdena som hör till felet.
ERROR_TEXTS = {
    "missing": "saknas",
    "extra_forbidden": "okänt fält",
    "string_too_short": "får inte vara tomt",
    "string_too_long": "högst {max_length} tecken",
    "string_pattern_mismatch": "skriv som #rrggbb",
    "string_type": "ska vara text",
    "too_short": "minst {min_length}",
    "too_long": "högst {max_length}",
    "greater_than_equal": "minst {ge}",
    "less_than_equal": "högst {le}",
    "literal_error": "ska vara {expected}",
    "list_type": "ska vara en lista",
    "model_type": "ska vara ett objekt",
}


def describe_place(location: tuple[str | int, ...]) -> str:
    """Var i paketet felet finns: ("actors", 1, "color") blir "Aktör 2, färg"."""
    words = []
    for part, following in zip(location, (*location[1:], None)):
        if isinstance(part, int):
            words[-1] += f" {part + 1}"
        elif part in PART_NAMES:
            words.append(PART_NAMES[part][0 if isinstance(following, int) else 1])
        else:
            words.append(FIELD_NAMES.get(part, part))
    place = ", ".join(words)
    return place[:1].upper() + place[1:]


def describe_error(error: dict) -> str:
    kind, details = error["type"], error.get("ctx", {})
    if kind == "json_invalid":
        return "Filen är inte giltig JSON"
    if kind == "value_error":
        problem = str(details["error"])
    elif kind in ERROR_TEXTS:
        problem = ERROR_TEXTS[kind].format(**details).replace(" or ", " eller ")
    elif kind.startswith("int"):
        problem = "ska vara ett heltal"
    elif kind.startswith(("float", "finite")):
        problem = "ska vara ett tal"
    elif kind.startswith("bool"):
        problem = "ska vara true eller false"
    else:
        problem = "har fel format"
    place = describe_place(error["loc"])
    return f"{place}: {problem}" if place else problem


def describe_errors(error: ValidationError) -> str:
    """Alla fel, ett per rad."""
    return limit_lines(
        [line for item in error.errors() for line in describe_error(item).split("\n")]
    )


def limit_lines(lines: list[str]) -> str:
    if len(lines) > MAX_ERRORS:
        lines = [*lines[:MAX_ERRORS], f"Och {len(lines) - MAX_ERRORS} fel till"]
    return "\n".join(lines)


class PackageError(Exception):
    """Paketet går inte att använda. Texten visas för spelledaren."""


def decode(content: bytes) -> str:
    """Filens text. Äldre program i Windows sparar inte alltid som UTF-8."""
    if content.startswith(b"PK"):  # så börjar Word-dokument och zip-filer
        raise PackageError(
            "Filen är inte vanlig text. Är det ett Word-dokument: kopiera texten och klistra in den"
        )
    if content.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        encodings = ["utf-16"]
    else:
        encodings = ["utf-8-sig", "cp1252"]
    for encoding in encodings:
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise PackageError("Filen går inte att läsa som text")


def parse_package(content: bytes) -> ScenarioPackage:
    """Gör om ett ifyllt underlag eller en exporterad JSON-fil till ett kontrollerat paket."""
    if len(content) > MAX_PACKAGE_BYTES:
        raise PackageError(f"Filen är för stor, högst {MAX_PACKAGE_BYTES // 1000} kB")
    text = decode(content)
    if not text.strip():
        raise PackageError("Underlaget är tomt")
    try:
        if is_json(text):
            return ScenarioPackage.model_validate_json(text)
        return ScenarioPackage.model_validate(parse_text(text))
    except TextError as error:
        raise PackageError(limit_lines(str(error).split("\n"))) from error
    except ValidationError as error:
        raise PackageError(describe_errors(error)) from error


def is_json(text: str) -> bool:
    return text.lstrip().startswith(("{", "["))


def read_map_choice(content: bytes, package: ScenarioPackage) -> tuple[bool, str | None]:
    """Om underlaget säger vilken karta det ska vara, och annars ett förslag."""
    text = decode(content)
    if is_json(text):
        return "map_template" in package.model_fields_set, None
    return find_map_choice(text)


# --- Skapa och exportera ---


def create_scenario_from_package(
    connection: sqlite3.Connection, package: ScenarioPackage
) -> int:
    """Skapar scenariot och returnerar dess id. Allt sparas i anroparens transaktion, så
    går något fel sparas ingenting."""
    scenario_id = connection.execute(
        """INSERT INTO scenarios
               (title, background, question, time_scale, ai_background, ai_criteria,
                map_template, map_image_id, map_overlay, mode, start_mode, scribe_code)
           VALUES (:title, :background, :question, :time_scale, :ai_background, :ai_criteria,
                   :map_template, :map_image_id, :map_overlay, :default_mode, :default_mode,
                   :scribe_code)""",
        package.model_dump(
            include={
                "title",
                "background",
                "question",
                "time_scale",
                "ai_background",
                "ai_criteria",
                "map_template",
                "map_image_id",
                "map_overlay",
                "default_mode",
            }
        )
        | {"scribe_code": new_access_code()},
    ).lastrowid
    zones = package.placed_zones()
    insert_zones(connection, scenario_id, zones)

    actor_ids: dict[str | None, int | None] = {None: None}
    for actor in package.actors:
        actor_id = connection.execute(
            """INSERT INTO actors (scenario_id, name, goal, color, secret_goal, access_code,
                                   view_code)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                scenario_id,
                actor.name,
                actor.goal,
                actor.color,
                actor.secret_goal,
                new_access_code(),
                new_access_code(),
            ),
        ).lastrowid
        actor_ids[actor.name] = actor_id
        for capability in actor.capabilities:
            owner = {"id": actor_id, "scenario_id": scenario_id}
            insert_capability(connection, owner, **capability.model_dump())

    connection.executemany(
        "INSERT INTO cards (scenario_id, title, text, modifier, actor_id) VALUES (?, ?, ?, ?, ?)",
        [
            (scenario_id, card.title, card.text, card.modifier, actor_ids[card.actor])
            for card in package.event_cards
        ],
    )
    insert_start_facts(connection, scenario_id, package.start_facts)
    for indicator in package.indicators:
        fields = indicator.model_dump(exclude={"min_value", "max_value"})
        insert_indicator(connection, scenario_id, **fields)
    for token, place in zip(package.tokens, token_places(package)):
        insert_token(
            connection,
            scenario_id,
            actor_ids[token.actor],
            token.label,
            place.x,
            place.y,
            token.confirmed,
        )
    mark_changed(connection, scenario_id)
    return scenario_id


def token_places(package: ScenarioPackage) -> list[Place]:
    """Var markörerna ska stå, i samma ordning som i paketet."""
    zone_by_name = {zone.name: zone for zone in package.placed_zones()}
    placed = dict.fromkeys(zone_by_name, 0)  # hur många som redan står i zonens mitt
    places = []
    for token in package.tokens:
        x, y = token.x, token.y
        if x is None:
            x, y = place_in_zone(zone_by_name[token.zone], placed[token.zone])
            placed[token.zone] += 1
        places.append(Place(x=x, y=y))
    return places


def template_title(scenario: sqlite3.Row) -> str:
    """Titeln utan omgångens nummer, så att en export inte heter "…, omgång 2"."""
    return scenario["title"].removesuffix(f", omgång {scenario['run_number']}")


def without_improvised(rows: list[sqlite3.Row]) -> list[sqlite3.Row]:
    """Det som hör till startläget."""
    return [row for row in rows if row["improvised_turn"] is None]


def export_package(connection: sqlite3.Connection, scenario_id: int) -> ScenarioPackage:
    """Scenariots startläge. Inget från spelomgången, inget improviserat och inga åtkomstkoder är
    med."""
    scenario = fetch_scenario(connection, scenario_id)
    zones = fetch_zones(connection, scenario_id)
    fixed = MAP_TEMPLATES[scenario["map_template"]].fixed  # då kommer rutorna från kartmallen
    actors = without_improvised(fetch_actors(connection, scenario_id))
    names = {None: None} | {actor["id"]: actor["name"] for actor in actors}
    start_card_ids = {
        row["id"]
        for row in connection.execute(
            "SELECT id FROM capabilities WHERE scenario_id = ? AND improvised_turn IS NULL",
            (scenario_id,),
        )
    }
    capabilities = [
        card for card in fetch_capabilities(connection, scenario_id) if card.id in start_card_ids
    ]
    tokens = []
    for token in without_improvised(fetch_tokens(connection, scenario_id)):
        zone = zone_at(zones, token["start_x"], token["start_y"])
        tokens.append(
            {
                "label": token["label"],
                "actor": names[token["actor_id"]],
                "zone": zone.name if zone else None,
                "x": token["start_x"],
                "y": token["start_y"],
                "confirmed": bool(token["start_confirmed"]),
            }
        )
    content = {
        "title": template_title(scenario),
        "background": scenario["background"],
        "question": scenario["question"],
        "time_scale": scenario["time_scale"],
        "ai_background": scenario["ai_background"],
        "ai_criteria": scenario["ai_criteria"],
        "default_mode": scenario["start_mode"],
        "map_template": scenario["map_template"],
        "map_image_id": scenario["map_image_id"],
        "map_overlay": scenario["map_overlay"],
        "zones": [
            zone.model_dump(include={"slot", "name", "supports"})
            for zone in zones
            if not fixed
        ],
        "actors": [
            {
                "name": actor["name"],
                "goal": actor["goal"],
                "secret_goal": actor["secret_goal"],
                "color": actor["color"],
                "capabilities": [
                    card.model_dump(include={"name", "text", "kind", "value", "uses"})
                    for card in capabilities
                    if card.actor_id == actor["id"]
                ],
            }
            for actor in actors
        ],
        "event_cards": [
            {
                "title": card["title"],
                "text": card["text"],
                "modifier": card["modifier"],
                "actor": names[card["actor_id"]],
            }
            for card in connection.execute(
                """SELECT * FROM cards WHERE scenario_id = ? AND improvised_turn IS NULL
                   ORDER BY id""",
                (scenario_id,),
            )
        ],
        "indicators": [
            {
                "name": indicator["name"],
                "description": indicator["description"],
                "min_value": indicator["min_value"],
                "max_value": indicator["max_value"],
                "start_value": indicator["start_value"],
                "higher_is_better": bool(indicator["higher_is_better"]),
            }
            for indicator in connection.execute(
                "SELECT * FROM indicators WHERE scenario_id = ? ORDER BY id", (scenario_id,)
            )
        ],
        "start_facts": [
            fact["text"]
            for fact in fetch_facts(connection, scenario_id)
            if fact["created_turn"] == 0
        ],
        "tokens": tokens,
    }
    # Samma kontroll som vid import, så att en exporterad fil alltid går att importera.
    try:
        return ScenarioPackage.model_validate(content)
    except ValidationError as error:
        raise PackageError(describe_errors(error)) from error

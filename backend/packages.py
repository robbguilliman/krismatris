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
    insert_zones,
    mark_changed,
    new_access_code,
    open_db,
    read_example,
)
from models import (
    MAX_ACTORS,
    MAX_CAPABILITIES,
    MAX_CARDS,
    MAX_INDICATORS,
    MIN_ACTORS,
    CapabilityCreate,
    CardFields,
    HexColor,
    RequiredText,
)
from package_text import TextError, parse_text
from queries import (
    fetch_actors,
    fetch_capabilities,
    fetch_facts,
    fetch_scenario,
    fetch_tokens,
    fetch_zones,
)
from zones import MAP_TEMPLATES, Zone, place_in_zone, place_zones, zone_at

MAX_PACKAGE_BYTES = 200_000
MIN_ZONES = 3  # eller inga alls, då saknar scenariot karta
MAX_ERRORS = 10  # så många fel visas åt gången


def text(max_length: int) -> type[str]:
    """Text som får vara tom, med en övre gräns."""
    return Annotated[str, StringConstraints(strip_whitespace=True, max_length=max_length)]


def required(max_length: int) -> type[str]:
    return Annotated[RequiredText, StringConstraints(max_length=max_length)]


class PackagePart(BaseModel):
    """Okända fält nekas, så att ett felstavat fält upptäcks."""

    model_config = ConfigDict(extra="forbid")


class PackageZone(PackagePart):
    slot: str  # platsen på kartmallen, se MAP_TEMPLATES
    name: required(30)
    supports: text(100) = ""


class PackageCapability(PackagePart, CapabilityCreate):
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

    label: required(40)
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
    ai_background: text(20_000) = ""
    ai_criteria: text(2_000) = ""
    map_template: str = "island"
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
            raise ValueError(f"Kartmallen {self.map_template} finns inte")
        problems = []
        if self.zones and not MIN_ZONES <= len(self.zones) <= len(template):
            problems.append(f"Zoner: ange {MIN_ZONES} till {len(template)}, eller inga alls")
        if self.tokens and not self.zones:
            problems.append("Markörer: scenariot måste ha zoner")
        for index, zone in enumerate(self.zones, start=1):
            if zone.slot not in template:
                problems.append(f"Zon {index}, plats: ska vara något av {', '.join(template)}")
        for label, values in {
            "Zoner, plats": [zone.slot for zone in self.zones],
            "Zoner, namn": [zone.name for zone in self.zones],
            "Aktörer, namn": [actor.name for actor in self.actors],
        }.items():
            repeated = sorted({value for value in values if values.count(value) > 1})
            problems += [f"{label}: {value} finns flera gånger" for value in repeated]

        actor_names = {None} | {actor.name for actor in self.actors}
        for index, card in enumerate(self.event_cards, start=1):
            if card.actor not in actor_names:
                problems.append(f"Händelsekort {index}: aktören {card.actor} finns inte i paketet")
        zone_names = {None} | {zone.name for zone in self.zones}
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
        return place_zones(self.map_template, [zone.model_dump() for zone in self.zones])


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
        if text.lstrip().startswith(("{", "[")):
            return ScenarioPackage.model_validate_json(text)
        return ScenarioPackage.model_validate(parse_text(text))
    except TextError as error:
        raise PackageError(limit_lines(str(error).split("\n"))) from error
    except ValidationError as error:
        raise PackageError(describe_errors(error)) from error


# --- Skapa och exportera ---


def create_scenario_from_package(
    connection: sqlite3.Connection, package: ScenarioPackage
) -> int:
    """Skapar scenariot och returnerar dess id. Allt sparas i anroparens transaktion, så
    går något fel sparas ingenting."""
    scenario_id = connection.execute(
        """INSERT INTO scenarios
               (title, background, question, ai_background, ai_criteria, map_template)
           VALUES (:title, :background, :question, :ai_background, :ai_criteria, :map_template)""",
        package.model_dump(
            include={
                "title",
                "background",
                "question",
                "ai_background",
                "ai_criteria",
                "map_template",
            }
        ),
    ).lastrowid
    zones = package.placed_zones()
    insert_zones(connection, scenario_id, zones)

    actor_ids: dict[str | None, int | None] = {None: None}
    for actor in package.actors:
        actor_id = connection.execute(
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
    insert_tokens(connection, scenario_id, package.tokens, zones, actor_ids)
    mark_changed(connection, scenario_id)
    return scenario_id


def insert_tokens(
    connection: sqlite3.Connection,
    scenario_id: int,
    tokens: list[PackageToken],
    zones: list[Zone],
    actor_ids: dict[str | None, int | None],
) -> None:
    """Ställer ut markörerna. Startläget sparas, så att nollställningen hittar tillbaka."""
    zone_by_name = {zone.name: zone for zone in zones}
    placed = dict.fromkeys(zone_by_name, 0)  # hur många som redan står i zonens mitt
    for token in tokens:
        x, y = token.x, token.y
        if x is None:
            x, y = place_in_zone(zone_by_name[token.zone], placed[token.zone])
            placed[token.zone] += 1
        connection.execute(
            """INSERT INTO tokens (scenario_id, actor_id, label, x, y, confirmed,
                                   start_x, start_y, start_confirmed)
               VALUES (:scenario_id, :actor_id, :label, :x, :y, :confirmed,
                       :x, :y, :confirmed)""",
            {
                "scenario_id": scenario_id,
                "actor_id": actor_ids[token.actor],
                "label": token.label,
                "x": x,
                "y": y,
                "confirmed": token.confirmed,
            },
        )


def export_package(connection: sqlite3.Connection, scenario_id: int) -> ScenarioPackage:
    """Scenariots startläge. Inget från spelomgången och inga åtkomstkoder är med."""
    scenario = fetch_scenario(connection, scenario_id)
    zones = fetch_zones(connection, scenario_id)
    actors = fetch_actors(connection, scenario_id)
    names = {None: None} | {actor["id"]: actor["name"] for actor in actors}
    capabilities = fetch_capabilities(connection, scenario_id)
    tokens = []
    for token in fetch_tokens(connection, scenario_id):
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
        "title": scenario["title"],
        "background": scenario["background"],
        "question": scenario["question"],
        "ai_background": scenario["ai_background"],
        "ai_criteria": scenario["ai_criteria"],
        "map_template": scenario["map_template"],
        "zones": [zone.model_dump(include={"slot", "name", "supports"}) for zone in zones],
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
                "SELECT * FROM cards WHERE scenario_id = ? ORDER BY id", (scenario_id,)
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


def seed_db() -> None:
    """Lägger in exempelscenariot, men bara om det inte finns några scenarier."""
    with open_db() as connection:
        if connection.execute("SELECT 1 FROM scenarios LIMIT 1").fetchone():
            return
        create_scenario_from_package(connection, ScenarioPackage(**read_example()))

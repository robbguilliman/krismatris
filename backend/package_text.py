"""Läser ett scenario skrivet som vanlig text: rubriker, och rader som "Namn: Facket".

Resultatet är samma innehåll som i en JSON-fil. packages.py kontrollerar det sedan på samma sätt.
Mallen som användaren fyller i finns i frontend/public/mallar/underlag.txt.
"""

import re

from zones import DEFAULT_MAP, MAP_TEMPLATES, MapTemplate, pick_start

# Rubriker med fri text under, och fältet i paketet som texten hamnar i.
TEXT_HEADINGS = {
    "titel": "title",
    "bakgrund": "background",
    "analysfråga": "question",
    "tidsram": "time_scale",
    "läge": "default_mode",
    "startfakta": "start_facts",
    "karta": "map_template",
    # I underlaget heter de AI-underlag och AI-kriterier, se clean_line.
    "aiunderlag": "ai_background",
    "aikriterier": "ai_criteria",
}
# Rubriker med fält under. Varje rubrik är en sak, till exempel en aktör.
BLOCK_HEADINGS = {
    "aktör": ("namn", "färg", "mål", "dolt mål"),
    "förmågekort": ("namn", "tillhör", "används när", "plus", "antal gånger"),
    "händelsekort": ("titel", "text", "påverkan", "gäller"),
    "indikator": ("namn", "beskrivning", "startvärde", "högt värde är"),
    "zon": ("namn", "plats", "stöder argument om"),
    "markör": ("namn", "tillhör", "zon", "dold"),
}
ALL_FIELDS = {name for names in BLOCK_HEADINGS.values() for name in names}

COLORS = {
    "blå": "#3b82f6",
    "gul": "#eab308",
    "grön": "#22c55e",
    "röd": "#ef4444",
    "lila": "#a855f7",
    "orange": "#f97316",
    "rosa": "#ec4899",
    "turkos": "#14b8a6",
}
MODES = {"grund": "grund", "full": "full", "grundläge": "grund", "fullt läge": "full"}
OUTSIDE = {"", "utanför", "ingen"}
NUMBER_WORDS = {"en": 1, "ett": 1, "två": 2, "tre": 3}

# "Dolt mål: text" eller "Aktör 1: Facket". Högst fyra ord före kolon.
LABEL = re.compile(
    r"(?P<label>[^\W\d_]+(?: [^\W\d_]+){0,3})\s*(?P<number>\d+)?\s*:(?P<rest>.*)"
)
PLAIN_HEADING = re.compile(r"(?P<label>[^\W\d_]+)\s*\d*")


class TextError(Exception):
    """Underlaget går inte att läsa. Ett fel per rad."""


class Block:
    """En rubrik med sina fält, till exempel en aktör."""

    def __init__(self, heading: str, line_number: int) -> None:
        self.heading = heading
        self.line_number = line_number
        self.fields: dict[str, str] = {}

    def get(self, name: str) -> str:
        return self.fields.get(name, "")


def clean_line(line: str) -> str:
    """Tar bort punkter, stjärnor och # som ordbehandlare och AI-tjänster lägger till."""
    line = line.replace("\u00a0", " ").strip()
    line = re.sub(r"^#+\s*", "", line)
    line = re.sub(r"^[-*•]\s+", "", line)
    line = line.replace("**", "").strip()
    return re.sub(r"^AI-(?=(underlag|kriterier)\b)", "AI", line, flags=re.IGNORECASE)


def is_skipped(line: str) -> bool:
    """Hjälptexten i mallen börjar med >. Streck och kodmarkeringar är bara utseende."""
    line = line.strip()
    return line.startswith((">", "```")) or bool(re.fullmatch(r"[-=_*]{3,}", line))


def find_heading(label: str) -> str | None:
    """Rubriken i entalsform, eller None. "Aktörer" räknas som Aktör."""
    for name in (*TEXT_HEADINGS, *BLOCK_HEADINGS):
        if label.lower() in (name, name + "er"):
            return name
    return None


class Reader:
    """Går igenom texten rad för rad och samlar rubriker, fält och fel."""

    def __init__(self) -> None:
        self.texts: dict[str, list[str]] = {}
        self.blocks: list[Block] = []
        self.problems: list[str] = []
        self.heading: str | None = None  # rubriken som läses just nu
        self.field: str | None = None  # fältet som läses just nu

    def read(self, text: str) -> None:
        for number, line in enumerate(text.splitlines(), start=1):
            if not is_skipped(line):
                self.read_line(number, clean_line(line))

    def read_line(self, number: int, line: str) -> None:
        match = LABEL.fullmatch(line)
        label = match["label"].lower() if match else ""
        rest = match["rest"].strip() if match else ""
        fields = BLOCK_HEADINGS.get(self.heading, ())
        # Fältet går före rubriken: "Titel: Brand" under HÄNDELSEKORT är kortets titel.
        if label in fields and match["number"] is None:
            self.start_field(number, label, rest)
            return
        heading = find_heading(label)
        if heading is None and (plain := PLAIN_HEADING.fullmatch(line)):
            heading = find_heading(plain["label"])
        if heading:
            self.start_heading(number, heading, rest)
            return
        # Ett felstavat ord får inte hamna i texten ovanför. Då kan ett dolt mål bli synligt.
        if len(line) > 5 and line.isupper() and self.heading not in ("karta", "läge"):
            self.problems.append(f'Rad {number}: känner inte igen rubriken "{line[:40]}"')
        elif fields and match:
            self.problems.append(
                f'Rad {number}: "{match["label"]}" finns inte under {self.heading.upper()}. '
                f"Använd {', '.join(name.capitalize() for name in fields)}"
            )
        elif label in ALL_FIELDS:
            self.problems.append(
                f'Rad {number}: "{match["label"]}" saknar rubrik ovanför, till exempel AKTÖR'
            )
        else:
            self.add_text(number, line)

    def start_heading(self, number: int, heading: str, rest: str) -> None:
        self.heading, self.field = heading, None
        if heading in BLOCK_HEADINGS:
            self.blocks.append(Block(heading, number))
            if rest:  # "Aktör 1: Facket" ger namnet direkt
                self.start_field(number, BLOCK_HEADINGS[heading][0], rest)
            return
        if heading in self.texts:
            self.problems.append(f"Rad {number}: rubriken {heading.upper()} finns två gånger")
        self.texts[heading] = [rest] if rest else []

    def start_field(self, number: int, name: str, value: str) -> None:
        block = self.blocks[-1]
        if block.get(name):
            self.problems.append(
                f"Rad {number}: {name.capitalize()} finns två gånger. "
                f"Skriv en ny rubrik {block.heading.upper()} för nästa"
            )
        block.fields[name] = value
        self.field = name

    def add_text(self, number: int, line: str) -> None:
        if self.heading in TEXT_HEADINGS:
            self.texts[self.heading].append(line)
        elif line and self.field:  # texten fortsätter på en ny rad
            block = self.blocks[-1]
            block.fields[self.field] = f"{block.get(self.field)} {line}".strip()
        elif line:
            self.problems.append(f'Rad {number}: "{line[:40]}" står inte under någon rubrik')


class Builder:
    """Översätter ord som "blå", "alla" och "obegränsat" till värdena i paketet."""

    def __init__(self, reader: Reader) -> None:
        self.texts = reader.texts
        self.problems = reader.problems
        # Delar av mallen som inte är ifyllda hoppas över.
        self.blocks = [block for block in reader.blocks if any(block.fields.values())]

    def blocks_of(self, heading: str) -> list[Block]:
        return [block for block in self.blocks if block.heading == heading]

    def fail(self, block: Block, name: str, advice: str) -> None:
        value = block.get(name)
        problem = f'förstår inte "{value[:40]}"' if value else "saknas"
        self.problems.append(
            f"{block.heading.capitalize()} på rad {block.line_number}, {name}: "
            f"{problem}. {advice}"
        )

    def number(self, block: Block, name: str, default: int) -> int:
        value = block.get(name).lower().replace("−", "-").replace("–", "-")
        if not value:
            return default
        if value in NUMBER_WORDS:
            return NUMBER_WORDS[value]
        # Tillåter "+2", "2 av 10" och "1 gång", men inte "2,5".
        match = re.match(r"([+-]?) ?(\d{1,4})(?![\d.,]*\d)\b", value)
        if match:
            return int(match[1] + match[2])
        self.fail(block, name, "Skriv en siffra")
        return default

    def choice[T](self, block: Block, name: str, words: dict[str, T], default: T) -> T:
        value = block.get(name).lower().rstrip(".")
        if not value:
            return default
        if value in words:
            return words[value]
        self.fail(block, name, f"Skriv {' eller '.join(words)}")
        return default

    def reference(
        self, block: Block, name: str, target: str, none_words: set[str]
    ) -> str | None:
        """Namnet på en aktör eller zon. Stora och små bokstäver spelar ingen roll."""
        value = block.get(name).lower()
        for other in self.blocks_of(target):
            if value and other.get("namn").lower() == value:
                return other.get("namn")
        if value not in none_words:
            self.fail(block, name, f"Skriv namnet precis som under {target.upper()}")
        return None

    def build(self) -> dict:
        texts = {
            TEXT_HEADINGS[heading]: "\n".join(lines).strip()
            for heading, lines in self.texts.items()
            if heading not in ("startfakta", "karta", "läge")
        }
        map_template = self.map_template()
        zones = self.zones(map_template) if map_template else []
        return texts | {
            "default_mode": self.mode(),
            "map_template": map_template or DEFAULT_MAP,
            "start_facts": [line for line in self.texts.get("startfakta", []) if line],
            "actors": self.actors(),
            "event_cards": [self.event_card(block) for block in self.blocks_of("händelsekort")],
            "indicators": [self.indicator(block) for block in self.blocks_of("indikator")],
            "zones": zones,
            "tokens": self.tokens(map_template, zones),
        }

    def mode(self) -> str:
        """Läget som är förvalt när en omgång startas. Utan rubriken blir det fullt läge."""
        value = " ".join(line for line in self.texts.get("läge", []) if line)
        if value and value.lower().rstrip(".") not in MODES:
            self.problems.append(f'Läge: förstår inte "{value[:40]}". Skriv grund eller full')
        return MODES.get(value.lower().rstrip("."), "full")

    def actors(self) -> list[dict]:
        blocks = self.blocks_of("aktör")
        cards = self.capabilities()
        return [
            named(block, "name")
            | {
                "goal": block.get("mål"),
                "secret_goal": block.get("dolt mål"),
                "color": color,
                "capabilities": cards.get(block.get("namn"), []),
            }
            for block, color in zip(blocks, self.colors(blocks))
        ]

    def colors(self, blocks: list[Block]) -> list[str]:
        """Aktörernas färger. Den som inte har valt får en ledig."""
        chosen = []
        for block in blocks:
            value = block.get("färg").lower()
            is_code = re.fullmatch(r"#[0-9a-f]{6}", value)
            chosen.append(value if is_code else self.choice(block, "färg", COLORS, ""))
        return fill_empty(chosen, list(COLORS.values()))

    def capabilities(self) -> dict[str | None, list[dict]]:
        """Förmågekorten, samlade per aktör."""
        cards: dict[str | None, list[dict]] = {}
        for block in self.blocks_of("förmågekort"):
            owner = self.reference(block, "tillhör", "aktör", none_words=set())
            unlimited = block.get("antal gånger").lower().startswith("obegräns")
            card = named(block, "name") | {
                "text": block.get("används när"),
                "kind": "privileged" if unlimited else "bonus",
                "value": self.number(block, "plus", default=1),
                "uses": None if unlimited else self.number(block, "antal gånger", default=1),
            }
            cards.setdefault(owner, []).append(card)
        return cards

    def event_card(self, block: Block) -> dict:
        no_effect = block.get("påverkan").lower().rstrip(".") in ("ingen", "inget")
        return named(block, "title", "titel") | {
            "text": block.get("text"),
            "modifier": 0 if no_effect else self.number(block, "påverkan", default=0),
            "actor": self.reference(block, "gäller", "aktör", {"", "alla", "alla aktörer"}),
        }

    def indicator(self, block: Block) -> dict:
        return named(block, "name") | {
            "description": block.get("beskrivning"),
            "start_value": self.number(block, "startvärde", default=5),
            "higher_is_better": self.choice(
                block, "högt värde är", {"bra": True, "dåligt": False}, True
            ),
        }

    def map_template(self) -> str | None:
        """Kartmallens id, eller None om kartan inte finns. Utan rubriken blir det
        kartan som zonernas platser passar på, annars ön."""
        value = " ".join(line for line in self.texts.get("karta", []) if line)
        ids = {template.name: template.id for template in MAP_TEMPLATES.values()}
        if not value:
            return self.suggest_map() or DEFAULT_MAP
        found = ids.get(value.lower().rstrip("."))
        if found is None:
            self.problems.append(f'Karta: förstår inte "{value[:40]}". Skriv {" eller ".join(ids)}')
        return found

    def suggest_map(self) -> str | None:
        """Kartan som har flest av platserna i underlaget, eller None om ingen plats känns igen."""
        stated = {block.get("plats").lower().rstrip(".") for block in self.blocks_of("zon")}
        best, most = None, 0
        for template in MAP_TEMPLATES.values():
            found = len(stated & {place.label for place in template.slots})
            if found > most and not template.fixed:
                best, most = template.id, found
        return best

    def zones(self, map_template: str) -> list[dict]:
        """Zonerna. Platserna, och orden för dem, beror på vilken karta som är vald."""
        template = MAP_TEMPLATES[map_template]
        blocks = self.blocks_of("zon")
        if template.fixed:
            if blocks:
                self.problems.append(
                    f"Zoner: {template.name} har färdiga rutor, {cell_range(template)}. "
                    "Ta bort delarna ZON"
                )
            return []
        slots = {place.label: place.slot for place in template.slots}
        chosen = [self.choice(block, "plats", slots, "") for block in blocks]
        return [
            named(block, "name") | {"slot": slot, "supports": block.get("stöder argument om")}
            for block, slot in zip(blocks, fill_empty(chosen, list(slots.values())))
        ]

    def cell(self, block: Block, template: MapTemplate) -> str | None:
        """Rutan som markören står i, på en karta med färdiga rutor."""
        value = block.get("zon").lower()
        for place in template.slots:
            if place.label.lower() == value:
                return place.label
        if value not in OUTSIDE:
            self.fail(block, "zon", f"Skriv en ruta, {cell_range(template)}")
        return None

    def own_tokens(self, names: list[str]) -> list[dict]:
        """En markör var till aktörerna. names är zonerna att sprida ut dem i."""
        actors = [block.get("namn") for block in self.blocks_of("aktör") if block.get("namn")]
        return [
            {"label": actor[:40], "actor": actor, "zone": pick_start(names, index)}
            for index, actor in enumerate(actors)
        ]

    def tokens(self, map_template: str | None, zones: list[dict]) -> list[dict]:
        """Markörerna. Är en karta vald men inga markörer ifyllda får varje aktör en egen."""
        template = MAP_TEMPLATES[map_template or DEFAULT_MAP]
        blocks = self.blocks_of("markör")
        if not blocks and any(self.texts.get("karta", [])):
            names = [place.label for place in template.slots] if template.fixed else [
                zone["name"] for zone in zones if "name" in zone
            ]
            return self.own_tokens(names) if names else []
        tokens = []
        outside = 0
        for block in blocks:
            if template.fixed:
                zone = self.cell(block, template)
            else:
                zone = self.reference(block, "zon", "zon", OUTSIDE)
            token = named(block, "label") | {
                "actor": self.reference(block, "tillhör", "aktör", {"", "ingen", "neutral"}),
                "zone": zone,
                "confirmed": not self.choice(block, "dold", {"ja": True, "nej": False}, False),
            }
            if zone is None:
                # I kartans vänstra kant, utanför alla zoner. Den första längst ned.
                token |= {"x": 5, "y": 93 - 8 * (outside % 11)}
                outside += 1
            tokens.append(token)
        return tokens


def cell_range(template: MapTemplate) -> str:
    return f"{template.slots[0].label} till {template.slots[-1].label}"


def named(block: Block, key: str, field: str = "namn") -> dict[str, str]:
    """Ett tomt namn utelämnas, så att felet blir "saknas"."""
    return {key: block.get(field)} if block.get(field) else {}


def fill_empty(chosen: list[str], options: list[str]) -> list[str]:
    """Ger varje tomt val ett ledigt alternativ. Är alla tagna används det första igen, och då
    säger kontrollen av paketet ifrån om antalet."""
    free = [option for option in options if option not in chosen]
    return [choice or (free.pop(0) if free else options[0]) for choice in chosen]


def parse_text(text: str) -> dict:
    """Gör om underlaget till innehållet i ett paket."""
    reader = Reader()
    reader.read(text)
    package = Builder(reader).build()
    if reader.problems:
        raise TextError("\n".join(reader.problems))
    return package


def find_map_choice(text: str) -> tuple[bool, str | None]:
    """Om underlaget säger vilken karta det ska vara, och annars den som platserna passar på."""
    reader = Reader()
    reader.read(text)
    if any(reader.texts.get("karta", [])):
        return True, None
    return False, Builder(reader).suggest_map()


# --- Skriva ett underlag, så att ett scenario går att ladda ner och ändra i ---


def safe_line(line: str) -> str:
    """En rad löptext som inte kan misstas för en rubrik eller ett fält när den läses in igen."""
    line = line.strip().lstrip(">").strip()
    cleaned = clean_line(line)
    match = LABEL.fullmatch(cleaned)
    plain = PLAIN_HEADING.fullmatch(cleaned)
    if match and (find_heading(match["label"]) or match["label"].lower() in ALL_FIELDS):
        line = line.replace(":", " –", 1)
    elif plain and find_heading(plain["label"]):
        line = f"{line}."
    if len(cleaned) > 5 and cleaned.isupper():
        line = line.capitalize()
    return line


def write_block(heading: str, *fields: tuple[str, object]) -> str:
    """En rubrik med fält. Radbrytningar tas bort, så att varje fält får en rad."""
    lines = [f"{name}: {' '.join(str(value).split())}".rstrip() for name, value in fields]
    return "\n".join([heading, *lines])


def write_text(package: dict) -> str:
    """Motsatsen till parse_text. Markörernas exakta plats följer inte med, bara zonen."""
    template = MAP_TEMPLATES[package["map_template"]]
    has_map = bool(package["tokens"])
    parts = [
        f"{heading}\n" + "\n".join(safe_line(line) for line in content.splitlines())
        for heading, content in (
            ("TITEL", package["title"]),
            ("BAKGRUND", package["background"]),
            ("ANALYSFRÅGA", package["question"]),
            ("TIDSRAM", package.get("time_scale", "")),
            ("LÄGE", package["default_mode"]),
            ("STARTFAKTA", "\n".join(package["start_facts"])),
            ("AI-UNDERLAG", package["ai_background"]),
            ("AI-KRITERIER", package["ai_criteria"]),
            # Utan markörer visas ingen karta, och då får den inte stå i underlaget.
            ("KARTA", template.name if has_map else ""),
        )
        if content
    ]
    for actor in package["actors"]:
        parts.append(
            write_block(
                "AKTÖR",
                ("Namn", actor["name"]),
                ("Färg", actor["color"]),
                ("Mål", actor["goal"]),
                ("Dolt mål", actor["secret_goal"]),
            )
        )
    for actor in package["actors"]:
        for card in actor["capabilities"]:
            uses = "obegränsat" if card["kind"] == "privileged" else card["uses"]
            parts.append(
                write_block(
                    "FÖRMÅGEKORT",
                    ("Namn", card["name"]),
                    ("Tillhör", actor["name"]),
                    ("Används när", card["text"]),
                    ("Plus", card["value"]),
                    ("Antal gånger", uses),
                )
            )
    for card in package["event_cards"]:
        parts.append(
            write_block(
                "HÄNDELSEKORT",
                ("Titel", card["title"]),
                ("Text", card["text"]),
                ("Påverkan", f"{card['modifier']:+}" if card["modifier"] else "ingen"),
                ("Gäller", card["actor"] or "alla"),
            )
        )
    for item in package["indicators"]:
        parts.append(
            write_block(
                "INDIKATOR",
                ("Namn", item["name"]),
                ("Beskrivning", item["description"]),
                ("Startvärde", item["start_value"]),
                ("Högt värde är", "bra" if item["higher_is_better"] else "dåligt"),
            )
        )
    for zone in package["zones"]:
        parts.append(
            write_block(
                "ZON",
                ("Namn", zone["name"]),
                ("Plats", template.get_slot(zone["slot"]).label),
                ("Stöder argument om", zone["supports"]),
            )
        )
    for token in package["tokens"]:
        parts.append(
            write_block(
                "MARKÖR",
                ("Namn", token["label"]),
                ("Tillhör", token["actor"] or "neutral"),
                ("Zon", token["zone"] or "utanför"),
                ("Dold", "nej" if token["confirmed"] else "ja"),
            )
        )
    return "\n\n".join(parts) + "\n"

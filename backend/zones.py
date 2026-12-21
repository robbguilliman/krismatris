"""Kartans zoner. De visar var en markör står, men ger inga automatiska plus på slaget."""

from pydantic import BaseModel

OUTSIDE_ZONES = "utanför zonerna"
MIN_ZONES = 3  # eller inga alls, då saknar scenariot karta


class Zone(BaseModel):
    """Ett område på kartan, i procent. supports = vad närvaro här är ett argument för."""

    slot: str  # platsen på kartmallen
    name: str
    supports: str
    left: float
    right: float
    top: float
    bottom: float


class MapSlot(BaseModel):
    """En plats på en kartmall. Scenariot bestämmer vad zonen på platsen heter."""

    slot: str
    label: str  # namnet i ett underlag, till exempel "Plats: norr"
    left: float
    right: float
    top: float
    bottom: float


class MapTemplate(BaseModel):
    id: str
    name: str  # namnet i ett underlag, till exempel "Karta: stad"
    # True = rutorna har redan namn, och scenariot anger inga egna zoner.
    fixed: bool = False
    slots: list[MapSlot]  # utan vald plats används de i den här ordningen

    def get_slot(self, slot: str) -> MapSlot | None:
        return next((place for place in self.slots if place.slot == slot), None)


def build_map(id: str, name: str, *places: tuple) -> MapTemplate:
    """places är (slot, label, left, right, top, bottom)."""
    slots = [MapSlot(**dict(zip(MapSlot.model_fields, place))) for place in places]
    return MapTemplate(id=id, name=name, slots=slots)


def build_blank_map(columns: str, rows: int) -> MapTemplate:
    """Ett tomt rutnät med koordinater: A1 uppe till vänster, som på en vanlig karta."""
    left, top, width, height = 8, 4, 11, 15  # procent
    slots = [
        MapSlot(
            slot=f"{letter}{row}".lower(),
            label=f"{letter}{row}",
            left=left + column * width,
            right=left + (column + 1) * width,
            top=top + (row - 1) * height,
            bottom=top + row * height,
        )
        for row in range(1, rows + 1)
        for column, letter in enumerate(columns)
    ]
    return MapTemplate(id="blank", name="tomt rutnät", fixed=True, slots=slots)


def build_hex_map(columns: str, rows: int) -> MapTemplate:
    """Tomma hexagoner med koordinater. Bokstaven är kolumnen, och varannan kolumn står en halv
    hexagon längre ner. Ytan är den ruta som precis rymmer hexagonen, så rutorna går in i
    varandra. zone_at avgör vilken hexagon en punkt ligger i."""
    side = 66  # i kartans enheter, där kartan är 1000 x 800
    width, height = 2 * side, 3**0.5 * side
    slots = []
    for row in range(1, rows + 1):
        for column, letter in enumerate(columns):
            x = 110 + column * 1.5 * side
            y = 28 + (row - 1 + column % 2 / 2) * height
            slots.append(
                MapSlot(
                    slot=f"{letter}{row}".lower(),
                    label=f"{letter}{row}",
                    left=round(x / 10, 2),
                    right=round((x + width) / 10, 2),
                    top=round(y / 8, 2),
                    bottom=round((y + height) / 8, 2),
                )
            )
    return MapTemplate(id="hex", name="tomt hexagonnät", fixed=True, slots=slots)


# Kartmallarna, den enda listan över dem. Ytorna är i procent av kartan och följer linjerna i
# kartans SVG i frontend. Lämna kanten till vänster (under 8) fri: där ställs markörer som är
# utanför zonerna. En ny mall behöver också en SVG i frontend/src/components/mapDrawings.js.
MAP_TEMPLATES = {
    template.id: template
    for template in (
        build_map(
            "island",
            "ö",
            ("center", "mitten", 37, 80, 35, 70),
            ("north", "norr", 20, 85, 5, 35),
            ("south", "söder", 30, 80, 70, 96),
            ("west", "väster", 8, 37, 35, 72),
            ("bridge", "bron", 80, 98, 38, 62),
        ),
        build_map(
            "coast",
            "kust",
            ("harbor", "hamnen", 34, 62, 36, 64),
            ("inland", "inlandet", 62, 96, 5, 95),
            ("north_coast", "norra kusten", 34, 62, 5, 36),
            ("south_coast", "södra kusten", 34, 62, 64, 95),
            ("sea", "havet", 10, 34, 5, 95),
        ),
        build_map(
            "city",
            "stad",
            ("center", "centrum", 32, 58, 35, 65),
            ("north", "norr", 10, 58, 5, 35),
            ("south", "söder", 10, 58, 65, 95),
            ("west", "väster", 10, 32, 35, 65),
            ("east", "öster", 77, 97, 5, 95),
            ("bridge", "bron", 58, 77, 36, 64),
        ),
        build_map(
            "border",
            "gräns",
            ("crossing", "övergången", 39, 61, 50, 95),
            ("northwest", "nordväst", 10, 39, 5, 50),
            ("southwest", "sydväst", 10, 39, 50, 95),
            ("northeast", "nordost", 61, 96, 5, 50),
            ("southeast", "sydost", 61, 96, 50, 95),
            ("borderland", "gränsområdet", 39, 61, 5, 50),
        ),
        build_map(
            "grid",
            "rutnät",
            ("cell1", "ruta 1", 10, 39, 5, 50),
            ("cell2", "ruta 2", 39, 68, 5, 50),
            ("cell3", "ruta 3", 68, 97, 5, 50),
            ("cell4", "ruta 4", 10, 39, 50, 95),
            ("cell5", "ruta 5", 39, 68, 50, 95),
            ("cell6", "ruta 6", 68, 97, 50, 95),
        ),
        build_blank_map("ABCDEFGH", rows=6),
        build_hex_map("ABCDEFGH", rows=6),
    )
}
DEFAULT_MAP = "island"

# Var markörerna hamnar runt zonens mitt, i procent: den första i mitten, nästa under,
# eftersom markörens namn står till höger om den.
OFFSETS = [(0, 0), (0, 8), (0, -8), (6, 0), (6, 8), (6, -8), (-6, 0), (-6, 8), (-6, -8)]


def place_zones(map_template: str, zones: list[dict]) -> list[Zone]:
    """Ger zonerna, med slot, name och supports, sina koordinater från kartmallen."""
    template = MAP_TEMPLATES[map_template]
    if template.fixed:
        return [
            Zone(name=place.label, supports="", **place.model_dump(exclude={"label"}))
            for place in template.slots
        ]
    return [
        Zone(**zone, **template.get_slot(zone["slot"]).model_dump(exclude={"slot", "label"}))
        for zone in zones
    ]


def check_zones(map_template: str, zones: list[tuple[str, str]]) -> list[str]:
    """Felen i ett scenarios zoner, som (slot, name). Tom lista = inga fel."""
    template = MAP_TEMPLATES[map_template]
    slots = [place.slot for place in template.slots]
    if template.fixed:
        first, last = template.slots[0].label, template.slots[-1].label
        return [f"Zoner: {template.name} har färdiga rutor, {first} till {last}. Ta bort zonerna"]
    problems = []
    if not MIN_ZONES <= len(zones) <= len(slots):
        problems.append(f"Zoner: ange {MIN_ZONES} till {len(slots)}, eller inga alls")
    for index, (slot, _) in enumerate(zones, start=1):
        if slot not in slots:
            problems.append(f"Zon {index}, plats: ska vara något av {', '.join(slots)}")
    for label, values in {
        "Zoner, plats": [slot for slot, _ in zones],
        "Zoner, namn": [name for _, name in zones],
    }.items():
        repeated = sorted({value for value in values if values.count(value) > 1})
        problems += [f"{label}: {value} finns flera gånger" for value in repeated]
    return problems


def pick_start[T](places: list[T], index: int) -> T:
    """Var aktör nummer index (från 0) får sin första markör. Sprider ut dem över kartan."""
    step = max(1, len(places) // 6)  # agy: högst sex aktörer
    return places[index * step % len(places)]


def place_in_zone(zone: Zone, index: int) -> tuple[float, float]:
    """Platsen för markör nummer index (från 0) som ställs i zonen utan egen position."""
    round_number, place = divmod(index, len(OFFSETS))
    shift = round_number * 1.5  # är alla platser tagna börjar nästa varv lite åt sidan
    x, y = OFFSETS[place]
    scale_x = shrink(zone.right - zone.left, 9)
    scale_y = shrink(zone.bottom - zone.top, 11)
    return (
        (zone.left + zone.right) / 2 + (x + shift) * scale_x,
        (zone.top + zone.bottom) / 2 + (y + shift) * scale_y,
    )


def shrink(size: float, reach: float) -> float:
    """Hur mycket avstånden krymps i en liten zon, så att markörerna stannar i den.
    reach är det längsta avståndet från mitten när 20 markörer står i zonen."""
    half = size / 2
    return 1 if half >= reach else half * 0.6 / reach  # 0.6 ryms även i en hexagon


def zone_at(zones: list[Zone], x: float, y: float) -> Zone | None:
    """Zonen som punkten ligger i, eller None om den ligger utanför alla zoner. Går zonernas ytor
    in i varandra gäller den med närmast mitt. Mellan hexagoner blir det precis deras gränser."""

    def distance(zone: Zone) -> float:
        # Kartan är 1000 x 800, så en procent är längre i x än i y.
        across = (x - (zone.left + zone.right) / 2) * 10
        down = (y - (zone.top + zone.bottom) / 2) * 8
        return across**2 + down**2

    inside = [
        zone for zone in zones if zone.left <= x <= zone.right and zone.top <= y <= zone.bottom
    ]
    return min(inside, key=distance, default=None)


def zone_name(zones: list[Zone], x: float, y: float) -> str:
    """Zonens namn, eller "utanför zonerna"."""
    zone = zone_at(zones, x, y)
    return zone.name if zone else OUTSIDE_ZONES

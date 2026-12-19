"""Kartans zoner. De visar var en markör står, men ger inga automatiska plus på slaget."""

from pydantic import BaseModel

OUTSIDE_ZONES = "utanför zonerna"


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
    slots: list[MapSlot]  # utan vald plats används de i den här ordningen

    def get_slot(self, slot: str) -> MapSlot | None:
        return next((place for place in self.slots if place.slot == slot), None)


def build_map(id: str, name: str, *places: tuple) -> MapTemplate:
    """places är (slot, label, left, right, top, bottom)."""
    slots = [MapSlot(**dict(zip(MapSlot.model_fields, place))) for place in places]
    return MapTemplate(id=id, name=name, slots=slots)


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
    )
}
DEFAULT_MAP = "island"

# Var markörerna hamnar runt zonens mitt, i procent: den första i mitten, nästa under,
# eftersom markörens namn står till höger om den.
OFFSETS = [(0, 0), (0, 8), (0, -8), (6, 0), (6, 8), (6, -8), (-6, 0), (-6, 8), (-6, -8)]


def place_zones(map_template: str, zones: list[dict]) -> list[Zone]:
    """Ger zonerna, med slot, name och supports, sina koordinater från kartmallen."""
    template = MAP_TEMPLATES[map_template]
    return [
        Zone(**zone, **template.get_slot(zone["slot"]).model_dump(exclude={"slot", "label"}))
        for zone in zones
    ]


def place_in_zone(zone: Zone, index: int) -> tuple[float, float]:
    """Platsen för markör nummer index (från 0) som ställs i zonen utan egen position."""
    round_number, place = divmod(index, len(OFFSETS))
    shift = round_number * 1.5  # är alla platser tagna börjar nästa varv lite åt sidan
    x, y = OFFSETS[place]
    return (zone.left + zone.right) / 2 + x + shift, (zone.top + zone.bottom) / 2 + y + shift


def zone_at(zones: list[Zone], x: float, y: float) -> Zone | None:
    """Zonen som punkten ligger i, eller None om den ligger utanför alla zoner."""
    for zone in zones:
        if zone.left <= x <= zone.right and zone.top <= y <= zone.bottom:
            return zone
    return None


def zone_name(zones: list[Zone], x: float, y: float) -> str:
    """Zonens namn, eller "utanför zonerna"."""
    zone = zone_at(zones, x, y)
    return zone.name if zone else OUTSIDE_ZONES

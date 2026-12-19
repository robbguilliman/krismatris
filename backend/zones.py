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


# Kartmallarna: varje plats och dess yta i procent. Namnen på zonerna bestäms av scenariot.
# Gränserna följer de streckade linjerna i frontend/src/components/IslandSvg.jsx.
MAP_TEMPLATES = {
    "island": {
        "north": {"left": 20, "right": 85, "top": 5, "bottom": 35},
        "west": {"left": 8, "right": 37, "top": 35, "bottom": 72},
        "center": {"left": 37, "right": 80, "top": 35, "bottom": 70},
        "south": {"left": 30, "right": 80, "top": 70, "bottom": 96},
        "bridge": {"left": 80, "right": 98, "top": 38, "bottom": 62},
    }
}

# Var markörerna hamnar runt zonens mitt, i procent: den första i mitten, nästa under,
# eftersom markörens namn står till höger om den.
OFFSETS = [(0, 0), (0, 8), (0, -8), (6, 0), (6, 8), (6, -8), (-6, 0), (-6, 8), (-6, -8)]


def place_zones(map_template: str, zones: list[dict]) -> list[Zone]:
    """Ger zonerna, med slot, name och supports, sina koordinater från kartmallen."""
    template = MAP_TEMPLATES[map_template]
    return [Zone(**zone, **template[zone["slot"]]) for zone in zones]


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

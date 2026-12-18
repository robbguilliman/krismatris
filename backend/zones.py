"""Kartans zoner. De visar var en markör står, men ger inga automatiska plus på slaget."""

from pydantic import BaseModel


class Zone(BaseModel):
    """Ett område på kartan, i procent. supports = vad närvaro här är ett argument för."""

    name: str
    supports: str
    left: float
    right: float
    top: float
    bottom: float


# Gränserna följer de streckade linjerna i frontend/src/components/IslandSvg.jsx.
ZONES = [
    Zone(name="Norra byarna", supports="att nå avskurna invånare",
         left=20, right=85, top=5, bottom=35),
    Zone(name="Kraftstationen", supports="elnät och reparationer",
         left=8, right=37, top=35, bottom=72),
    Zone(name="Centralorten", supports="ledning, vård och information",
         left=37, right=80, top=35, bottom=70),
    Zone(name="Hamnen", supports="bränsle och transporter",
         left=30, right=80, top=70, bottom=96),
    Zone(name="Bron", supports="hjälp och trafik från fastlandet",
         left=80, right=98, top=38, bottom=62),
]


OUTSIDE_ZONES = "utanför zonerna"


def zone_at(x: float, y: float) -> Zone | None:
    """Zonen som punkten ligger i, eller None om den ligger utanför alla zoner."""
    for zone in ZONES:
        if zone.left <= x <= zone.right and zone.top <= y <= zone.bottom:
            return zone
    return None


def zone_name(x: float, y: float) -> str:
    """Zonens namn, eller "utanför zonerna"."""
    zone = zone_at(x, y)
    return zone.name if zone else OUTSIDE_ZONES

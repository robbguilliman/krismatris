"""Tester för kartans zoner."""

import pytest

import db
from zones import MAP_TEMPLATES, place_in_zone, place_zones, zone_at

EXAMPLE = db.read_example()
ZONES = place_zones(EXAMPLE["map_template"], EXAMPLE["zones"])


def test_seed_tokens_start_in_expected_zones() -> None:
    zones = [zone_at(ZONES, token["x"], token["y"]) for token in EXAMPLE["tokens"]]
    assert [zone.name if zone else None for zone in zones] == [
        "Centralorten",  # Krisledning
        "Kraftstationen",  # Reparationslag 1
        "Hamnen",  # Reparationslag 2
        "Centralorten",  # Reporter
        None,  # Falska konton står i havet
        "Norra byarna",
        "Hamnen",
    ]


@pytest.mark.parametrize(("x", "y", "name"), [(88, 50, "Bron"), (60, 20, "Norra byarna")])
def test_zone_at(x: float, y: float, name: str) -> None:
    assert zone_at(ZONES, x, y).name == name


def test_every_slot_has_room_for_twenty_tokens() -> None:
    assert len(ZONES) == len(MAP_TEMPLATES["island"].slots)
    for zone in ZONES:
        places = [place_in_zone(zone, index) for index in range(20)]
        assert places[0] == ((zone.left + zone.right) / 2, (zone.top + zone.bottom) / 2)
        assert len(set(places)) == 20
        assert all(zone_at([zone], x, y) for x, y in places)

"""Tester för kartans zoner."""

import pytest

from db import SEED_TOKENS
from zones import zone_at


def test_seed_tokens_start_in_expected_zones() -> None:
    zones = [zone_at(token["x"], token["y"]) for token in SEED_TOKENS]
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
    assert zone_at(x, y).name == name

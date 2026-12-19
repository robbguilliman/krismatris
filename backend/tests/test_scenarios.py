"""Tester för scenariolistan på startsidan, med en tillfällig databas."""

from pathlib import Path

import pytest

import db
from models import ActorCreate, ScenarioCreate
from routers.actors import create_actor
from vastero import start_vastero
from routers.scenarios import create_scenario, list_scenarios


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Exempelscenariot i en egen databas, så att det riktiga spelet inte rörs."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.init_db()
    start_vastero()


def actors_per_title() -> dict[str, list[tuple[str, str]]]:
    return {
        scenario.title: [(actor.name, actor.color) for actor in scenario.actors]
        for scenario in list_scenarios()
    }


def test_list_has_actor_names_and_colors_in_order() -> None:
    assert actors_per_title()["Stormen över Västerö, omgång 1"] == [
        ("Västerö kommun", "#3b82f6"),
        ("Kraftbolaget", "#eab308"),
        ("Lokalredaktionen", "#22c55e"),
        ("Okänd påverkansaktör", "#ef4444"),
    ]


def test_actors_are_listed_under_their_own_scenario() -> None:
    create_scenario(ScenarioCreate(title="Tomt"))
    other = create_scenario(ScenarioCreate(title="Eget"))
    create_actor(other.id, ActorCreate(name="Regionen", color="#123456"))
    actors = actors_per_title()
    assert actors["Tomt"] == []
    assert actors["Eget"] == [("Regionen", "#123456")]
    assert len(actors["Stormen över Västerö, omgång 1"]) == 4

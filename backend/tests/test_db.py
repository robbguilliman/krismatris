"""Tester för migreringen: en äldre databas ska få de kolumner som saknas."""

import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

import db

# Så såg tabellerna ut innan ability, ability_modifier och argument_modifier fanns.
OLD_SCHEMA = """
CREATE TABLE scenarios (
    id           INTEGER PRIMARY KEY,
    title        TEXT NOT NULL,
    background   TEXT NOT NULL DEFAULT '',
    question     TEXT NOT NULL DEFAULT '',
    current_turn INTEGER NOT NULL DEFAULT 1,
    status       TEXT NOT NULL DEFAULT 'active',
    conclusions  TEXT NOT NULL DEFAULT ''
);
CREATE TABLE actors (
    id          INTEGER PRIMARY KEY,
    scenario_id INTEGER NOT NULL REFERENCES scenarios(id),
    name        TEXT NOT NULL,
    goal        TEXT NOT NULL DEFAULT '',
    color       TEXT NOT NULL
);
CREATE TABLE actions (
    id                INTEGER PRIMARY KEY,
    scenario_id       INTEGER NOT NULL REFERENCES scenarios(id),
    actor_id          INTEGER NOT NULL REFERENCES actors(id),
    turn              INTEGER NOT NULL,
    description       TEXT NOT NULL,
    desired_result    TEXT NOT NULL DEFAULT '',
    pro_arguments     TEXT NOT NULL DEFAULT '',
    counter_arguments TEXT NOT NULL DEFAULT '',
    modifier          INTEGER,
    card_modifier     INTEGER,
    roll              INTEGER,
    success           INTEGER,
    narrative         TEXT NOT NULL DEFAULT ''
);
INSERT INTO scenarios (id, title) VALUES (1, 'Gammalt spel');
INSERT INTO actors (id, scenario_id, name, color) VALUES (1, 1, 'Kommunen', '#3b82f6');
INSERT INTO actions (id, scenario_id, actor_id, turn, description, modifier, card_modifier,
                     roll, success)
VALUES (1, 1, 1, 1, 'Avgjord', 2, -1, 8, 1),
       (2, 1, 1, 2, 'Inte avgjord', NULL, NULL, NULL, NULL);
"""


@pytest.fixture(autouse=True)
def old_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """En äldre databas i en tillfällig mapp, så att det riktiga spelet inte rörs."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "old.db")
    with closing(sqlite3.connect(db.DB_PATH)) as connection:
        connection.executescript(OLD_SCHEMA)


def columns(table: str) -> set[str]:
    with db.open_db() as connection:
        return set(db.fetch_columns(connection, table))


def test_init_db_adds_missing_columns() -> None:
    assert "ability" not in columns("actors")
    assert "argument_modifier" not in columns("actions")
    db.init_db()
    assert "ability" in columns("actors")
    assert {"argument_modifier", "ability_modifier"} <= columns("actions")


def test_saved_games_are_kept() -> None:
    db.init_db()
    with db.open_db() as connection:
        actor = connection.execute("SELECT * FROM actors").fetchone()
        decided, pending = connection.execute("SELECT * FROM actions ORDER BY id").fetchall()
    assert (actor["name"], actor["ability"]) == ("Kommunen", "")
    assert (decided["description"], decided["modifier"]) == ("Avgjord", 2)
    # 3 från argument och -1 från kortet gav summan 2.
    assert (decided["argument_modifier"], decided["card_modifier"]) == (3, -1)
    assert decided["ability_modifier"] == 0
    assert pending["argument_modifier"] is None


def test_init_db_can_run_again() -> None:
    db.init_db()
    before = columns("actions")
    db.init_db()
    assert columns("actions") == before

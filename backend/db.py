"""Databasanslutning och tabeller (SQLite)."""

import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path

# Ligger alltid i backend/, oavsett vilken mapp servern startas från.
DB_PATH = Path(__file__).parent / "wargame.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS scenarios (
    id           INTEGER PRIMARY KEY,
    title        TEXT NOT NULL,
    background   TEXT NOT NULL DEFAULT '',
    question     TEXT NOT NULL DEFAULT '',
    current_turn INTEGER NOT NULL DEFAULT 1,
    status       TEXT NOT NULL DEFAULT 'active',
    conclusions  TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS actors (
    id          INTEGER PRIMARY KEY,
    scenario_id INTEGER NOT NULL REFERENCES scenarios(id),
    name        TEXT NOT NULL,
    goal        TEXT NOT NULL DEFAULT '',
    color       TEXT NOT NULL
);

-- modifier, roll och success är NULL tills handlingen är avgjord.
CREATE TABLE IF NOT EXISTS actions (
    id                INTEGER PRIMARY KEY,
    scenario_id       INTEGER NOT NULL REFERENCES scenarios(id),
    actor_id          INTEGER NOT NULL REFERENCES actors(id),
    turn              INTEGER NOT NULL,
    description       TEXT NOT NULL,
    desired_result    TEXT NOT NULL DEFAULT '',
    pro_arguments     TEXT NOT NULL DEFAULT '',
    counter_arguments TEXT NOT NULL DEFAULT '',
    modifier          INTEGER,
    roll              INTEGER,
    success           INTEGER,
    narrative         TEXT NOT NULL DEFAULT ''
);

-- actor_id är NULL för neutrala markörer. x och y är procent av kartans storlek.
CREATE TABLE IF NOT EXISTS tokens (
    id          INTEGER PRIMARY KEY,
    scenario_id INTEGER NOT NULL REFERENCES scenarios(id),
    actor_id    INTEGER REFERENCES actors(id),
    label       TEXT NOT NULL,
    x           REAL NOT NULL,
    y           REAL NOT NULL
);

-- drawn_turn är NULL så länge kortet ligger kvar i leken.
CREATE TABLE IF NOT EXISTS cards (
    id          INTEGER PRIMARY KEY,
    scenario_id INTEGER NOT NULL REFERENCES scenarios(id),
    title       TEXT NOT NULL,
    text        TEXT NOT NULL,
    drawn_turn  INTEGER
);
"""


def get_connection() -> sqlite3.Connection:
    """Öppnar databasen. Den som anropar ansvarar för att stänga anslutningen."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row  # gör att kolumner nås med namn: row["title"]
    connection.execute("PRAGMA foreign_keys = ON")  # är avstängt som standard i SQLite
    return connection


@contextmanager
def open_db() -> Iterator[sqlite3.Connection]:
    """Används med with: sparar om allt gick bra, ångrar vid fel och stänger alltid."""
    with closing(get_connection()) as connection:
        with connection:
            yield connection


def init_db() -> None:
    """Skapar de tabeller som saknas. Befintlig data rörs inte."""
    with closing(get_connection()) as connection:
        connection.executescript(SCHEMA)

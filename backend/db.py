"""Databasanslutning, tabeller och exempeldata (SQLite)."""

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

# Exempelscenariot från docs/exempelscenario.md.
SEED_SCENARIO = {
    "title": "Stormen över Västerö",
    "background": (
        "Västerö är en fiktiv skärgårdskommun med 12 000 invånare. Fastlandet och ön "
        "förbinds av en enda bro. En kraftig vinterstorm drar in och slår ut delar av "
        "elnätet. Samtidigt börjar falska uppgifter spridas i sociala medier: att bron är "
        "på väg att rasa och att kommunen döljer att reservkraften på vårdcentralen har "
        "slutat fungera."
    ),
    "question": (
        "Hur påverkas kommunens förmåga att upprätthålla elförsörjning och allmänhetens "
        "förtroende när en naturkris sammanfaller med en desinformationskampanj?"
    ),
}

SEED_ACTORS = [
    {
        "name": "Västerö kommun",
        "goal": "Återställa samhällsviktiga funktioner och behålla invånarnas förtroende",
        "color": "#3b82f6",  # blå
    },
    {
        "name": "Kraftbolaget",
        "goal": "Få tillbaka strömmen så snabbt som möjligt, prioritera kritiska anläggningar",
        "color": "#eab308",  # gul
    },
    {
        "name": "Lokalredaktionen",
        "goal": "Ge invånarna korrekt och snabb information, granska kommunens hantering",
        "color": "#22c55e",  # grön
    },
    {
        "name": "Okänd påverkansaktör",
        "goal": "Underminera förtroendet för kommunen och skapa oro och splittring",
        "color": "#ef4444",  # röd
    },
]

# Startmarkörer. x och y är procent av kartans storlek. Utan aktör är markören neutral.
SEED_TOKENS = [
    {"actor": "Västerö kommun", "label": "Krisledning", "x": 47, "y": 49},
    {"actor": "Kraftbolaget", "label": "Reparationslag 1", "x": 15, "y": 54},
    {"actor": "Kraftbolaget", "label": "Reparationslag 2", "x": 43, "y": 80},
    {"actor": "Lokalredaktionen", "label": "Reporter", "x": 47, "y": 58},
    {"actor": "Okänd påverkansaktör", "label": "Falska konton", "x": 5, "y": 93},
    {"actor": None, "label": "Strömavbrott", "x": 43, "y": 25},
    {"actor": None, "label": "Strömavbrott", "x": 43, "y": 87},
]

# Händelsekorten som spelledaren kan dra.
SEED_CARDS = [
    {
        "title": "Träd över vägen",
        "text": "Vägen till Norra byarna blockeras. Reparationer där kräver en extra handling.",
    },
    {
        "title": "Viralt filmklipp",
        "text": "Ett gammalt klipp på en svajande bro sprids som om det vore nytt.",
    },
    {
        "title": "Reservkraften hackar",
        "text": "Vårdcentralens reservaggregat behöver bränsle från Hamnen inom ett drag.",
    },
    {
        "title": "Mobilnätet går ner",
        "text": "I Norra byarna går det inte att nå invånare digitalt.",
    },
    {
        "title": "Frivilliga anmäler sig",
        "text": "30 frivilliga vill hjälpa till. Vem tar hand om dem?",
    },
    {
        "title": "Stormen bedarrar",
        "text": "Reparationer får +1 nästa drag.",
    },
]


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


def seed_db() -> None:
    """Lägger in exempelscenariot, men bara om det inte finns några scenarier."""
    with open_db() as connection:
        if connection.execute("SELECT 1 FROM scenarios LIMIT 1").fetchone():
            return
        scenario_id = connection.execute(
            """INSERT INTO scenarios (title, background, question)
               VALUES (:title, :background, :question)""",
            SEED_SCENARIO,
        ).lastrowid
        connection.executemany(
            """INSERT INTO actors (scenario_id, name, goal, color)
               VALUES (:scenario_id, :name, :goal, :color)""",
            [{"scenario_id": scenario_id, **actor} for actor in SEED_ACTORS],
        )
        rows = connection.execute(
            "SELECT name, id FROM actors WHERE scenario_id = ?", (scenario_id,)
        )
        actor_ids = {row["name"]: row["id"] for row in rows}
        connection.executemany(
            "INSERT INTO tokens (scenario_id, actor_id, label, x, y) VALUES (?, ?, ?, ?, ?)",
            [
                (scenario_id, actor_ids.get(token["actor"]), token["label"], token["x"], token["y"])
                for token in SEED_TOKENS
            ],
        )
        connection.executemany(
            "INSERT INTO cards (scenario_id, title, text) VALUES (?, ?, ?)",
            [(scenario_id, card["title"], card["text"]) for card in SEED_CARDS],
        )

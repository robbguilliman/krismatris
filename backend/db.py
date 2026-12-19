"""Databasanslutning, tabeller och exempeldata (SQLite)."""

import secrets
import sqlite3
import textwrap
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
    conclusions  TEXT NOT NULL DEFAULT '',
    gm_notes     TEXT NOT NULL DEFAULT '',  -- spelledarens anteckningar, aldrig på projektorn
    goals_revealed INTEGER NOT NULL DEFAULT 0,  -- 1 = de dolda målen är avslöjade
    revealed_turn INTEGER NOT NULL DEFAULT 0,  -- senaste draget med avslöjade handlingar
    revision     INTEGER NOT NULL DEFAULT 0  -- ökar vid varje ändring, se mark_changed
);

CREATE TABLE IF NOT EXISTS actors (
    id          INTEGER PRIMARY KEY,
    scenario_id INTEGER NOT NULL REFERENCES scenarios(id),
    name        TEXT NOT NULL,
    goal        TEXT NOT NULL DEFAULT '',
    color       TEXT NOT NULL,
    ability     TEXT NOT NULL DEFAULT '',  -- används inte längre (se capabilities)
    access_code TEXT,  -- hemlig kod i spelarens länk (se fill_access_codes)
    secret_goal TEXT NOT NULL DEFAULT '',  -- dolt för de andra tills goals_revealed är 1
    goal_result TEXT  -- 'uppnått', 'delvis' eller 'inte'. NULL = inte bedömt
);

-- Modifierarna, roll och success är NULL tills handlingen är avgjord. Avgörs den utan tärning
-- är roll fortfarande NULL, så det är success som visar om en handling är avgjord.
-- modifier är summan som lades till slaget, begränsad till -3..+3. argument_modifier,
-- card_modifier och förmågekorten i action_capabilities är delarna före begränsningen.
-- ability_modifier finns bara för handlingar som avgjordes innan förmågekorten.
CREATE TABLE IF NOT EXISTS actions (
    id                INTEGER PRIMARY KEY,
    scenario_id       INTEGER NOT NULL REFERENCES scenarios(id),
    actor_id          INTEGER NOT NULL REFERENCES actors(id),
    turn              INTEGER NOT NULL,
    description       TEXT NOT NULL,
    desired_result    TEXT NOT NULL DEFAULT '',
    pro_arguments     TEXT NOT NULL DEFAULT '',
    counter_arguments TEXT NOT NULL DEFAULT '',
    supporting_fact_ids TEXT NOT NULL DEFAULT '[]',  -- JSON-lista med id från facts
    chosen_capability_ids TEXT NOT NULL DEFAULT '[]',  -- JSON-lista med korten aktören önskar
    modifier          INTEGER,
    argument_modifier INTEGER,
    card_modifier     INTEGER,
    ability_modifier  INTEGER,
    roll              INTEGER,
    success           INTEGER,
    gm_modifier       INTEGER NOT NULL DEFAULT 0,  -- spelledarens justering, en del av summan
    forced_outcome    TEXT,  -- 'success' eller 'failure' om spelledaren avgjorde utan tärning
    lapsed            INTEGER NOT NULL DEFAULT 0,  -- 1 = utgick, draget slutade utan avgörande
    narrative         TEXT NOT NULL DEFAULT ''
);

-- actor_id är NULL för neutrala markörer. x och y är procent av kartans storlek.
CREATE TABLE IF NOT EXISTS tokens (
    id          INTEGER PRIMARY KEY,
    scenario_id INTEGER NOT NULL REFERENCES scenarios(id),
    actor_id    INTEGER REFERENCES actors(id),
    label       TEXT NOT NULL,
    x           REAL NOT NULL,
    y           REAL NOT NULL,
    confirmed   INTEGER NOT NULL DEFAULT 1  -- 0 = syns bara för spelledaren och ägaren
);

-- drawn_turn är NULL så länge kortet ligger kvar i leken.
-- modifier påverkar slagen i draget då kortet dras: för actor_id, eller för alla om NULL.
CREATE TABLE IF NOT EXISTS cards (
    id          INTEGER PRIMARY KEY,
    scenario_id INTEGER NOT NULL REFERENCES scenarios(id),
    title       TEXT NOT NULL,
    text        TEXT NOT NULL,
    modifier    INTEGER NOT NULL DEFAULT 0,
    actor_id    INTEGER REFERENCES actors(id),
    drawn_turn  INTEGER
);

-- En rad per förflyttning till en annan zon. action_id är handlingen som flytten följde av,
-- eller NULL. Uppställningen före den första handlingen loggas inte.
CREATE TABLE IF NOT EXISTS moves (
    id          INTEGER PRIMARY KEY,
    scenario_id INTEGER NOT NULL REFERENCES scenarios(id),
    token_id    INTEGER NOT NULL REFERENCES tokens(id),
    action_id   INTEGER REFERENCES actions(id),
    turn        INTEGER NOT NULL,
    from_zone   TEXT NOT NULL,
    to_zone     TEXT NOT NULL
);

-- Aktörernas förmågekort. uses är antal gånger per spel, NULL = obegränsat.
-- deck är 'core' för aktörens fasta kort. 'pool' är förberett för senare.
CREATE TABLE IF NOT EXISTS capabilities (
    id          INTEGER PRIMARY KEY,
    scenario_id INTEGER NOT NULL REFERENCES scenarios(id),
    actor_id    INTEGER NOT NULL REFERENCES actors(id),
    name        TEXT NOT NULL,
    text        TEXT NOT NULL DEFAULT '',
    kind        TEXT NOT NULL CHECK (kind IN ('bonus', 'privileged')),
    value       INTEGER NOT NULL CHECK (value BETWEEN 1 AND 3),
    uses        INTEGER,
    deck        TEXT NOT NULL DEFAULT 'core' CHECK (deck IN ('core', 'pool')),
    in_hand     INTEGER NOT NULL DEFAULT 1  -- 1 = aktören har kortet
);

-- Korten som användes när en handling avgjordes. En rad = kortet är använt en gång.
-- value är 0 för gamla förmågor, där +1 redan finns i handlingens ability_modifier.
-- free är 1 när användningen inte räknas: spelledaren gav tillbaka kortet eller lät aktören
-- använda ett förbrukat kort.
CREATE TABLE IF NOT EXISTS action_capabilities (
    action_id     INTEGER NOT NULL REFERENCES actions(id),
    capability_id INTEGER NOT NULL REFERENCES capabilities(id),
    value         INTEGER NOT NULL,
    free          INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (action_id, capability_id)
);

-- Motargument som spelare skriver själva. actor_id är den som skrev.
-- Spelledarens eget fält är actions.counter_arguments.
CREATE TABLE IF NOT EXISTS player_counters (
    id         INTEGER PRIMARY KEY,
    action_id  INTEGER NOT NULL REFERENCES actions(id),
    actor_id   INTEGER NOT NULL REFERENCES actors(id),
    text       TEXT NOT NULL CHECK (length(text) BETWEEN 1 AND 200),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP  -- UTC
);

-- Spelledarens ingrepp. reason syns för alla i rapporten. payload är JSON med bland annat
-- description, en kort text om vad som gjordes. action_id NULL = hör inte till en handling.
CREATE TABLE IF NOT EXISTS gm_interventions (
    id          INTEGER PRIMARY KEY,
    scenario_id INTEGER NOT NULL REFERENCES scenarios(id),
    turn        INTEGER NOT NULL,
    kind        TEXT NOT NULL,
    action_id   INTEGER REFERENCES actions(id),
    payload     TEXT NOT NULL DEFAULT '{}',
    reason      TEXT NOT NULL CHECK (length(reason) BETWEEN 1 AND 200),
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP  -- UTC
);

-- Lärdomar som fångas medan spelet pågår. action_id NULL = gäller hela draget.
CREATE TABLE IF NOT EXISTS insights (
    id          INTEGER PRIMARY KEY,
    scenario_id INTEGER NOT NULL REFERENCES scenarios(id),
    turn        INTEGER NOT NULL,
    action_id   INTEGER REFERENCES actions(id),
    kind        TEXT NOT NULL CHECK (kind IN ('insikt', 'risk', 'fråga')),
    text        TEXT NOT NULL CHECK (length(text) BETWEEN 1 AND 200),
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP  -- UTC
);

-- Lägesfakta: det som är sant i spelet. created_turn 0 = startläget.
-- source_action_id NULL = startfaktum eller lagt av spelledaren. revoked_turn NULL = gäller.
CREATE TABLE IF NOT EXISTS facts (
    id                   INTEGER PRIMARY KEY,
    scenario_id          INTEGER NOT NULL REFERENCES scenarios(id),
    text                 TEXT NOT NULL CHECK (length(text) BETWEEN 1 AND 120),
    source_action_id     INTEGER REFERENCES actions(id),
    created_turn         INTEGER NOT NULL,
    revoked_turn         INTEGER,
    revoked_by_action_id INTEGER REFERENCES actions(id)
);

-- Lägesindikatorer: mätare som visar hur läget utvecklas. value är värdet just nu.
CREATE TABLE IF NOT EXISTS indicators (
    id               INTEGER PRIMARY KEY,
    scenario_id      INTEGER NOT NULL REFERENCES scenarios(id),
    name             TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 30),
    description      TEXT NOT NULL DEFAULT '',
    min_value        INTEGER NOT NULL DEFAULT 0,
    max_value        INTEGER NOT NULL DEFAULT 10,
    start_value      INTEGER NOT NULL,
    value            INTEGER NOT NULL CHECK (value BETWEEN min_value AND max_value),
    higher_is_better INTEGER NOT NULL DEFAULT 1  -- 0 = ett högt värde är dåligt
);

CREATE TABLE IF NOT EXISTS indicator_changes (
    id           INTEGER PRIMARY KEY,
    indicator_id INTEGER NOT NULL REFERENCES indicators(id),
    turn         INTEGER NOT NULL,
    action_id    INTEGER REFERENCES actions(id),  -- NULL = hör inte till någon handling
    delta        INTEGER NOT NULL CHECK (delta BETWEEN -2 AND 2 AND delta <> 0),
    reason       TEXT NOT NULL CHECK (length(reason) BETWEEN 1 AND 120)
);
"""

# Tabeller som har fått nya kolumner efter hand. init_db kompletterar äldre databaser.
MIGRATED_TABLES = ("scenarios", "actors", "actions", "tokens", "action_capabilities")

MAX_CAPABILITY_NAME = 30  # tecken

# Mätarna i exempelscenariot. De hör ihop med analysfrågan.
SEED_INDICATORS = [
    {
        "name": "Förtroende för kommunen",
        "description": "Hur mycket invånarna litar på kommunens besked.",
        "start_value": 6,
        "higher_is_better": True,
    },
    {
        "name": "Elförsörjning",
        "description": "Hur stor del av ön som har el.",
        "start_value": 4,
        "higher_is_better": True,
    },
    {
        "name": "Oro bland invånarna",
        "description": "Hur rädda och osäkra invånarna är.",
        "start_value": 5,
        "higher_is_better": False,
    },
]

# Det som är sant när exempelscenariot börjar.
SEED_FACTS = [
    "Elen är ute i Norra byarna och Hamnen",
    "Bron är öppen",
    "Rykten om att bron är skadad sprids i sociala medier",
]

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
        "secret_goal": "Förhindra att det blir känt att vårdcentralens reservaggregat inte har "
        "servats enligt plan.",
    },
    {
        "name": "Kraftbolaget",
        "goal": "Få tillbaka strömmen så snabbt som möjligt, prioritera kritiska anläggningar",
        "color": "#eab308",  # gul
        "secret_goal": "Prioritera Hamnen, där ett avtal med vite gäller, före Norra byarna.",
    },
    {
        "name": "Lokalredaktionen",
        "goal": "Ge invånarna korrekt och snabb information, granska kommunens hantering",
        "color": "#22c55e",  # grön
        "secret_goal": "Bli först med en granskning av kommunens krisberedskap.",
    },
    {
        "name": "Okänd påverkansaktör",
        "goal": "Underminera förtroendet för kommunen och skapa oro och splittring",
        "color": "#ef4444",  # röd
        "secret_goal": "Få kommunen att stänga bron i minst ett drag.",
    },
]

# Förmågekorten för varje aktör. 'bonus' förbrukas, 'privileged' går att använda flera gånger.
# Spelledaren bedömer om kortets text passar handlingen.
SEED_CAPABILITIES = {
    "Västerö kommun": [
        {
            "name": "Krisledningsstab",
            "text": "En samordnande handling som berör flera aktörer",
            "kind": "bonus",
            "value": 2,
            "uses": 1,
        },
        {
            "name": "Kommunens kanaler",
            "text": "Officiell information till invånarna",
            "kind": "privileged",
            "value": 1,
            "uses": None,
        },
        {
            "name": "Frivilligorganisation",
            "text": "Handlingar som kräver många händer",
            "kind": "bonus",
            "value": 1,
            "uses": 1,
        },
    ],
    "Kraftbolaget": [
        {
            "name": "Nätägare",
            "text": "Handlingar som rör elnätet",
            "kind": "privileged",
            "value": 1,
            "uses": None,
        },
        {
            "name": "Reservaggregat",
            "text": "Återställa ström till en enskild anläggning",
            "kind": "bonus",
            "value": 2,
            "uses": 1,
        },
        {
            "name": "Beredskapsavtal",
            "text": "Ta in extra personal eller material",
            "kind": "bonus",
            "value": 1,
            "uses": 1,
        },
    ],
    "Lokalredaktionen": [
        {
            "name": "Reporter på plats",
            "text": "Granska något i samma zon som reportern",
            "kind": "privileged",
            "value": 1,
            "uses": None,
        },
        {
            "name": "Källnätverk",
            "text": "Få fram information som andra döljer",
            "kind": "bonus",
            "value": 1,
            "uses": 1,
        },
        {
            "name": "Förstasida",
            "text": "Nå hela ön med ett budskap",
            "kind": "bonus",
            "value": 2,
            "uses": 1,
        },
    ],
    "Okänd påverkansaktör": [
        {
            "name": "Falska konton",
            "text": "Sprida rykten i sociala medier",
            "kind": "privileged",
            "value": 1,
            "uses": None,
        },
        {
            "name": "Djupförfalskning",
            "text": "Ett trovärdigt falskt bild- eller ljudklipp",
            "kind": "bonus",
            "value": 2,
            "uses": 1,
        },
        {
            "name": "Lokal medlöpare",
            "text": "Handlingar som kräver någon på plats på ön",
            "kind": "bonus",
            "value": 1,
            "uses": 1,
        },
    ],
}

# Startmarkörer. x och y är procent av kartans storlek. Utan aktör är markören neutral.
# Med confirmed: False är markören dold för de andra tills spelledaren bekräftar den.
SEED_TOKENS = [
    {"actor": "Västerö kommun", "label": "Krisledning", "x": 47, "y": 49},
    {"actor": "Kraftbolaget", "label": "Reparationslag 1", "x": 15, "y": 54},
    {"actor": "Kraftbolaget", "label": "Reparationslag 2", "x": 43, "y": 80},
    {"actor": "Lokalredaktionen", "label": "Reporter", "x": 47, "y": 58},
    {
        "actor": "Okänd påverkansaktör",
        "label": "Falska konton",
        "x": 5,
        "y": 93,
        "confirmed": False,
    },
    {"actor": None, "label": "Strömavbrott", "x": 43, "y": 25},
    {"actor": None, "label": "Strömavbrott", "x": 43, "y": 87},
]

# Händelsekorten som spelledaren kan dra. De sex första är berättande: spelledaren väger in
# dem själv. De sex sista påverkar slagen i draget, för en aktör eller för alla.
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
    {
        "title": "Orkanbyar",
        "text": "Vinden ökar till orkanstyrka. Allt arbete försvåras.",
        "modifier": -1,
    },
    {
        "title": "Stormens öga",
        "text": "Vinden mojnar tillfälligt.",
        "modifier": 1,
    },
    {
        "title": "Förstärkning från fastlandet",
        "text": "Ett extra reparationslag hinner över bron.",
        "modifier": 1,
        "actor": "Kraftbolaget",
    },
    {
        "title": "Växeln överbelastad",
        "text": "Kommunens telefonväxel klarar inte trycket.",
        "modifier": -1,
        "actor": "Västerö kommun",
    },
    {
        "title": "Källa träder fram",
        "text": "En insider lämnar bevis till redaktionen.",
        "modifier": 1,
        "actor": "Lokalredaktionen",
    },
    {
        "title": "Läckt mejl",
        "text": "Ett internt mejl om reservkraften sprids.",
        "modifier": 1,
        "actor": "Okänd påverkansaktör",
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
    """Skapar de tabeller och kolumner som saknas. Sparade spel finns kvar."""
    with closing(get_connection()) as connection:
        connection.executescript(SCHEMA)
    with open_db() as connection:
        added = {table: add_missing_columns(connection, table) for table in MIGRATED_TABLES}
        if "revealed_turn" in added["scenarios"]:
            reveal_started_turns(connection)
        if "confirmed" in added["tokens"]:
            hide_start_tokens(connection)
        fill_modifier_parts(connection)
        migrate_abilities(connection)
        add_missing_start_facts(connection)
        add_missing_indicators(connection)
        add_missing_secret_goals(connection)
        fill_access_codes(connection)


def fetch_columns(connection: sqlite3.Connection, table: str) -> dict[str, sqlite3.Row]:
    """Tabellens kolumner, med namnet som nyckel."""
    return {row["name"]: row for row in connection.execute(f"PRAGMA table_info({table})")}


def reveal_started_turns(connection: sqlite3.Connection) -> None:
    """Har ett drag redan börjat avgöras i ett äldre spel räknas det som avslöjat."""
    connection.execute(
        """UPDATE scenarios SET revealed_turn = current_turn
           WHERE EXISTS (SELECT 1 FROM actions
                         WHERE scenario_id = scenarios.id AND turn = current_turn
                               AND roll IS NOT NULL)"""
    )


def hide_start_tokens(connection: sqlite3.Connection) -> None:
    """Döljer startmarkörerna i äldre spel som inte har börjat. I pågående spel syns de."""
    connection.executemany(
        """UPDATE tokens SET confirmed = 0
           WHERE label = :label AND actor_id IN (SELECT id FROM actors WHERE name = :actor)
                 AND scenario_id NOT IN (SELECT scenario_id FROM actions)""",
        [
            {"label": token["label"], "actor": token["actor"]}
            for token in SEED_TOKENS
            if not is_confirmed(token)
        ],
    )


def is_confirmed(seed_token: dict) -> bool:
    return seed_token.get("confirmed", True)


def add_missing_columns(connection: sqlite3.Connection, table: str) -> set[str]:
    """Jämför tabellen med SCHEMA, lägger till de kolumner som saknas och returnerar deras namn."""
    # En tom databas i minnet visar hur tabellen ska se ut, så att SCHEMA är enda facit.
    with closing(sqlite3.connect(":memory:")) as blank:
        blank.row_factory = sqlite3.Row
        blank.executescript(SCHEMA)
        expected = fetch_columns(blank, table)

    existing = fetch_columns(connection, table)
    added = set()
    for name, column in expected.items():
        if name in existing:
            continue
        definition = f"{name} {column['type']}"
        if column["notnull"]:
            definition += " NOT NULL"
        if column["dflt_value"] is not None:
            definition += f" DEFAULT {column['dflt_value']}"
        connection.execute(f"ALTER TABLE {table} ADD COLUMN {definition}")
        added.add(name)
    return added


def fill_modifier_parts(connection: sqlite3.Connection) -> None:
    """Räknar ut delarna för handlingar som avgjordes innan delarna sparades var för sig."""
    connection.execute(
        """UPDATE actions
           SET card_modifier = COALESCE(card_modifier, 0),
               ability_modifier = COALESCE(ability_modifier, 0),
               argument_modifier =
                   modifier - COALESCE(card_modifier, 0) - COALESCE(ability_modifier, 0)
           WHERE roll IS NOT NULL AND argument_modifier IS NULL"""
    )


def insert_capability(
    connection: sqlite3.Connection,
    actor: sqlite3.Row,
    name: str,
    text: str,
    kind: str,
    value: int,
    uses: int | None,
) -> int:
    """Ger aktören ett förmågekort och returnerar kortets id."""
    return connection.execute(
        """INSERT INTO capabilities (scenario_id, actor_id, name, text, kind, value, uses)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (actor["scenario_id"], actor["id"], name, text, kind, value, uses),
    ).lastrowid


def split_ability(ability: str) -> tuple[str, str]:
    """Gör en förmåga i fritext till namn och text: 'Krisstab: samlar ...' delas vid kolon."""
    name, _, text = (part.strip() for part in ability.partition(":"))
    if 0 < len(name) <= MAX_CAPABILITY_NAME:
        return name, text
    # För långt för ett namn: korta det, och behåll hela förmågan som text.
    short = textwrap.shorten(ability, MAX_CAPABILITY_NAME, placeholder="…")
    if short == "…":  # ett enda långt ord
        short = ability[: MAX_CAPABILITY_NAME - 1] + "…"
    return short, ability


def insert_ability_card(connection: sqlite3.Connection, actor: sqlite3.Row, ability: str) -> int:
    """En förmåga i fritext blir ett bonuskort: +1, en gång per spel."""
    name, text = split_ability(ability)
    return insert_capability(connection, actor, name, text, "bonus", value=1, uses=1)


def migrate_abilities(connection: sqlite3.Connection) -> None:
    """Gör om varje gammal förmåga till ett kort, om aktören inte redan har fått sina kort."""
    actors = connection.execute(
        """SELECT * FROM actors
           WHERE TRIM(ability) <> '' AND id NOT IN (SELECT actor_id FROM capabilities)"""
    ).fetchall()
    for actor in actors:
        capability_id = insert_ability_card(connection, actor, actor["ability"].strip())
        # Är förmågan redan använd ska kortet vara förbrukat.
        connection.execute(
            """INSERT INTO action_capabilities (action_id, capability_id, value)
               SELECT id, ?, 0 FROM actions WHERE actor_id = ? AND ability_modifier > 0""",
            (capability_id, actor["id"]),
        )


def insert_start_facts(connection: sqlite3.Connection, scenario_id: int) -> None:
    connection.executemany(
        "INSERT INTO facts (scenario_id, text, created_turn) VALUES (?, ?, 0)",
        [(scenario_id, text) for text in SEED_FACTS],
    )


def add_missing_start_facts(connection: sqlite3.Connection) -> None:
    """Ger ett exempelscenario från före lägesfakta sina startfakta."""
    # Bara exempelscenariot har markörer, så ett eget scenario med samma titel påverkas inte.
    scenarios = connection.execute(
        """SELECT id FROM scenarios
           WHERE title = ? AND id IN (SELECT scenario_id FROM tokens)
                 AND id NOT IN (SELECT scenario_id FROM facts WHERE created_turn = 0)""",
        (SEED_SCENARIO["title"],),
    ).fetchall()
    for scenario in scenarios:
        insert_start_facts(connection, scenario["id"])


def insert_indicator(
    connection: sqlite3.Connection,
    scenario_id: int,
    name: str,
    description: str,
    start_value: int,
    higher_is_better: bool,
) -> int:
    """Skapar en indikator som står på sitt startvärde och returnerar dess id."""
    return connection.execute(
        """INSERT INTO indicators
               (scenario_id, name, description, start_value, value, higher_is_better)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (scenario_id, name, description, start_value, start_value, higher_is_better),
    ).lastrowid


def add_missing_indicators(connection: sqlite3.Connection) -> None:
    """Ger ett exempelscenario från före indikatorerna sina tre indikatorer."""
    scenarios = connection.execute(
        """SELECT id FROM scenarios
           WHERE title = ? AND id IN (SELECT scenario_id FROM tokens)
                 AND id NOT IN (SELECT scenario_id FROM indicators)""",
        (SEED_SCENARIO["title"],),
    ).fetchall()
    for scenario in scenarios:
        for indicator in SEED_INDICATORS:
            insert_indicator(connection, scenario["id"], **indicator)


def add_missing_secret_goals(connection: sqlite3.Connection) -> None:
    """Ger aktörerna i ett äldre exempelscenario sina dolda mål."""
    connection.executemany(
        """UPDATE actors SET secret_goal = :secret_goal
           WHERE name = :name AND secret_goal = '' AND scenario_id IN (
               SELECT id FROM scenarios
               WHERE title = :title AND id IN (SELECT scenario_id FROM tokens))""",
        [
            {
                "name": actor["name"],
                "secret_goal": actor["secret_goal"],
                "title": SEED_SCENARIO["title"],
            }
            for actor in SEED_ACTORS
        ],
    )


def new_access_code() -> str:
    """En kod som inte går att gissa, med tecken som fungerar i en länk."""
    return secrets.token_urlsafe(12)


def fill_access_codes(connection: sqlite3.Connection) -> None:
    """Ger äldre aktörer en kod och ser till att två aktörer aldrig kan få samma."""
    for actor in connection.execute("SELECT id FROM actors WHERE access_code IS NULL").fetchall():
        connection.execute(
            "UPDATE actors SET access_code = ? WHERE id = ?", (new_access_code(), actor["id"])
        )
    # Indexet skapas här och inte i SCHEMA, för i en äldre databas finns inte kolumnen än då.
    connection.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS unique_access_code ON actors (access_code)"
    )


def mark_changed(connection: sqlite3.Connection, scenario_id: int) -> None:
    """Höjer scenariots revision, så att projektorvyn vet att den ska hämta på nytt."""
    connection.execute(
        "UPDATE scenarios SET revision = revision + 1 WHERE id = ?", (scenario_id,)
    )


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
            """INSERT INTO actors (scenario_id, name, goal, color, secret_goal, access_code)
               VALUES (:scenario_id, :name, :goal, :color, :secret_goal, :access_code)""",
            [
                {"scenario_id": scenario_id, "access_code": new_access_code(), **actor}
                for actor in SEED_ACTORS
            ],
        )
        actors = connection.execute(
            "SELECT * FROM actors WHERE scenario_id = ?", (scenario_id,)
        ).fetchall()
        actor_ids = {actor["name"]: actor["id"] for actor in actors}
        for actor in actors:
            for capability in SEED_CAPABILITIES[actor["name"]]:
                insert_capability(connection, actor, **capability)
        connection.executemany(
            """INSERT INTO tokens (scenario_id, actor_id, label, x, y, confirmed)
               VALUES (?, ?, ?, ?, ?, ?)""",
            [
                (
                    scenario_id,
                    actor_ids.get(token["actor"]),
                    token["label"],
                    token["x"],
                    token["y"],
                    is_confirmed(token),
                )
                for token in SEED_TOKENS
            ],
        )
        connection.executemany(
            """INSERT INTO cards (scenario_id, title, text, modifier, actor_id)
               VALUES (?, ?, ?, ?, ?)""",
            [
                (
                    scenario_id,
                    card["title"],
                    card["text"],
                    card.get("modifier", 0),
                    actor_ids.get(card.get("actor")),
                )
                for card in SEED_CARDS
            ],
        )
        insert_start_facts(connection, scenario_id)
        for indicator in SEED_INDICATORS:
            insert_indicator(connection, scenario_id, **indicator)


def reset_scenario(connection: sqlite3.Connection, scenario_id: int) -> None:
    """Börjar om från drag 1: tömmer handlingar, motargument, ingrepp, förflyttningar, insikter och
    slutsatser, lägger tillbaka alla kort och markörer. Förmågekorten blir oanvända igen, och bara
    startfakta finns kvar. Indikatorerna får tillbaka sina startvärden. De dolda målen döljs
    igen. Spelledarens anteckningar finns kvar, och revision börjar aldrig om."""
    # Allt som pekar på handlingarna måste tas bort före dem.
    connection.execute(
        """DELETE FROM action_capabilities
           WHERE action_id IN (SELECT id FROM actions WHERE scenario_id = ?)""",
        (scenario_id,),
    )
    connection.execute(
        """DELETE FROM player_counters
           WHERE action_id IN (SELECT id FROM actions WHERE scenario_id = ?)""",
        (scenario_id,),
    )
    connection.execute("DELETE FROM gm_interventions WHERE scenario_id = ?", (scenario_id,))
    connection.execute("DELETE FROM moves WHERE scenario_id = ?", (scenario_id,))
    connection.execute("DELETE FROM insights WHERE scenario_id = ?", (scenario_id,))
    connection.execute(
        """DELETE FROM indicator_changes
           WHERE indicator_id IN (SELECT id FROM indicators WHERE scenario_id = ?)""",
        (scenario_id,),
    )
    connection.execute(
        "UPDATE indicators SET value = start_value WHERE scenario_id = ?", (scenario_id,)
    )
    connection.execute(
        "DELETE FROM facts WHERE scenario_id = ? AND created_turn > 0", (scenario_id,)
    )
    connection.execute(
        """UPDATE facts SET revoked_turn = NULL, revoked_by_action_id = NULL
           WHERE scenario_id = ?""",
        (scenario_id,),
    )
    connection.execute("DELETE FROM actions WHERE scenario_id = ?", (scenario_id,))
    connection.execute("UPDATE cards SET drawn_turn = NULL WHERE scenario_id = ?", (scenario_id,))
    connection.execute(
        """UPDATE scenarios SET current_turn = 1, conclusions = '', goals_revealed = 0,
                                revealed_turn = 0
           WHERE id = ?""",
        (scenario_id,),
    )
    connection.execute("UPDATE actors SET goal_result = NULL WHERE scenario_id = ?", (scenario_id,))
    # Bara exempelscenariot har markörer. De skapades i samma ordning som SEED_TOKENS.
    tokens = connection.execute(
        "SELECT id FROM tokens WHERE scenario_id = ? ORDER BY id", (scenario_id,)
    ).fetchall()
    connection.executemany(
        "UPDATE tokens SET x = ?, y = ?, confirmed = ? WHERE id = ?",
        [
            (seed["x"], seed["y"], is_confirmed(seed), token["id"])
            for seed, token in zip(SEED_TOKENS, tokens)
        ],
    )

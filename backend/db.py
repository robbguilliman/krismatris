"""Databasanslutning, tabeller, migrering och nollställning (SQLite)."""

import json
import os
import secrets
import sqlite3
import textwrap
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path

from zones import Zone, place_zones

# Ligger i backend/ som standard, eller i KRISMATRIS_DATA_DIR (t.ex. Docker-volym /data).
DATA_DIR = (
    Path(os.environ["KRISMATRIS_DATA_DIR"])
    if os.environ.get("KRISMATRIS_DATA_DIR")
    else Path(__file__).parent
)
DB_PATH = DATA_DIR / "wargame.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS scenarios (
    id           INTEGER PRIMARY KEY,
    title        TEXT NOT NULL,
    background   TEXT NOT NULL DEFAULT '',
    question     TEXT NOT NULL DEFAULT '',
    current_turn INTEGER NOT NULL DEFAULT 1,
    status       TEXT NOT NULL DEFAULT 'active',  -- 'finished' = omgången är avslutad
    conclusions  TEXT NOT NULL DEFAULT '',
    gm_notes     TEXT NOT NULL DEFAULT '',  -- äldre anteckningar, flyttas till tabellen gm_notes vid start
    goals_revealed INTEGER NOT NULL DEFAULT 0,  -- 1 = de dolda målen är avslöjade
    revealed_turn INTEGER NOT NULL DEFAULT 0,  -- senaste draget med avslöjade handlingar
    revision     INTEGER NOT NULL DEFAULT 0,  -- ökar vid varje ändring (se mark_changed)
    map_template TEXT NOT NULL DEFAULT 'island',  -- se MAP_TEMPLATES i zones.py
    map_image_id TEXT,  -- agy: uppladdad egen kartbild i map_images, NULL = inbyggd karta
    map_overlay  TEXT NOT NULL DEFAULT 'none',  -- agy: 'none', 'blank' (rutnät) eller 'hex' (hexagonnät)
    mode         TEXT NOT NULL DEFAULT 'full',  -- 'grund' eller 'full', se features.py
    start_mode   TEXT NOT NULL DEFAULT 'full',  -- läget som omgången startades i
    ai_background TEXT NOT NULL DEFAULT '',  -- underlag till AI:n, bara för spelledaren
    ai_criteria  TEXT NOT NULL DEFAULT '',  -- vad som gör ett argument starkt i scenariot
    ai_model     TEXT NOT NULL DEFAULT 'sonnet',  -- se MODELS i ai_cost.py. 'none' = ingen AI
    ai_summary   TEXT NOT NULL DEFAULT '',  -- äldre AI-förslag på lärdomar (Lessons), skrivs inte längre
    method_note  TEXT NOT NULL DEFAULT '',  -- texten på metodbilden. Tom = standardtexten i deck.py
    time_scale   TEXT NOT NULL DEFAULT '',  -- agy: valfri grundtidsram (t.ex. hur långt ett drag är)
    turn_labels  TEXT NOT NULL DEFAULT '{}',  -- agy: JSON {"1": "Dag 1, 18–22", ...}
    timer_ends_at TEXT,  -- agy: UTC ISO-tidpunkt när en mjuk beslutstimer når 00:00
    timer_paused_left INTEGER,  -- agy: återstående sekunder när timern är pausad
    scribe_code  TEXT,  -- agy: hemlig kod i sekreterarens länk för just den här omgången
    template_key TEXT,  -- mallen som omgången startades från. NULL = skapad utan mall
    run_number   INTEGER  -- omgångens nummer för mallen
);

-- Mallar: orörda scenariopaket. En omgång är en egen kopia i scenarios och tabellerna under den.
-- built_in 1 = kommer från en fil i backend/scenarios och skrivs över vid start (templates.py).
CREATE TABLE IF NOT EXISTS scenario_templates (
    key          TEXT PRIMARY KEY,
    title        TEXT NOT NULL,
    package      TEXT NOT NULL,  -- JSON, innehåller dolda mål
    built_in     INTEGER NOT NULL DEFAULT 0,
    intro        INTEGER NOT NULL DEFAULT 0,  -- 1 = passar första gången
    created_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP  -- UTC
);

-- agy: Uppladdade egna kartbilder (PNG, JPG eller WebP, aldrig SVG). Delas av mallar och omgångar.
CREATE TABLE IF NOT EXISTS map_images (
    id         TEXT PRIMARY KEY,
    mime_type  TEXT NOT NULL,
    data       BLOB NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP  -- UTC
);

-- agy: Taktiska ritningar på kartan (pilar, linjer, områden, kryss). Hör till omgången, inte mallen.
CREATE TABLE IF NOT EXISTS map_annotations (
    id           INTEGER PRIMARY KEY,
    scenario_id  INTEGER NOT NULL REFERENCES scenarios(id),
    kind         TEXT NOT NULL,  -- 'arrow', 'line', 'circle', 'cross'
    x1           REAL NOT NULL,  -- procent 0..100
    y1           REAL NOT NULL,
    x2           REAL NOT NULL,  -- procent 0..100
    y2           REAL NOT NULL,
    color        TEXT NOT NULL,
    label        TEXT NOT NULL DEFAULT '',
    created_turn INTEGER NOT NULL DEFAULT 1
);

-- improvised_turn är draget då något lades till mitt i spelet, NULL = startläget. Kolumnen finns i
-- actors, tokens, cards och capabilities. Det som har ett värde där hör bara till omgången:
-- nollställningen tar bort det, och exporten hoppar över det.
CREATE TABLE IF NOT EXISTS actors (
    id          INTEGER PRIMARY KEY,
    scenario_id INTEGER NOT NULL REFERENCES scenarios(id),
    name        TEXT NOT NULL,
    goal        TEXT NOT NULL DEFAULT '',
    color       TEXT NOT NULL,
    ability     TEXT NOT NULL DEFAULT '',  -- används inte längre (se capabilities)
    access_code TEXT,  -- hemlig kod i spelarens länk (se fill_access_codes)
    view_code TEXT,  -- agy: hemlig läskod för övriga lagmedlemmar (bara läsning)
    gm_controlled INTEGER NOT NULL DEFAULT 0,  -- 1 = spelas av spelledaren, utan åtkomstkod
    improvised_turn INTEGER,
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
    coordinated_with_actor_id INTEGER REFERENCES actors(id),  -- agy: vald samordningspartner i draget
    coordination_modifier INTEGER NOT NULL DEFAULT 0,  -- agy: +1 vid godkänd ömsesidig samordning
    modifier          INTEGER,
    argument_modifier INTEGER,
    card_modifier     INTEGER,
    ability_modifier  INTEGER,
    roll              INTEGER,
    success           INTEGER,
    gm_modifier       INTEGER NOT NULL DEFAULT 0,  -- spelledarens justering, en del av summan
    forced_outcome    TEXT,  -- 'success' eller 'failure' om spelledaren avgjorde utan tärning
    lapsed            INTEGER NOT NULL DEFAULT 0,  -- 1 = utgick, draget slutade utan avgörande
    own_dice          INTEGER NOT NULL DEFAULT 0,  -- 1 = gruppen slog egna tärningar
    assessment        TEXT,  -- låst bedömning som JSON (Assessment), när siffran visas före slaget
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
    confirmed   INTEGER NOT NULL DEFAULT 1,  -- 0 = syns bara för spelledaren och ägaren
    start_x     REAL,  -- startläget, dit nollställningen flyttar tillbaka markören
    start_y     REAL,
    start_confirmed INTEGER,
    improvised_turn INTEGER
);

-- Scenariots zoner på kartan, i procent. Inga rader = scenariot saknar karta.
-- slot är platsen på kartmallen. left och right är ord i SQL och skrivs därför inom citattecken.
CREATE TABLE IF NOT EXISTS zones (
    id          INTEGER PRIMARY KEY,
    scenario_id INTEGER NOT NULL REFERENCES scenarios(id),
    slot        TEXT NOT NULL,
    name        TEXT NOT NULL,
    supports    TEXT NOT NULL DEFAULT '',
    "left"      REAL NOT NULL,
    "right"     REAL NOT NULL,
    top         REAL NOT NULL,
    bottom      REAL NOT NULL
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
    drawn_turn  INTEGER,
    improvised_turn INTEGER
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
    in_hand     INTEGER NOT NULL DEFAULT 1,  -- 1 = aktören har kortet
    improvised_turn INTEGER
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
-- kind 'händelse' är en spelledarhändelse, och då är description texten som alla får läsa.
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

-- Spelledarens egna anteckningar, en rad per anteckning. turn NULL = skriven före en nollställning,
-- eller i en äldre version av appen.
CREATE TABLE IF NOT EXISTS gm_notes (
    id          INTEGER PRIMARY KEY,
    scenario_id INTEGER NOT NULL REFERENCES scenarios(id),
    turn        INTEGER,
    text        TEXT NOT NULL,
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

-- Ett anrop till AI:n per rad. Finns kvar när omgången tas bort, för pengarna är förbrukade.
CREATE TABLE IF NOT EXISTS ai_usage (
    id                 INTEGER PRIMARY KEY,
    scenario_id        INTEGER REFERENCES scenarios(id),  -- NULL = ett nytt scenario, eller borttagen omgång
    kind               TEXT NOT NULL,  -- se AiKind i ai_cost.py
    model              TEXT NOT NULL,
    input_tokens       INTEGER NOT NULL,  -- det som inte gick genom cachen
    cache_write_tokens INTEGER NOT NULL,
    cache_read_tokens  INTEGER NOT NULL,
    output_tokens      INTEGER NOT NULL,
    cost               REAL NOT NULL,  -- dollar
    created_at         TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP  -- UTC
);

-- Spelarnas svar efter spelet.
CREATE TABLE IF NOT EXISTS reflections (
    id          INTEGER PRIMARY KEY,
    scenario_id INTEGER NOT NULL REFERENCES scenarios(id),
    actor_id    INTEGER NOT NULL UNIQUE REFERENCES actors(id),  -- högst ett svar per aktör
    intent      TEXT NOT NULL,  -- vad ville vi uppnå
    beliefs     TEXT NOT NULL,  -- JSON: [{"actor_id": 2, "text": "..."}], vad vi trodde om de andra
    surprise    TEXT NOT NULL,  -- vad som överraskade oss
    excluded    INTEGER NOT NULL DEFAULT 0,  -- 1 = spelledaren visar inte svaret i presentationen
    updated_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP  -- UTC
);

-- Åtgärdslistan. lesson är lärdomens text när åtgärden skapades.
CREATE TABLE IF NOT EXISTS action_items (
    id          INTEGER PRIMARY KEY,
    scenario_id INTEGER NOT NULL REFERENCES scenarios(id),
    text        TEXT NOT NULL,
    owner_role  TEXT NOT NULL,  -- en roll eller funktion, aldrig ett namn
    priority    TEXT NOT NULL CHECK (priority IN ('hög', 'medel', 'låg')),
    insight_id  INTEGER REFERENCES insights(id) ON DELETE SET NULL,
    lesson      TEXT NOT NULL DEFAULT '',
    from_ai     INTEGER NOT NULL DEFAULT 0,  -- 1 = lärdomen kommer från AI-analysen
    turns       TEXT NOT NULL,  -- JSON-lista med dragen som åtgärden bygger på
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP  -- UTC
);

-- AI-analysen efter spelet, en rad per del. Den är aldrig en del av speldatan eller rapporten.
CREATE TABLE IF NOT EXISTS ai_analyses (
    id          INTEGER PRIMARY KEY,
    scenario_id INTEGER NOT NULL REFERENCES scenarios(id),
    part        TEXT NOT NULL CHECK (part IN ('aktör', 'lärdomar', 'analysfrågan')),
    actor_id    INTEGER REFERENCES actors(id),  -- NULL = gäller hela spelet
    text        TEXT NOT NULL,  -- rubriker, och en punkt per rad som börjar med "- "
    turns       TEXT NOT NULL,  -- JSON-lista med dragen som texten hänvisar till
    status      TEXT NOT NULL DEFAULT 'utkast' CHECK (status IN ('utkast', 'godkänd', 'struken')),
    edited      INTEGER NOT NULL DEFAULT 0,  -- 1 = redigerad av spelledaren
    removed     INTEGER NOT NULL DEFAULT 0,  -- påståenden som togs bort i kontrollen
    model       TEXT NOT NULL,  -- modellens namn, visas på bilderna
    cost        REAL NOT NULL,  -- kronor för hela analysen, samma på alla rader
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP  -- UTC
);

-- AI:ns förslag bredvid det som spelledaren kom fram till. Mätdata, inte en del av spelet.
CREATE TABLE IF NOT EXISTS advisor_judgments (
    id             INTEGER PRIMARY KEY,
    scenario_id    INTEGER NOT NULL REFERENCES scenarios(id),
    template_key   TEXT,
    mode           TEXT NOT NULL,
    action_id      INTEGER REFERENCES actions(id),  -- NULL = omgången är nollställd sedan dess
    turn           INTEGER NOT NULL,
    action         TEXT NOT NULL,  -- handlingens text när AI:n tillfrågades
    model          TEXT NOT NULL,
    assessment     TEXT NOT NULL,  -- JSON: argumenten med AI:ns motiveringar
    strong_pro     INTEGER NOT NULL,
    strong_counter INTEGER NOT NULL,
    final_pro      INTEGER,  -- spelledarens antal. NULL = inte avgjord än
    final_counter  INTEGER,
    forced         INTEGER NOT NULL DEFAULT 0,  -- 1 = avgjordes utan tärning
    reason         TEXT NOT NULL DEFAULT '',  -- varför spelledaren ändrade, valfritt
    created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP  -- UTC
);
"""

# Tabeller som har fått nya kolumner efter hand. init_db kompletterar äldre databaser.
MIGRATED_TABLES = (
    "scenarios",
    "actors",
    "actions",
    "tokens",
    "cards",
    "capabilities",
    "action_capabilities",
)

MAX_CAPABILITY_NAME = 30  # tecken

# Exempelscenariot, i samma format som en exporterad fil (se packages.py).
EXAMPLE_PATH = Path(__file__).parent / "scenarios" / "vastero.json"


def read_example() -> dict:
    """Exempelscenariot Västerö som det står i filen."""
    return json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))


INDEXES = """
CREATE INDEX IF NOT EXISTS idx_actors_scenario ON actors(scenario_id);
CREATE INDEX IF NOT EXISTS idx_actions_scenario_turn ON actions(scenario_id, turn);
CREATE INDEX IF NOT EXISTS idx_actions_actor ON actions(actor_id);
CREATE INDEX IF NOT EXISTS idx_tokens_scenario ON tokens(scenario_id);
CREATE INDEX IF NOT EXISTS idx_zones_scenario ON zones(scenario_id);
CREATE INDEX IF NOT EXISTS idx_cards_scenario ON cards(scenario_id);
CREATE INDEX IF NOT EXISTS idx_capabilities_scenario ON capabilities(scenario_id);
CREATE INDEX IF NOT EXISTS idx_action_capabilities_action ON action_capabilities(action_id);
CREATE INDEX IF NOT EXISTS idx_player_counters_action ON player_counters(action_id);
CREATE INDEX IF NOT EXISTS idx_facts_scenario ON facts(scenario_id);
CREATE INDEX IF NOT EXISTS idx_indicators_scenario ON indicators(scenario_id);
CREATE INDEX IF NOT EXISTS idx_indicator_changes_indicator ON indicator_changes(indicator_id);
CREATE INDEX IF NOT EXISTS idx_insights_scenario ON insights(scenario_id);
CREATE INDEX IF NOT EXISTS idx_gm_notes_scenario ON gm_notes(scenario_id);
CREATE INDEX IF NOT EXISTS idx_gm_interventions_scenario ON gm_interventions(scenario_id);
CREATE INDEX IF NOT EXISTS idx_moves_scenario ON moves(scenario_id);
CREATE INDEX IF NOT EXISTS idx_map_annotations_scenario ON map_annotations(scenario_id);
"""


def get_connection() -> sqlite3.Connection:
    """Öppnar databasen. Den som anropar ansvarar för att stänga anslutningen."""
    connection = sqlite3.connect(DB_PATH, timeout=10.0)
    connection.row_factory = sqlite3.Row  # gör att kolumner nås med namn: row["title"]
    connection.execute("PRAGMA busy_timeout = 10000")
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
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(get_connection()) as connection:
        connection.execute("PRAGMA journal_mode = WAL")
        connection.executescript(SCHEMA)
        connection.executescript(INDEXES)
    with open_db() as connection:
        added = {table: add_missing_columns(connection, table) for table in MIGRATED_TABLES}
        if "revealed_turn" in added["scenarios"]:
            reveal_started_turns(connection)
        if "confirmed" in added["tokens"]:
            hide_start_tokens(connection)
        fill_modifier_parts(connection)
        migrate_abilities(connection)
        move_old_notes(connection)
        # Spel från tiden före scenariopaketen: bara exempelscenariot hade markörer. Nyare
        # scenarier kompletteras aldrig, för där är det som saknas borttaget med flit.
        if "map_template" in added["scenarios"]:
            add_missing_start_facts(connection)
            add_missing_indicators(connection)
            add_missing_secret_goals(connection)
            add_missing_zones(connection)
            fill_token_starts(connection)
        if "template_key" in added["scenarios"]:
            number_older_runs(connection)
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
            for token in read_example()["tokens"]
            if not token["confirmed"]
        ],
    )


def number_older_runs(connection: sqlite3.Connection) -> None:
    """Exempelscenarier från före mallarna blir omgångar av mallen, i den ordning de skapades."""
    rows = connection.execute(
        """SELECT id FROM scenarios
           WHERE title = ? AND id IN (SELECT scenario_id FROM tokens) ORDER BY id""",
        (read_example()["title"],),
    ).fetchall()
    connection.executemany(
        "UPDATE scenarios SET template_key = ?, run_number = ? WHERE id = ?",
        [(EXAMPLE_PATH.stem, number, row["id"]) for number, row in enumerate(rows, start=1)],
    )


def insert_zones(connection: sqlite3.Connection, scenario_id: int, zones: list[Zone]) -> None:
    connection.executemany(
        """INSERT INTO zones
               (scenario_id, slot, name, supports, "left", "right", top, bottom)
           VALUES (:scenario_id, :slot, :name, :supports, :left, :right, :top, :bottom)""",
        [{"scenario_id": scenario_id, **zone.model_dump()} for zone in zones],
    )


def insert_token(
    connection: sqlite3.Connection,
    scenario_id: int,
    actor_id: int | None,
    label: str,
    x: float,
    y: float,
    confirmed: bool = True,
    improvised_turn: int | None = None,
) -> int:
    """Ställer ut en markör och returnerar dess id. Startläget sparas, så att nollställningen
    hittar tillbaka."""
    return connection.execute(
        """INSERT INTO tokens (scenario_id, actor_id, label, x, y, confirmed,
                               start_x, start_y, start_confirmed, improvised_turn)
           VALUES (:scenario_id, :actor_id, :label, :x, :y, :confirmed, :x, :y, :confirmed,
                   :improvised_turn)""",
        {
            "scenario_id": scenario_id,
            "actor_id": actor_id,
            "label": label,
            "x": x,
            "y": y,
            "confirmed": confirmed,
            "improvised_turn": improvised_turn,
        },
    ).lastrowid


def add_missing_zones(connection: sqlite3.Connection) -> None:
    """Ger äldre scenarier med markörer Västerös zoner, som tidigare gällde alla kartor."""
    example = read_example()
    zones = place_zones(example["map_template"], example["zones"])
    for scenario in connection.execute(
        """SELECT DISTINCT scenario_id AS id FROM tokens
           WHERE scenario_id NOT IN (SELECT scenario_id FROM zones)"""
    ).fetchall():
        insert_zones(connection, scenario["id"], zones)


def fill_token_starts(connection: sqlite3.Connection) -> None:
    """Ger äldre markörer ett startläge. De skapades i samma ordning som i exempelscenariot."""
    starts = read_example()["tokens"]
    for scenario in connection.execute("SELECT DISTINCT scenario_id AS id FROM tokens").fetchall():
        tokens = connection.execute(
            "SELECT id FROM tokens WHERE scenario_id = ? ORDER BY id", (scenario["id"],)
        ).fetchall()
        connection.executemany(
            "UPDATE tokens SET start_x = ?, start_y = ?, start_confirmed = ? WHERE id = ?",
            [
                (start["x"], start["y"], start["confirmed"], token["id"])
                for start, token in zip(starts, tokens)
            ],
        )
    # Reserv för en markör som inte finns i exempelscenariot: dess nuvarande läge.
    connection.execute(
        """UPDATE tokens SET start_x = x, start_y = y, start_confirmed = confirmed
           WHERE start_x IS NULL"""
    )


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
    actor: sqlite3.Row | dict,
    name: str,
    text: str,
    kind: str,
    value: int,
    uses: int | None,
    improvised_turn: int | None = None,
) -> int:
    """Ger aktören ett förmågekort och returnerar kortets id."""
    return connection.execute(
        """INSERT INTO capabilities
               (scenario_id, actor_id, name, text, kind, value, uses, improvised_turn)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (actor["scenario_id"], actor["id"], name, text, kind, value, uses, improvised_turn),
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
    return insert_capability(
        connection,
        actor,
        name,
        text,
        "bonus",
        value=1,
        uses=1,
        improvised_turn=actor["improvised_turn"],
    )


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


def move_old_notes(connection: sqlite3.Connection) -> None:
    """Gör det gamla anteckningsfältet till en egen anteckning, och tömmer fältet."""
    connection.execute(
        """INSERT INTO gm_notes (scenario_id, text)
           SELECT id, TRIM(gm_notes) FROM scenarios WHERE TRIM(gm_notes) <> ''"""
    )
    connection.execute("UPDATE scenarios SET gm_notes = '' WHERE gm_notes <> ''")


def insert_start_facts(
    connection: sqlite3.Connection, scenario_id: int, texts: list[str]
) -> None:
    connection.executemany(
        "INSERT INTO facts (scenario_id, text, created_turn) VALUES (?, ?, 0)",
        [(scenario_id, text) for text in texts],
    )


def add_missing_start_facts(connection: sqlite3.Connection) -> None:
    """Ger ett exempelscenario från före lägesfakta sina startfakta."""
    # Bara exempelscenariot hade markörer, så ett eget scenario med samma titel påverkas inte.
    example = read_example()
    scenarios = connection.execute(
        """SELECT id FROM scenarios
           WHERE title = ? AND id IN (SELECT scenario_id FROM tokens)
                 AND id NOT IN (SELECT scenario_id FROM facts WHERE created_turn = 0)""",
        (example["title"],),
    ).fetchall()
    for scenario in scenarios:
        insert_start_facts(connection, scenario["id"], example["start_facts"])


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
    example = read_example()
    scenarios = connection.execute(
        """SELECT id FROM scenarios
           WHERE title = ? AND id IN (SELECT scenario_id FROM tokens)
                 AND id NOT IN (SELECT scenario_id FROM indicators)""",
        (example["title"],),
    ).fetchall()
    for scenario in scenarios:
        for indicator in example["indicators"]:
            insert_indicator(
                connection,
                scenario["id"],
                indicator["name"],
                indicator["description"],
                indicator["start_value"],
                indicator["higher_is_better"],
            )


def add_missing_secret_goals(connection: sqlite3.Connection) -> None:
    """Ger aktörerna i ett äldre exempelscenario sina dolda mål."""
    example = read_example()
    connection.executemany(
        """UPDATE actors SET secret_goal = :secret_goal
           WHERE name = :name AND secret_goal = '' AND scenario_id IN (
               SELECT id FROM scenarios
               WHERE title = :title AND id IN (SELECT scenario_id FROM tokens))""",
        [
            {
                "name": actor["name"],
                "secret_goal": actor["secret_goal"],
                "title": example["title"],
            }
            for actor in example["actors"]
        ],
    )


def new_access_code() -> str:
    """En kod som inte går att gissa, med tecken som fungerar i en länk."""
    return secrets.token_urlsafe(12)


def fill_access_codes(connection: sqlite3.Connection) -> None:
    """Ger äldre aktörer och omgångar en kod och ser till att två koder aldrig kan krocka.
    En aktör som spelledaren styr ska aldrig ha någon kod."""
    for actor in connection.execute(
        "SELECT id FROM actors WHERE access_code IS NULL AND gm_controlled = 0"
    ).fetchall():
        connection.execute(
            "UPDATE actors SET access_code = ? WHERE id = ?", (new_access_code(), actor["id"])
        )
    for actor in connection.execute(
        "SELECT id FROM actors WHERE view_code IS NULL AND gm_controlled = 0"
    ).fetchall():
        connection.execute(
            "UPDATE actors SET view_code = ? WHERE id = ?", (new_access_code(), actor["id"])
        )
    for scenario in connection.execute(
        "SELECT id FROM scenarios WHERE scribe_code IS NULL"
    ).fetchall():
        connection.execute(
            "UPDATE scenarios SET scribe_code = ? WHERE id = ?",
            (new_access_code(), scenario["id"]),
        )
    # Indexen skapas här och inte i SCHEMA, för i en äldre databas finns inte kolumnen än då.
    connection.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS unique_access_code ON actors (access_code)"
    )
    connection.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS unique_view_code ON actors (view_code)"
    )
    connection.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS unique_scribe_code ON scenarios (scribe_code)"
    )


def mark_changed(connection: sqlite3.Connection, scenario_id: int) -> None:
    """Höjer scenariots revision, så att projektorvyn vet att den ska hämta på nytt."""
    connection.execute(
        "UPDATE scenarios SET revision = revision + 1 WHERE id = ?", (scenario_id,)
    )


def reset_scenario(connection: sqlite3.Connection, scenario_id: int) -> None:
    """Börjar om från drag 1: tömmer handlingar, motargument, ingrepp, förflyttningar, insikter och
    slutsatser med AI:ns lärdomar, lägger tillbaka alla kort och markörer. Förmågekorten blir oanvända igen, och bara
    startfakta finns kvar. Indikatorerna får tillbaka sina startvärden. De dolda målen döljs
    igen. Det som improviserades tas bort, och omgången går tillbaka till läget den startades i. Spelledarens anteckningar finns kvar, och revision
    börjar aldrig om."""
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
    connection.execute("DELETE FROM map_annotations WHERE scenario_id = ?", (scenario_id,))
    connection.execute("DELETE FROM reflections WHERE scenario_id = ?", (scenario_id,))
    connection.execute("DELETE FROM action_items WHERE scenario_id = ?", (scenario_id,))
    connection.execute("DELETE FROM insights WHERE scenario_id = ?", (scenario_id,))
    # Anteckningarna behålls, men dragen de skrevs i finns inte längre.
    connection.execute("UPDATE gm_notes SET turn = NULL WHERE scenario_id = ?", (scenario_id,))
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
    connection.execute("DELETE FROM ai_analyses WHERE scenario_id = ?", (scenario_id,))
    # AI:ns bedömningar är mätdata och finns kvar. De som aldrig avgjordes säger inget.
    connection.execute(
        "DELETE FROM advisor_judgments WHERE scenario_id = ? AND final_pro IS NULL", (scenario_id,)
    )
    connection.execute(
        "UPDATE advisor_judgments SET action_id = NULL WHERE scenario_id = ?", (scenario_id,)
    )
    connection.execute("DELETE FROM actions WHERE scenario_id = ?", (scenario_id,))
    delete_improvised(connection, scenario_id)
    connection.execute("UPDATE cards SET drawn_turn = NULL WHERE scenario_id = ?", (scenario_id,))
    connection.execute(
        """UPDATE scenarios SET current_turn = 1, conclusions = '', ai_summary = '',
                                goals_revealed = 0,
                                revealed_turn = 0, status = 'active', mode = start_mode,
                                turn_labels = '{}', timer_ends_at = NULL, timer_paused_left = NULL
           WHERE id = ?""",
        (scenario_id,),
    )
    connection.execute("UPDATE actors SET goal_result = NULL WHERE scenario_id = ?", (scenario_id,))
    connection.execute(
        """UPDATE tokens SET x = start_x, y = start_y, confirmed = start_confirmed
           WHERE scenario_id = ?""",
        (scenario_id,),
    )


def delete_improvised(connection: sqlite3.Connection, scenario_id: int) -> None:
    """Tar bort det som lades till mitt i spelet. Handlingarna måste redan vara borttagna."""
    # Det som pekar på en aktör måste tas bort före aktörerna.
    for table in ("cards", "tokens", "capabilities", "actors"):
        connection.execute(
            f"DELETE FROM {table} WHERE scenario_id = ? AND improvised_turn IS NOT NULL",
            (scenario_id,),
        )


def delete_scenario(connection: sqlite3.Connection, scenario_id: int) -> None:
    """Tar bort scenariot och allt som hör till det. Mallen påverkas inte."""
    reset_scenario(connection, scenario_id)  # tömmer allt som pekar på handlingarna
    connection.execute("DELETE FROM advisor_judgments WHERE scenario_id = ?", (scenario_id,))
    # Kostnaden finns kvar, så att månadstaket stämmer.
    connection.execute(
        "UPDATE ai_usage SET scenario_id = NULL WHERE scenario_id = ?", (scenario_id,)
    )
    # Ordningen spelar roll: det som pekar på en aktör måste tas bort före aktörerna.
    tables = ("gm_notes", "facts", "indicators", "cards", "tokens", "zones", "capabilities", "actors")
    for table in tables:
        connection.execute(f"DELETE FROM {table} WHERE scenario_id = ?", (scenario_id,))
    connection.execute("DELETE FROM scenarios WHERE id = ?", (scenario_id,))
    cleanup_unused_map_images(connection)


def cleanup_unused_map_images(connection: sqlite3.Connection) -> None:
    """agy: Tar bort uppladdade kartbilder som varken används av någon omgång eller någon mall."""
    used = {
        row["map_image_id"]
        for row in connection.execute(
            "SELECT DISTINCT map_image_id FROM scenarios WHERE map_image_id IS NOT NULL"
        )
    }
    for row in connection.execute("SELECT package FROM scenario_templates"):
        try:
            image_id = json.loads(row["package"]).get("map_image_id")
            if image_id:
                used.add(image_id)
        except json.JSONDecodeError:
            continue
    for row in connection.execute("SELECT id FROM map_images").fetchall():
        if row["id"] not in used:
            connection.execute("DELETE FROM map_images WHERE id = ?", (row["id"],))

"""Krigsspelsledaren – API:ets startpunkt."""

import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, StringConstraints

from db import init_db, open_db

MAX_ACTORS = 4

# Text som måste fyllas i. Mellanslag i början och slutet tas bort.
RequiredText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
# Färg som #rrggbb, samma format som webbläsarens färgväljare ger.
HexColor = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Det före yield körs när servern startar."""
    init_db()
    yield


app = FastAPI(title="Krigsspelsledaren", lifespan=lifespan)

# Reserv om Vite-proxyn inte används: låt frontend anropa backend direkt.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Modeller: vad API:et tar emot och skickar tillbaka ---


class HealthResponse(BaseModel):
    status: str


class ScenarioCreate(BaseModel):
    title: RequiredText
    background: str = ""
    question: str = ""


class Scenario(BaseModel):
    id: int
    title: str
    background: str
    question: str
    current_turn: int
    status: str
    conclusions: str


class ActorCreate(BaseModel):
    name: RequiredText
    goal: str = ""
    color: HexColor


class Actor(BaseModel):
    id: int
    scenario_id: int
    name: str
    goal: str
    color: str


class Action(BaseModel):
    id: int
    scenario_id: int
    actor_id: int
    turn: int
    description: str
    desired_result: str
    pro_arguments: str
    counter_arguments: str
    # None tills handlingen är avgjord.
    modifier: int | None
    roll: int | None
    success: bool | None
    narrative: str


class ScenarioDetail(Scenario):
    """Ett scenario med allt som spelvyn behöver."""

    actors: list[Actor]
    actions: list[Action]


# --- Hjälpfunktioner ---


def fetch_scenario(connection: sqlite3.Connection, scenario_id: int) -> sqlite3.Row:
    """Hämtar ett scenario, eller svarar 404 om det inte finns."""
    row = connection.execute(
        "SELECT * FROM scenarios WHERE id = ?", (scenario_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Scenariot finns inte")
    return row


def fetch_actors(connection: sqlite3.Connection, scenario_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM actors WHERE scenario_id = ? ORDER BY id", (scenario_id,)
    ).fetchall()


def fetch_actions(connection: sqlite3.Connection, scenario_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM actions WHERE scenario_id = ? ORDER BY turn, id", (scenario_id,)
    ).fetchall()


# --- Endpoints ---


@app.get("/api/health")
def get_health() -> HealthResponse:
    """Visar att backend är igång."""
    return HealthResponse(status="ok")


@app.get("/api/scenarios")
def list_scenarios() -> list[Scenario]:
    with open_db() as connection:
        rows = connection.execute("SELECT * FROM scenarios ORDER BY id").fetchall()
        return [Scenario(**row) for row in rows]


@app.post("/api/scenarios", status_code=201)
def create_scenario(scenario: ScenarioCreate) -> Scenario:
    with open_db() as connection:
        cursor = connection.execute(
            "INSERT INTO scenarios (title, background, question) VALUES (?, ?, ?)",
            (scenario.title, scenario.background, scenario.question),
        )
        return Scenario(**fetch_scenario(connection, cursor.lastrowid))


@app.get("/api/scenarios/{scenario_id}")
def get_scenario(scenario_id: int) -> ScenarioDetail:
    with open_db() as connection:
        return ScenarioDetail(
            **fetch_scenario(connection, scenario_id),
            actors=[Actor(**row) for row in fetch_actors(connection, scenario_id)],
            actions=[Action(**row) for row in fetch_actions(connection, scenario_id)],
        )


@app.post("/api/scenarios/{scenario_id}/actors", status_code=201)
def create_actor(scenario_id: int, actor: ActorCreate) -> Actor:
    with open_db() as connection:
        fetch_scenario(connection, scenario_id)
        if len(fetch_actors(connection, scenario_id)) >= MAX_ACTORS:
            raise HTTPException(
                status_code=400, detail=f"Ett scenario kan ha högst {MAX_ACTORS} aktörer"
            )
        cursor = connection.execute(
            "INSERT INTO actors (scenario_id, name, goal, color) VALUES (?, ?, ?, ?)",
            (scenario_id, actor.name, actor.goal, actor.color),
        )
        return Actor(id=cursor.lastrowid, scenario_id=scenario_id, **actor.model_dump())

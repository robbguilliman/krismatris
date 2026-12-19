"""Roller, inbjudningar och avslöjanden."""

from fastapi import APIRouter

from db import mark_changed, open_db
from models import ActorName, Invite, Me, Network, Override, Scenario, ScenarioName
from queries import fetch_actor, fetch_actors, fetch_missing_actors, fetch_scenario
from roles import GM_ONLY, CurrentRole, local_addresses
from rules import RuleCheck, require_all_actors_ready

router = APIRouter()


@router.get("/api/me")
def get_me(role: CurrentRole) -> Me:
    """Vem är jag? Svaret beror på koden i X-Access-Code."""
    if role.name != "player":
        return Me(role=role.name)
    with open_db() as connection:
        return Me(
            role=role.name,
            actor=ActorName(**fetch_actor(connection, role.scenario_id, role.actor_id)),
            scenario=ScenarioName(**fetch_scenario(connection, role.scenario_id)),
        )


@router.get("/api/network", dependencies=GM_ONLY)
def get_network() -> Network:
    """Datorns adresser i lokala nätverket, till spelarlänkarna."""
    return Network(addresses=local_addresses())


@router.get("/api/scenarios/{scenario_id}/invites", dependencies=GM_ONLY)
def list_invites(scenario_id: int) -> list[Invite]:
    """En spelarlänk per aktör, utom dem som spelledaren styr. Det här är enda svaret som
    innehåller spelarnas koder."""
    with open_db() as connection:
        fetch_scenario(connection, scenario_id)
        return [
            Invite(
                actor_id=actor["id"],
                name=actor["name"],
                color=actor["color"],
                path=f"/#/spela/{actor['access_code']}",
            )
            for actor in fetch_actors(connection, scenario_id)
            if not actor["gm_controlled"]
        ]


@router.post("/api/scenarios/{scenario_id}/reveal-actions", dependencies=GM_ONLY)
def reveal_actions(scenario_id: int, override: Override = Override()) -> Scenario:
    """Avslöjar dragets handlingar för alla samtidigt, när alla aktörer har lagt sina."""
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        turn = scenario["current_turn"]
        rules = RuleCheck(override)
        rules.check(require_all_actors_ready, connection, scenario_id, turn)
        rules.enforce()
        missing = fetch_missing_actors(connection, scenario_id, turn)
        rules.log(connection, scenario, skipped_actor_ids=[actor["id"] for actor in missing])
        connection.execute(
            "UPDATE scenarios SET revealed_turn = current_turn WHERE id = ?", (scenario_id,)
        )
        mark_changed(connection, scenario_id)
        return Scenario(**fetch_scenario(connection, scenario_id))


@router.post("/api/scenarios/{scenario_id}/reveal-goals", dependencies=GM_ONLY)
def reveal_goals(scenario_id: int) -> Scenario:
    """Avslöjar de dolda målen. Bara en nollställning döljer dem igen."""
    with open_db() as connection:
        fetch_scenario(connection, scenario_id)
        connection.execute(
            "UPDATE scenarios SET goals_revealed = 1 WHERE id = ?", (scenario_id,)
        )
        mark_changed(connection, scenario_id)
        return Scenario(**fetch_scenario(connection, scenario_id))

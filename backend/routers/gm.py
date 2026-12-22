"""Roller, inbjudningar och avslöjanden."""

import os

import segno
from fastapi import APIRouter, HTTPException

from db import mark_changed, open_db
from models import (
    ActorName,
    Invite,
    Me,
    Motivation,
    Network,
    Override,
    QrCode,
    QrRequest,
    Scenario,
    ScenarioName,
    ScribeInvite,
)
from queries import fetch_actor, fetch_actors, fetch_missing_actors, fetch_scenario
from roles import GM_ONLY, CurrentRole, local_addresses
from rules import RuleCheck, log_intervention, require_all_actors_ready

QR_BORDER = 4  # ljusa rutor runt koden, annars hittar kameran den inte

router = APIRouter()


@router.get("/api/me")
def get_me(role: CurrentRole) -> Me:
    """Vem är jag? Svaret beror på koden i X-Access-Code."""
    if role.name == "scribe":
        with open_db() as connection:
            return Me(
                role=role.name,
                scenario=ScenarioName(**fetch_scenario(connection, role.scenario_id)),
            )
    if role.name not in ("player", "viewer"):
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
    # LOCAL_ONLY sätts av start.py. Med uvicorn och Vite vet servern inte, och då är svaret False.
    return Network(addresses=local_addresses(), local_only=bool(os.environ.get("LOCAL_ONLY")))


@router.post("/api/qr", dependencies=GM_ONLY)
def create_qr(request: QrRequest) -> QrCode:
    """Ritar en QR-kod här på datorn. Texten är en spelarlänk med en kod, så den skickas i innehållet
    och aldrig i adressen, som kan hamna i en logg."""
    rows = segno.make_qr(request.text).matrix
    path = "".join(
        f"M{x + QR_BORDER} {y + QR_BORDER}h1v1h-1z"
        for y, row in enumerate(rows)
        for x, is_dark in enumerate(row)
        if is_dark
    )
    return QrCode(size=len(rows) + 2 * QR_BORDER, path=path)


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
                view_path=f"/#/lag/{actor['view_code']}",
            )
            for actor in fetch_actors(connection, scenario_id)
            if not actor["gm_controlled"]
        ]


@router.get("/api/scenarios/{scenario_id}/scribe-invite", dependencies=GM_ONLY)
def get_scribe_invite(scenario_id: int) -> ScribeInvite:
    """Sekreterarens personliga länk till just den här omgången. Endast för spelledaren."""
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        return ScribeInvite(path=f"/#/sekreterare/{scenario['scribe_code']}")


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


@router.post("/api/scenarios/{scenario_id}/full-mode", dependencies=GM_ONLY)
def switch_to_full_mode(scenario_id: int, motivation: Motivation) -> Scenario:
    """Byter från grundläge till fullt läge. Bara en nollställning går tillbaka."""
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        if scenario["mode"] == "full":
            raise HTTPException(status_code=400, detail="Omgången spelas redan i fullt läge")
        connection.execute("UPDATE scenarios SET mode = 'full' WHERE id = ?", (scenario_id,))
        log_intervention(connection, scenario, "läge", motivation.reason, "Bytte till fullt läge")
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

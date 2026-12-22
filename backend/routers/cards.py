"""Händelsekort och förmågekort."""

import random

from fastapi import APIRouter, HTTPException

from db import insert_capability, mark_changed, open_db
from models import (
    Capability,
    CapabilityCreate,
    Card,
    Motivation,
    Override,
)
from queries import (
    fetch_actions,
    fetch_actor,
    fetch_capabilities,
    fetch_card,
    fetch_deck,
    fetch_scenario,
)
from roles import GM_ONLY
from rules import (
    RuleCheck,
    log_intervention,
    require_feature,
    require_room_for_capability,
    require_turn_open,
)

router = APIRouter()


def require_no_locked_assessment(connection, scenario) -> None:
    """När siffran inför ett eget tärningsslag är visad för gruppen får kortleken inte ändra den."""
    locked = connection.execute(
        """SELECT 1 FROM actions
           WHERE scenario_id = ? AND turn = ? AND assessment IS NOT NULL""",
        (scenario["id"], scenario["current_turn"]),
    ).fetchone()
    if locked is not None:
        raise HTTPException(
            status_code=409,
            detail="En handling har en låst bedömning inför tärningsslaget. Avgör eller lås upp bedömningen först",
        )


@router.post(
    "/api/scenarios/{scenario_id}/actors/{actor_id}/capabilities",
    status_code=201,
    dependencies=GM_ONLY,
)
def create_capability(scenario_id: int, actor_id: int, capability: CapabilityCreate) -> Capability:
    """Ger en aktör ett förmågekort. Har spelet börjat hör kortet bara till omgången."""
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        require_feature(scenario, "capabilities")
        actor = fetch_actor(connection, scenario_id, actor_id)
        existing = [
            card
            for card in fetch_capabilities(connection, scenario_id)
            if card.actor_id == actor_id
        ]
        rules = RuleCheck(capability)
        rules.check(require_turn_open, connection, scenario)
        rules.check(require_room_for_capability, len(existing))
        rules.enforce()
        rules.log(connection, scenario)
        improvised = (
            rules.broken
            or actor["improvised_turn"] is not None
            or fetch_actions(connection, scenario_id)
        )
        new_id = insert_capability(
            connection,
            actor,
            **capability.model_dump(exclude={"force", "reason"}),
            improvised_turn=scenario["current_turn"] if improvised else None,
        )
        mark_changed(connection, scenario_id)
        return next(
            card for card in fetch_capabilities(connection, scenario_id) if card.id == new_id
        )


@router.post("/api/capabilities/{capability_id}/restore-use", dependencies=GM_ONLY)
def restore_capability_use(capability_id: int, motivation: Motivation) -> Capability:
    """Ger tillbaka den senaste användningen av ett förmågekort. Utfallet ändras inte."""
    with open_db() as connection:
        row = connection.execute(
            "SELECT scenario_id FROM capabilities WHERE id = ?", (capability_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Förmågekortet finns inte")
        scenario = fetch_scenario(connection, row["scenario_id"])
        require_feature(scenario, "capabilities")
        cards = {card.id: card for card in fetch_capabilities(connection, scenario["id"])}
        card = cards[capability_id]
        if card.uses is None or card.uses_left == card.uses:
            raise HTTPException(
                status_code=400, detail=f"Kortet {card.name} har ingen användning att ge tillbaka"
            )
        used_id = connection.execute(
            """SELECT MAX(action_id) FROM action_capabilities
               WHERE capability_id = ? AND free = 0""",
            (capability_id,),
        ).fetchone()[0]
        connection.execute(
            "UPDATE action_capabilities SET free = 1 WHERE capability_id = ? AND action_id = ?",
            (capability_id, used_id),
        )
        owner = fetch_actor(connection, scenario["id"], card.actor_id)
        log_intervention(
            connection,
            scenario,
            "kort tillbaka",
            motivation.reason,
            f"Gav tillbaka kortet {card.name} till {owner['name']}",
            capability_id=capability_id,
            used_in_action_id=used_id,
        )
        mark_changed(connection, scenario["id"])
        cards = fetch_capabilities(connection, scenario["id"])
        return next(card for card in cards if card.id == capability_id)


@router.post("/api/scenarios/{scenario_id}/draw-card", dependencies=GM_ONLY)
def draw_card(scenario_id: int, override: Override = Override()) -> Card:
    """Drar ett slumpat händelsekort ur leken och loggar det i aktuellt drag."""
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        require_feature(scenario, "event_deck")
        require_no_locked_assessment(connection, scenario)
        rules = RuleCheck(override)
        rules.check(require_turn_open, connection, scenario)  # kortet ska gälla lika för alla
        deck = fetch_deck(connection, scenario_id)
        if not deck:
            raise HTTPException(status_code=400, detail="Kortleken är tom")
        rules.enforce()
        rules.log(connection, scenario)
        card_id = random.choice(deck)["id"]
        connection.execute(
            "UPDATE cards SET drawn_turn = ? WHERE id = ?", (scenario["current_turn"], card_id)
        )
        mark_changed(connection, scenario["id"])
        return Card(**fetch_card(connection, card_id))


@router.post("/api/cards/{card_id}/return", dependencies=GM_ONLY)
def return_card(card_id: int, override: Override = Override()) -> Card:
    """Lägger tillbaka ett kort i leken, så länge inget i draget är avgjort. Ett improviserat kort
    tas bort i stället, så att det inte dras igen av en slump."""
    with open_db() as connection:
        card = fetch_card(connection, card_id)
        scenario = fetch_scenario(connection, card["scenario_id"])
        require_feature(scenario, "event_deck")
        require_no_locked_assessment(connection, scenario)
        if card["drawn_turn"] != scenario["current_turn"]:
            raise HTTPException(status_code=400, detail="Kortet är inte draget i det här draget")
        rules = RuleCheck(override)
        rules.check(require_turn_open, connection, scenario)
        rules.enforce()
        rules.log(connection, scenario)
        if card["improvised_turn"] is None:
            connection.execute("UPDATE cards SET drawn_turn = NULL WHERE id = ?", (card_id,))
        else:
            connection.execute("DELETE FROM cards WHERE id = ?", (card_id,))
            if not rules.broken:  # kortet hann inte påverka något, så ingreppet är också ångrat
                connection.execute(
                    """DELETE FROM gm_interventions
                       WHERE scenario_id = ? AND json_extract(payload, '$.card_id') = ?""",
                    (scenario["id"], card_id),
                )
        mark_changed(connection, scenario["id"])
        return Card(**dict(card) | {"drawn_turn": None})

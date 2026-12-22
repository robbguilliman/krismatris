"""Reglerna som kan säga nej till ett anrop, och loggen när spelledaren går förbi dem."""

import json
import sqlite3
from collections.abc import Callable, Set

from fastapi import HTTPException

from features import LABELS, is_on
from models import MAX_CAPABILITIES, MIN_ACTORS, Capability, InterventionKind, Override
from queries import (
    fetch_action,
    fetch_actions,
    fetch_actors,
    fetch_capabilities,
    fetch_facts,
    fetch_missing_actors,
    fetch_turn_actions,
    is_adjudicated,
    is_revealed,
    is_spent,
)
from roles import GM, Role, is_facilitator


CAN_FORCE = "X-Can-Force"


class BrokenRule(HTTPException):
    """En regel säger nej. RuleCheck låter spelledaren gå förbi den."""

    def __init__(self, detail: str) -> None:
        super().__init__(status_code=400, detail=detail)


class RuleCheck:
    """Samlar de regler som säger nej till ett anrop.

    Svaret 409 med headern X-Can-Force betyder att spelledaren får skicka anropet igen med force
    och en motivering.
    Andra fel (400) går inte att gå förbi."""

    def __init__(self, override: Override, role: Role = GM) -> None:
        self.override = override
        self.role = role
        self.broken: list[str] = []
        if override.force and role.name != "gm":
            raise HTTPException(status_code=403, detail="Bara spelledaren får gå förbi en regel")

    def check(self, rule: Callable[..., None], *args: object) -> None:
        """Prövar en regel, till exempel check(require_revealed, scenario)."""
        try:
            rule(*args)
        except BrokenRule as error:
            self.broken.append(error.detail)

    def enforce(self) -> None:
        """Stoppar anropet om någon regel bröts och spelledaren inte går förbi den."""
        if self.broken and not self.override.force:
            status = 409 if self.role.name == "gm" else 400
            # Headern säger till api.js att det går att välja Gör ändå.
            headers = {CAN_FORCE: "1"} if status == 409 else None
            raise HTTPException(status, detail=". ".join(self.broken), headers=headers)

    def describe(self, text: str) -> str:
        """Texten om ett ingrepp, med reglerna som det gick förbi."""
        return ". Gick förbi: ".join([text, *([". ".join(self.broken)] if self.broken else [])])

    def log(
        self,
        connection: sqlite3.Connection,
        scenario: sqlite3.Row,
        action_id: int | None = None,
        **payload: object,
    ) -> None:
        """Sparar ingreppet, men bara om en regel verkligen bröts."""
        if self.broken:
            log_intervention(
                connection,
                scenario,
                "regel",
                self.override.reason,
                ". ".join(self.broken),
                action_id,
                **payload,
            )


def log_intervention(
    connection: sqlite3.Connection,
    scenario: sqlite3.Row,
    kind: InterventionKind,
    reason: str,
    description: str,
    action_id: int | None = None,
    **payload: object,
) -> int:
    """Sparar ett ingrepp i det aktuella draget och returnerar dess id."""
    return connection.execute(
        """INSERT INTO gm_interventions (scenario_id, turn, kind, action_id, payload, reason)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (
            scenario["id"],
            scenario["current_turn"],
            kind,
            action_id,
            json.dumps({"description": description, **payload}, ensure_ascii=False),
            reason,
        ),
    ).lastrowid


def require_feature(scenario: sqlite3.Row, feature: str) -> None:
    """Nekar en funktion som är avslagen i omgångens läge. Det går inte att gå förbi med force, för
    spelledaren kan byta till fullt läge i stället."""
    if not is_on(scenario["mode"], feature):
        raise HTTPException(
            status_code=409, detail=f"{LABELS[feature]} finns bara i fullt läge"
        )


def require_not_lapsed(action: sqlite3.Row) -> None:
    if action["lapsed"]:
        raise HTTPException(status_code=400, detail="Handlingen utgick när draget avslutades")


def choose_capabilities(
    connection: sqlite3.Connection,
    scenario_id: int,
    actor_id: int,
    capability_ids: list[int],
    rules: RuleCheck | None = None,
) -> list[Capability]:
    """Hämtar de valda korten, eller svarar 400 om något av dem inte får användas.

    Med rules får spelledaren gå förbi att ett kort är förbrukat."""
    cards = {card.id: card for card in fetch_capabilities(connection, scenario_id)}
    chosen = []
    for capability_id in capability_ids:
        card = cards.get(capability_id)
        if card is None:
            problem = "Förmågekortet finns inte i det här scenariot"
        elif card.actor_id != actor_id:
            problem = f"Kortet {card.name} tillhör en annan aktör"
        elif not card.in_hand:
            problem = f"Aktören har inte kortet {card.name} på handen"
        elif card in chosen:
            problem = f"Kortet {card.name} är valt två gånger"
        elif is_spent(card) and rules is None:
            problem = f"Kortet {card.name} är förbrukat"
        else:
            if is_spent(card):
                rules.broken.append(f"Kortet {card.name} är förbrukat")
            chosen.append(card)
            continue
        raise HTTPException(status_code=400, detail=problem)
    return chosen


def require_counters_open(
    connection: sqlite3.Connection, scenario: sqlite3.Row, action: sqlite3.Row
) -> None:
    """Motargument skrivs mellan avslöjandet och avgörandet."""
    if is_adjudicated(action):
        raise HTTPException(status_code=400, detail="Handlingen är redan avgjord")
    if action["turn"] != scenario["current_turn"] or not is_revealed(scenario):
        raise HTTPException(status_code=400, detail="Handlingen visas inte för alla än")


def require_gm_fields(role: Role, fields: Set[str]) -> None:
    """Motargumenten kommer från de andra aktörerna, och berättelsen är spelledarens/sekreterarens."""
    if not is_facilitator(role) and fields & {"counter_arguments", "narrative"}:
        raise HTTPException(
            status_code=403, detail="Motargument och berättelse skrivs av spelledaren"
        )


def require_facts_valid(
    connection: sqlite3.Connection, scenario_id: int, fact_ids: list[int]
) -> None:
    """Argument får bara bygga på fakta som finns i scenariot och fortfarande gäller."""
    facts = {fact["id"]: fact for fact in fetch_facts(connection, scenario_id)}
    for fact_id in fact_ids:
        if fact_id not in facts:
            raise HTTPException(status_code=400, detail="Faktumet finns inte i scenariot")
        if facts[fact_id]["revoked_turn"] is not None:
            raise HTTPException(
                status_code=400, detail=f"Faktumet är upphävt: {facts[fact_id]['text']}"
            )


def require_decided_action(
    connection: sqlite3.Connection, scenario_id: int, action_id: int
) -> sqlite3.Row:
    """Hämtar en handling som måste vara avgjord och höra till scenariot."""
    action = fetch_action(connection, action_id)
    if action["scenario_id"] != scenario_id:
        raise HTTPException(status_code=400, detail="Handlingen hör till ett annat scenario")
    if not is_adjudicated(action):
        raise HTTPException(status_code=400, detail="Handlingen är inte avgjord än")
    return action


def require_success(action: sqlite3.Row) -> None:
    """Bara en lyckad handling kan skapa eller upphäva fakta."""
    if not action["success"]:
        raise BrokenRule("Bara en lyckad handling kan ändra läget")


def require_not_revealed(scenario: sqlite3.Row, role: Role) -> None:
    """Simultana drag: en spelare får inte ändra sig efter att ha sett de andras handlingar."""
    if not is_facilitator(role) and is_revealed(scenario):
        raise HTTPException(
            status_code=400,
            detail="Handlingarna är visade för alla. Be spelledaren om något måste rättas",
        )


def require_turn_open(connection: sqlite3.Connection, scenario: sqlite3.Row) -> None:
    """Simultana drag: inget får läggas till när draget har börjat avgöras."""
    actions = fetch_turn_actions(connection, scenario["id"], scenario["current_turn"])
    if any(is_adjudicated(action) for action in actions):
        raise BrokenRule("Draget har börjat avgöras. Vänta till nästa drag")


def require_move_allowed(decided_ids: set[int]) -> None:
    """En förflyttning är en följd av något som har avgjorts i draget, inte ett eget drag."""
    if not decided_ids:
        raise BrokenRule("Flytta markörer efter att en handling har avgjorts")


def require_move_action(decided_ids: set[int], action_id: int | None) -> None:
    if action_id is not None and action_id not in decided_ids:
        raise HTTPException(
            status_code=400,
            detail="Förflyttningen måste höra till en avgjord handling i det här draget",
        )


def require_revealed(scenario: sqlite3.Row) -> None:
    """Alla ska ha fått se handlingen, och kunnat invända, innan den avgörs."""
    if not is_revealed(scenario):
        raise BrokenRule("Visa handlingarna för alla innan ni avgör dem")


def require_all_actors_ready(
    connection: sqlite3.Connection, scenario_id: int, turn: int
) -> None:
    """Simultana drag: alla aktörer måste ha lagt en handling innan något avgörs."""
    if len(fetch_actors(connection, scenario_id)) < MIN_ACTORS:
        raise BrokenRule(f"Det behövs minst {MIN_ACTORS} aktörer")
    missing = [actor["name"] for actor in fetch_missing_actors(connection, scenario_id, turn)]
    if missing:
        raise BrokenRule(f"Handling saknas från: {', '.join(missing)}")


def require_all_decided(actions: list[sqlite3.Row]) -> None:
    """Draget är klart när det har handlingar och alla är avgjorda."""
    if not actions:
        raise BrokenRule("Draget har inga handlingar")
    if not all(is_adjudicated(action) for action in actions):
        raise BrokenRule("Alla handlingar är inte avgjorda")


def require_actors_open(count: int) -> None:
    """Nya scenarier skapas med alla aktörer. Bara äldre kan ha för få."""
    if count >= MIN_ACTORS:
        raise BrokenRule("Aktörerna är låsta när spelet har startat")


def require_room_for_capability(count: int) -> None:
    if count >= MAX_CAPABILITIES:
        raise BrokenRule(f"En aktör kan ha högst {MAX_CAPABILITIES} förmågekort")


def require_no_actions(connection: sqlite3.Connection, scenario_id: int) -> None:
    if fetch_actions(connection, scenario_id):
        raise BrokenRule("Indikatorer läggs till före den första handlingen")

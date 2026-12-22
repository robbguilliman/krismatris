"""Läser ur databasen, bygger svaren och filtrerar dem efter roll. Ändrar ingenting."""

import json
import sqlite3

from fastapi import HTTPException

from features import Mode, is_on
from game_logic import total_modifier
from models import (
    AnnouncedModifier,
    Assessment,
    AnalysisPart,
    Action,
    ActionItem,
    Actor,
    Capability,
    Card,
    Fact,
    GmEvent,
    GmNote,
    Indicator,
    IndicatorChange,
    Insight,
    Intervention,
    MapAnnotation,
    Move,
    PlayerCounter,
    Reflection,
    Template,
    Token,
    TurnValue,
    UsedCapability,
)
from roles import Role, is_facilitator, owns_actor
from zones import MAP_TEMPLATES, Zone, place_zones


def visible_interventions(
    connection: sqlite3.Connection, scenario_id: int, tokens: list[Token]
) -> list[Intervention]:
    """Ingreppen, utom de som gäller en markör som inte finns i tokens."""
    shown_ids = {None} | {token.id for token in tokens}
    interventions = []
    for row in connection.execute(
        "SELECT * FROM gm_interventions WHERE scenario_id = ? ORDER BY id", (scenario_id,)
    ):
        payload = json.loads(row["payload"])
        if payload.get("token_id") in shown_ids:
            interventions.append(Intervention(**row, description=payload["description"]))
    return interventions


def fetch_events(connection: sqlite3.Connection, scenario_id: int) -> list[GmEvent]:
    """Spelledarhändelserna, som alla får läsa."""
    rows = connection.execute(
        "SELECT * FROM gm_interventions WHERE scenario_id = ? AND kind = 'händelse' ORDER BY id",
        (scenario_id,),
    )
    return [
        GmEvent(id=row["id"], turn=row["turn"], text=json.loads(row["payload"])["description"])
        for row in rows
    ]


def fetch_skipped_actor_ids(
    connection: sqlite3.Connection, scenario_id: int, turn: int
) -> list[int]:
    """Aktörerna som saknade handling när spelledaren avslöjade draget ändå, eller som lades till
    efter avslöjandet."""
    rows = connection.execute(
        "SELECT payload FROM gm_interventions WHERE scenario_id = ? AND turn = ?",
        (scenario_id, turn),
    )
    return [
        actor_id
        for row in rows
        for actor_id in json.loads(row["payload"]).get("skipped_actor_ids", [])
    ]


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


def fetch_actor(
    connection: sqlite3.Connection, scenario_id: int, actor_id: int
) -> sqlite3.Row:
    """Hämtar en aktör i scenariot, eller svarar 404 om den inte finns."""
    row = connection.execute(
        "SELECT * FROM actors WHERE id = ? AND scenario_id = ?", (actor_id, scenario_id)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Aktören finns inte i scenariot")
    return row


def fetch_actions(connection: sqlite3.Connection, scenario_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM actions WHERE scenario_id = ? ORDER BY turn, id", (scenario_id,)
    ).fetchall()


def fetch_tokens(connection: sqlite3.Connection, scenario_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM tokens WHERE scenario_id = ? ORDER BY id", (scenario_id,)
    ).fetchall()


def fetch_template(connection: sqlite3.Connection, key: str) -> sqlite3.Row:
    """Hämtar en mall, eller svarar 404 om den inte finns."""
    row = connection.execute(
        "SELECT * FROM scenario_templates WHERE key = ?", (key,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Mallen finns inte")
    return row


def build_template(row: sqlite3.Row) -> Template:
    """Det som alla får veta om mallen. Beskrivningen är analysfrågan, annars bakgrunden."""
    package = json.loads(row["package"])
    map_template = package["map_template"]
    map_image_id = package.get("map_image_id")
    map_overlay = package.get("map_overlay", "none")
    free_custom = bool(map_image_id and map_overlay == "none")
    zones = [] if free_custom else place_zones(map_template, package["zones"])
    map_name = (
        "egen karta"
        if map_image_id
        else (MAP_TEMPLATES[map_template].name if package["tokens"] else None)
    )
    return Template(
        **row,
        description=package["question"] or package["background"],
        default_mode=package.get("default_mode", "full"),  # saknas i äldre mallar
        actors=package["actors"],  # ActorLabel tar bara med namn och färg
        map_template=map_template,
        map_name=map_name,
        map_image_id=map_image_id,
        map_overlay=map_overlay,
        zones=zones,
    )


def has_map(connection: sqlite3.Connection, scenario_id: int) -> bool:
    """Om kartan visas i appen. Innan det finns aktörer saknas även markörer. Efter det betyder
    inga markörer att gruppen spelar på en egen karta."""
    (shown,) = connection.execute(
        """SELECT EXISTS (SELECT 1 FROM tokens WHERE scenario_id = :id)
                  OR (SELECT map_image_id IS NOT NULL FROM scenarios WHERE id = :id)
                  OR (EXISTS (SELECT 1 FROM zones WHERE scenario_id = :id)
                      AND NOT EXISTS (SELECT 1 FROM actors WHERE scenario_id = :id))""",
        {"id": scenario_id},
    ).fetchone()
    return bool(shown)


def fetch_zones(connection: sqlite3.Connection, scenario_id: int) -> list[Zone]:
    """Scenariots zoner. Tom lista om scenariot saknar karta."""
    rows = connection.execute(
        "SELECT * FROM zones WHERE scenario_id = ? ORDER BY id", (scenario_id,)
    )
    return [Zone(**row) for row in rows]


def fetch_token(connection: sqlite3.Connection, token_id: int) -> sqlite3.Row:
    """Hämtar en markör, eller svarar 404 om den inte finns."""
    row = connection.execute("SELECT * FROM tokens WHERE id = ?", (token_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Markören finns inte")
    return row


def fetch_moves(connection: sqlite3.Connection, scenario_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM moves WHERE scenario_id = ? ORDER BY id", (scenario_id,)
    ).fetchall()


def fetch_annotations(connection: sqlite3.Connection, scenario_id: int) -> list[MapAnnotation]:
    """agy: Hämtar alla kartritningar i omgången i ritordning."""
    rows = connection.execute(
        "SELECT * FROM map_annotations WHERE scenario_id = ? ORDER BY id", (scenario_id,)
    ).fetchall()
    return [MapAnnotation(**row) for row in rows]


def fetch_annotation(connection: sqlite3.Connection, annotation_id: int) -> sqlite3.Row:
    """agy: Hämtar en kartritning, eller svarar 404 om den inte finns."""
    row = connection.execute(
        "SELECT * FROM map_annotations WHERE id = ?", (annotation_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Kartritningen finns inte")
    return row


def fetch_insights(connection: sqlite3.Connection, scenario_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM insights WHERE scenario_id = ? ORDER BY id", (scenario_id,)
    ).fetchall()


def fetch_insight(connection: sqlite3.Connection, insight_id: int) -> sqlite3.Row:
    """Hämtar en insikt, eller svarar 404 om den inte finns."""
    row = connection.execute("SELECT * FROM insights WHERE id = ?", (insight_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Insikten finns inte")
    return row


def fetch_note(connection: sqlite3.Connection, note_id: int) -> sqlite3.Row:
    """Hämtar en anteckning, eller svarar 404 om den inte finns."""
    row = connection.execute("SELECT * FROM gm_notes WHERE id = ?", (note_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Anteckningen finns inte")
    return row


def build_reflection(row: sqlite3.Row) -> Reflection:
    return Reflection(**dict(row) | {"beliefs": json.loads(row["beliefs"])})


def visible_reflections(
    connection: sqlite3.Connection, scenario_id: int, role: Role, goals_revealed: bool
) -> list[Reflection]:
    """Svaren visas först när målen är avslöjade, även för spelledaren, som ofta visar analysen på
    projektorn. Bara spelledaren ser de uteslutna."""
    if not goals_revealed:
        return []
    rows = connection.execute(
        "SELECT * FROM reflections WHERE scenario_id = ? ORDER BY actor_id", (scenario_id,)
    )
    reflections = [build_reflection(row) for row in rows]
    return [item for item in reflections if is_facilitator(role) or not item.excluded]


def build_action_item(row: sqlite3.Row) -> ActionItem:
    return ActionItem(**dict(row) | {"turns": json.loads(row["turns"])})


def fetch_action_items(connection: sqlite3.Connection, scenario_id: int) -> list[ActionItem]:
    """Åtgärderna, den viktigaste först. En ändrad insikt syns med sin nya text."""
    rows = connection.execute(
        """SELECT action_items.*, insights.text AS insight
           FROM action_items LEFT JOIN insights ON insights.id = action_items.insight_id
           WHERE action_items.scenario_id = ?
           ORDER BY CASE priority WHEN 'hög' THEN 1 WHEN 'medel' THEN 2 ELSE 3 END,
                    action_items.id""",
        (scenario_id,),
    ).fetchall()
    items = [(build_action_item(row), row["insight"]) for row in rows]
    return [item.model_copy(update={"lesson": insight or item.lesson}) for item, insight in items]


def fetch_facts(connection: sqlite3.Connection, scenario_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM facts WHERE scenario_id = ? ORDER BY id", (scenario_id,)
    ).fetchall()


def fetch_fact(connection: sqlite3.Connection, fact_id: int) -> sqlite3.Row:
    """Hämtar ett faktum, eller svarar 404 om det inte finns."""
    row = connection.execute("SELECT * FROM facts WHERE id = ?", (fact_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Faktumet finns inte")
    return row


def fetch_indicator(connection: sqlite3.Connection, indicator_id: int) -> sqlite3.Row:
    """Hämtar en indikator, eller svarar 404 om den inte finns."""
    row = connection.execute("SELECT * FROM indicators WHERE id = ?", (indicator_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Indikatorn finns inte")
    return row


def fetch_indicator_change(connection: sqlite3.Connection, change_id: int) -> sqlite3.Row:
    """Hämtar en ändring, eller svarar 404 om den inte finns."""
    row = connection.execute(
        "SELECT * FROM indicator_changes WHERE id = ?", (change_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Ändringen finns inte")
    return row


def build_indicators(connection: sqlite3.Connection, scenario_id: int) -> list[Indicator]:
    """Scenariots indikatorer, var och en med sina ändringar."""
    indicators = connection.execute(
        "SELECT * FROM indicators WHERE scenario_id = ? ORDER BY id", (scenario_id,)
    ).fetchall()
    return [
        Indicator(
            **indicator,
            changes=[
                IndicatorChange(**change)
                for change in connection.execute(
                    "SELECT * FROM indicator_changes WHERE indicator_id = ? ORDER BY id",
                    (indicator["id"],),
                )
            ],
        )
        for indicator in indicators
    ]


def values_per_turn(indicator: Indicator, last_turn: int) -> list[TurnValue]:
    """Värdet vid start (drag 0) och efter varje drag."""
    return [
        TurnValue(
            turn=turn,
            value=indicator.start_value
            + sum(change.delta for change in indicator.changes if change.turn <= turn),
        )
        for turn in range(last_turn + 1)
    ]


def fetch_drawn_cards(connection: sqlite3.Connection, scenario_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        """SELECT * FROM cards WHERE scenario_id = ? AND drawn_turn IS NOT NULL
           ORDER BY drawn_turn, id""",
        (scenario_id,),
    ).fetchall()


def fetch_card_effect(connection: sqlite3.Connection, action: sqlite3.Row) -> int:
    """Summan av effekterna från dragets kort för den aktör som utför handlingen."""
    return connection.execute(
        """SELECT COALESCE(SUM(modifier), 0) FROM cards
           WHERE scenario_id = ? AND drawn_turn = ? AND (actor_id IS NULL OR actor_id = ?)""",
        (action["scenario_id"], action["turn"], action["actor_id"]),
    ).fetchone()[0]


def fetch_deck(connection: sqlite3.Connection, scenario_id: int) -> list[sqlite3.Row]:
    """Korten som ligger kvar i leken."""
    return connection.execute(
        "SELECT * FROM cards WHERE scenario_id = ? AND drawn_turn IS NULL", (scenario_id,)
    ).fetchall()


def fetch_card(connection: sqlite3.Connection, card_id: int) -> sqlite3.Row:
    """Hämtar ett kort, eller svarar 404 om det inte finns."""
    row = connection.execute("SELECT * FROM cards WHERE id = ?", (card_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Kortet finns inte")
    return row


def fetch_action(connection: sqlite3.Connection, action_id: int) -> sqlite3.Row:
    """Hämtar en handling, eller svarar 404 om den inte finns."""
    row = connection.execute("SELECT * FROM actions WHERE id = ?", (action_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Handlingen finns inte")
    return row


def fetch_turn_actions(
    connection: sqlite3.Connection, scenario_id: int, turn: int
) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM actions WHERE scenario_id = ? AND turn = ? ORDER BY id",
        (scenario_id, turn),
    ).fetchall()


def is_adjudicated(action: sqlite3.Row) -> bool:
    """roll duger inte, för den saknas när spelledaren avgör utan tärning."""
    return action["success"] is not None


def outcome_name(action: sqlite3.Row) -> str:
    if not is_adjudicated(action):
        return "utgick"
    return "lyckad" if action["success"] else "misslyckad"


def fetch_capabilities(connection: sqlite3.Connection, scenario_id: int) -> list[Capability]:
    """Alla förmågekort i scenariot. En rad i action_capabilities är en användning. Rader med
    free = 1 räknas inte."""
    rows = connection.execute(
        """SELECT capabilities.*,
                  uses - (SELECT COUNT(*) FROM action_capabilities
                          WHERE capability_id = capabilities.id AND free = 0) AS uses_left
           FROM capabilities WHERE scenario_id = ? ORDER BY id""",
        (scenario_id,),
    )
    return [Capability(**row) for row in rows]  # NULL minus ett antal är NULL: obegränsat


def build_actors(
    connection: sqlite3.Connection,
    scenario_id: int,
    role: Role,
    goals_revealed: bool = False,
    mode: Mode = "full",
) -> list[Actor]:
    """Aktörerna som rollen får se dem: av andra syns bara antalet kort, inte målet."""
    show_cards = is_on(mode, "capabilities")
    cards = fetch_capabilities(connection, scenario_id) if show_cards else []
    actors = []
    for row in fetch_actors(connection, scenario_id):
        own_cards = [card for card in cards if card.actor_id == row["id"]]
        is_own = owns_actor(role, row["id"])
        show_goal = is_own or goals_revealed
        actors.append(
            Actor(
                id=row["id"],
                scenario_id=row["scenario_id"],
                name=row["name"],
                goal=row["goal"],
                color=row["color"],
                capabilities=own_cards if is_own else [],
                capability_count=sum(is_usable(card) for card in own_cards),
                secret_goal=row["secret_goal"] if show_goal else None,
                goal_result=row["goal_result"] if show_goal else None,
                gm_controlled=bool(row["gm_controlled"]),
            )
        )
    return actors


def is_spent(card: Capability) -> bool:
    return card.uses_left is not None and card.uses_left <= 0


def is_usable(card: Capability) -> bool:
    """Kortet är på handen och inte förbrukat."""
    return card.in_hand and not is_spent(card)


def build_action(connection: sqlite3.Connection, row: sqlite3.Row) -> Action:
    """En handling med förmågekorten som användes och spelarnas motargument."""
    used = [
        UsedCapability(**card)
        for card in connection.execute(
            """SELECT capabilities.id, capabilities.name, action_capabilities.value
               FROM action_capabilities
               JOIN capabilities ON capabilities.id = capability_id
               WHERE action_id = ? ORDER BY capabilities.id""",
            (row["id"],),
        )
    ]
    fields = dict(row)
    fields["supporting_fact_ids"] = json.loads(row["supporting_fact_ids"])
    fields["chosen_capability_ids"] = json.loads(row["chosen_capability_ids"])
    if is_adjudicated(row):
        # Antingen en gammal förmåga eller nya förmågekort, aldrig båda.
        fields["ability_modifier"] = (row["ability_modifier"] or 0) + sum(
            card.value for card in used
        )
    fields["assessment"] = fields["announced"] = None
    if row["assessment"] and not is_adjudicated(row) and not row["lapsed"]:
        fields["assessment"] = Assessment.model_validate_json(row["assessment"])
        fields["announced"] = announce_modifier(connection, row, fields["assessment"])
    counters = fetch_counters(connection, row["id"])
    return Action(
        **fields, capabilities=used, player_counters=counters, counter_count=len(counters)
    )


def announce_modifier(
    connection: sqlite3.Connection, action: sqlite3.Row, assessment: Assessment
) -> AnnouncedModifier:
    """Räknar ut siffran för en låst bedömning. Händelsekorten räknas som de är just nu."""
    capability_sum = sum(
        connection.execute("SELECT value FROM capabilities WHERE id = ?", (card_id,)).fetchone()[0]
        for card_id in assessment.capability_ids
    )
    coordination = 1 if assessment.coordination_bonus else 0
    modifier = total_modifier(
        assessment.strong_pro,
        assessment.strong_counter,
        fetch_card_effect(connection, action),
        capability_sum,
        assessment.gm_adjustment or 0,
        coordination,
    )
    return AnnouncedModifier(
        argument=modifier.argument,
        card=modifier.card,
        capabilities=modifier.capabilities,
        gm=modifier.gm,
        coordination=modifier.coordination,
        total=modifier.total,
    )


def fetch_counters(connection: sqlite3.Connection, action_id: int) -> list[PlayerCounter]:
    rows = connection.execute(
        """SELECT player_counters.*, actors.name AS actor_name
           FROM player_counters JOIN actors ON actors.id = player_counters.actor_id
           WHERE action_id = ? ORDER BY player_counters.id""",
        (action_id,),
    )
    return [PlayerCounter(**row) for row in rows]


def fetch_counter(connection: sqlite3.Connection, counter_id: int) -> sqlite3.Row:
    """Hämtar ett motargument, eller svarar 404 om det inte finns."""
    row = connection.execute(
        "SELECT * FROM player_counters WHERE id = ?", (counter_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Motargumentet finns inte")
    return row


def filter_actions(
    actions: list[Action], turn: int, revealed_turn: int, role: Role
) -> list[Action]:
    """Handlingarna som rollen får se dem.

    Dragen är simultana: andras handlingar har tomma texter tills spelledaren avslöjar draget,
    eller avgör just den handlingen i förväg.
    Vilka kort en aktör önskar använda syns bara för aktören själv och spelledaren.
    Spelarnas motargument syns för alla när handlingen är avgjord, innan dess bara för den som
    skrev och spelledaren.
    Den låsta bedömningen är spelledarens, men siffran (announced) syns för alla."""
    if is_facilitator(role):
        return actions
    hidden = {
        "description": "",
        "desired_result": "",
        "pro_arguments": "",
        "counter_arguments": "",
        "supporting_fact_ids": [],
        "coordinated_with_actor_id": None,
        "announced": None,
    }
    visible = []
    for action in actions:
        changes = {"assessment": None}
        if not owns_actor(role, action.actor_id):
            changes["chosen_capability_ids"] = []
            if action.turn == turn and revealed_turn < turn and action.success is None:
                changes |= hidden
        if action.success is None and not action.lapsed:
            changes["narrative"] = ""
            changes["player_counters"] = [
                counter for counter in action.player_counters if counter.actor_id == role.actor_id
            ]
        visible.append(action.model_copy(update=changes))
    return visible


def visible_tokens(
    connection: sqlite3.Connection, scenario_id: int, role: Role, mode: Mode = "full"
) -> list[Token]:
    """Obekräftade markörer syns bara för spelledaren och aktören som äger dem. Är dolda markörer
    avslagna syns de bara för spelledaren."""
    owner_sees = is_facilitator(role) or is_on(mode, "hidden_tokens")
    return [
        Token(**row)
        for row in fetch_tokens(connection, scenario_id)
        if row["confirmed"] or (owner_sees and owns_actor(role, row["actor_id"]))
    ]


def visible_moves(
    connection: sqlite3.Connection, scenario_id: int, tokens: list[Token]
) -> list[Move]:
    """Förflyttningarna för de markörer som syns, annars avslöjar listan en dold markör."""
    shown_ids = {token.id for token in tokens}
    return [
        Move(**row)
        for row in fetch_moves(connection, scenario_id)
        if row["token_id"] in shown_ids
    ]


def visible_notes(
    connection: sqlite3.Connection, scenario_id: int, role: Role
) -> list[GmNote]:
    """Anteckningarna är spelledarens och sekreterarens gemensamma, och finns i båda lägena."""
    if not is_facilitator(role):
        return []
    rows = connection.execute(
        "SELECT * FROM gm_notes WHERE scenario_id = ? ORDER BY id", (scenario_id,)
    )
    return [GmNote(**row) for row in rows]


def visible_insights(
    connection: sqlite3.Connection, scenario_id: int, role: Role, mode: Mode
) -> list[Insight]:
    """Insikterna är spelledarens och sekreterarens."""
    if not is_facilitator(role) or not is_on(mode, "insights"):
        return []
    return [Insight(**row) for row in fetch_insights(connection, scenario_id)]


# Det som är avslaget i omgångens läge skickas inte till någon, men det finns kvar i databasen.


def visible_facts(connection: sqlite3.Connection, scenario_id: int, mode: Mode) -> list[Fact]:
    if not is_on(mode, "facts"):
        return []
    return [Fact(**row) for row in fetch_facts(connection, scenario_id)]


def visible_indicators(
    connection: sqlite3.Connection, scenario_id: int, mode: Mode
) -> list[Indicator]:
    return build_indicators(connection, scenario_id) if is_on(mode, "indicators") else []


def visible_cards(connection: sqlite3.Connection, scenario_id: int, mode: Mode) -> list[Card]:
    """De dragna korten."""
    if not is_on(mode, "event_deck"):
        return []
    return [Card(**row) for row in fetch_drawn_cards(connection, scenario_id)]


def count_deck(connection: sqlite3.Connection, scenario_id: int, mode: Mode) -> int:
    """Hur många kort som är kvar i leken."""
    return len(fetch_deck(connection, scenario_id)) if is_on(mode, "event_deck") else 0


def is_revealed(scenario: sqlite3.Row) -> bool:
    """Spelledaren bestämmer när dragets handlingar avslöjas, se reveal_actions."""
    return scenario["revealed_turn"] >= scenario["current_turn"]


def fetch_decided_ids(connection: sqlite3.Connection, scenario: sqlite3.Row) -> set[int]:
    """De avgjorda handlingarna i det aktuella draget."""
    return {
        action["id"]
        for action in fetch_turn_actions(connection, scenario["id"], scenario["current_turn"])
        if is_adjudicated(action)
    }


def fetch_missing_actors(
    connection: sqlite3.Connection, scenario_id: int, turn: int
) -> list[sqlite3.Row]:
    """Aktörerna som inte har lagt en handling, utom dem som spelledaren har gått vidare utan."""
    actions = fetch_turn_actions(connection, scenario_id, turn)
    done_ids = {action["actor_id"] for action in actions}
    done_ids.update(fetch_skipped_actor_ids(connection, scenario_id, turn))
    return [
        actor for actor in fetch_actors(connection, scenario_id) if actor["id"] not in done_ids
    ]


PART_TITLES = {"lärdomar": "Lärdomar", "analysfrågan": "Svar på analysfrågan"}


def fetch_analysis(connection: sqlite3.Connection, scenario_id: int) -> list[AnalysisPart]:
    """AI-analysens delar. Bara för spelledaren."""
    rows = connection.execute(
        """SELECT ai_analyses.*, actors.name AS actor_name
           FROM ai_analyses LEFT JOIN actors ON actors.id = ai_analyses.actor_id
           WHERE ai_analyses.scenario_id = ? ORDER BY ai_analyses.id""",
        (scenario_id,),
    )
    return [
        AnalysisPart(
            **dict(row)
            | {
                "title": row["actor_name"] or PART_TITLES[row["part"]],
                "turns": json.loads(row["turns"]),
            }
        )
        for row in rows
    ]

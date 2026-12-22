"""Säkerhetskopiering och återställning av en hel spelad omgång (utan åtkomstkoder)."""

import base64
import io
import json
import sqlite3
import uuid
from datetime import UTC, datetime

from PIL import Image, UnidentifiedImageError

from db import mark_changed, new_access_code
from queries import fetch_scenario

BACKUP_FORMAT = "krismatris-omgang"
BACKUP_VERSION = 1
MAX_BACKUP_BYTES = 10_000_000  # 10 MB (ryms även med 5 MB egen kartbild i base64)
MAX_IMAGE_BYTES = 5_000_000
ALLOWED_IMAGE_MIMES = {"image/png", "image/jpeg", "image/webp"}
IMAGE_FORMATS = {"PNG": "image/png", "JPEG": "image/jpeg", "WEBP": "image/webp"}

SCENARIO_FIELDS = (
    "title",
    "background",
    "question",
    "current_turn",
    "status",
    "conclusions",
    "goals_revealed",
    "revealed_turn",
    "map_template",
    "map_overlay",
    "mode",
    "start_mode",
    "ai_background",
    "ai_criteria",
    "ai_model",
    "ai_summary",
    "method_note",
    "time_scale",
    "turn_labels",
    "template_key",
)


class BackupError(Exception):
    """Säkerhetskopian är ogiltig eller skadad. Texten visas för spelledaren."""


def _rows(connection: sqlite3.Connection, sql: str, params: tuple) -> list[dict]:
    return [dict(row) for row in connection.execute(sql, params).fetchall()]


def export_run_backup(connection: sqlite3.Connection, scenario_id: int) -> dict:
    """Exporterar en hel omgång (alla drag, handlingar, karta, logg, svar och åtgärder).

    Åtkomstkoder (access_code, view_code, scribe_code) och API-kostnadsloggar tas aldrig med.
    """
    scenario = dict(fetch_scenario(connection, scenario_id))
    scenario_data = {field: scenario[field] for field in SCENARIO_FIELDS}

    map_image = None
    if scenario["map_image_id"]:
        row = connection.execute(
            "SELECT mime_type, data FROM map_images WHERE id = ?",
            (scenario["map_image_id"],),
        ).fetchone()
        if row is not None:
            map_image = {
                "mime_type": row["mime_type"],
                "data_base64": base64.b64encode(row["data"]).decode("ascii"),
            }

    actors = [
        {
            "id": row["id"],
            "name": row["name"],
            "goal": row["goal"],
            "color": row["color"],
            "ability": row["ability"],
            "gm_controlled": row["gm_controlled"],
            "improvised_turn": row["improvised_turn"],
            "secret_goal": row["secret_goal"],
            "goal_result": row["goal_result"],
        }
        for row in connection.execute(
            "SELECT * FROM actors WHERE scenario_id = ? ORDER BY id", (scenario_id,)
        )
    ]

    return {
        "format": BACKUP_FORMAT,
        "version": BACKUP_VERSION,
        "exported_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scenario": scenario_data,
        "map_image": map_image,
        "zones": _rows(
            connection,
            'SELECT slot, name, supports, "left", "right", top, bottom '
            "FROM zones WHERE scenario_id = ? ORDER BY id",
            (scenario_id,),
        ),
        "actors": actors,
        "capabilities": _rows(
            connection,
            "SELECT id, actor_id, name, text, kind, value, uses, deck, in_hand, improvised_turn "
            "FROM capabilities WHERE scenario_id = ? ORDER BY id",
            (scenario_id,),
        ),
        "tokens": _rows(
            connection,
            "SELECT id, actor_id, label, x, y, confirmed, start_x, start_y, start_confirmed, "
            "improvised_turn FROM tokens WHERE scenario_id = ? ORDER BY id",
            (scenario_id,),
        ),
        "cards": _rows(
            connection,
            "SELECT id, title, text, modifier, actor_id, drawn_turn, improvised_turn "
            "FROM cards WHERE scenario_id = ? ORDER BY id",
            (scenario_id,),
        ),
        "facts": _rows(
            connection,
            "SELECT id, text, source_action_id, created_turn, revoked_turn, revoked_by_action_id "
            "FROM facts WHERE scenario_id = ? ORDER BY id",
            (scenario_id,),
        ),
        "indicators": _rows(
            connection,
            "SELECT id, name, description, min_value, max_value, start_value, value, "
            "higher_is_better FROM indicators WHERE scenario_id = ? ORDER BY id",
            (scenario_id,),
        ),
        "indicator_changes": _rows(
            connection,
            "SELECT ic.indicator_id, ic.turn, ic.action_id, ic.delta, ic.reason "
            "FROM indicator_changes ic JOIN indicators i ON i.id = ic.indicator_id "
            "WHERE i.scenario_id = ? ORDER BY ic.id",
            (scenario_id,),
        ),
        "actions": _rows(
            connection,
            "SELECT id, actor_id, turn, description, desired_result, pro_arguments, "
            "counter_arguments, supporting_fact_ids, chosen_capability_ids, "
            "coordinated_with_actor_id, coordination_modifier, modifier, argument_modifier, "
            "card_modifier, ability_modifier, roll, success, gm_modifier, forced_outcome, "
            "lapsed, own_dice, assessment, narrative "
            "FROM actions WHERE scenario_id = ? ORDER BY id",
            (scenario_id,),
        ),
        "action_capabilities": _rows(
            connection,
            "SELECT ac.action_id, ac.capability_id, ac.value, ac.free "
            "FROM action_capabilities ac JOIN actions a ON a.id = ac.action_id "
            "WHERE a.scenario_id = ? ORDER BY ac.action_id, ac.capability_id",
            (scenario_id,),
        ),
        "player_counters": _rows(
            connection,
            "SELECT pc.action_id, pc.actor_id, pc.text, pc.created_at "
            "FROM player_counters pc JOIN actions a ON a.id = pc.action_id "
            "WHERE a.scenario_id = ? ORDER BY pc.id",
            (scenario_id,),
        ),
        "moves": _rows(
            connection,
            "SELECT token_id, action_id, turn, from_zone, to_zone "
            "FROM moves WHERE scenario_id = ? ORDER BY id",
            (scenario_id,),
        ),
        "map_annotations": _rows(
            connection,
            "SELECT kind, x1, y1, x2, y2, color, label, created_turn "
            "FROM map_annotations WHERE scenario_id = ? ORDER BY id",
            (scenario_id,),
        ),
        "gm_interventions": _rows(
            connection,
            "SELECT turn, kind, action_id, payload, reason, created_at "
            "FROM gm_interventions WHERE scenario_id = ? ORDER BY id",
            (scenario_id,),
        ),
        "insights": _rows(
            connection,
            "SELECT id, turn, action_id, kind, text, created_at "
            "FROM insights WHERE scenario_id = ? ORDER BY id",
            (scenario_id,),
        ),
        "gm_notes": _rows(
            connection,
            "SELECT turn, text, created_at FROM gm_notes WHERE scenario_id = ? ORDER BY id",
            (scenario_id,),
        ),
        "reflections": _rows(
            connection,
            "SELECT actor_id, intent, beliefs, surprise, excluded, updated_at "
            "FROM reflections WHERE scenario_id = ? ORDER BY id",
            (scenario_id,),
        ),
        "action_items": _rows(
            connection,
            "SELECT text, owner_role, priority, insight_id, lesson, from_ai, turns, created_at "
            "FROM action_items WHERE scenario_id = ? ORDER BY id",
            (scenario_id,),
        ),
        "ai_analyses": _rows(
            connection,
            "SELECT part, actor_id, text, turns, status, edited, removed, model, cost, created_at "
            "FROM ai_analyses WHERE scenario_id = ? ORDER BY id",
            (scenario_id,),
        ),
    }


def _parse_json(content: bytes) -> dict:
    if len(content) > MAX_BACKUP_BYTES:
        raise BackupError(f"Filen är för stor, högst {MAX_BACKUP_BYTES // 1_000_000} MB")
    if not content.strip():
        raise BackupError("Filen är tom")
    try:
        data = json.loads(content.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise BackupError("Filen är inte en giltig JSON-fil") from error
    if not isinstance(data, dict) or data.get("format") != BACKUP_FORMAT:
        raise BackupError(
            "Filen är inte en säkerhetskopia av en omgång. "
            "Är det en mallfil använder du Importera scenario i stället."
        )
    if data.get("version") != BACKUP_VERSION:
        raise BackupError(f"Säkerhetskopians version ({data.get('version')}) stöds inte")
    scenario = data.get("scenario")
    if not isinstance(scenario, dict) or not str(scenario.get("title", "")).strip():
        raise BackupError("Säkerhetskopian saknar scenariots titel")
    if scenario.get("status", "active") not in ("active", "finished"):
        raise BackupError("Säkerhetskopian har ett ogiltigt läge för status")
    if scenario.get("mode", "full") not in ("grund", "full"):
        raise BackupError("Säkerhetskopian har ett ogiltigt spelläge")
    return data


def _store_map_image(connection: sqlite3.Connection, map_image: dict | None) -> str | None:
    if map_image is None:
        return None
    if not isinstance(map_image, dict):
        raise BackupError("Kartbilden i säkerhetskopian har fel format")
    encoded = map_image.get("data_base64")
    if not isinstance(encoded, str):
        raise BackupError("Kartbilden i säkerhetskopian saknar bilddata")
    try:
        raw = base64.b64decode(encoded, validate=True)
    except Exception as error:
        raise BackupError("Kartbilden i säkerhetskopian gick inte att avkoda") from error
    if len(raw) > MAX_IMAGE_BYTES:
        raise BackupError("Kartbilden i säkerhetskopian är för stor")
    try:
        with Image.open(io.BytesIO(raw)) as image:
            fmt = image.format
            image.verify()
    except (UnidentifiedImageError, OSError, ValueError) as error:
        raise BackupError("Kartbilden i säkerhetskopian är inte en giltig bild") from error
    mime = IMAGE_FORMATS.get(fmt or "")
    if mime not in ALLOWED_IMAGE_MIMES:
        raise BackupError("Kartbilden i säkerhetskopian har en bildtyp som inte stöds")
    image_id = uuid.uuid4().hex
    connection.execute(
        "INSERT INTO map_images (id, mime_type, data) VALUES (?, ?, ?)",
        (image_id, mime, raw),
    )
    return image_id


def _map_id(mapping: dict[int, int], old_id: int | None, label: str) -> int | None:
    if old_id is None:
        return None
    if old_id not in mapping:
        raise BackupError(f"Säkerhetskopian har en trasig hänvisning ({label}: {old_id})")
    return mapping[old_id]


def _map_id_list(raw_json: str, mapping: dict[int, int], label: str) -> str:
    items = json.loads(raw_json or "[]")
    if not isinstance(items, list):
        raise BackupError(f"Ogiltig lista i säkerhetskopian ({label})")
    return json.dumps([_map_id(mapping, item, label) for item in items])


def _remap_assessment(raw_json: str | None, cap_map: dict[int, int]) -> str | None:
    if not raw_json:
        return None
    data = json.loads(raw_json)
    if isinstance(data, dict) and "capability_ids" in data:
        data["capability_ids"] = [
            _map_id(cap_map, cid, "capability") for cid in data["capability_ids"]
        ]
    return json.dumps(data, ensure_ascii=False)


def _remap_intervention_payload(
    raw_json: str,
    actor_map: dict[int, int],
    action_map: dict[int, int],
    token_map: dict[int, int],
    card_map: dict[int, int],
) -> str:
    data = json.loads(raw_json or "{}")
    if not isinstance(data, dict):
        return "{}"
    if data.get("token_id") in token_map:
        data["token_id"] = token_map[data["token_id"]]
    if data.get("actor_id") in actor_map:
        data["actor_id"] = actor_map[data["actor_id"]]
    if data.get("card_id") in card_map:
        data["card_id"] = card_map[data["card_id"]]
    if isinstance(data.get("skipped_actor_ids"), list):
        data["skipped_actor_ids"] = [
            actor_map[aid] for aid in data["skipped_actor_ids"] if aid in actor_map
        ]
    if isinstance(data.get("lapsed_action_ids"), list):
        data["lapsed_action_ids"] = [
            action_map[aid] for aid in data["lapsed_action_ids"] if aid in action_map
        ]
    return json.dumps(data, ensure_ascii=False)


def _remap_beliefs(raw_json: str, actor_map: dict[int, int]) -> str:
    items = json.loads(raw_json or "[]")
    remapped = [
        {"actor_id": _map_id(actor_map, item["actor_id"], "aktör"), "text": item["text"]}
        for item in items
        if isinstance(item, dict) and "actor_id" in item and "text" in item
    ]
    return json.dumps(remapped, ensure_ascii=False)


def restore_run_backup(connection: sqlite3.Connection, content: bytes) -> int:
    """Återställer en säkerhetskopia som en ny omgång och returnerar det nya scenario-id:t.

    Skapar nya åtkomstkoder (spelare, läsvy och sekreterare). Allt sker i anroparens transaktion.
    """
    data = _parse_json(content)
    sc = data["scenario"]
    try:
        map_image_id = _store_map_image(connection, data.get("map_image"))
        scenario_id = connection.execute(
            """INSERT INTO scenarios (
                   title, background, question, current_turn, status, conclusions,
                   goals_revealed, revealed_turn, revision, map_template, map_image_id,
                   map_overlay, mode, start_mode, ai_background, ai_criteria, ai_model,
                   ai_summary, method_note, time_scale, turn_labels, scribe_code,
                   template_key, run_number
               ) VALUES (
                   ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL
               )""",
            (
                str(sc["title"]).strip(),
                sc.get("background", ""),
                sc.get("question", ""),
                int(sc.get("current_turn", 1)),
                sc.get("status", "active"),
                sc.get("conclusions", ""),
                int(bool(sc.get("goals_revealed", 0))),
                int(sc.get("revealed_turn", 0)),
                sc.get("map_template", "island"),
                map_image_id,
                sc.get("map_overlay", "none") if map_image_id else "none",
                sc.get("mode", "full"),
                sc.get("start_mode", sc.get("mode", "full")),
                sc.get("ai_background", ""),
                sc.get("ai_criteria", ""),
                sc.get("ai_model", "sonnet"),
                sc.get("ai_summary", ""),
                sc.get("method_note", ""),
                sc.get("time_scale", ""),
                sc.get("turn_labels", "{}"),
                new_access_code(),
                sc.get("template_key"),
            ),
        ).lastrowid

        for zone in data.get("zones", []):
            connection.execute(
                """INSERT INTO zones
                       (scenario_id, slot, name, supports, "left", "right", top, bottom)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    scenario_id,
                    zone["slot"],
                    zone["name"],
                    zone.get("supports", ""),
                    zone["left"],
                    zone["right"],
                    zone["top"],
                    zone["bottom"],
                ),
            )

        actor_map: dict[int, int] = {}
        for actor in data.get("actors", []):
            gm_controlled = int(bool(actor.get("gm_controlled", 0)))
            new_id = connection.execute(
                """INSERT INTO actors (
                       scenario_id, name, goal, color, ability, access_code, view_code,
                       gm_controlled, improvised_turn, secret_goal, goal_result
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    scenario_id,
                    actor["name"],
                    actor.get("goal", ""),
                    actor["color"],
                    actor.get("ability", ""),
                    None if gm_controlled else new_access_code(),
                    None if gm_controlled else new_access_code(),
                    gm_controlled,
                    actor.get("improvised_turn"),
                    actor.get("secret_goal", ""),
                    actor.get("goal_result"),
                ),
            ).lastrowid
            actor_map[actor["id"]] = new_id

        cap_map: dict[int, int] = {}
        for cap in data.get("capabilities", []):
            new_id = connection.execute(
                """INSERT INTO capabilities (
                       scenario_id, actor_id, name, text, kind, value, uses, deck,
                       in_hand, improvised_turn
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    scenario_id,
                    _map_id(actor_map, cap["actor_id"], "aktör"),
                    cap["name"],
                    cap.get("text", ""),
                    cap["kind"],
                    cap["value"],
                    cap.get("uses"),
                    cap.get("deck", "core"),
                    int(bool(cap.get("in_hand", 1))),
                    cap.get("improvised_turn"),
                ),
            ).lastrowid
            cap_map[cap["id"]] = new_id

        token_map: dict[int, int] = {}
        for token in data.get("tokens", []):
            new_id = connection.execute(
                """INSERT INTO tokens (
                       scenario_id, actor_id, label, x, y, confirmed,
                       start_x, start_y, start_confirmed, improvised_turn
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    scenario_id,
                    _map_id(actor_map, token.get("actor_id"), "aktör"),
                    token["label"],
                    token["x"],
                    token["y"],
                    int(bool(token.get("confirmed", 1))),
                    token.get("start_x", token["x"]),
                    token.get("start_y", token["y"]),
                    int(bool(token.get("start_confirmed", token.get("confirmed", 1)))),
                    token.get("improvised_turn"),
                ),
            ).lastrowid
            token_map[token["id"]] = new_id

        card_map: dict[int, int] = {}
        for card in data.get("cards", []):
            new_id = connection.execute(
                """INSERT INTO cards (
                       scenario_id, title, text, modifier, actor_id, drawn_turn, improvised_turn
                   ) VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    scenario_id,
                    card["title"],
                    card["text"],
                    card.get("modifier", 0),
                    _map_id(actor_map, card.get("actor_id"), "aktör"),
                    card.get("drawn_turn"),
                    card.get("improvised_turn"),
                ),
            ).lastrowid
            card_map[card["id"]] = new_id

        # Steg 1 för fakta: skapa utan action-koppling, koppla efter att handlingarna skapats.
        fact_map: dict[int, int] = {}
        facts_data = data.get("facts", [])
        for fact in facts_data:
            new_id = connection.execute(
                """INSERT INTO facts (scenario_id, text, created_turn, revoked_turn)
                   VALUES (?, ?, ?, ?)""",
                (
                    scenario_id,
                    fact["text"],
                    fact["created_turn"],
                    fact.get("revoked_turn"),
                ),
            ).lastrowid
            fact_map[fact["id"]] = new_id

        indicator_map: dict[int, int] = {}
        for ind in data.get("indicators", []):
            new_id = connection.execute(
                """INSERT INTO indicators (
                       scenario_id, name, description, min_value, max_value,
                       start_value, value, higher_is_better
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    scenario_id,
                    ind["name"],
                    ind.get("description", ""),
                    ind.get("min_value", 0),
                    ind.get("max_value", 10),
                    ind["start_value"],
                    ind["value"],
                    int(bool(ind.get("higher_is_better", 1))),
                ),
            ).lastrowid
            indicator_map[ind["id"]] = new_id

        action_map: dict[int, int] = {}
        for act in data.get("actions", []):
            new_id = connection.execute(
                """INSERT INTO actions (
                       scenario_id, actor_id, turn, description, desired_result, pro_arguments,
                       counter_arguments, supporting_fact_ids, chosen_capability_ids,
                       coordinated_with_actor_id, coordination_modifier, modifier,
                       argument_modifier, card_modifier, ability_modifier, roll, success,
                       gm_modifier, forced_outcome, lapsed, own_dice, assessment, narrative
                   ) VALUES (
                       ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                   )""",
                (
                    scenario_id,
                    _map_id(actor_map, act["actor_id"], "aktör"),
                    act["turn"],
                    act["description"],
                    act.get("desired_result", ""),
                    act.get("pro_arguments", ""),
                    act.get("counter_arguments", ""),
                    _map_id_list(act.get("supporting_fact_ids", "[]"), fact_map, "faktum"),
                    _map_id_list(act.get("chosen_capability_ids", "[]"), cap_map, "förmågekort"),
                    _map_id(actor_map, act.get("coordinated_with_actor_id"), "samordning"),
                    act.get("coordination_modifier", 0),
                    act.get("modifier"),
                    act.get("argument_modifier"),
                    act.get("card_modifier"),
                    act.get("ability_modifier"),
                    act.get("roll"),
                    act.get("success"),
                    act.get("gm_modifier", 0),
                    act.get("forced_outcome"),
                    int(bool(act.get("lapsed", 0))),
                    int(bool(act.get("own_dice", 0))),
                    _remap_assessment(act.get("assessment"), cap_map),
                    act.get("narrative", ""),
                ),
            ).lastrowid
            action_map[act["id"]] = new_id

        # Steg 2 för fakta: återställ kopplingar till källhandling och upphävande handling.
        for fact in facts_data:
            source_id = _map_id(action_map, fact.get("source_action_id"), "handling")
            revoked_by = _map_id(action_map, fact.get("revoked_by_action_id"), "handling")
            if source_id is not None or revoked_by is not None:
                connection.execute(
                    """UPDATE facts SET source_action_id = ?, revoked_by_action_id = ?
                       WHERE id = ?""",
                    (source_id, revoked_by, fact_map[fact["id"]]),
                )

        for ac in data.get("action_capabilities", []):
            connection.execute(
                """INSERT INTO action_capabilities (action_id, capability_id, value, free)
                   VALUES (?, ?, ?, ?)""",
                (
                    _map_id(action_map, ac["action_id"], "handling"),
                    _map_id(cap_map, ac["capability_id"], "förmågekort"),
                    ac["value"],
                    int(bool(ac.get("free", 0))),
                ),
            )

        for pc in data.get("player_counters", []):
            connection.execute(
                """INSERT INTO player_counters (action_id, actor_id, text, created_at)
                   VALUES (?, ?, ?, ?)""",
                (
                    _map_id(action_map, pc["action_id"], "handling"),
                    _map_id(actor_map, pc["actor_id"], "aktör"),
                    pc["text"],
                    pc["created_at"],
                ),
            )

        for move in data.get("moves", []):
            connection.execute(
                """INSERT INTO moves (scenario_id, token_id, action_id, turn, from_zone, to_zone)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    scenario_id,
                    _map_id(token_map, move["token_id"], "markör"),
                    _map_id(action_map, move.get("action_id"), "handling"),
                    move["turn"],
                    move["from_zone"],
                    move["to_zone"],
                ),
            )

        for ann in data.get("map_annotations", []):
            connection.execute(
                """INSERT INTO map_annotations
                       (scenario_id, kind, x1, y1, x2, y2, color, label, created_turn)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    scenario_id,
                    ann["kind"],
                    ann["x1"],
                    ann["y1"],
                    ann["x2"],
                    ann["y2"],
                    ann["color"],
                    ann.get("label", ""),
                    ann.get("created_turn", 1),
                ),
            )

        for change in data.get("indicator_changes", []):
            connection.execute(
                """INSERT INTO indicator_changes (indicator_id, turn, action_id, delta, reason)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    _map_id(indicator_map, change["indicator_id"], "indikator"),
                    change["turn"],
                    _map_id(action_map, change.get("action_id"), "handling"),
                    change["delta"],
                    change["reason"],
                ),
            )

        for item in data.get("gm_interventions", []):
            connection.execute(
                """INSERT INTO gm_interventions
                       (scenario_id, turn, kind, action_id, payload, reason, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    scenario_id,
                    item["turn"],
                    item["kind"],
                    _map_id(action_map, item.get("action_id"), "handling"),
                    _remap_intervention_payload(
                        item.get("payload", "{}"), actor_map, action_map, token_map, card_map
                    ),
                    item["reason"],
                    item["created_at"],
                ),
            )

        insight_map: dict[int, int] = {}
        for ins in data.get("insights", []):
            new_id = connection.execute(
                """INSERT INTO insights (scenario_id, turn, action_id, kind, text, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    scenario_id,
                    ins["turn"],
                    _map_id(action_map, ins.get("action_id"), "handling"),
                    ins["kind"],
                    ins["text"],
                    ins["created_at"],
                ),
            ).lastrowid
            insight_map[ins["id"]] = new_id

        for note in data.get("gm_notes", []):
            connection.execute(
                """INSERT INTO gm_notes (scenario_id, turn, text, created_at)
                   VALUES (?, ?, ?, ?)""",
                (scenario_id, note.get("turn"), note["text"], note["created_at"]),
            )

        for refl in data.get("reflections", []):
            connection.execute(
                """INSERT INTO reflections
                       (scenario_id, actor_id, intent, beliefs, surprise, excluded, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    scenario_id,
                    _map_id(actor_map, refl["actor_id"], "aktör"),
                    refl.get("intent", ""),
                    _remap_beliefs(refl.get("beliefs", "[]"), actor_map),
                    refl.get("surprise", ""),
                    int(bool(refl.get("excluded", 0))),
                    refl["updated_at"],
                ),
            )

        for item in data.get("action_items", []):
            connection.execute(
                """INSERT INTO action_items
                       (scenario_id, text, owner_role, priority, insight_id, lesson,
                        from_ai, turns, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    scenario_id,
                    item["text"],
                    item["owner_role"],
                    item["priority"],
                    _map_id(insight_map, item.get("insight_id"), "insikt"),
                    item.get("lesson", ""),
                    int(bool(item.get("from_ai", 0))),
                    item.get("turns", "[]"),
                    item["created_at"],
                ),
            )

        for analysis in data.get("ai_analyses", []):
            connection.execute(
                """INSERT INTO ai_analyses
                       (scenario_id, part, actor_id, text, turns, status, edited,
                        removed, model, cost, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    scenario_id,
                    analysis["part"],
                    _map_id(actor_map, analysis.get("actor_id"), "aktör"),
                    analysis["text"],
                    analysis.get("turns", "[]"),
                    analysis.get("status", "utkast"),
                    int(bool(analysis.get("edited", 0))),
                    int(analysis.get("removed", 0)),
                    analysis["model"],
                    analysis["cost"],
                    analysis["created_at"],
                ),
            )

        mark_changed(connection, scenario_id)
        return scenario_id
    except BackupError:
        raise
    except (KeyError, TypeError, ValueError, sqlite3.IntegrityError) as error:
        raise BackupError(f"Säkerhetskopian är ofullständig eller skadad ({error})") from error

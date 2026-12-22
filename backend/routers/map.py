"""Kartmallarna, egna kartbilder, och kartans markörer: lägga till, flytta, bekräfta och dölja."""

import io
import secrets

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response
from PIL import Image, UnidentifiedImageError

from db import insert_token, mark_changed, open_db
from models import (
    MAX_ANNOTATIONS,
    MapAnnotation,
    MapAnnotationCreate,
    MapImage,
    Token,
    TokenCreate,
    TokenUpdate,
)
from queries import (
    fetch_actions,
    fetch_actor,
    fetch_annotation,
    fetch_decided_ids,
    fetch_scenario,
    fetch_token,
    fetch_turn_actions,
    fetch_zones,
    has_map,
)
from roles import FACILITATORS, GM_ONLY, CurrentRole, require_own_scenario
from rules import (
    RuleCheck,
    log_intervention,
    require_feature,
    require_move_action,
    require_move_allowed,
)
from zones import MAP_TEMPLATES, MapTemplate, zone_name

router = APIRouter()

MAX_MAP_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB


def detect_image_mime(data: bytes) -> str | None:
    """agy: Kontrollerar filens riktiga filhuvud (magic bytes). Tillåter aldrig SVG."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


@router.get("/api/map-templates")
def list_map_templates() -> list[MapTemplate]:
    """Kartorna som ett scenario kan ha, med platserna på varje karta."""
    return list(MAP_TEMPLATES.values())


@router.post("/api/map-images", status_code=201, dependencies=GM_ONLY)
async def upload_map_image(request: Request) -> MapImage:
    """agy: Laddar upp en egen kartbild (PNG, JPG eller WebP, högst 5 MB)."""
    chunks = bytearray()
    async for part in request.stream():
        chunks.extend(part)
        if len(chunks) > MAX_MAP_IMAGE_BYTES:
            raise HTTPException(status_code=400, detail="Bilden är för stor, högst 5 MB")
    data = bytes(chunks)
    if not data:
        raise HTTPException(status_code=400, detail="Bildfilen är tom")
    mime = detect_image_mime(data)
    if mime is None:
        raise HTTPException(
            status_code=400,
            detail="Filtypen stöds inte. Välj en PNG-, JPG- eller WebP-bild (inte SVG)",
        )
    try:
        with Image.open(io.BytesIO(data)) as verified:
            verified.verify()
    except (UnidentifiedImageError, OSError, ValueError) as error:
        raise HTTPException(
            status_code=400,
            detail="Bildfilen gick inte att läsa. Välj en giltig PNG-, JPG- eller WebP-bild",
        ) from error
    image_id = secrets.token_hex(8)
    with open_db() as connection:
        connection.execute(
            "INSERT INTO map_images (id, mime_type, data) VALUES (?, ?, ?)",
            (image_id, mime, data),
        )
    return MapImage(id=image_id, url=f"/api/map-images/{image_id}", mime_type=mime)


@router.get("/api/map-images/{image_id}")
def get_map_image(image_id: str) -> Response:
    """agy: Hämtar en uppladdad kartbild. Öppen för projektor och spelare, precis som kartmallarna."""
    with open_db() as connection:
        row = connection.execute(
            "SELECT mime_type, data FROM map_images WHERE id = ?", (image_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Kartbilden finns inte")
    return Response(content=bytes(row["data"]), media_type=row["mime_type"])


@router.post("/api/scenarios/{scenario_id}/tokens", status_code=201, dependencies=GM_ONLY)
def create_token(scenario_id: int, token: TokenCreate) -> Token:
    """Improviserar en markör mitt i spelet. Den hör bara till omgången."""
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        if not token.confirmed:
            require_feature(scenario, "hidden_tokens")
        if token.actor_id is not None:
            fetch_actor(connection, scenario_id, token.actor_id)
        if not has_map(connection, scenario_id):
            raise HTTPException(status_code=400, detail="Omgången spelas utan karta i appen")
        token_id = insert_token(
            connection,
            scenario_id,
            **token.model_dump(exclude={"reason"}),
            improvised_turn=scenario["current_turn"],
        )
        zone = zone_name(fetch_zones(connection, scenario_id), token.x, token.y)
        # Med token_id följer ingreppet markörens synlighet, se visible_interventions.
        log_intervention(
            connection,
            scenario,
            "improviserat",
            token.reason,
            f"Ny markör: {token.label}, {zone}",
            token_id=token_id,
        )
        mark_changed(connection, scenario_id)
        return Token(**fetch_token(connection, token_id))


@router.patch("/api/tokens/{token_id}", dependencies=FACILITATORS)
def update_token(token_id: int, update: TokenUpdate, role: CurrentRole) -> Token:
    """Flyttar en markör på kartan. Byter den zon efter uppställningen loggas det."""
    with open_db() as connection:
        token = fetch_token(connection, token_id)
        require_own_scenario(role, token["scenario_id"])
        scenario = fetch_scenario(connection, token["scenario_id"])
        # Uppställning: innan spelets första handling är sparad får allt flyttas fritt.
        setup = not fetch_actions(connection, scenario["id"])
        # I steg 1 (Läget) innan någon handling lagts i det nya draget får neutrala markörer
        # (t.ex. drivande olja eller väghinder från händelsekort) flyttas utan regelbrott.
        neutral_situation = (
            token["actor_id"] is None
            and update.action_id is None
            and not fetch_turn_actions(connection, scenario["id"], scenario["current_turn"])
        )
        rules = RuleCheck(update, role)
        if (not setup and not neutral_situation) or update.action_id is not None:
            decided_ids = fetch_decided_ids(connection, scenario)
            require_move_action(decided_ids, update.action_id)
            rules.check(require_move_allowed, decided_ids)
        rules.enforce()
        rules.log(connection, scenario, update.action_id, token_id=token_id)

        connection.execute(
            "UPDATE tokens SET x = ?, y = ? WHERE id = ?", (update.x, update.y, token_id)
        )
        zones = fetch_zones(connection, scenario["id"])
        from_zone = zone_name(zones, token["x"], token["y"])
        to_zone = zone_name(zones, update.x, update.y)
        if not setup and from_zone != to_zone:
            connection.execute(
                """INSERT INTO moves (scenario_id, token_id, action_id, turn, from_zone, to_zone)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    scenario["id"],
                    token_id,
                    update.action_id,
                    scenario["current_turn"],
                    from_zone,
                    to_zone,
                ),
            )
        mark_changed(connection, scenario["id"])
        return Token(**fetch_token(connection, token_id))


@router.post("/api/tokens/{token_id}/confirm", dependencies=FACILITATORS)
def confirm_token(token_id: int, role: CurrentRole) -> Token:
    """Visar markören, och dess tidigare förflyttningar, för alla."""
    return set_confirmed(token_id, True, role)


@router.post("/api/tokens/{token_id}/hide", dependencies=FACILITATORS)
def hide_token(token_id: int, role: CurrentRole) -> Token:
    """Döljer markören för alla utom spelledaren, sekreteraren och ägaren."""
    return set_confirmed(token_id, False, role)


def set_confirmed(token_id: int, confirmed: bool, role: CurrentRole) -> Token:
    with open_db() as connection:
        token = fetch_token(connection, token_id)
        require_own_scenario(role, token["scenario_id"])
        if not confirmed:
            require_feature(fetch_scenario(connection, token["scenario_id"]), "hidden_tokens")
        connection.execute("UPDATE tokens SET confirmed = ? WHERE id = ?", (confirmed, token_id))
        mark_changed(connection, token["scenario_id"])
        return Token(**fetch_token(connection, token_id))


@router.post("/api/scenarios/{scenario_id}/annotations", status_code=201, dependencies=FACILITATORS)
def create_annotation(
    scenario_id: int, annotation: MapAnnotationCreate, role: CurrentRole
) -> MapAnnotation:
    """agy: Sparar en taktisk ritning (pil, linje, område eller kryss) på kartan."""
    require_own_scenario(role, scenario_id)
    with open_db() as connection:
        scenario = fetch_scenario(connection, scenario_id)
        if not has_map(connection, scenario_id):
            raise HTTPException(status_code=400, detail="Omgången spelas utan karta i appen")
        count = connection.execute(
            "SELECT COUNT(*) FROM map_annotations WHERE scenario_id = ?", (scenario_id,)
        ).fetchone()[0]
        if count >= MAX_ANNOTATIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Högst {MAX_ANNOTATIONS} ritningar på kartan samtidigt. Ta bort en gammal först.",
            )
        cursor = connection.execute(
            """INSERT INTO map_annotations
               (scenario_id, kind, x1, y1, x2, y2, color, label, created_turn)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                scenario_id,
                annotation.kind,
                annotation.x1,
                annotation.y1,
                annotation.x2,
                annotation.y2,
                annotation.color,
                annotation.label,
                scenario["current_turn"],
            ),
        )
        mark_changed(connection, scenario_id)
        return MapAnnotation(**fetch_annotation(connection, cursor.lastrowid))


@router.delete("/api/annotations/{annotation_id}", dependencies=FACILITATORS)
def delete_annotation(annotation_id: int, role: CurrentRole) -> MapAnnotation:
    """agy: Tar bort en enskild kartritning."""
    with open_db() as connection:
        row = fetch_annotation(connection, annotation_id)
        require_own_scenario(role, row["scenario_id"])
        deleted = MapAnnotation(**row)
        connection.execute("DELETE FROM map_annotations WHERE id = ?", (annotation_id,))
        mark_changed(connection, deleted.scenario_id)
        return deleted


@router.delete("/api/scenarios/{scenario_id}/annotations", dependencies=FACILITATORS)
def clear_annotations(scenario_id: int, role: CurrentRole) -> list[MapAnnotation]:
    """agy: Rensar alla kartritningar i omgången."""
    require_own_scenario(role, scenario_id)
    with open_db() as connection:
        fetch_scenario(connection, scenario_id)
        connection.execute("DELETE FROM map_annotations WHERE scenario_id = ?", (scenario_id,))
        mark_changed(connection, scenario_id)
        return []

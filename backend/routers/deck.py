"""Bildleken: samma innehåll till presentationen, PowerPoint och Markdown. Bara för spelledaren."""

from typing import Literal

from fastapi import APIRouter, HTTPException, Response

from ai_log import count_run_agreement
from db import open_db
from deck import build_deck
from deck_export import to_markdown, to_pptx
from models import Deck
from queries import fetch_analysis, fetch_scenario
from roles import GM, GM_ONLY
from routers.scenarios import get_report

router = APIRouter()

# Källorna som ska med i leken, i den ordning de visas.
Include = Literal[
    "data", "players", "ai", "data,players", "data,ai", "players,ai", "data,players,ai"
]
PPTX_TYPE = "application/vnd.openxmlformats-officedocument.presentationml.presentation"


@router.get("/api/scenarios/{scenario_id}/deck", dependencies=GM_ONLY)
def get_deck(scenario_id: int, include: Include = "data") -> Deck:
    """Bilderna, med samma filter som rapporten. Av AI-analysen kommer bara godkända delar med, och av
    spelarnas svar bara de som inte är uteslutna."""
    sources = tuple(include.split(","))
    report = get_report(scenario_id, GM)
    with open_db() as connection:
        note = fetch_scenario(connection, scenario_id)["method_note"]
        agreement = count_run_agreement(connection, scenario_id)
        parts = fetch_analysis(connection, scenario_id)
    if "ai" in sources and not any(part.status == "godkänd" for part in parts):
        raise HTTPException(status_code=400, detail="Godkänn minst en del av AI-analysen först")
    if "players" in sources and all(answer.excluded for answer in report.reflections):
        detail = "Spelarnas svar går att visa när målen är avslöjade och någon har svarat"
        raise HTTPException(status_code=400, detail=detail)
    return build_deck(report, note, agreement, sources, parts)


@router.get("/api/scenarios/{scenario_id}/deck.pptx", dependencies=GM_ONLY)
def get_deck_as_pptx(scenario_id: int, include: Include = "data") -> Response:
    content = to_pptx(get_deck(scenario_id, include))
    headers = {"Content-Disposition": "attachment; filename=analys.pptx"}
    return Response(content, media_type=PPTX_TYPE, headers=headers)


@router.get("/api/scenarios/{scenario_id}/deck.md", dependencies=GM_ONLY)
def get_deck_as_markdown(scenario_id: int, include: Include = "data") -> Response:
    content = to_markdown(get_deck(scenario_id, include))
    headers = {"Content-Disposition": "attachment; filename=analys.md"}
    return Response(content, media_type="text/markdown; charset=utf-8", headers=headers)

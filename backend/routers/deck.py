"""Bildleken: samma innehåll till presentationen, PowerPoint och Markdown. Bara för spelledaren."""

from typing import Literal

from fastapi import APIRouter, HTTPException, Response

from ai_log import count_run_agreement
from db import open_db
from deck import add_analysis, build_deck
from deck_export import to_markdown, to_pptx
from models import Deck
from queries import fetch_analysis, fetch_scenario
from roles import GM, GM_ONLY
from routers.scenarios import get_report

router = APIRouter()

Include = Literal["data", "data,ai", "ai"]  # källorna som ska med i leken
PPTX_TYPE = "application/vnd.openxmlformats-officedocument.presentationml.presentation"


@router.get("/api/scenarios/{scenario_id}/deck", dependencies=GM_ONLY)
def get_deck(scenario_id: int, include: Include = "data") -> Deck:
    """Bilderna, med samma filter som rapporten. Av AI-analysen kommer bara godkända delar med."""
    report = get_report(scenario_id, GM)
    with open_db() as connection:
        note = fetch_scenario(connection, scenario_id)["method_note"]
        deck = build_deck(report, note, count_run_agreement(connection, scenario_id))
        if include == "data":
            return deck
        parts = fetch_analysis(connection, scenario_id)
    if not any(part.status == "godkänd" for part in parts):
        raise HTTPException(status_code=400, detail="Godkänn minst en del av AI-analysen först")
    return add_analysis(deck, parts, only_ai=include == "ai")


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

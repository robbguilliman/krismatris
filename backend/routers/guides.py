# agy
"""Guider som läses från projektets Markdown-filer: Ditt första spel och Spelarbladet."""

import re
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from db import open_db

ROOT = Path(__file__).resolve().parents[2]
HTML_COMMENT = re.compile(r"<!--.*?-->\s*", re.DOTALL)

router = APIRouter()


class GuideResponse(BaseModel):
    markdown: str


class PlayerSheetResponse(BaseModel):
    title: str
    question: str
    markdown: str


def read_guide_file(filename: str, root: Path = ROOT) -> str:
    """Läser en guidefil i projektroten och tar bort HTML-kommentarer."""
    path = root / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Guiden saknas")
    text = path.read_text(encoding="utf-8")
    return HTML_COMMENT.sub("", text).lstrip()


@router.get("/api/guides/first-game", response_model=GuideResponse)
def get_first_game_guide() -> GuideResponse:
    """Öppen läsning av FORSTA-SPELET.md för länken på startsidan."""
    return GuideResponse(markdown=read_guide_file("FORSTA-SPELET.md"))


@router.get("/api/scenarios/{scenario_id}/player-sheet", response_model=PlayerSheetResponse)
def get_player_sheet(scenario_id: int) -> PlayerSheetResponse:
    """Returnerar spelarbladet med bara titel och analysfråga, aldrig dolda mål eller koder."""
    with open_db() as connection:
        row = connection.execute(
            "SELECT title, question FROM scenarios WHERE id = ?",
            (scenario_id,),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Scenariot finns inte")
    return PlayerSheetResponse(
        title=row["title"],
        question=row["question"],
        markdown=read_guide_file("SPELARBLAD.md"),
    )

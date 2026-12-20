"""Visar den färdigbyggda webbsidan från samma port som API:et, så att appen blir ett enda program.

Under utveckling används Vite i stället, se README.md.
"""

import mimetypes
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.responses import Response
from starlette.types import Scope

DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"

# Windows läser filtyperna ur registret, där andra program kan ha skrivit fel. Med fel typ vägrar
# webbläsaren köra filen och sidan blir blank.
for file_type, ending in (
    ("text/javascript", ".js"),
    ("text/css", ".css"),
    ("image/svg+xml", ".svg"),
    ("audio/ogg", ".ogg"),
):
    mimetypes.add_type(file_type, ending)


class Website(StaticFiles):
    """Filerna i dist. Inget utanför mappen går att läsa."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        response = await super().get_response(path, scope)
        if not path.startswith("assets"):
            # Filerna i assets byter namn vid varje bygge. De andra gör inte det, så webbläsaren måste
            # fråga efter dem. Annars kan den visa en gammal sida efter en ny version.
            response.headers["Cache-Control"] = "no-cache"
        return response


def serve_website(app: FastAPI, dist: Path = DIST) -> None:
    """Läggs till sist, så att adresserna under /api går först. Utan dist händer inget.

    Appens sidor skiljs åt av det efter # i adressen. Därför räcker det med index.html på /.
    """
    if (dist / "index.html").exists():
        app.mount("/", Website(directory=dist, html=True), name="website")

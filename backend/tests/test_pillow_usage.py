"""Pillow 13.0.0 har en känd sårbarhet (CVE-2026-137940) som bara finns i ImageMath. Den undantas
i pip-audit (kontroll.yml) så länge appen aldrig använder ImageMath. Det här testet håller det sant."""

import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent


def test_backend_source_never_mentions_imagemath() -> None:
    hits = [
        path.relative_to(BACKEND)
        for path in BACKEND.rglob("*.py")
        if ".venv" not in path.parts
        and path.name != Path(__file__).name
        and "ImageMath" in path.read_text(encoding="utf-8")
    ]
    assert hits == []


def test_imagemath_is_not_loaded_when_the_app_starts() -> None:
    # I en egen process, så att andra tester inte påverkar vilka moduler som är laddade.
    code = "import sys, main, deck_export; print('PIL.ImageMath' in sys.modules)"
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=BACKEND, capture_output=True, text=True, check=True
    )
    assert result.stdout.strip().endswith("False")

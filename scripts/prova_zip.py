"""Provar zip-filen som en spelledare: packar upp, kör starta.bat utan internet och öppnar appen.

Körs av kontrollen på GitHub. På en egen Windows-dator, i projektets rot:

    backend/.venv/Scripts/python scripts/prova_zip.py release/krigsspelsledaren-1.0.zip 3.14
"""

import argparse
import hashlib
import os
import re
import subprocess
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

NOWHERE = "http://127.0.0.1:9/"  # ingen svarar där, så pip kan bara använda wheelhouse/
MAX_WAIT = 480  # sekunder. Första starten installerar paketen


def check_sum(target: Path) -> None:
    expected = target.with_suffix(".zip.sha256").read_text(encoding="utf-8").split()[0]
    if hashlib.sha256(target.read_bytes()).hexdigest() != expected:
        raise SystemExit("Kontrollsumman stämmer inte")


def start_app(folder: Path, python: str, log: Path) -> subprocess.Popen:
    """starta.bat provar py först. PY_PYTHON3 säger vilken version den ska välja."""
    environment = os.environ | {
        "PIP_INDEX_URL": NOWHERE,
        "PIP_RETRIES": "0",
        "PY_PYTHON3": python,
    }
    with log.open("wb") as output:
        return subprocess.Popen(
            ["cmd", "/c", str(folder / "starta.bat"), "--utan-webblasare"],
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.STDOUT,
        )


def wait_for_address(app: subprocess.Popen, log: Path) -> str:
    """Adressen som startfilen skriver ut, när den svarar."""
    deadline = time.monotonic() + MAX_WAIT
    while time.monotonic() < deadline and app.poll() is None:
        text = log.read_text(encoding="utf-8", errors="replace")
        if found := re.search(r"http://127\.0\.0\.1:\d+", text):
            try:
                read(found[0] + "/api/health")
                return found[0]
            except OSError:
                pass  # servern är inte uppe än
        time.sleep(0.5)
    raise SystemExit("Appen startade inte")


def read(address: str) -> str:
    with urllib.request.urlopen(address, timeout=5) as answer:
        return answer.read().decode()


def check_app(folder: Path, address: str, python: str, log: Path) -> None:
    page = read(address)
    script = re.search(r'src="(/assets/[^"]+\.js)"', page)
    if script is None or not read(address + script[1]):
        raise SystemExit("Webbsidan är tom")
    if "Västerö" not in read(address + "/api/templates"):
        raise SystemExit("Exempelscenariot saknas")
    used = (folder / "backend" / ".venv" / "installerat.txt").read_text(encoding="utf-8")
    if used.split()[0] != python:
        raise SystemExit(f"Appen startade med Python {used.split()[0]} och inte {python}")
    if "internet" in log.read_text(encoding="utf-8", errors="replace"):
        raise SystemExit("Paketen i zip-filen räckte inte, appen försökte hämta från internet")


def main() -> None:
    parser = argparse.ArgumentParser(description="Provar att zip-filen startar utan internet.")
    parser.add_argument("zip", type=Path)
    parser.add_argument("python", help="versionen som ska användas, till exempel 3.15")
    options = parser.parse_args()
    check_sum(options.zip)
    # Mellanslag och å, ä, ö i mappen, som i Windows på svenska.
    with tempfile.TemporaryDirectory(prefix="Ny mapp åäö ", ignore_cleanup_errors=True) as place:
        with zipfile.ZipFile(options.zip) as archive:
            archive.extractall(place)
        folder = Path(place) / options.zip.stem
        log = Path(place) / "fonstret.txt"
        app = start_app(folder, options.python, log)
        try:
            address = wait_for_address(app, log)
            check_app(folder, address, options.python, log)
        finally:
            # /T stoppar även Python, som startfilen har startat.
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(app.pid)], capture_output=True, check=False)
            print(log.read_text(encoding="utf-8", errors="replace"))
    print(f"Klart: zip-filen startade utan internet med Python {options.python}")


if __name__ == "__main__":
    main()

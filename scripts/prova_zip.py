"""Provar zip-filen som en spelledare på en helt ren Windows-dator:
packar upp, rensar systemets Python ur PATH, blockerar internet och kör starta.bat.

Körs av kontrollen på GitHub. På en egen Windows-dator, i projektets rot:

    backend/.venv/Scripts/python scripts/prova_zip.py release/krigsspelsledaren-1.7.zip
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

NOWHERE = "http://127.0.0.1:9/"  # ingen svarar där, så inget kan hämtas från internet
MAX_WAIT = 90  # sekunder (med inbäddad Python startar appen på några sekunder)


def check_sum(target: Path) -> None:
    expected = target.with_suffix(".zip.sha256").read_text(encoding="utf-8").split()[0]
    if hashlib.sha256(target.read_bytes()).hexdigest() != expected:
        raise SystemExit("Kontrollsumman stämmer inte")


def start_app(folder: Path, log: Path) -> subprocess.Popen:
    """Kör starta.bat helt utan systemets Python i PATH och utan internet."""
    system_root = os.environ.get("SystemRoot", r"C:\Windows")
    clean_path = f"{system_root}\\System32;{system_root}"
    environment = os.environ | {
        "PATH": clean_path,
        "PIP_INDEX_URL": NOWHERE,
        "PIP_RETRIES": "0",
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
        time.sleep(0.4)
    raise SystemExit("Appen startade inte")


def read(address: str) -> str:
    with urllib.request.urlopen(address, timeout=5) as answer:
        return answer.read().decode()


def check_app(folder: Path, address: str, log: Path) -> None:
    page = read(address)
    script = re.search(r'src="(/assets/[^"]+\.js)"', page)
    if script is None or not read(address + script[1]):
        raise SystemExit("Webbsidan är tom")
    templates = read(address + "/api/templates")
    if "Västerö" not in templates or "Almvik" not in templates:
        raise SystemExit("Inbyggda scenarier saknas")
    if (folder / "backend" / ".venv").exists():
        raise SystemExit("Appen skapade .venv i stället för att använda den inbäddade Python-miljön")
    if "internet" in log.read_text(encoding="utf-8", errors="replace"):
        raise SystemExit("Appen försökte hämta paket från internet")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Provar att zip-filen startar utan internet och utan systemets Python."
    )
    parser.add_argument("zip", type=Path)
    options = parser.parse_args()
    check_sum(options.zip)
    # Mellanslag och å, ä, ö i mappen, som i Windows på svenska.
    with tempfile.TemporaryDirectory(prefix="Ny mapp åäö ", ignore_cleanup_errors=True) as place:
        with zipfile.ZipFile(options.zip) as archive:
            archive.extractall(place)
        folder = Path(place) / options.zip.stem
        log = Path(place) / "fonstret.txt"
        started = time.monotonic()
        app = start_app(folder, log)
        try:
            address = wait_for_address(app, log)
            elapsed = time.monotonic() - started
            check_app(folder, address, log)
        finally:
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(app.pid)], capture_output=True, check=False
            )
            print(log.read_text(encoding="utf-8", errors="replace"))
    print(f"Klart: zip-filen startade utan Python på datorn och utan internet på {elapsed:.1f} s")


if __name__ == "__main__":
    main()

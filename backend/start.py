"""Startprogrammet bakom starta.bat och starta.command.

Det körs först med datorns egen Python, skapar .venv och installerar paketen. Sedan startar det sig själv
igen med Python ur .venv och kör appen. Därför får bara standardbiblioteket importeras högst upp.
"""

import argparse
import hashlib
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path
from urllib.parse import quote

from settings import read_setting, write_setting

BACKEND = Path(__file__).resolve().parent
ROOT = BACKEND.parent
VENV = BACKEND / ".venv"
EMBEDDED_PYTHON = ROOT / "python"  # agy: medföljande Python i Windows-zippen
REQUIREMENTS = BACKEND / "requirements.txt"
WHEELS = ROOT / "wheelhouse"  # paketen i zip-filen, så att första starten går utan internet
DIST = ROOT / "frontend" / "dist"
MIN_PYTHON = (3, 12)
PORTS = range(8000, 8011)
THIS_COMPUTER = "127.0.0.1"
NETWORK = "0.0.0.0"


class StartError(Exception):
    """Något som användaren själv kan rätta till. Texten visas i fönstret."""


# --- Första starten ---


def is_embedded() -> bool:
    """agy: True när appen körs med den inbäddade Python-miljön i zip-filen (alla paket redan klara)."""
    return (
        Path(sys.prefix).resolve() == EMBEDDED_PYTHON.resolve()
        and (EMBEDDED_PYTHON / "inbaddad.txt").exists()
    )


def venv_python(venv: Path) -> Path:
    if sys.platform == "win32":
        return venv / "Scripts" / "python.exe"
    return venv / "bin" / "python"


def install_mark() -> str:
    """Ändras när paketlistan eller Python byts. Då installeras paketen på nytt."""
    listed = hashlib.sha256(REQUIREMENTS.read_bytes()).hexdigest()
    return f"{sys.version_info.major}.{sys.version_info.minor} {listed}"


def prepare_venv(venv: Path = VENV) -> Path:
    """Skapar .venv och installerar paketen om det behövs. Svarar med dess Python."""
    python = venv_python(venv)
    mark = venv / "installerat.txt"  # skrivs sist, så att en avbruten installation görs om
    if works(python) and mark.exists() and mark.read_text(encoding="utf-8") == install_mark():
        return python
    print("Första starten: appen förbereds. Det kan ta några minuter.", flush=True)
    if not works(python):  # saknas, eller pekar på en Python som är borttagen
        clean = ["--clear"] if venv.exists() else []
        subprocess.run([sys.executable, "-m", "venv", *clean, str(venv)], check=True)
    install_packages(python)
    mark.write_text(install_mark(), encoding="utf-8")
    return python


def works(python: Path) -> bool:
    """Finns den, och är det samma version som nu?"""
    if not python.exists():
        return False
    ask = "import sys; print(sys.version_info[:2])"
    answer = subprocess.run([str(python), "-c", ask], capture_output=True, text=True, check=False)
    return answer.stdout.strip() == str(sys.version_info[:2])


def install_packages(python: Path) -> None:
    command = [str(python), "-m", "pip", "install", "--quiet", "--disable-pip-version-check"]
    listed = ["-r", str(REQUIREMENTS)]
    if WHEELS.exists():
        offline = [*command, "--no-index", "--find-links", str(WHEELS), *listed]
        if subprocess.run(offline, capture_output=True, check=False).returncode == 0:
            return
        print("Paketen i zip-filen passar inte den här datorn. Hämtar från internet.", flush=True)
    if subprocess.run([*command, *listed], check=False).returncode != 0:
        raise StartError(
            "Paketen gick inte att installera. Kontrollera att datorn har internet och försök igen."
        )


def ensure_gm_code(path: Path | None = None) -> str:
    """Koden ur .env. Saknas den skapas en stark kod som sparas där."""
    code = read_setting("GM_CODE", path)
    if not code:
        code = secrets.token_urlsafe(12)  # 16 tecken
        write_setting("GM_CODE", code, path)
    return code


# --- Starta ---


def is_busy(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(0.5)
        return probe.connect_ex((THIS_COMPUTER, port)) == 0


def find_port() -> int:
    """Den första lediga porten, så att ett annat program inte stoppar appen."""
    for port in PORTS:
        if not is_busy(port):
            return port
    raise StartError("Appen hittar ingen ledig port. Stäng andra program, eller starta om datorn.")


def start_url(port: int, code: str) -> str:
    """Adressen som loggar in spelledaren. Det efter # skickas aldrig till någon server."""
    return f"http://{THIS_COMPUTER}:{port}/#/start/{quote(code, safe='')}"


def open_when_ready(port: int, url: str) -> None:
    for _ in range(150):
        if is_busy(port):
            webbrowser.open(url)
            return
        time.sleep(0.2)


def run_app(with_players: bool, open_browser: bool) -> None:
    if str(BACKEND) not in sys.path:
        sys.path.insert(0, str(BACKEND))
    import uvicorn  # finns i .venv eller i inbäddad Python

    if not (DIST / "index.html").exists():
        raise StartError(
            "Webbsidan saknas (frontend/dist). Ladda ner zip-filen under Releases på GitHub, "
            "eller följ stegen för utvecklare i README.md."
        )
    code = ensure_gm_code()
    port = find_port()
    # Läses av /api/network, så att appen inte visar spelarlänkar som ingen kan öppna.
    os.environ["LOCAL_ONLY"] = "" if with_players else "1"
    os.environ["HIDE_DOCS"] = "1"  # sidan /docs är till för utvecklare
    print("\nKrigsspelsledaren startar. Webbläsaren öppnas av sig själv.")
    print(f"Adress på den här datorn: http://{THIS_COMPUTER}:{port}")
    if with_players:
        from roles import local_addresses

        for address in local_addresses():
            print(f"Adress för spelarna:      http://{address}:{port}")
        print("Alla i samma nätverk kan nå appen. Använd ett nätverk ni litar på.")
        print("Öppna Bjud in spelare i spelet. Där finns en länk och en QR-kod per spelare.")
    else:
        print("Bara den här datorn når appen. Ska spelare ansluta startar ni starta-med-spelare.")
    print("Stäng det här fönstret när ni är klara. Spelet är sparat.\n", flush=True)
    if open_browser:
        url = start_url(port, code)
        threading.Thread(target=open_when_ready, args=(port, url), daemon=True).start()
    host = NETWORK if with_players else THIS_COMPUTER
    uvicorn.run("main:app", host=host, port=port, log_level="warning")


def main() -> int:
    parser = argparse.ArgumentParser(description="Startar Krigsspelsledaren.")
    parser.add_argument("--med-spelare", action="store_true", help="öppna appen för nätverket")
    parser.add_argument("--utan-webblasare", action="store_true")
    options = parser.parse_args()
    try:
        if sys.version_info < MIN_PYTHON:
            wanted = ".".join(str(part) for part in MIN_PYTHON)
            raise StartError(
                f"Appen behöver Python {wanted} eller senare. Hämta den på https://www.python.org/downloads/"
            )
        if not is_embedded() and Path(sys.prefix).resolve() != VENV.resolve():
            python = prepare_venv()
            return subprocess.call([str(python), str(Path(__file__).resolve()), *sys.argv[1:]])
        run_app(options.med_spelare, not options.utan_webblasare)
    except StartError as error:
        print(f"\n{error}", flush=True)
        return 1
    except PermissionError:
        print("\nAppen får inte skriva i sin mapp. Flytta den till Dokument och försök igen.")
        return 1
    except KeyboardInterrupt:
        pass  # Ctrl+C är ett vanligt sätt att stänga
    return 0


if __name__ == "__main__":
    sys.exit(main())

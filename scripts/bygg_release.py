"""Bygger zip-filen som en spelledare laddar ner. Körs i projektets rot av den som ger ut en ny version:

    backend/.venv/Scripts/python scripts/bygg_release.py 1.7

Bara filer som finns i git tas med, plus den färdigbyggda webbsidan och en inbäddad Windows-Python
med alla beroenden färdiginstallerade. Därför behöver en spelledare på Windows varken installera
Python eller ha internet, och varken databasen, .env eller egna anteckningar kan följa med.
"""

import argparse
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# agy: Officiellt signerat Windows Embeddable Package från python.org (låst version + SHA-256).
EMBED_PYTHON_VERSION = "3.14.0"
EMBED_PYTHON_SHORT = "3.14"
EMBED_PYTHON_URL = (
    f"https://www.python.org/ftp/python/{EMBED_PYTHON_VERSION}/"
    f"python-{EMBED_PYTHON_VERSION}-embed-amd64.zip"
)
EMBED_PYTHON_SHA256 = "8d4d3590c10449d78aa4375f534e6d5f3027d67fdc362dd1a882279db6f90fdf"
EMBED_DIR = "python"

APP_FILES = (
    "starta.bat",
    "starta-med-spelare.bat",
    "starta.command",
    "starta-med-spelare.command",
    "README.md",
    "FORSTA-SPELET.md",  # agy
    "SPELARBLAD.md",  # agy
    "SPELREGLER.md",
    "SPELGUIDE.md",
    "SÄKERHET.md",
    "KOSTNADER.md",
    "LJUD.md",
    "LICENSE",
)
NOT_NEEDED = ("backend/tests/", "backend/requirements-dev.txt")
FORBIDDEN = (".env", "settings.json")  # en sista kontroll, om någon har lagt till dem i git
FORBIDDEN_ENDINGS = (".db", ".pyc")

READ_ME_FIRST = """KRIGSSPELSLEDAREN

1. Packa upp hela zip-filen, till exempel i Dokument.
2. Dubbelklicka på starta.bat. Python och alla paket följer med i mappen — inget behöver installeras.
   Webbläsaren öppnas efter några sekunder och ni är inloggade som spelledare.
   Varnar Windows: klicka på Mer information och Kör ändå.

Ska spelare ansluta med mobilen: dubbelklicka på starta-med-spelare.bat i stället, och öppna
Bjud in spelare i spelet. Frågar Windows om Python får använda nätverket, välj Tillåt.
På skol- eller jobbnätverk kan enheter ibland blockeras från att nå varandra — dela då internet
(hotspot) från en mobil och anslut datorn och spelarnas mobiler dit.

Stäng det svarta fönstret när ni är klara. Allt sparas i backend/wargame.db.

AI-hjälpen är valfri. Hela spelet fungerar utan AI. Vill du använda AI-hjälpen klickar du på
AI-inställningar längst upp på startsidan och klistrar in en API-nyckel från Anthropic
(console.anthropic.com).

Ser sidan konstig ut i webbläsaren (till exempel jättestora ikoner eller vita knappar längst ned)?
Det beror oftast på ett webbläsartillägg (särskilt i Firefox). Stäng av tillägget för sidan, eller
öppna adressen i ett privat/inkognito-fönster.

Ny version: stäng appen och kopiera backend/wargame.db och backend/.env från den gamla mappen till den nya.

Mac: starta.command och starta-med-spelare.command (kräver Python 3.12+ på Mac; inte provade på en riktig Mac).

Börja gärna med FORSTA-SPELET.md. Reglerna står i SPELREGLER.md och guiden för spelledaren i
SPELGUIDE.md. De är lättast att läsa på https://github.com/robbguilliman/krismatris
"""


def tracked_files(root: Path) -> list[str]:
    answer = subprocess.run(
        ["git", "-c", "core.quotepath=off", "ls-files", "-z"],
        cwd=root,
        capture_output=True,
        check=True,
    )
    return [name for name in answer.stdout.decode().split("\0") if name]


def pick_files(root: Path, tracked: list[str]) -> list[str]:
    """Filerna som ska med, som sökvägar från roten."""
    chosen = [
        name
        for name in tracked
        if name in APP_FILES or (name.startswith("backend/") and not name.startswith(NOT_NEEDED))
    ]
    for folder in ("frontend/dist", EMBED_DIR):
        chosen += [
            path.relative_to(root).as_posix()
            for path in sorted((root / folder).rglob("*"))
            if path.is_file()
        ]
    bad = [
        name
        for name in chosen
        if Path(name).name in FORBIDDEN or name.endswith(FORBIDDEN_ENDINGS)
    ]
    if bad:
        raise SystemExit(f"De här filerna får inte följa med: {', '.join(bad)}")
    return chosen


def write_zip(root: Path, names: list[str], target: Path) -> None:
    folder = target.stem  # allt ligger i en mapp, så att uppackningen inte sprider filerna
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(f"{folder}/LÄS MIG FÖRST.txt", READ_ME_FIRST.replace("\n", "\r\n"))
        for name in names:
            info = zipfile.ZipInfo.from_file(root / name, f"{folder}/{name}")
            info.compress_type = zipfile.ZIP_DEFLATED
            content = (root / name).read_bytes()
            if name.endswith(".bat"):
                content = content.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            if name.endswith(".command"):
                content = content.replace(b"\r\n", b"\n")
                info.create_system = 3  # Unix, annars läser Mac inte att filen får köras
                info.external_attr = 0o100755 << 16
            archive.writestr(info, content)


def write_checksum(target: Path) -> Path:
    """Summan visar att den nedladdade filen är samma som den som gavs ut."""
    total = hashlib.sha256(target.read_bytes()).hexdigest()
    path = target.with_suffix(".zip.sha256")
    path.write_text(f"{total}  {target.name}\n", encoding="utf-8", newline="\n")
    return path


def build_website(root: Path) -> None:
    npm = shutil.which("npm")
    if npm is None:
        raise SystemExit("Node.js behövs för att bygga webbsidan")
    subprocess.run([npm, "run", "build"], cwd=root / "frontend", check=True)


def fetch_embed_python() -> bytes:
    """agy: Hämtar det officiella Windows embeddable-paketet och verifierar SHA-256."""
    with urllib.request.urlopen(EMBED_PYTHON_URL, timeout=60) as response:
        data = response.read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != EMBED_PYTHON_SHA256:
        raise SystemExit(
            f"Kontrollsumman för {EMBED_PYTHON_URL} stämmer inte "
            f"(fick {digest}, väntade {EMBED_PYTHON_SHA256})"
        )
    return data


def prepare_embedded_python(root: Path, embed_zip_bytes: bytes | None = None) -> None:
    """agy: Skapar python/ med inbäddad Windows-Python och alla beroenden färdiginstallerade."""
    embed = root / EMBED_DIR
    shutil.rmtree(embed, ignore_errors=True)
    embed.mkdir(parents=True)

    raw = fetch_embed_python() if embed_zip_bytes is None else embed_zip_bytes
    with tempfile.TemporaryDirectory(prefix="embed_build_") as temp_dir:
        temp = Path(temp_dir)
        archive_path = temp / "python-embed.zip"
        archive_path.write_bytes(raw)
        with zipfile.ZipFile(archive_path) as archive:
            archive.extractall(embed)

        # Installera alla Windows-beroenden direkt in i python/Lib/site-packages utan .pyc-filer.
        site_packages = embed / "Lib" / "site-packages"
        site_packages.mkdir(parents=True, exist_ok=True)
        requirements = root / "backend" / "requirements.txt"
        wheels = temp / "wheels"
        wheels.mkdir()
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "download",
                "--quiet",
                "--only-binary=:all:",
                "--platform",
                "win_amd64",
                "--python-version",
                EMBED_PYTHON_SHORT,
                "-r",
                str(requirements),
                "-d",
                str(wheels),
            ],
            check=True,
        )
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "--quiet",
                "--no-index",
                "--find-links",
                str(wheels),
                "--no-compile",
                "--only-binary=:all:",
                "--platform",
                "win_amd64",
                "--python-version",
                EMBED_PYTHON_SHORT,
                "--implementation",
                "cp",
                "--target",
                str(site_packages),
                "-r",
                str(requirements),
            ],
            check=True,
        )

    # Städa bort ev. kvarvarande __pycache__ eller .pyc (t.ex. från paket utan --no-compile-stöd).
    for pyc in list(embed.rglob("*.pyc")):
        pyc.unlink(missing_ok=True)
    for cache_dir in list(embed.rglob("__pycache__")):
        shutil.rmtree(cache_dir, ignore_errors=True)

    # Konfigurera sökvägarna för den inbäddade Python-tolken så både site-packages och backend hittas.
    tag = EMBED_PYTHON_SHORT.replace(".", "")
    pth = embed / f"python{tag}._pth"
    pth.write_text(
        f"python{tag}.zip\n.\nLib\\site-packages\n..\\backend\nimport site\n",
        encoding="utf-8",
        newline="\n",
    )
    req_hash = hashlib.sha256((root / "backend" / "requirements.txt").read_bytes()).hexdigest()
    (embed / "inbaddad.txt").write_text(
        f"{EMBED_PYTHON_VERSION} {req_hash}\n", encoding="utf-8", newline="\n"
    )


def missing_embedded_packages(requirements: str, names: list[str]) -> list[str]:
    """agy: Kontrollerar att inbäddad python.exe, ._pth och varje låst paket finns i zip-filen."""
    missing = []
    if f"{EMBED_DIR}/python.exe" not in names:
        missing.append("python/python.exe")
    tag = EMBED_PYTHON_SHORT.replace(".", "")
    if f"{EMBED_DIR}/python{tag}._pth" not in names:
        missing.append(f"python/python{tag}._pth")
    dist_infos = {
        plain(Path(name).parent.name.split("-", 1)[0])
        for name in names
        if name.startswith(f"{EMBED_DIR}/Lib/site-packages/")
        and Path(name).parent.name.endswith(".dist-info")
    }
    for line in requirements.splitlines():
        package, _, version = line.strip().partition("==")
        if not version or line.startswith("#"):
            continue
        if plain(package) not in dist_infos:
            missing.append(f"{package} {version}")
    return missing


def plain(package: str) -> str:
    """python-pptx och python_pptx är samma paket."""
    return re.sub(r"[-_.]+", "-", package).lower()


def main() -> None:
    parser = argparse.ArgumentParser(description="Bygger zip-filen som spelledare laddar ner.")
    parser.add_argument("version", help="till exempel 1.7")
    version = parser.parse_args().version
    changed = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=no"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    if changed:
        raise SystemExit(
            f"Committa först, annars går det inte att säga vad som är i filen:\n{changed}"
        )
    build_website(ROOT)
    prepare_embedded_python(ROOT)
    target = ROOT / "release" / f"krigsspelsledaren-{version}.zip"
    target.parent.mkdir(exist_ok=True)
    names = pick_files(ROOT, tracked_files(ROOT))
    requirements = (ROOT / "backend" / "requirements.txt").read_text(encoding="utf-8")
    if missing := missing_embedded_packages(requirements, names):
        raise SystemExit(f"Delar saknas i inbäddad Python: {', '.join(missing)}")
    write_zip(ROOT, names, target)
    checksum = write_checksum(target)
    print(f"Klart: {target} ({target.stat().st_size / 1e6:.0f} MB)\nSumma: {checksum}")


if __name__ == "__main__":
    main()

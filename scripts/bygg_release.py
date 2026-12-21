"""Bygger zip-filen som en spelledare laddar ner. Körs i projektets rot av den som ger ut en ny version:

    backend/.venv/Scripts/python scripts/bygg_release.py 1.0

Bara filer som finns i git tas med, plus den färdigbyggda webbsidan och Python-paketen. Därför kan
varken databasen, .env eller egna anteckningar följa med.
"""

import argparse
import hashlib
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PYTHONS = ("3.14", "3.15")  # versionerna som startar utan internet. Ändras de ska README också ändras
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
2. Installera Python från https://www.python.org/downloads/ om datorn saknar det. Med 3.14 eller 3.15
   startar appen utan internet.
   Kryssa i "Add python.exe to PATH".
3. Dubbelklicka på starta.bat. Webbläsaren öppnas och ni är inloggade som spelledare.
   Varnar Windows: klicka på Mer information och Kör ändå. Första starten tar ett par minuter.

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

Mac: starta.command och starta-med-spelare.command. De är inte provade på en riktig Mac.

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
    for folder in ("frontend/dist", "wheelhouse"):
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


def download_packages(root: Path) -> None:
    """Alla paket för Windows. Andra datorer hämtar sina från internet."""
    wheels = root / "wheelhouse"
    shutil.rmtree(wheels, ignore_errors=True)
    requirements = root / "backend" / "requirements.txt"
    for python in PYTHONS:  # paket som passar båda versionerna hämtas bara en gång
        command = [sys.executable, "-m", "pip", "download", "--quiet", "--only-binary=:all:"]
        command += ["--platform", "win_amd64", "--python-version", python]
        command += ["-r", str(requirements), "-d", str(wheels)]
        subprocess.run(command, check=True)


def missing_wheels(requirements: str, names: list[str]) -> list[str]:
    """Paketen som saknas för någon Python-version, till exempel "pillow 13.0.0 för Python 3.15".
    names är filerna i zip-filen. Ett filnamn slutar på version, Python, abi och system."""
    wheels = []
    for name in names:
        if name.startswith("wheelhouse/") and name.endswith(".whl"):
            package, version, *_, python, _abi, system = Path(name).stem.split("-")
            wheels.append((plain(package), version, python.split("."), system))
    missing = []
    for line in requirements.splitlines():
        package, _, version = line.strip().partition("==")
        if not version or line.startswith("#"):
            continue
        for python in PYTHONS:
            fits = {"py3", "cp" + python.replace(".", "")}
            if not any(
                (package_found, version_found) == (plain(package), version)
                and fits & set(tags)
                and system in ("any", "win_amd64")
                for package_found, version_found, tags, system in wheels
            ):
                missing.append(f"{package} {version} för Python {python}")
    return missing


def plain(package: str) -> str:
    """python-pptx och python_pptx är samma paket."""
    return re.sub(r"[-_.]+", "-", package).lower()


def main() -> None:
    parser = argparse.ArgumentParser(description="Bygger zip-filen som spelledare laddar ner.")
    parser.add_argument("version", help="till exempel 1.0")
    version = parser.parse_args().version
    changed = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=no"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    if changed:
        raise SystemExit(f"Committa först, annars går det inte att säga vad som är i filen:\n{changed}")
    build_website(ROOT)
    download_packages(ROOT)
    target = ROOT / "release" / f"krigsspelsledaren-{version}.zip"
    target.parent.mkdir(exist_ok=True)
    names = pick_files(ROOT, tracked_files(ROOT))
    requirements = (ROOT / "backend" / "requirements.txt").read_text(encoding="utf-8")
    if missing := missing_wheels(requirements, names):
        raise SystemExit(f"Paket saknas i wheelhouse: {', '.join(missing)}")
    write_zip(ROOT, names, target)
    checksum = write_checksum(target)
    print(f"Klart: {target} ({target.stat().st_size / 1e6:.0f} MB)\nSumma: {checksum}")


if __name__ == "__main__":
    main()

"""Tester för startprogrammet, webbsidan från backend, QR-koderna och zip-filen."""

import re
import socket
import sys
import zipfile
from pathlib import Path

import pytest
from fastapi import FastAPI

import main
import roles
import start
from api_client import raw_request, request
from settings import read_setting
from website import serve_website

ROOT = Path(__file__).parents[2]
sys.path.append(str(ROOT / "scripts"))
import bygg_release  # noqa: E402  ligger utanför backend

GM = "spelledarens-kod"


@pytest.fixture
def website(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """En liten färdigbyggd webbsida, och en hemlig fil bredvid den."""
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<h1>Appen</h1>", encoding="utf-8")
    (dist / "assets" / "index-1.js").write_text("1", encoding="utf-8")
    (tmp_path / "hemlig.txt").write_text("hemligt", encoding="utf-8")
    app = FastAPI()
    for router in main.ROUTERS:
        app.include_router(router)
    serve_website(app, dist)
    monkeypatch.setattr(main, "app", app)
    return dist


# --- Webbsidan från samma port som API:et ---


def test_the_backend_shows_the_website_and_the_api(website: Path) -> None:
    assert raw_request("GET", "/") == (200, b"<h1>Appen</h1>")
    assert raw_request("GET", "/assets/index-1.js") == (200, b"1")
    assert request("GET", "/api/health")[0] == 200
    assert raw_request("GET", "/api/finns-inte")[0] == 404


@pytest.mark.parametrize("path", ["/../hemlig.txt", "/assets/../../hemlig.txt", "/..\\hemlig.txt"])
def test_files_outside_the_website_are_never_sent(website: Path, path: str) -> None:
    status, content = raw_request("GET", path)
    assert status == 404 and b"hemligt" not in content


def test_without_a_built_website_the_api_works_alone(tmp_path: Path) -> None:
    app = FastAPI()
    serve_website(app, tmp_path)
    assert "website" not in [getattr(route, "name", "") for route in app.routes]


# --- Spelledarkoden ---


def test_a_missing_code_is_created_once(tmp_path: Path) -> None:
    path = tmp_path / ".env"
    path.write_text("# Kommentar\nGM_CODE=\nANTHROPIC_API_KEY=nyckel\n", encoding="utf-8")
    code = start.ensure_gm_code(path)
    assert re.fullmatch(r"[\w-]{16,}", code)
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines == ["# Kommentar", f"GM_CODE={code}", "ANTHROPIC_API_KEY=nyckel"]
    assert start.ensure_gm_code(path) == code
    assert read_setting("GM_CODE", path) == code


def test_a_new_installation_gets_the_example_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("GM_CODE", raising=False)
    example = (ROOT / "backend" / ".env.example").read_text(encoding="utf-8")
    (tmp_path / ".env.example").write_text(example, encoding="utf-8")
    code = start.ensure_gm_code(tmp_path / ".env")
    expected = example.replace("\nGM_CODE=\n", f"\nGM_CODE={code}\n")
    assert (tmp_path / ".env").read_text(encoding="utf-8") == expected


def test_a_chosen_code_is_kept(tmp_path: Path) -> None:
    path = tmp_path / ".env"
    path.write_text("GM_CODE=storm-2026\n", encoding="utf-8")
    assert start.ensure_gm_code(path) == "storm-2026"
    assert path.read_text(encoding="utf-8") == "GM_CODE=storm-2026\n"


def test_the_code_is_after_the_hash_and_survives_special_characters() -> None:
    url = start.start_url(8001, "å /#%")
    assert url == "http://127.0.0.1:8001/#/start/%C3%A5%20%2F%23%25"


# --- Starta ---


def test_a_busy_port_is_skipped(monkeypatch: pytest.MonkeyPatch) -> None:
    with socket.socket() as other:
        other.bind(("127.0.0.1", 0))
        other.listen()
        busy = other.getsockname()[1]
        assert start.is_busy(busy)
        monkeypatch.setattr(start, "PORTS", [busy])
        with pytest.raises(start.StartError):
            start.find_port()


@pytest.mark.parametrize(
    ("with_players", "host", "local_only"), [(False, "127.0.0.1", "1"), (True, "0.0.0.0", "")]
)
def test_only_one_start_file_opens_the_network(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, with_players: bool, host: str, local_only: str
) -> None:
    import uvicorn

    started = []
    (tmp_path / "index.html").write_text("X", encoding="utf-8")
    monkeypatch.setenv("LOCAL_ONLY", "")
    monkeypatch.setattr(start, "DIST", tmp_path)
    monkeypatch.setattr(start, "ensure_gm_code", lambda: GM)
    monkeypatch.setattr(roles, "local_addresses", lambda: ["192.168.1.20"])
    monkeypatch.setattr(uvicorn, "run", lambda app, **options: started.append(options))
    start.run_app(with_players, open_browser=False)
    assert started[0]["host"] == host
    assert "reload" not in started[0]
    assert start.os.environ["LOCAL_ONLY"] == local_only


def test_the_start_files_exist_and_choose_the_right_network() -> None:
    for ending in ("bat", "command"):
        alone = (ROOT / f"starta.{ending}").read_text(encoding="utf-8")
        shared = (ROOT / f"starta-med-spelare.{ending}").read_text(encoding="utf-8")
        assert "start.py" in alone and "--med-spelare" not in alone
        assert "--med-spelare" in shared
    assert start.THIS_COMPUTER == "127.0.0.1"


def test_a_missing_website_is_explained(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(start, "DIST", tmp_path)
    with pytest.raises(start.StartError, match="Releases"):
        start.run_app(with_players=False, open_browser=False)


# --- QR-koden ---


def test_the_qr_code_is_drawn_for_the_gm(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    text = "http://192.168.1.20:8000/#/spela/abc"
    status, code = request("POST", "/api/qr", GM, {"text": text})
    assert status == 200
    assert code["path"].startswith("M4 4h1v1h-1z")  # hörnets mörka ruta, innanför den ljusa kanten
    assert code["size"] > 29
    assert request("POST", "/api/qr", GM, {"text": "x" * 301})[0] == 422


# --- Zip-filen ---


def test_the_zip_has_the_app_and_no_secrets(tmp_path: Path) -> None:
    root = tmp_path / "app"
    tracked = ["starta.bat", "starta.command", "README.md", "backend/main.py", "backend/tests/test_x.py"]
    local = ["backend/wargame.db", "backend/.env", "HISTORIK.md"]  # finns på disken men inte i git
    built = ["frontend/dist/index.html", "python/python.exe", "python/inbaddad.txt"]
    for name in [*tracked, *local, *built]:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(b"a\r\nb\n")
    target = tmp_path / "krigsspelsledaren-1.0.zip"
    bygg_release.write_zip(root, bygg_release.pick_files(root, tracked), target)
    with zipfile.ZipFile(target) as archive:
        names = {name.removeprefix("krigsspelsledaren-1.0/") for name in archive.namelist()}
        mac = archive.getinfo("krigsspelsledaren-1.0/starta.command")
        assert mac.external_attr >> 16 & 0o111  # filen får köras
        assert archive.read(mac) == b"a\nb\n"
        assert archive.read("krigsspelsledaren-1.0/starta.bat") == b"a\r\nb\r\n"
    expected = {*tracked, *built, "LÄS MIG FÖRST.txt"} - {"backend/tests/test_x.py"}
    assert names == expected
    total = bygg_release.write_checksum(target).read_text(encoding="utf-8").split()
    assert re.fullmatch(r"[0-9a-f]{64}", total[0]) and total[1] == target.name


@pytest.mark.parametrize("name", ["backend/.env", "backend/settings.json", "backend/spel.db"])
def test_a_secret_in_git_stops_the_build(tmp_path: Path, name: str) -> None:
    with pytest.raises(SystemExit):
        bygg_release.pick_files(tmp_path, [name])


def test_embedded_python_is_detected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    embed = tmp_path / "python"
    embed.mkdir()
    monkeypatch.setattr(start, "EMBEDDED_PYTHON", embed)
    monkeypatch.setattr(start.sys, "prefix", str(embed))
    assert start.is_embedded() is False
    (embed / "inbaddad.txt").write_text("3.14.0 ok\n", encoding="utf-8")
    assert start.is_embedded() is True


def test_the_zip_checks_embedded_python_and_packages(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Låtsas hämta inbäddad Python och paket, packar zip-filen och kontrollerar innehållet."""
    requirements = (ROOT / "backend" / "requirements.txt").read_text(encoding="utf-8")
    (tmp_path / "backend").mkdir()
    (tmp_path / "backend" / "requirements.txt").write_text(requirements, encoding="utf-8")

    # Bygg en minimal fejklad python-embed.zip
    fake_embed = tmp_path / "fake.zip"
    with zipfile.ZipFile(fake_embed, "w") as archive:
        archive.writestr("python.exe", b"MZ")
        archive.writestr("python314.zip", b"PK")

    def fake_pip(command: list[str], check: bool) -> None:
        if "install" in command:
            target_dir = Path(command[command.index("--target") + 1])
            for package, version in re.findall(r"^([\w-]+)==(.+)$", requirements, re.MULTILINE):
                dist = target_dir / f"{package.replace('-', '_')}-{version}.dist-info"
                dist.mkdir(parents=True, exist_ok=True)
                (dist / "METADATA").write_text(f"Name: {package}\n", encoding="utf-8")

    monkeypatch.setattr(bygg_release.subprocess, "run", fake_pip)
    bygg_release.prepare_embedded_python(tmp_path, embed_zip_bytes=fake_embed.read_bytes())
    target = tmp_path / "krigsspelsledaren-1.0.zip"
    bygg_release.write_zip(tmp_path, bygg_release.pick_files(tmp_path, []), target)
    with zipfile.ZipFile(target) as archive:
        names = [name.partition("/")[2] for name in archive.namelist()]
        pth = archive.read("krigsspelsledaren-1.0/python/python314._pth").decode("utf-8")
    assert "Lib\\site-packages" in pth and "..\\backend" in pth
    assert bygg_release.missing_embedded_packages(requirements, names) == []
    without = [name for name in names if "pillow" not in name.lower()]
    assert bygg_release.missing_embedded_packages(requirements, without) == ["pillow 13.0.0"]


def test_the_readme_explains_zero_install_on_windows() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "utan att installera Python" in readme or "Python följer med" in readme


def test_github_tests_the_zip_without_system_python() -> None:
    workflow = (ROOT / ".github" / "workflows" / "kontroll.yml").read_text(encoding="utf-8")
    assert "prova_zip.py release/krigsspelsledaren-kontroll.zip" in workflow


def test_every_listed_file_exists() -> None:
    assert [name for name in bygg_release.APP_FILES if not (ROOT / name).exists()] == []


def test_every_version_is_locked() -> None:
    for name in ("requirements.txt", "requirements-dev.txt"):
        lines = (ROOT / "backend" / name).read_text(encoding="utf-8").splitlines()
        packages = [line for line in lines if line and not line.startswith(("#", "-r"))]
        assert packages and all(re.fullmatch(r"[\w-]+==[\w.]+", line) for line in packages)

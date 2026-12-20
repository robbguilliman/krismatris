"""Tester för ljudfilerna: varje ljud har en fil, och varje fil har en känd licens."""

import re
from pathlib import Path

ROOT = Path(__file__).parents[2]
FOLDER = ROOT / "frontend" / "public" / "sounds"
CODE = (ROOT / "frontend" / "src" / "components" / "sounds.js").read_text(encoding="utf-8")

# dice: { ... file: 'tarning.ogg' blir {"dice": "tarning.ogg"}
SOUNDS = dict(re.findall(r"^  (\w+): \{\s*file: '([\w-]+\.ogg)'", CODE, re.MULTILINE))
FUNCTIONS = {
    "playDice",
    "playOutcome",
    "playCard",
    "playDrop",
    "playSubmitted",
    "playReveal",
    "playLock",
    "playNewTurn",
    "playIntervention",
}


def test_every_function_has_a_file() -> None:
    lines = dict(re.findall(r"^export const (play\w+) = (.+)$", CODE, re.MULTILINE))
    assert set(lines) == FUNCTIONS
    used = set()
    for function, line in lines.items():
        names = re.findall(r"'(\w+)'", line)
        assert names, function
        used.update(names)
    assert used == set(SOUNDS)
    assert len(re.findall(r"'(\w+)'", lines["playOutcome"])) == 2  # lyckat och misslyckat


def test_the_folder_has_exactly_the_files_in_the_code() -> None:
    assert {path.name for path in FOLDER.iterdir()} == set(SOUNDS.values())


def test_every_file_is_listed_as_cc0() -> None:
    lines = (ROOT / "LJUD.md").read_text(encoding="utf-8").splitlines()
    for path in FOLDER.iterdir():
        rows = [line for line in lines if line.startswith(f"| `{path.name}` |")]
        assert len(rows) == 1, path.name
        assert "| Kenney | CC0 |" in rows[0], path.name


def test_the_files_are_small() -> None:
    sizes = [path.stat().st_size for path in FOLDER.iterdir()]
    assert max(sizes) <= 60_000
    assert sum(sizes) <= 600_000


def test_the_source_packs_are_not_committed() -> None:
    assert "ljudkallor/" in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()

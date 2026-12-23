"""Mallar och omgångar. En mall är ett orört scenariopaket, en omgång är ett spelat scenario.

Inbyggda mallar kommer från filerna i backend/scenarios/. Egna mallar skapas med import.
"""

import re
import sqlite3
import unicodedata
from pathlib import Path

from pydantic import ValidationError

from db import EXAMPLE_PATH
from features import Mode
from packages import (
    PackageError,
    ScenarioPackage,
    create_scenario_from_package,
    describe_errors,
    parse_package,
)

BUILT_IN_DIR = EXAMPLE_PATH.parent
INTRO_KEY = EXAMPLE_PATH.stem  # mallen som passar första gången


class BuiltInTemplateExists(Exception):
    """En inbyggd mall går inte att ersätta med en import."""


def load_built_in_templates(
    connection: sqlite3.Connection, directory: Path = BUILT_IN_DIR
) -> None:
    """Läser in filerna på nytt vid varje start, så att de inbyggda mallarna följer git."""
    packages = {path.stem: parse_package(path.read_bytes()) for path in directory.glob("*.json")}
    for key, package in packages.items():
        make_room_for(connection, key)
        connection.execute(
            """INSERT INTO scenario_templates (key, title, package, built_in, intro)
               VALUES (:key, :title, :package, 1, :intro)
               ON CONFLICT (key) DO UPDATE
               SET title = :title, package = :package, built_in = 1, intro = :intro""",
            {
                "key": key,
                "title": package.title,
                "package": package.model_dump_json(),
                "intro": key == INTRO_KEY,
            },
        )
    # En fil som har tagits bort ur git ska inte ligga kvar som mall.
    for row in connection.execute(
        "SELECT key FROM scenario_templates WHERE built_in = 1"
    ).fetchall():
        if row["key"] not in packages:
            connection.execute("DELETE FROM scenario_templates WHERE key = ?", (row["key"],))


def make_room_for(connection: sqlite3.Connection, key: str) -> None:
    """Har en egen mall redan nyckeln som en ny inbyggd mall behöver får den egna byta nyckel."""
    row = connection.execute(
        "SELECT 1 FROM scenario_templates WHERE key = ? AND built_in = 0", (key,)
    ).fetchone()
    if row is None:
        return
    new_key = find_free_key(connection, key)
    connection.execute("UPDATE scenario_templates SET key = ? WHERE key = ?", (new_key, key))
    connection.execute(
        "UPDATE scenarios SET template_key = ? WHERE template_key = ?", (new_key, key)
    )


def make_key(title: str) -> str:
    """"Stormen över Västerö" blir stormen-over-vastero."""
    plain = unicodedata.normalize("NFKD", title.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-") or "mall"


def find_free_key(connection: sqlite3.Connection, key: str) -> str:
    """Nyckeln, eller nyckeln med ett nummer om den är upptagen."""
    taken = {row["key"] for row in connection.execute("SELECT key FROM scenario_templates")}
    candidate, number = key, 2
    while candidate in taken:
        candidate, number = f"{key}-{number}", number + 1
    return candidate


def require_own_title(connection: sqlite3.Connection, title: str) -> None:
    """En egen mall får inte heta som en inbyggd."""
    key = make_key(title)
    for row in connection.execute("SELECT key, title FROM scenario_templates WHERE built_in = 1"):
        if key in (row["key"], make_key(row["title"])):
            raise BuiltInTemplateExists(
                f"{row['title']} finns redan som inbyggd mall. Byt titel och försök igen."
            )


def save_template(connection: sqlite3.Connection, package: ScenarioPackage) -> str:
    """Sparar en egen mall och returnerar nyckeln. En mall skrivs aldrig över av en import."""
    require_own_title(connection, package.title)
    key = find_free_key(connection, make_key(package.title))
    connection.execute(
        "INSERT INTO scenario_templates (key, title, package) VALUES (?, ?, ?)",
        (key, package.title, package.model_dump_json()),
    )
    return key


def update_template(connection: sqlite3.Connection, key: str, package: ScenarioPackage) -> None:
    """Skriver över en egen mall. Nyckeln behålls, så omgångarna och AI-statistiken hänger kvar.
    Omgångar som redan är startade har sin egen kopia och ändras inte."""
    require_own_title(connection, package.title)
    connection.execute(
        "UPDATE scenario_templates SET title = ?, package = ? WHERE key = ?",
        (package.title, package.model_dump_json(), key),
    )


def read_template_package(template: sqlite3.Row) -> ScenarioPackage:
    try:
        return ScenarioPackage.model_validate_json(template["package"])
    except ValidationError as error:  # formatet kan ha ändrats sedan mallen sparades
        raise PackageError(describe_errors(error)) from error


def run_title(title: str, run_number: int) -> str:
    return f"{title}, omgång {run_number}"


def start_run(
    connection: sqlite3.Connection,
    template: sqlite3.Row,
    with_map: bool = True,
    mode: Mode | None = None,
) -> int:
    """Skapar en ny omgång från mallen och returnerar scenariots id. Utan mode gäller mallens
    förval. Utan karta skapas inga
    markörer, och då visas ingen karta. Zonerna finns kvar, så att platserna har namn."""
    package = read_template_package(template)
    if not with_map:
        package = package.model_copy(
            update={"tokens": [], "map_image_id": None, "map_overlay": "none"}
        )
    if mode is not None:
        package = package.model_copy(update={"default_mode": mode})
    scenario_id = create_scenario_from_package(connection, package)
    (last_number,) = connection.execute(
        "SELECT COALESCE(MAX(run_number), 0) FROM scenarios WHERE template_key = ?",
        (template["key"],),
    ).fetchone()
    connection.execute(
        "UPDATE scenarios SET title = ?, template_key = ?, run_number = ? WHERE id = ?",
        (
            run_title(template["title"], last_number + 1),
            template["key"],
            last_number + 1,
            scenario_id,
        ),
    )
    return scenario_id

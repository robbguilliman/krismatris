"""Hjälp för tester som behöver en spelomgång. Appen startar ingen omgång själv."""

import db
from features import Mode
from queries import fetch_template
from templates import load_built_in_templates, start_run

TITLE = db.read_example()["title"]


def start_vastero(mode: Mode = "full") -> int:
    """Läser in mallarna, startar en omgång av Västerö och returnerar scenariots id.

    I en tom databas får omgången id 1, och det är den omgången testerna menar med 1."""
    with db.open_db() as connection:
        load_built_in_templates(connection)
        return start_run(connection, fetch_template(connection, "vastero"), mode=mode)


def use_old_title() -> None:
    """Scenariot hette som mallen innan omgångarna fanns. Migreringen letar efter den titeln."""
    with db.open_db() as connection:
        connection.execute("UPDATE scenarios SET title = ? WHERE id = 1", (TITLE,))
        connection.execute("ALTER TABLE scenarios DROP COLUMN template_key")
        connection.execute("ALTER TABLE scenarios DROP COLUMN run_number")

"""Tester för scenariopaketen: importera, exportera och nollställa."""

import copy
import json
from contextlib import closing
from pathlib import Path

import pytest

import db
import roles
from api_client import player_codes, request
from packages import MAX_PACKAGE_BYTES, PackageError, parse_package
from vastero import start_vastero

GM = "spelledarens-kod"
IMPORT = "/api/scenarios/import"
TABLES = ("scenario_templates", "scenarios", "zones", "actors", "capabilities", "cards", "indicators", "facts", "tokens")

# Ett litet scenario med egna zoner. Markörerna saknar x och y, utom den sista.
PACKAGE = {
    "title": "Fabriken",
    "ai_background": "Hemligt AI-underlag",
    "ai_criteria": "Hemliga kriterier",
    "zones": [
        {"slot": "north", "name": "Skogen", "supports": "skydd"},
        {"slot": "center", "name": "Fabriken", "supports": "produktion"},
        {"slot": "bridge", "name": "Vägen", "supports": "transporter"},
    ],
    "actors": [
        {"name": "Ledningen", "secret_goal": "Dolt mål A", "color": "#112233"},
        {
            "name": "Facket",
            "color": "#445566",
            "capabilities": [{"name": "Strejk", "kind": "bonus", "value": 2}],
        },
    ],
    "event_cards": [{"title": "Brand", "text": "Det brinner.", "modifier": -2, "actor": "Facket"}],
    "indicators": [{"name": "Oro", "start_value": 3, "higher_is_better": False}],
    "start_facts": ["Porten är låst"],
    "tokens": [
        {"label": "Vakt", "actor": "Ledningen", "zone": "Fabriken"},
        {"label": "Ombud", "actor": "Facket", "zone": "Fabriken", "confirmed": False},
        {"label": "Båt", "x": 3, "y": 4},
    ],
}


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    db.init_db()
    start_vastero()


def gm(method: str, path: str, body: dict | None = None) -> dict | list:
    status, answer = request(method, path, GM, body)
    assert status in (200, 201), (path, answer)
    return answer


def start(package: dict) -> int:
    """Importerar paketet som mall och startar en omgång. Ger scenariots id."""
    key = gm("POST", IMPORT, package)["key"]
    return gm("POST", f"/api/templates/{key}/start")["id"]


def count_rows() -> dict[str, int]:
    with db.open_db() as connection:
        return {
            table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in TABLES
        }


def changed(path: str, value: object) -> dict:
    """PACKAGE med ett värde utbytt. path är till exempel "actors.1.color"."""
    package = copy.deepcopy(PACKAGE)
    *parents, last = [int(part) if part.isdigit() else part for part in path.split(".")]
    target = package
    for part in parents:
        target = target[part]
    target[last] = value
    return package


def test_import_creates_the_scenario() -> None:
    new_id = start(PACKAGE)
    scenario = gm("GET", f"/api/scenarios/{new_id}")
    assert scenario["revision"] > 0
    assert [zone["name"] for zone in scenario["zones"]] == ["Skogen", "Fabriken", "Vägen"]
    assert [(t["label"], t["x"], t["y"], t["confirmed"]) for t in scenario["tokens"]] == [
        ("Vakt", 58.5, 52.5, True),  # zonens mitt
        ("Ombud", 58.5, 60.5, False),  # under, så att båda namnen syns
        ("Båt", 3, 4, True),
    ]
    assert len(set(player_codes())) == 6


def test_export_and_import_give_the_same_start() -> None:
    for scenario_id in (1, start(PACKAGE)):
        first = gm("GET", f"/api/scenarios/{scenario_id}/package")
        copy_id = start(first | {"title": "Kopia"})
        assert gm("GET", f"/api/scenarios/{copy_id}/package") == (
            first | {"title": "Kopia"}
        )
    assert len(set(player_codes())) == len(player_codes())


def test_example_file_is_an_export() -> None:
    assert gm("GET", "/api/scenarios/1/package") == db.read_example() | {"default_mode": "full"}


def play(scenario_id: int) -> None:
    """Ett avgjort drag med allt som går att lägga till under spelet."""
    path = f"/api/scenarios/{scenario_id}"
    before = gm("GET", path)
    for actor in before["actors"]:
        body = {"actor_id": actor["id"], "description": "SPELAT handling"}
        gm("POST", path + "/actions", body)
    gm("POST", path + "/reveal-actions")
    actions = gm("GET", path)["actions"]
    codes = {i["actor_id"]: i["path"].split("/")[-1] for i in gm("GET", path + "/invites")}
    writer = codes[actions[0]["actor_id"]]
    counter = f"/api/actions/{actions[1]['id']}/counters"
    assert request("POST", counter, writer, {"text": "SPELAT nej"})[0] == 201
    outcome = {"forced_outcome": "success", "decision_reason": "SPELAT ingrepp"}
    for action in actions:
        gm("POST", f"/api/actions/{action['id']}/adjudicate", outcome)
    for token in before["tokens"]:
        gm("PATCH", f"/api/tokens/{token['id']}", {"x": 50, "y": 10})
        gm("POST", f"/api/tokens/{token['id']}/{'hide' if token['confirmed'] else 'confirm'}")
    gm("POST", path + "/insights", {"kind": "risk", "text": "SPELAT insikt"})
    gm("POST", path + "/facts", {"text": "SPELAT faktum"})
    gm("POST", f"/api/facts/{before['facts'][0]['id']}/revoke")
    change = {"delta": 2, "reason": "SPELAT ändring"}
    gm("POST", f"/api/indicators/{before['indicators'][0]['id']}/changes", change)
    gm("PATCH", path, {"conclusions": "SPELAT slutsats", "gm_notes": "SPELAT anteckning"})
    gm("POST", path + "/reveal-goals")
    gm("PATCH", f"/api/actors/{before['actors'][0]['id']}", {"goal_result": "delvis"})


def test_export_has_only_the_start() -> None:
    new_id = start(PACKAGE)
    for scenario_id in (1, new_id):
        path = f"/api/scenarios/{scenario_id}"
        before = gm("GET", path + "/package")
        play(scenario_id)
        after = gm("GET", path + "/package")
        assert after == before
        text = json.dumps(after, ensure_ascii=False)
        assert not [word for word in ("SPELAT", "access_code", *player_codes()) if word in text]


def test_export_keeps_what_the_gm_added() -> None:
    card = {"title": "Nytt kort", "text": "Text", "modifier": 2, "actor_id": 1}
    gm("POST", "/api/scenarios/1/cards", card)
    exported = gm("GET", "/api/scenarios/1/package")["event_cards"][-1]
    assert exported == {
        "title": "Nytt kort",
        "text": "Text",
        "modifier": 2,
        "actor": "Västerö kommun",
    }


def test_reset_restores_the_own_tokens() -> None:
    ids = (1, start(PACKAGE))
    for scenario_id in ids:
        path = f"/api/scenarios/{scenario_id}"
        before = gm("GET", path)
        play(scenario_id)
        assert gm("GET", path)["tokens"] != before["tokens"]
        gm("POST", path + "/reset")
        after = gm("GET", path)
        for field in ("tokens", "facts", "indicators", "cards_left", "moves"):
            assert after[field] == before[field], field


def test_own_zones_are_used_in_the_log_and_by_the_advisor(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prompts: list[str] = []

    def draft(prompt: str, success: bool) -> dict:
        prompts.append(prompt)
        return {"narrative": ""}

    monkeypatch.setattr("routers.ai.draft_narrative", draft)
    new_id = start(PACKAGE)
    play(new_id)
    scenario = gm("GET", f"/api/scenarios/{new_id}")
    assert [(move["from_zone"], move["to_zone"]) for move in scenario["moves"]] == [
        ("Fabriken", "Skogen"),
        ("Fabriken", "Skogen"),
        ("utanför zonerna", "Skogen"),
    ]
    gm("POST", f"/api/actions/{scenario['actions'][0]['id']}/narrative-draft")
    assert "Ombud (Facket): Skogen" in prompts[0]
    assert "Hemlig" not in prompts[0]
    report = gm("GET", f"/api/scenarios/{new_id}/report")
    assert report["zones"] == scenario["zones"]


def test_the_package_is_only_for_the_gm() -> None:
    new_id = start(PACKAGE)
    for code in (None, player_codes()[-1]):
        assert request("GET", f"/api/scenarios/{new_id}/package", code)[0] == 403
        assert request("POST", IMPORT, code, PACKAGE)[0] == 403
        for path in ("", "/report"):
            text = json.dumps(request("GET", f"/api/scenarios/{new_id}{path}", code)[1])
            assert "Hemlig" not in text


@pytest.mark.parametrize(
    ("package", "message"),
    [
        (changed("title", " "), "Titel: får inte vara tomt"),
        (changed("titel", "X"), "Titel: okänt fält"),
        (changed("ai_background", "x" * 20_001), "AI-bakgrund: högst 20000 tecken"),
        (changed("ai_criteria", "x" * 2_001), "AI-kriterier: högst 2000 tecken"),
        (changed("map_template", "moon"), "Kartmallen moon finns inte. Välj island, coast"),
        (changed("zones", PACKAGE["zones"][:2]), "Zoner: ange 3 till 5, eller inga alls"),
        (changed("zones", []), "Markörer: scenariot måste ha zoner"),
        (changed("zones.1.slot", "moon"), "Zon 2, plats: ska vara något av center, north"),
        (changed("zones.1.slot", "north"), "Zoner, plats: north finns flera gånger"),
        (changed("zones.1.name", "Skogen"), "Zoner, namn: Skogen finns flera gånger"),
        (changed("actors", PACKAGE["actors"][:1]), "Aktörer: minst 2"),
        (changed("actors", PACKAGE["actors"] * 3), "Aktörer: högst 4"),
        (changed("actors.1.name", "Ledningen"), "Aktörer, namn: Ledningen finns flera gånger"),
        (changed("actors.1.color", "röd"), "Aktör 2, färg: skriv som #rrggbb"),
        (
            changed("actors.1.capabilities.0.value", 4),
            "Aktör 2, förmågekort 1, värde: högst 3",
        ),
        (changed("actors.1.capabilities.0.kind", "x"), "typ: ska vara 'bonus' eller 'privileged'"),
        (changed("event_cards", PACKAGE["event_cards"] * 16), "Händelsekort: högst 15"),
        (changed("event_cards.0.modifier", 3), "Händelsekort 1, modifierare: högst 2"),
        (changed("event_cards.0.modifier", "två"), "modifierare: ska vara ett heltal"),
        (changed("event_cards.0.actor", "X"), "Händelsekort 1: aktören X finns inte i paketet"),
        (changed("indicators", PACKAGE["indicators"] * 4), "Indikatorer: högst 3"),
        (changed("indicators.0.max_value", 20), "Indikator 1, högsta värde: ska vara 10"),
        (changed("start_facts", ["x"] * 7), "Startfakta: högst 6"),
        (changed("start_facts.0", "x" * 121), "Startfaktum 1: högst 120 tecken"),
        (changed("tokens.0.actor", "X"), "Markör 1: aktören X finns inte i paketet"),
        (changed("tokens.0.zone", "X"), "Markör 1: zonen X finns inte i paketet"),
        (changed("tokens.0.zone", None), "Markör 1: ange en zon, eller x och y"),
        (changed("tokens.2.y", None), "Markör 3: x och y måste anges tillsammans"),
        (changed("tokens.2.zone", "Skogen"), "Markör 3: x och y ligger utanför zonerna"),
        ([PACKAGE], "Ska vara ett objekt"),
        (changed("background", "x" * MAX_PACKAGE_BYTES), "Filen är för stor, högst 200 kB"),
    ],
)
def test_a_wrong_package_is_refused(package: dict, message: str) -> None:
    before = count_rows()
    status, answer = request("POST", IMPORT, GM, package)
    assert status == 422
    assert message.lower() in answer["detail"].lower()
    assert count_rows() == before


def test_nothing_is_saved_when_something_fails_halfway(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*args: object) -> None:
        raise RuntimeError

    before = count_rows()
    monkeypatch.setattr("packages.insert_token", fail)
    with pytest.raises(RuntimeError):
        request("POST", "/api/templates/vastero/start", GM)
    assert count_rows() == before


def test_files_from_notepad_and_broken_files() -> None:
    content = json.dumps(PACKAGE).encode()
    assert parse_package(b"\xef\xbb\xbf" + content).title == "Fabriken"
    for broken, message in {
        b"": "Underlaget är tomt",
        b"{": "Filen är inte giltig JSON",
        b"PK\x03\x04": "Word-dokument",
    }.items():
        with pytest.raises(PackageError, match=message):
            parse_package(broken)


def test_own_scenario_without_a_map() -> None:
    own = gm("POST", "/api/scenarios", {"title": "Eget"})["id"]
    path = f"/api/scenarios/{own}"
    gm("POST", path + "/actors", {"name": "A", "color": "#ffffff"})
    status, answer = request("GET", path + "/package", GM)
    assert status == 400
    assert answer["detail"] == "Scenariot går inte att exportera än.\nAktörer: minst 2"
    gm("POST", path + "/actors", {"name": "B", "color": "#000000"})
    package = gm("GET", path + "/package")
    assert (package["zones"], package["tokens"]) == ([], [])
    assert gm("POST", IMPORT, package)["title"] == "Eget"


def test_the_deck_has_a_limit_and_checks_the_actor() -> None:
    cards = "/api/scenarios/1/cards"
    body = {"title": "Nytt", "text": "Text"}
    other = start(PACKAGE)
    outsider = gm("GET", f"/api/scenarios/{other}")["actors"][0]["id"]
    assert request("POST", cards, GM, {**body, "actor_id": outsider})[0] in (400, 404)
    for _ in range(3):
        assert gm("POST", cards, body)["drawn_turn"] is None
    assert gm("GET", "/api/scenarios/1")["cards_left"] == 15
    status, answer = request("POST", cards, GM, body)
    assert (status, answer["detail"]) == (400, "Ett scenario kan ha högst 15 händelsekort")


def test_older_database_gets_zones_and_token_starts() -> None:
    """En flyttad markör i ett äldre spel hittar tillbaka till exempelscenariots startläge."""
    before = gm("GET", "/api/scenarios/1")
    gm("POST", "/api/scenarios", {"title": "Utan karta"})
    gm("PATCH", "/api/tokens/5", {"x": 50, "y": 10})
    gm("POST", "/api/tokens/5/confirm")
    with closing(db.get_connection()) as connection:
        connection.execute("DROP TABLE zones")
        for column in ("start_x", "start_y", "start_confirmed"):
            connection.execute(f"ALTER TABLE tokens DROP COLUMN {column}")
        for column in ("ai_background", "ai_criteria", "map_template"):
            connection.execute(f"ALTER TABLE scenarios DROP COLUMN {column}")
        connection.commit()
    db.init_db()
    db.init_db()
    moved = gm("GET", "/api/scenarios/1")
    assert moved["zones"] == before["zones"]
    assert (moved["tokens"][4]["x"], moved["tokens"][4]["confirmed"]) == (50, True)
    assert gm("GET", "/api/scenarios/2")["zones"] == []
    gm("POST", "/api/scenarios/1/reset")
    assert gm("GET", "/api/scenarios/1")["tokens"] == before["tokens"]


def test_restart_does_not_fill_in_an_imported_scenario() -> None:
    """Ett scenario med samma titel som exemplet kompletteras inte vid nästa start."""
    scenario_id = start(PACKAGE | {"indicators": [], "start_facts": []})
    with db.open_db() as connection:
        connection.execute(
            "UPDATE scenarios SET title = ? WHERE id = ?",
            (db.read_example()["title"], scenario_id),
        )
    path = f"/api/scenarios/{scenario_id}"
    before = gm("GET", path)
    db.init_db()
    assert gm("GET", path) == before

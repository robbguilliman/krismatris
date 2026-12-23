"""Tester för mallar och omgångar. En mall är orörd, en omgång spelas."""

import json
from pathlib import Path

import pytest

import db
import main
import roles
from api_client import player_codes, request
from templates import load_built_in_templates, make_key
from vastero import TITLE, start_vastero, use_old_title

GM = "spelledarens-kod"
START = "/api/templates/vastero/start"
IMPORT = "/api/scenarios/import"
OWN_TEXT = "TITEL\nStrejk på Åsö\n\nAKTÖR\nNamn: Facket\nDolt mål: Hemligt\n\nAKTÖR\nNamn: Chefen\n"


@pytest.fixture(autouse=True)
def database_with_templates(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Som efter första starten: mallarna finns, men ingen omgång."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    db.init_db()
    with db.open_db() as connection:
        load_built_in_templates(connection)


def gm(method: str, path: str, body: dict | str | None = None) -> dict | list:
    status, answer = request(method, path, GM, body)
    assert status in (200, 201), (path, answer)
    return answer


def start_full() -> dict:
    """Testerna här använder kort, fakta och indikatorer, som finns i fullt läge."""
    return gm("POST", START, {"mode": "full"})


def stored_package(key: str) -> str:
    with db.open_db() as connection:
        row = connection.execute(
            "SELECT package FROM scenario_templates WHERE key = ?", (key,)
        ).fetchone()
    return row["package"]


def test_the_app_starts_with_templates_but_no_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def start_twice() -> None:
        for _ in range(2):
            async with main.lifespan(main.app):
                pass

    import asyncio

    monkeypatch.setattr(db, "DB_PATH", tmp_path / "new.db")
    asyncio.run(start_twice())
    assert gm("GET", "/api/scenarios") == []
    first = gm("GET", "/api/templates")[0]
    assert (first["key"], first["title"], first["intro"], first["built_in"]) == (
        "vastero",
        TITLE,
        True,
        True,
    )


def test_two_runs_are_independent() -> None:
    first, second = start_full(), start_full()
    assert [run["title"] for run in (first, second)] == [
        f"{TITLE}, omgång 1",
        f"{TITLE}, omgång 2",
    ]
    assert [(run["template_key"], run["run_number"]) for run in (first, second)] == [
        ("vastero", 1),
        ("vastero", 2),
    ]
    codes = player_codes()
    assert len(codes) == len(set(codes)) == 8

    before = gm("GET", f"/api/scenarios/{second['id']}")
    path = f"/api/scenarios/{first['id']}"
    actor_id = gm("GET", path)["actors"][0]["id"]
    gm("POST", path + "/actions", {"actor_id": actor_id, "description": "X"})
    gm("POST", path + "/draw-card")
    gm("POST", path + "/facts", {"text": "Nytt"})
    assert gm("GET", f"/api/scenarios/{second['id']}") == before


def test_a_changed_run_does_not_change_the_template() -> None:
    before = stored_package("vastero")
    run = start_full()
    path = f"/api/scenarios/{run['id']}"
    gm("POST", path + "/cards", {"title": "Nytt kort", "text": "Text"})
    actor = gm("GET", path)["actors"][0]
    gm(
        "POST",
        f"{path}/actors/{actor['id']}/capabilities",
        {"name": "Nytt", "kind": "bonus", "value": 1},
    )
    assert stored_package("vastero") == before
    assert gm("GET", path + "/package") != gm("GET", "/api/templates/vastero/package")
    fresh = gm("GET", f"/api/scenarios/{start_full()['id']}/package")
    assert fresh == gm("GET", "/api/templates/vastero/package") | {"default_mode": "full"}


def test_the_actors_of_a_run_are_locked() -> None:
    run = gm("POST", "/api/templates/systemfelet/start")
    new = {"name": "Pressen", "color": "#ffffff"}
    assert request("POST", f"/api/scenarios/{run['id']}/actors", GM, new)[0] == 409
    assert len(gm("GET", f"/api/scenarios/{run['id']}")["actors"]) == 3


def test_built_in_templates_are_restored_from_the_files() -> None:
    original = stored_package("vastero")
    with db.open_db() as connection:
        connection.execute("UPDATE scenario_templates SET title = 'X', package = '{}', intro = 0")
        connection.execute(
            "INSERT INTO scenario_templates (key, title, package, built_in) VALUES (?, ?, ?, 1)",
            ("borttagen", "Borttagen fil", "{}"),
        )
        load_built_in_templates(connection)
    assert stored_package("vastero") == original
    templates = gm("GET", "/api/templates")
    assert (templates[0]["title"], templates[0]["intro"]) == (TITLE, True)
    keys = {template["key"] for template in templates}
    assert "borttagen" not in keys
    assert "tallmo" not in keys
    assert {"almvik", "sundby", "tystnad"} <= keys
    for key in ("almvik", "sundby", "tystnad"):
        run = gm("POST", f"/api/templates/{key}/start")
        detail = gm("GET", f"/api/scenarios/{run['id']}")
        assert detail["mode"] == "full"
        assert len(detail["actors"]) == 5
        assert detail["time_scale"]


def test_a_new_built_in_file_does_not_replace_an_own_template(tmp_path: Path) -> None:
    own = gm("POST", IMPORT, OWN_TEXT)["key"]
    gm("POST", f"/api/templates/{own}/start")
    example = json.dumps(db.read_example() | {"title": "Inbyggd"})
    (tmp_path / f"{own}.json").write_text(example, encoding="utf-8")
    with db.open_db() as connection:
        load_built_in_templates(connection, tmp_path)
    titles = {template["key"]: template["title"] for template in gm("GET", "/api/templates")}
    assert titles == {own: "Inbyggd", f"{own}-2": "Strejk på Åsö"}
    assert gm("GET", "/api/scenarios")[0]["template_key"] == f"{own}-2"


def test_import_makes_a_template_and_not_a_run() -> None:
    template = gm("POST", IMPORT, OWN_TEXT)
    assert (template["key"], template["title"]) == ("strejk-pa-aso", "Strejk på Åsö")
    assert (template["built_in"], template["intro"]) == (False, False)
    assert gm("GET", "/api/scenarios") == []
    # Samma titel igen skriver inte över.
    assert gm("POST", IMPORT, OWN_TEXT)["key"] == "strejk-pa-aso-2"


@pytest.mark.parametrize("title", [TITLE, "Vasterö", TITLE.upper()])
def test_import_cannot_replace_a_built_in_template(title: str) -> None:
    before = stored_package("vastero")
    body = OWN_TEXT.replace("Strejk på Åsö", f"Titel: {title}").replace("TITEL\n", "")
    status, answer = request("POST", IMPORT, GM, body)
    assert status == 409
    assert "Byt titel" in answer["detail"]
    assert stored_package("vastero") == before
    assert [t["key"] for t in gm("GET", "/api/templates") if not t["built_in"]] == []


def test_export_of_a_run_has_the_title_of_the_template() -> None:
    run = start_full()
    assert gm("GET", f"/api/scenarios/{run['id']}/package") == db.read_example() | {
        "default_mode": "full"
    }


def test_only_the_gm_starts_runs_and_reads_packages() -> None:
    start_full()
    own = gm("POST", IMPORT, OWN_TEXT)["key"]
    for code in (None, player_codes()[0]):
        status, templates = request("GET", "/api/templates", code)
        assert status == 200
        text = json.dumps(templates, ensure_ascii=False)
        assert "package" not in text
        assert not [a for a in db.read_example()["actors"] if a["secret_goal"] in text]
        assert request("POST", START, code)[0] == 403
        assert request("GET", "/api/templates/vastero/package", code)[0] == 403
        assert request("DELETE", f"/api/templates/{own}", code)[0] == 403
    assert len(gm("GET", "/api/scenarios")) == 1


def test_own_templates_can_be_removed() -> None:
    own = gm("POST", IMPORT, OWN_TEXT)["key"]
    run = gm("POST", f"/api/templates/{own}/start")
    gm("DELETE", f"/api/templates/{own}")
    assert own not in [template["key"] for template in gm("GET", "/api/templates")]
    assert len(gm("GET", f"/api/scenarios/{run['id']}")["actors"]) == 2  # omgången finns kvar
    assert request("DELETE", "/api/templates/vastero", GM)[0] == 400
    for method, path in [("DELETE", ""), ("POST", "/start"), ("GET", "/package")]:
        assert request(method, f"/api/templates/finns-inte{path}", GM)[0] == 404


def test_a_run_can_be_finished_and_opened_again() -> None:
    path = f"/api/scenarios/{start_full()['id']}"
    for status in ("finished", "active"):
        assert gm("PATCH", path, {"status": status})["status"] == status
        assert gm("GET", path + "/report")["scenario"]["status"] == status
    assert request("PATCH", path, GM, {"status": "X"})[0] == 422
    gm("PATCH", path, {"status": "finished"})
    assert gm("POST", path + "/reset")["status"] == "active"


def row_counts() -> dict[str, int]:
    with db.open_db() as connection:
        tables = [
            row["name"]
            for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        ]
        return {
            table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in tables
        }


def test_removing_a_played_run_leaves_nothing_behind() -> None:
    kept = start_full()["id"]
    before, rows = gm("GET", f"/api/scenarios/{kept}"), row_counts()

    path = f"/api/scenarios/{start_full()['id']}"
    gm("POST", path + "/draw-card")
    game = gm("GET", path)
    codes = player_codes()[4:]
    actions = [
        gm("POST", path + "/actions", {"actor_id": actor["id"], "description": "X"})["id"]
        for actor in game["actors"]
    ]
    gm("POST", path + "/reveal-actions")
    counter = {"text": "Nej"}
    assert request("POST", f"/api/actions/{actions[0]}/counters", codes[1], counter)[0] == 201
    card = game["actors"][0]["capabilities"][0]["id"]
    win = {"forced_outcome": "success", "decision_reason": "Test"}
    gm("POST", f"/api/actions/{actions[0]}/adjudicate", {"capability_ids": [card]})
    gm("POST", f"/api/actions/{actions[1]}/adjudicate", win)
    gm("POST", path + "/facts", {"text": "Nytt", "source_action_id": actions[1]})
    change = {"delta": 1, "reason": "Test", "action_id": actions[1]}
    gm("POST", f"/api/indicators/{game['indicators'][0]['id']}/changes", change)
    gm("POST", path + "/insights", {"kind": "risk", "text": "X", "action_id": actions[1]})
    token = {"x": 1, "y": 1, "action_id": actions[1]}
    gm("PATCH", f"/api/tokens/{game['tokens'][0]['id']}", token)
    used = row_counts()
    for table in ("moves", "insights", "player_counters", "action_capabilities"):
        assert used[table] > 0, table
    assert used["gm_interventions"] > 0 and used["indicator_changes"] > 0

    gm("DELETE", path)
    assert row_counts() == rows
    assert gm("GET", f"/api/scenarios/{kept}") == before
    assert request("GET", path, GM)[0] == 404
    assert request("GET", "/api/me", codes[0])[0] == 401  # spelarlänken slutar gälla
    assert request("DELETE", path, GM)[0] == 404


def test_older_games_become_runs() -> None:
    start_vastero()
    gm("POST", "/api/scenarios", {"title": TITLE})  # ett eget scenario utan karta
    use_old_title()
    with db.open_db() as connection:
        connection.execute("DROP TABLE scenario_templates")
    for _ in range(2):
        db.init_db()
        with db.open_db() as connection:
            load_built_in_templates(connection)
    old, own = gm("GET", "/api/scenarios")
    assert (old["title"], old["template_key"], old["run_number"]) == (TITLE, "vastero", 1)
    assert (own["template_key"], own["run_number"]) == (None, None)
    assert start_full()["run_number"] == 2


def test_keys_are_plain() -> None:
    assert make_key("Kris i Malmö: 2 dygn!") == "kris-i-malmo-2-dygn"
    assert make_key("???") == "mall"


def test_templates_show_actors_and_map_but_no_secrets() -> None:
    gm("POST", IMPORT, OWN_TEXT)
    templates = {item["title"]: item for item in request("GET", "/api/templates")[1]}
    vastero, own = templates[TITLE], templates["Strejk på Åsö"]
    assert [actor["name"] for actor in vastero["actors"]] == [
        actor["name"] for actor in db.read_example()["actors"]
    ]
    assert all(actor.keys() == {"name", "color"} for actor in vastero["actors"])
    assert (vastero["map_name"], len(vastero["zones"])) == ("ö", 5)
    assert (own["map_name"], own["zones"], len(own["actors"])) == (None, [], 2)
    assert "Falska konton" not in json.dumps(vastero)  # en dold markör


def test_a_run_can_be_played_on_an_own_map() -> None:
    status, run = request("POST", START, GM, {"with_map": False, "mode": "full"})
    path = f"/api/scenarios/{run['id']}"
    scenario = gm("GET", path)
    assert (status, scenario["tokens"], len(scenario["zones"])) == (201, [], 5)
    with_map = gm("GET", f"/api/scenarios/{start_full()['id']}")
    for part in ("facts", "indicators"):  # allt annat är detsamma
        assert len(scenario[part]) == len(with_map[part]) > 0
    assert [actor["name"] for actor in scenario["actors"]] == [
        actor["name"] for actor in with_map["actors"]
    ]
    assert scenario["cards_left"] == with_map["cards_left"]
    assert len(with_map["tokens"]) == 7

    gm("POST", path + "/draw-card")
    actions = [
        gm("POST", path + "/actions", {"actor_id": actor["id"], "description": "X"})["id"]
        for actor in scenario["actors"]
    ]
    gm("POST", path + "/reveal-actions")
    for action_id in actions:
        gm("POST", f"/api/actions/{action_id}/adjudicate", {})
    assert gm("POST", path + "/next-turn")["current_turn"] == 2
    assert gm("POST", path + "/reset")["current_turn"] == 1
    assert (gm("GET", path)["tokens"], gm("GET", path + "/report")["tokens"]) == ([], [])
    assert gm("GET", path + "/package")["tokens"] == []


def test_all_built_in_scenarios_are_balanced_and_complete() -> None:
    """Alla 8 inbyggda scenarier ska hålla samma speldesign- och AI-underlagsnivå."""
    import math

    from packages import parse_package
    from zones import place_zones, zone_at

    scenarios_dir = Path(__file__).resolve().parent.parent / "scenarios"
    files = sorted(scenarios_dir.glob("*.json"))
    assert len(files) == 8

    for path in files:
        raw = json.loads(path.read_text(encoding="utf-8"))
        pkg = parse_package(path.read_bytes())
        assert "default_mode" in raw, path.name
        assert raw["default_mode"] == ("grund" if path.stem == "vastero" else "full"), path.name
        assert len(pkg.ai_background) >= 500, path.name
        assert len(pkg.ai_criteria) >= 300, path.name
        assert len(pkg.indicators) == 3, path.name
        assert any(not ind.higher_is_better for ind in pkg.indicators), path.name
        assert len(pkg.start_facts) >= 3, path.name

        for actor in pkg.actors:
            assert actor.secret_goal.strip(), (path.name, actor.name)
            assert len(actor.capabilities) == 3, (path.name, actor.name)
            kinds = sorted(cap.kind for cap in actor.capabilities)
            assert kinds == ["bonus", "bonus", "privileged"], (path.name, actor.name)

        mods = [card.modifier for card in pkg.event_cards]
        assert 10 <= len(pkg.event_cards) <= 12, path.name
        assert sum(mods) == 0, (path.name, mods)
        assert mods.count(0) >= 2, (path.name, mods)
        titles = [card.title for card in pkg.event_cards]
        assert len(titles) == len(set(titles)), (path.name, titles)

        zones = place_zones(pkg.map_template, [z.model_dump() for z in pkg.zones])
        coords = []
        for token in pkg.tokens:
            assert token.x is not None and token.y is not None, (path.name, token.label)
            if token.zone is not None:
                found = zone_at(zones, token.x, token.y)
                assert found is not None and found.name == token.zone, (
                    path.name,
                    token.label,
                    token.zone,
                    found.name if found else None,
                )
            for ox, oy, olabel in coords:
                dist = math.hypot((token.x - ox) * 10, (token.y - oy) * 8)
                assert dist >= 70, (path.name, token.label, olabel, round(dist, 1))
            coords.append((token.x, token.y, token.label))


def test_an_own_template_can_be_changed_without_touching_its_runs() -> None:
    own = gm("POST", IMPORT, OWN_TEXT)["key"]
    old_run = gm("POST", f"/api/templates/{own}/start")
    changed = OWN_TEXT.replace("Strejk på Åsö", "Strejken").replace("Namn: Chefen", "Namn: Ledningen")
    template = gm("PUT", f"/api/templates/{own}", changed)
    # Nyckeln behålls, så omgångarna hör fortfarande till mallen.
    assert (template["key"], template["title"]) == (own, "Strejken")
    assert [a["name"] for a in gm("GET", f"/api/scenarios/{old_run['id']}")["actors"]] == [
        "Facket",
        "Chefen",
    ]
    new_run = gm("POST", f"/api/templates/{own}/start")
    assert [a["name"] for a in gm("GET", f"/api/scenarios/{new_run['id']}")["actors"]] == [
        "Facket",
        "Ledningen",
    ]
    assert {run["template_key"] for run in gm("GET", "/api/scenarios")} == {own}


def test_a_template_saved_unchanged_stays_exactly_the_same() -> None:
    own = gm("POST", IMPORT, db.read_example() | {"title": "Egen"})["key"]
    before = stored_package(own)
    gm("PUT", f"/api/templates/{own}", gm("GET", f"/api/templates/{own}/package"))
    assert stored_package(own) == before


def test_changing_a_template_is_checked_like_an_import() -> None:
    own = gm("POST", IMPORT, OWN_TEXT)["key"]
    before = stored_package(own)
    for body, status in [
        ("", 422),
        ("TITEL\nUtan aktörer\n", 422),
        (OWN_TEXT.replace("Strejk på Åsö", TITLE), 409),
    ]:
        answer = request("PUT", f"/api/templates/{own}", GM, body)
        assert answer[0] == status, answer
    assert stored_package(own) == before


def test_built_in_templates_cannot_be_changed() -> None:
    before = stored_package("vastero")
    status, answer = request("PUT", "/api/templates/vastero", GM, OWN_TEXT)
    assert status == 400 and "Anpassa som eget scenario" in answer["detail"]
    assert stored_package("vastero") == before
    assert request("PUT", "/api/templates/finns-inte", GM, OWN_TEXT)[0] == 404
    own = gm("POST", IMPORT, OWN_TEXT)["key"]
    start_full()  # så att det finns en spelarkod att prova med
    for code in (None, player_codes()[0]):
        assert request("PUT", f"/api/templates/{own}", code, OWN_TEXT)[0] == 403

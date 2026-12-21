"""Tester för AI-hjälpen i Nytt scenario. Inget test anropar Claude på riktigt."""

from pathlib import Path

import pytest

import ai_cost
import db
import roles
from ai_advisor import ask_claude as real_ask_claude
from api_client import player_codes, request
from fake_ai import COST, fake_claude, fake_client
from package_text import parse_text, write_text
from packages import ScenarioPackage, parse_package
from scenario_ai import (
    DetailCard,
    DetailIndicator,
    Details,
    DetailsDraft,
    DetailToken,
    DetailZone,
    MapAnswer,
    NewActor,
    NewActors,
    NewCapability,
    ScenarioDraft,
    Sketch,
    SketchDraft,
    build_details,
    build_details_question,
    build_map_question,
    build_sketch_question,
    clip,
)
from templates import BUILT_IN_DIR
from vastero import start_vastero
from zones import MAP_TEMPLATES

GM = "spelledarens-kod"
COLORS = ("#3b82f6", "#eab308", "#22c55e", "#ef4444")
PARTS = ["event_cards", "indicators", "start_facts", "tokens", "ai_material"]

SKETCH = Sketch(
    title="AI-titel",
    background="AI-bakgrund",
    question="AI-fråga?",
    time_scale="Varje drag är ca 6 timmar. Drag 1: fredag kväll.",
)
CARDS = [
    NewCapability(name="Strejkvakt", used_when="På plats", plus=1, uses=0),
    NewCapability(name="Kassa", used_when="Pengar", plus=9, uses=1),
    NewCapability(name=" ", used_when="Tomt namn", plus=1, uses=1),
]
ACTORS = NewActors(
    actors=[
        NewActor(
            name=f"Part {number}",
            goal=f"Mål {number}",
            secret_goal=f"Dolt {number}",
            capabilities=CARDS,
        )
        for number in (1, 2, 3)
    ]
)
DETAILS = Details(
    event_cards=[
        DetailCard(title="Dimma", text="Inget syns.\nAlls.", modifier=-5, actor="alla"),
        DetailCard(title="Stöd", text="Hjälp kommer.", modifier=1, actor="bolaget"),
    ],
    indicators=[
        DetailIndicator(name="Oro " * 20, description="X", start_value=14, higher_is_better=False)
    ],
    start_facts=["Hamnen är stängd", " "],
    tokens=[
        DetailToken(label="Vakt", actor="Facket", zone="inlandet", hidden=False),
        DetailToken(label="Spion", actor="Bolaget", zone="havet", hidden=True),
        DetailToken(label="Vrak", actor="neutral", zone="Månen", hidden=True),
    ],
    assessment_background="Långt till fastlandet",
    assessment_criteria="Starkt när det räknar med tiden",
)
OWN_DETAILS = {
    "event_cards": [{"title": "Egen storm", "text": "Det blåser.", "actor": "Facket"}],
    "indicators": [{"name": "Egen mätare", "start_value": 3}],
    "start_facts": ["Eget faktum"],
    "tokens": [{"label": "Egen bil", "actor": None, "zone": "Hamnen"}],
    "ai_background": "Eget underlag",
    "ai_criteria": "Egna kriterier",
}


def actor(index: int, **fields: object) -> dict:
    return {"color": COLORS[index], **fields}


def draft(**fields: object) -> dict:
    return {"model": "sonnet", "theme": "Strejk i en hamn", "part": "scenario", **fields}


def ready(**fields: object) -> dict:
    """Ett utkast som räcker för detaljerna. Alla delar får skapas."""
    zones = [
        {"slot": "harbor", "name": "Hamnen"},
        {"slot": "inland", "name": "Inlandet"},
        {"slot": "sea", "name": "Havet"},
    ]
    content = {
        "title": "Strejken",
        "background": "Det strejkas",
        "question": "Vem ger sig?",
        "time_scale": "Varje drag är ett dygn.",
        "map_template": "coast",
        "map_chosen": True,
        "zones": zones,
        "actors": [actor(0, name="Facket", goal="Höja lönen"), actor(1, name="Bolaget")],
        "parts": PARTS,
    }
    return draft(**content | fields)


def build(details: Details = DETAILS, **fields: object) -> ScenarioPackage:
    return build_details(DetailsDraft(**ready(**fields)), details)


@pytest.fixture(autouse=True)
def app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    monkeypatch.setattr(ai_cost, "read_setting", lambda name: "")
    db.init_db()
    start_vastero()


def ask(step: str, body: dict, code: str | None = GM) -> tuple[int, dict]:
    return request("POST", f"/api/ai/{step}", code, body)


# --- Steg 1: scenariot ---


def test_a_theme_is_enough(monkeypatch: pytest.MonkeyPatch) -> None:
    questions = fake_claude(monkeypatch, answers={"sketch": SKETCH})
    status, answer = ask("sketch", draft())
    assert (status, answer["title"], answer["background"], answer["time_scale"]) == (
        200,
        "AI-titel",
        "AI-bakgrund",
        "Varje drag är ca 6 timmar. Drag 1: fredag kväll.",
    )
    assert answer["actors"] == []  # de hör till steg 3
    assert answer["cost"] == COST * 10
    assert "Strejk i en hamn" in questions[0].prompt
    assert "Strejk i en hamn" not in questions[0].system  # underlaget är data, inte uppdraget


def test_the_scenario_keeps_what_the_gm_wrote(monkeypatch: pytest.MonkeyPatch) -> None:
    questions = fake_claude(monkeypatch, answers={"sketch": SKETCH})
    own = [actor(0, name="Facket", goal="Höja lönen", secret_goal="Bli chef")]
    _, answer = ask(
        "sketch",
        draft(title="Min titel", question="Min fråga?", time_scale="Min tidsram", actors=own),
    )
    assert (answer["title"], answer["question"], answer["time_scale"]) == (
        "Min titel",
        "Min fråga?",
        "Min tidsram",
    )
    assert answer["background"] == "AI-bakgrund"
    assert answer["actors"][0]["secret_goal"] == "Bli chef"
    assert "Höja lönen" in questions[0].prompt
    assert "Bli chef" not in questions[0].prompt  # alla läser bakgrunden


# --- Steg 3: aktörerna och deras förmågekort ---


def test_the_actors_get_goals_and_cards(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_claude(monkeypatch, answers={"actors": ACTORS})
    status, answer = ask("sketch", draft(part="actors"))
    assert (status, answer["title"]) == (200, "")  # titeln hör till steg 1
    assert [item["name"] for item in answer["actors"]] == ["Part 1", "Part 2", "Part 3"]
    cards = answer["actors"][0]["capabilities"]
    assert [(card["name"], card["kind"], card["value"], card["uses"]) for card in cards] == [
        ("Strejkvakt", "privileged", 1, None),
        ("Kassa", "bonus", 3, 1),
    ]


def test_own_actors_and_cards_are_never_changed(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_claude(monkeypatch, answers={"actors": ACTORS})
    card = {"name": "Eget", "kind": "bonus", "value": 2, "uses": 1}
    own = [
        actor(0, name="Facket", secret_goal="Eget mål", capabilities=[card]),
        actor(1, goal="Tjäna pengar"),
    ]
    _, answer = ask("sketch", draft(part="actors", actors=own))
    first, second = answer["actors"]  # två är valt, så den tredje används inte
    assert (first["name"], first["goal"], first["secret_goal"]) == ("Facket", "Mål 1", "Eget mål")
    assert [item["name"] for item in first["capabilities"]] == ["Eget"]
    assert (second["name"], second["goal"]) == ("Part 2", "Tjäna pengar")
    assert len(second["capabilities"]) == 2


def test_new_actors_do_not_get_a_name_that_is_taken(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_claude(monkeypatch, answers={"actors": ACTORS})
    _, answer = ask("sketch", draft(part="actors", actors=[actor(0), actor(1, name="Part 1")]))
    assert [item["name"] for item in answer["actors"]] == ["", "Part 1"]


def test_a_sketch_costs_nothing_when_it_is_pointless(monkeypatch: pytest.MonkeyPatch) -> None:
    questions = fake_claude(monkeypatch, answers={"sketch": SKETCH, "actors": ACTORS})
    assert ask("sketch", {"model": "haiku", "part": "scenario"})[0] == 400
    assert ask("sketch", ready())[1]["detail"] == "Allt är redan ifyllt"
    card = {"name": "Eget", "kind": "bonus", "value": 2}
    full = [
        actor(i, name=f"A{i}", goal="X", secret_goal="Y", capabilities=[card]) for i in (0, 1)
    ]
    assert ask("sketch", ready(part="actors", actors=full))[0] == 400
    assert ask("sketch", ready(part="actors", zones=[{"slot": "nope", "name": "X"}]))[0] == 422
    assert questions == []


# --- Steg 2: kartan ---

COAST = MapAnswer(
    map="kust",
    reason="Strejken gäller en hamn.",
    zones=[
        DetailZone(place="Hamnen", name="Oljehamnen", supports="bränsle"),
        DetailZone(place="inlandet", name="Skogen", supports="skydd"),
        DetailZone(place="norra kusten", name="Fyren", supports="sikt"),
        DetailZone(place="södra kusten", name="Byn", supports="förtroende"),
        DetailZone(place="havet", name="Farleden", supports="transporter"),
    ],
)


def test_the_answer_can_name_every_map() -> None:
    names = MapAnswer.model_json_schema()["properties"]["map"]["enum"]
    assert names == [template.name for template in MAP_TEMPLATES.values()]


def test_the_ai_picks_a_map_and_names_its_zones(monkeypatch: pytest.MonkeyPatch) -> None:
    questions = fake_claude(monkeypatch, answers={"map": COAST})
    actors = [actor(0, name="Facket", goal="Höja lönen", secret_goal="Bli chef")]
    status, answer = ask("map", draft(actors=actors))
    assert (status, answer["map_template"], answer["cost"]) == (200, "coast", COST * 10)
    assert answer["reason"] == "Strejken gäller en hamn."
    assert [(zone["slot"], zone["name"], zone["supports"]) for zone in answer["zones"]] == [
        ("harbor", "Oljehamnen", "bränsle"),
        ("inland", "Skogen", "skydd"),
        ("north_coast", "Fyren", "sikt"),
        ("south_coast", "Byn", "förtroende"),
        ("sea", "Farleden", "transporter"),
    ]
    assert "Höja lönen" in questions[0].prompt
    assert "Bli chef" not in questions[0].prompt  # alla ser zonerna


def test_a_chosen_map_and_own_zones_are_kept(monkeypatch: pytest.MonkeyPatch) -> None:
    # AI:n svarar med en annan karta, och vill byta namn på allt.
    fake_claude(monkeypatch, answers={"map": COAST.model_copy(update={"map": "ö"})})
    zones = [
        {"slot": "harbor", "name": "Piren", "supports": "", "own": True},
        {"slot": "inland", "name": "Inlandet", "supports": "jakt", "own": True},
        {"slot": "sea", "name": "Havet"},
    ]
    status, answer = ask("map", ready(zones=zones))
    assert (status, answer["map_template"], answer["reason"]) == (200, "coast", "")
    assert [(zone["name"], zone["supports"]) for zone in answer["zones"]] == [
        ("Piren", "bränsle"),
        ("Inlandet", "jakt"),
        ("Farleden", "transporter"),
    ]  # de borttagna zonerna kommer inte tillbaka


def test_untouched_zone_does_not_duplicate_an_own_zone_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """agy: om spelledaren ger en zon samma namn som en annan zons standardnamn får ingen dubblett skapas."""
    ai_answer = MapAnswer(
        map="kust",
        reason="",
        zones=[DetailZone(place="havet", name="Havet", supports="sjöfart")],
    )
    fake_claude(monkeypatch, answers={"map": ai_answer})
    zones = [
        {"slot": "harbor", "name": "Havet", "supports": "", "own": True},
        {"slot": "sea", "name": "Havet"},
        {"slot": "inland", "name": "Skogen", "own": True},
    ]
    status, answer = ask("map", ready(zones=zones))
    assert status == 200
    names = [zone["name"].lower() for zone in answer["zones"] if zone["name"]]
    assert len(names) == len(set(names))
    assert answer["zones"][0]["name"] == "Havet"
    assert answer["zones"][1]["name"] == ""


@pytest.mark.parametrize("chosen", [True, False])
def test_a_zone_that_is_not_on_the_map_is_refused(
    monkeypatch: pytest.MonkeyPatch, chosen: bool
) -> None:
    zones = [*COAST.zones, DetailZone(place="bron", name="Bron", supports="trafik")]
    fake_claude(monkeypatch, answers={"map": COAST.model_copy(update={"zones": zones})})
    status, answer = ask("map", ready() if chosen else draft())
    assert (status, "bron finns inte på kartan kust" in answer["detail"]) == (503, True)
    assert request("GET", "/api/ai", GM)[1]["month_cost"] == COST * 10  # svaret kostade ändå


@pytest.mark.parametrize("name", ["tomt rutnät", "tomt hexagonnät"])
def test_empty_grids_get_no_zones(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    fake_claude(monkeypatch, answers={"map": MapAnswer(map=name, reason="Avstånd", zones=[])})
    status, answer = ask("map", draft())
    assert (status, answer["zones"], answer["reason"]) == (200, [], "Avstånd")


def test_the_map_costs_nothing_when_it_is_pointless(monkeypatch: pytest.MonkeyPatch) -> None:
    questions = fake_claude(monkeypatch, answers={"map": COAST})
    done = [{"slot": "harbor", "name": "Piren", "supports": "olja", "own": True}]
    assert ask("map", {"model": "haiku"})[0] == 400  # inget skrivet
    assert ask("map", ready(zones=done))[0] == 400
    assert ask("map", ready(map_template="blank", zones=[]))[0] == 400
    assert ask("map", ready(map_template=None, zones=[]))[0] == 422  # vald utan karta
    assert ask("map", ready(zones=[{"slot": "nope", "name": "X"}]))[0] == 422
    assert questions == []


# --- Steg 4: detaljerna ---


def test_details_become_parts_that_can_be_saved(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_claude(monkeypatch, answers={"details": DETAILS})
    status, answer = ask("details", ready(mode="grund"))
    assert (status, answer["cost"], answer["created"]) == (200, COST * 10, PARTS)
    package = answer["package"]
    assert (package["title"], package["default_mode"]) == ("Strejken", "grund")
    assert package["ai_criteria"] == "Starkt när det räknar med tiden"
    assert len(request("GET", "/api/templates", GM)[1]) == 6  # inget är sparat
    assert request("POST", "/api/scenarios/import", GM, package)[0] == 201


def test_answers_are_kept_within_the_limits() -> None:
    package = build()
    assert [card.modifier for card in package.event_cards] == [-2, 1]
    assert package.event_cards[0].text == "Inget syns. Alls."
    assert [card.actor for card in package.event_cards] == [None, "Bolaget"]
    assert len(package.indicators[0].name) <= 30 and package.indicators[0].start_value == 10
    assert package.start_facts == ["Hamnen är stängd"]


def test_tokens_follow_the_zones() -> None:
    tokens = [(item.label, item.actor, item.zone, item.confirmed) for item in build().tokens]
    assert tokens == [
        ("Vakt", "Facket", "Inlandet", True),
        ("Spion", "Bolaget", "Havet", False),
        ("Vrak", None, None, True),  # zonen fanns inte, och neutrala är aldrig dolda
    ]
    actors = [actor(0, name="Facket", start="harbor"), actor(1, name="Bolaget")]
    package = build(actors=actors)
    assert package.tokens[0].zone == "Hamnen"  # spelledaren har valt var aktören börjar


@pytest.mark.parametrize("part", PARTS)
def test_only_the_part_that_was_asked_for_is_made(
    monkeypatch: pytest.MonkeyPatch, part: str
) -> None:
    """AI:n svarar på allt, men bara den begärda delen används."""
    questions = fake_claude(monkeypatch, answers={"part": DETAILS})
    status, answer = ask("details", ready(parts=[part]))
    assert (status, answer["created"]) == (200, [part])
    fields = {"ai_material": "ai_background"}
    filled = [item for item in PARTS if answer["package"][fields.get(item, item)]]
    assert filled == [part]
    assert f"## Delar att skapa\n{part}" in questions[0].prompt


def test_own_details_are_never_changed(monkeypatch: pytest.MonkeyPatch) -> None:
    questions = fake_claude(monkeypatch, answers={"part": DETAILS, "details": DETAILS})
    assert ask("details", ready(**OWN_DETAILS))[0] == 400  # inget saknas
    assert questions == []
    body = ready(**OWN_DETAILS | {"indicators": [], "ai_criteria": ""})
    status, answer = ask("details", body)
    assert (status, answer["created"]) == (200, ["indicators", "ai_material"])
    package = answer["package"]
    assert package["event_cards"][0]["title"] == "Egen storm"
    assert package["start_facts"] == ["Eget faktum"]
    assert package["tokens"][0]["label"] == "Egen bil"
    assert package["ai_background"] == "Eget underlag"
    assert package["ai_criteria"] == "Starkt när det räknar med tiden"
    assert "Egen storm" in questions[0].prompt  # så att det nya stämmer med det som finns


def test_zones_from_the_map_step_survive_the_details(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_claude(monkeypatch, answers={"map": COAST, "details": DETAILS})
    zones = ask("map", draft())[1]["zones"]
    package = ask("details", ready(zones=zones))[1]["package"]
    assert [(zone["name"], zone["supports"]) for zone in package["zones"]] == [
        (zone["name"], zone["supports"]) for zone in zones
    ]


@pytest.mark.parametrize("map_template", [None, "blank", "hex"])
def test_maps_without_zones(map_template: str | None) -> None:
    tokens = [DetailToken(label="Vakt", actor="Facket", zone="c4", hidden=False)]
    details = DETAILS.model_copy(update={"tokens": tokens})
    package = build(details, map_template=map_template, zones=[])
    assert package.zones == []
    assert [item.zone for item in package.tokens] == (["C4"] if map_template else [])


def test_a_bad_draft_costs_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    questions = fake_claude(monkeypatch, answers={"details": DETAILS})
    assert ask("details", ready(title=""))[0] == 422
    assert ask("details", ready(actors=[actor(0, name="Ensam")]))[0] == 422
    assert ask("details", ready(zones=[{"slot": "nope", "name": "X"}]))[0] == 422
    assert ask("details", ready(event_cards=[{"title": "X" * 61, "text": "Y"}]))[0] == 422
    assert ask("details", ready(map_template=None, zones=[], parts=["tokens"]))[0] == 400
    assert ask("details", ready(parts=["allt"]))[0] == 422
    assert questions == []


# --- Göra om ---


def test_a_new_attempt_sees_the_old_one_and_the_wish(monkeypatch: pytest.MonkeyPatch) -> None:
    questions = fake_claude(
        monkeypatch, answers={"sketch": SKETCH, "map": COAST, "actors": ACTORS, "part": DETAILS}
    )
    redo = {"previous": "Gammal text", "comment": "Mer om sjukvården"}
    for step, body in (
        ("sketch", draft(redo=redo)),
        ("map", draft(redo=redo)),
        ("sketch", draft(part="actors", redo=redo)),
        ("details", ready(parts=["indicators"], redo=redo)),
    ):
        assert ask(step, body)[0] == 200
    for question in questions:
        assert "## Förra förslaget\nGammal text" in question.prompt
        assert "Mer om sjukvården" in question.prompt
        assert "Mer om sjukvården" not in question.system  # kommentaren är data
    ask("sketch", draft())
    assert "Förra förslaget" not in questions[-1].prompt


def test_a_wish_has_a_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    questions = fake_claude(monkeypatch)
    assert ask("sketch", draft(redo={"comment": "x" * 301}))[0] == 422
    assert questions == []


# --- Uppdraget, priset och rollerna ---


def test_the_rules_are_in_every_question() -> None:
    questions = [
        build_sketch_question(SketchDraft(**ready())),
        build_sketch_question(SketchDraft(**ready(part="actors"))),
        build_map_question(ScenarioDraft(**ready())),
        build_details_question(DetailsDraft(**ready())),
    ]
    for question in questions:
        assert "inga verkliga personer" in question.system
        assert "beslutsnivå" in question.system
        assert "Det strejkas" in question.prompt and "Det strejkas" not in question.system
    assert "precis 2" in questions[1].system
    assert "utan korten" in questions[3].system


def test_the_setup_is_not_cached_and_gets_more_time(monkeypatch: pytest.MonkeyPatch) -> None:
    sent = fake_client(monkeypatch, DETAILS.model_dump_json())
    question = build_details_question(DetailsDraft(**ready()))
    assert real_ask_claude("details", question, Details).answer == DETAILS
    assert "cache_control" not in sent[0]["system"][0]  # frågas bara en gång
    assert sent[0]["max_tokens"] == 20_000


def test_the_budget_also_stops_new_scenarios(monkeypatch: pytest.MonkeyPatch) -> None:
    questions = fake_claude(monkeypatch, cost=6, answers={"sketch": SKETCH, "details": DETAILS})
    assert ask("sketch", draft())[0] == 200
    setup = request("GET", "/api/ai", GM)[1]
    assert (setup["month_cost"], setup["budget"]) == (60, 50)
    assert setup["models"][1]["prices"].keys() == {"sketch", "map", "actors", "details", "part"}
    for step, body in (
        ("sketch", draft()),
        ("sketch", draft(part="actors")),
        ("map", draft()),
        ("details", ready()),
    ):
        status, answer = ask(step, body)
        assert (status, "Månadstaket" in answer["detail"]) == (400, True)
    assert len(questions) == 1
    assert request("GET", "/api/scenarios/1/ai", GM)[1]["run_cost"] == 0


def test_only_the_gm_can_ask(monkeypatch: pytest.MonkeyPatch) -> None:
    questions = fake_claude(monkeypatch, answers={"sketch": SKETCH, "details": DETAILS})
    for code in (None, player_codes()[0]):
        assert request("GET", "/api/ai", code)[0] == 403
        assert ask("sketch", draft(), code)[0] == 403
        assert ask("map", draft(), code)[0] == 403
        assert ask("details", ready(), code)[0] == 403
    assert questions == []


# --- Underlaget som text ---


@pytest.mark.parametrize("path", sorted(BUILT_IN_DIR.glob("*.json")), ids=lambda path: path.stem)
def test_text_can_be_read_back(path: Path) -> None:
    package = parse_package(path.read_bytes())
    again = parse_package(write_text(package.model_dump()).encode())
    skipped = {"tokens", "ai_criteria"}  # punkter i början av en rad och exakta platser följer inte med
    assert again.model_dump(exclude=skipped) == package.model_dump(exclude=skipped)
    assert len(again.ai_criteria.splitlines()) == len(package.ai_criteria.splitlines())
    assert [(item.label, item.zone) for item in again.tokens] == [
        (item.label, item.zone) for item in package.tokens
    ]


def test_text_that_looks_like_headings_stays_where_it_is() -> None:
    background = "Karta: saknas\nAktörer\nDOLT MÅL FINNS\n> citat\nDolt mål: att vinna"
    read = parse_text(write_text(build(background=background).model_dump()))
    assert read["background"].splitlines() == [
        "Karta – saknas",
        "Aktörer.",
        "Dolt mål finns",
        "citat",
        "Dolt mål – att vinna",
    ]
    assert len(read["actors"]) == 2


def test_ai_headings_can_share_the_line() -> None:
    text = "AI-underlag: Bron är smal\nBACKGRUND"
    with pytest.raises(Exception, match="BACKGRUND"):  # felstavat, hamnar inte i underlaget
        parse_text(text)
    assert parse_text("## AI-KRITERIER\nTiden räknas")["ai_criteria"] == "Tiden räknas"


def test_clip_cuts_at_a_word() -> None:
    assert clip("ett två tre", 11) == "ett två tre"
    assert clip("ett två tre", 9) == "ett två…"
    assert clip("x" * 20, 5) == "xxxx…"

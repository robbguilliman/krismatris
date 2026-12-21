"""Tester för underlaget som vanlig text, och för mallarna som går att ladda ner."""

import re
from pathlib import Path

import pytest

import db
import roles
from api_client import request
from packages import PackageError, ScenarioPackage, parse_package
from zones import MAP_TEMPLATES, MapTemplate

TEMPLATES = Path(__file__).parents[2] / "frontend" / "public" / "mallar"
EXAMPLE = (TEMPLATES / "exempel.txt").read_text(encoding="utf-8")
BLANK = (TEMPLATES / "underlag.txt").read_text(encoding="utf-8")

SHORT = """TITEL
Strejken

AKTÖR
Namn: Facket
Dolt mål: Hemligt

AKTÖR
Namn: Ledningen
"""


def parse(text: str) -> ScenarioPackage:
    return parse_package(text.encode())


def problems(text: str) -> str:
    with pytest.raises(PackageError) as error:
        parse(text)
    return str(error.value)


def test_text_can_be_imported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: "kod")
    db.init_db()
    status, new = request("POST", "/api/scenarios/import", "kod", EXAMPLE)
    assert (status, new["title"]) == (201, "Värmebölja i Solköping")
    status, answer = request("POST", "/api/scenarios/import", "kod", BLANK)
    assert (status, answer["detail"]) == (422, "Titel: får inte vara tomt\nAktörer: minst 2")


def test_every_part_is_read() -> None:
    package = parse(EXAMPLE)
    assert package.background.count("\n\n") == 1  # stycken finns kvar
    assert package.background.endswith("otjänligt.")
    assert [actor.name for actor in package.actors] == [
        "Solköpings kommun",
        "Vattenbolaget",
        "Livsmedelsfabriken",
    ]
    assert package.actors[0].color == "#3b82f6"
    assert package.actors[2].secret_goal == "Säkra eget vatten även om andra blir utan."
    cards = [actor.capabilities[0] for actor in package.actors]
    assert [(card.kind, card.value, card.uses) for card in cards] == [
        ("bonus", 2, 1),
        ("privileged", 1, None),
        ("bonus", 2, 2),
    ]
    assert [(card.modifier, card.actor) for card in package.event_cards] == [
        (-1, None),
        (1, "Vattenbolaget"),
        (0, None),
    ]
    assert [(item.start_value, item.higher_is_better) for item in package.indicators] == [
        (5, True),
        (6, False),
    ]
    assert len(package.start_facts) == 3
    assert package.map_template == "city"
    assert [zone.slot for zone in package.zones] == ["center", "north", "west", "south"]
    assert [(token.actor, token.zone, token.confirmed) for token in package.tokens] == [
        ("Solköpings kommun", "Centrum", True),
        ("Vattenbolaget", "Vattenverket", True),
        ("Livsmedelsfabriken", "Industrihamnen", False),
        (None, "Centrum", True),
    ]


def write_zones(map_name: str, *places: str) -> str:
    zones = [f"ZON\nNamn: Z{number}\nPlats: {place}\n" for number, place in enumerate(places)]
    return SHORT + f"KARTA\n{map_name}\n" + "".join(zones)


NAMED_MAPS = [template for template in MAP_TEMPLATES.values() if not template.fixed]


@pytest.mark.parametrize("template", NAMED_MAPS, ids=lambda template: template.id)
def test_every_map_and_place_has_a_word(template: MapTemplate) -> None:
    places = [place.label for place in template.slots]
    package = parse(write_zones(template.name.upper(), *(place.upper() for place in places)))
    assert package.map_template == template.id
    assert [zone.slot for zone in package.zones] == [place.slot for place in template.slots]
    # Utan valda platser används de i tur och ordning.
    assert parse(write_zones(template.name, *[""] * len(places))).zones == package.zones
    # Det tomma underlaget förklarar kartan och alla dess platser.
    (line,) = re.findall(rf"^> +{template.name} +platser: (.*)$", BLANK, re.M)
    expected = "ruta 1 till ruta 6" if template.id == "grid" else ", ".join(places)
    assert line.startswith(expected)


@pytest.mark.parametrize(("name", "key"), [("Tomt rutnät", "blank"), ("Tomt hexagonnät", "hex")])
def test_the_empty_maps_have_coordinates(name: str, key: str) -> None:
    text = SHORT + f"Karta: {name}\n"
    package = parse(text + "MARKÖR\nNamn: Bil\nZon: c4\nMARKÖR\nNamn: Båt\nZon: utanför\n")
    assert (package.map_template, package.zones) == (key, [])
    assert [token.zone for token in package.tokens] == ["C4", None]
    assert name.lower() in BLANK and "A1 till H6" in BLANK
    # Utan markörer får varje aktör en egen.
    assert [(token.label, token.zone) for token in parse(text).tokens] == [
        (actor.name, cell) for actor, cell in zip(parse(text).actors, ["A1", "A2"])
    ]


def test_actors_get_tokens_when_a_map_is_chosen() -> None:
    text = write_zones("stad", "norr", "söder", "bron")
    assert [(token.actor, token.zone) for token in parse(text).tokens] == [
        (actor.name, zone) for actor, zone in zip(parse(text).actors, ["Z0", "Z1"])
    ]
    assert parse(write_zones("", "", "", "")).tokens == []  # ingen karta vald


def test_the_heading_karta_chooses_the_map() -> None:
    assert parse(write_zones("", "", "", "")).map_template == "island"
    assert parse(SHORT).map_template == "island"
    zones = "ZON\nNamn: A\nPlats: öster\nZON\nNamn: B\nZON\nNamn: C\n"
    package = parse(SHORT + zones + "Karta: stad\n")  # ordningen i underlaget spelar ingen roll
    assert (package.map_template, package.zones[0].slot) == ("city", "east")


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        (write_zones("måne", "norr"), 'Karta: förstår inte "måne". Skriv ö eller kust eller stad'),
        (write_zones("stad", "hamnen"), 'plats: förstår inte "hamnen". Skriv centrum eller norr'),
        (write_zones("ö", *[""] * 6), "Zoner: ange 3 till 5"),
        (write_zones("tomt rutnät", ""), "tomt rutnät har färdiga rutor, A1 till H6"),
        (SHORT + "KARTA\ntomt rutnät\nMARKÖR\nNamn: X\nZon: J9\n", "Skriv en ruta, A1 till H6"),
        (write_zones("rutnät", *[""] * 7), "Zoner: ange 3 till 6"),
    ],
)
def test_wrong_map_or_place_is_explained(text: str, problem: str) -> None:
    with pytest.raises(PackageError) as error:
        parse(text)
    assert problem in str(error.value)


def test_a_filled_template_works_with_the_help_left() -> None:
    text = BLANK.replace("TITEL\n", "TITEL\nStrejken\n")
    for name in ("Facket", "Ledningen"):
        text = text.replace("Namn:\nFärg:", f"Namn: {name}\nFärg:", 1)
    package = parse(text)
    assert [actor.name for actor in package.actors] == ["Facket", "Ledningen"]
    assert (package.title, package.event_cards, package.zones) == ("Strejken", [], [])
    assert len({actor.color for actor in package.actors}) == 2  # appen valde färgerna


def test_formatting_from_word_and_ai_is_accepted() -> None:
    text = """```
## Titel: Strejken
**BAKGRUND**
Läget är
spänt.
### Aktör 1: Facket
- **Mål:** Högre lön
och kortare dagar
**AKTÖR 2**
* Namn: Ledningen
HÄNDELSEKORT
Titel: Bråk
Text: Det låter.
Påverkan: \u22122
Gäller: facket
MARKÖR
Namn: Båt
Zon: utanför
ZONER
Namn: A
ZON
Namn: B
ZON
Namn: C
Plats: Mitten
```"""
    package = parse(text.replace("\n", "\r\n"))
    assert package.title == "Strejken"
    assert package.background == "Läget är\nspänt."
    assert package.actors[0].goal == "Högre lön och kortare dagar"
    assert (package.event_cards[0].modifier, package.event_cards[0].actor) == (-2, "Facket")
    assert [zone.slot for zone in package.zones] == ["north", "south", "center"]
    assert package.tokens[0].zone is None


def test_old_windows_files_can_be_read() -> None:
    for encoding in ("cp1252", "utf-16", "utf-8-sig"):
        package = parse_package(SHORT.encode(encoding))
        assert package.actors[0].secret_goal == "Hemligt"


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (SHORT.replace("Dolt", "Dålt"), 'Rad 6: "Dålt mål" finns inte under AKTÖR. Använd Namn, '),
        (SHORT + "HÄNDELSKORT\n", 'Rad 10: känner inte igen rubriken "HÄNDELSKORT"'),
        ("BAKGRUND\nText\nAktor\nDolt mål: X\n" + SHORT, 'Rad 4: "Dolt mål" saknar rubrik ovanför'),
        ("Hej på er\n" + SHORT, 'Rad 1: "Hej på er" står inte under någon rubrik'),
        (SHORT + "TITEL\nX\n", "Rad 10: rubriken TITEL finns två gånger"),
        (SHORT + "Namn: Pressen\n", "Rad 10: Namn finns två gånger. Skriv en ny rubrik AKTÖR"),
        (SHORT + "Färg: beige\n", 'Aktör på rad 8, färg: förstår inte "beige". Skriv blå eller'),
        (
            SHORT + "FÖRMÅGEKORT\nNamn: X\nTillhör: Polisen\n",
            'Förmågekort på rad 10, tillhör: förstår inte "Polisen". Skriv namnet precis som',
        ),
        (SHORT + "FÖRMÅGEKORT\nNamn: X\n", "Förmågekort på rad 10, tillhör: saknas. Skriv namnet"),
        (
            SHORT + "INDIKATOR\nNamn: X\nStartvärde: högt\n",
            'Indikator på rad 10, startvärde: förstår inte "högt". Skriv en siffra',
        ),
        (SHORT + "INDIKATOR\nNamn: X\nStartvärde: 12,5\n", 'förstår inte "12,5"'),
        (SHORT + "HÄNDELSEKORT\nTitel: X\nText: Y\nPåverkan: 5\n", "modifierare: högst 2"),
        (SHORT + "MARKÖR\nNamn: X\n", "Markörer: scenariot måste ha zoner"),
        (SHORT + "AKTÖR\nMål: Vinna\n", "Aktör 3, namn: saknas"),
    ],
)
def test_mistakes_are_explained(text: str, message: str) -> None:
    assert message in problems(text)

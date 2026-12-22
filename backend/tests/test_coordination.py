# agy
"""Tester för samordnade handlingar (+1 vid godkänd ömsesidig samordning i fullt läge)."""

from pathlib import Path

import pytest

import db
import roles
from api_client import player_codes, request
from vastero import start_vastero

GM = "spelledarens-kod"


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(roles, "read_setting", lambda name: GM)
    db.init_db()
    start_vastero()


def lay(
    actor_id: int,
    partner_id: int | None = None,
    scenario_id: int = 1,
    code: str = GM,
) -> tuple[int, dict]:
    body = {
        "actor_id": actor_id,
        "description": f"Handling från {actor_id}",
        "coordinated_with_actor_id": partner_id,
    }
    return request("POST", f"/api/scenarios/{scenario_id}/actions", code, body)


def test_mutual_coordination_gives_plus_one_and_appears_in_deck() -> None:
    codes = player_codes()
    # Aktör 1 och 2 samordnar med varandra; aktör 3 hoppas på stöd från aktör 4 som inte svarar.
    s1, a1 = lay(1, partner_id=2, code=codes[0])
    s2, a2 = lay(2, partner_id=1, code=codes[1])
    s3, a3 = lay(3, partner_id=4, code=codes[2])
    s4, a4 = lay(4, partner_id=None, code=codes[3])
    assert (s1, s2, s3, s4) == (201, 201, 201, 201)

    # Före avslöjandet: andra spelare och projektorn ser inte vem någon försöker samordna med.
    _, pub_before = request("GET", "/api/scenarios/1")
    assert all(item["coordinated_with_actor_id"] is None for item in pub_before["actions"])
    _, p2_before = request("GET", "/api/scenarios/1", codes[1])
    by_actor_p2 = {item["actor_id"]: item for item in p2_before["actions"]}
    assert by_actor_p2[2]["coordinated_with_actor_id"] == 1
    assert by_actor_p2[1]["coordinated_with_actor_id"] is None

    # Avslöja draget
    assert request("POST", "/api/scenarios/1/reveal-actions", GM)[0] == 200

    # Lås bedömning med samordning +1 -> syns i announced
    status, locked = request(
        "POST",
        f"/api/actions/{a1['id']}/assessment",
        GM,
        {"strong_pro": 1, "strong_counter": 0, "coordination_bonus": True},
    )
    assert status == 200
    assert locked["announced"]["coordination"] == 1
    assert locked["announced"]["total"] == 2

    # Avgör med eget slag 6 -> 6 + 2 = 8 (lyckad)
    status, decided1 = request(
        "POST",
        f"/api/actions/{a1['id']}/adjudicate",
        GM,
        {"own_roll": 6},
    )
    assert status == 200
    assert decided1["coordination_modifier"] == 1
    assert decided1["modifier"] == 2
    assert decided1["success"] is True

    # Återöppna nollställer coordination_modifier
    status, reopened = request(
        "POST", f"/api/actions/{a1['id']}/reopen", GM, {"reason": "Rättar slag"}
    )
    assert status == 200
    assert reopened["coordination_modifier"] == 0

    # Avgör igen (låst bedömning ligger kvar) med slag 5 -> 5 + 2 = 7 (lyckad med förbehåll)
    status, decided1_again = request(
        "POST", f"/api/actions/{a1['id']}/adjudicate", GM, {"own_roll": 5}
    )
    assert status == 200
    assert decided1_again["coordination_modifier"] == 1

    # Ensidig samordning (aktör 3 -> 4) nekas +1
    status, err = request(
        "POST",
        f"/api/actions/{a3['id']}/adjudicate",
        GM,
        {"strong_pro": 0, "coordination_bonus": True},
    )
    assert status == 400
    assert "båda aktörerna" in err["detail"]

    # Avgör aktör 3 utan bonus och kolla bildleken (deck.py)
    assert request("POST", f"/api/actions/{a3['id']}/adjudicate", GM, {"own_roll": 7})[0] == 200
    status, deck = request("GET", "/api/scenarios/1/deck", GM)
    assert status == 200
    turn_notes = "\n".join(slide["notes"] for slide in deck["slides"] if slide["kind"] == "turn")
    assert "Ömsesidigt samordnad med Kraftbolaget (+1 godkänd)" in turn_notes
    assert "Förutsatte stöd från Okänd påverkansaktör (inte bekräftat)" in turn_notes


def test_coordination_respects_cap_and_validation() -> None:
    assert lay(1, partner_id=1)[0] == 400  # inte med sig själv
    assert lay(1, partner_id=999)[0] == 400  # finns inte

    _, a1 = lay(1, partner_id=2)
    lay(2, partner_id=1)
    lay(3)
    lay(4)
    request("POST", "/api/scenarios/1/reveal-actions", GM)

    # Tak på +3 gäller även med samordning +1
    status, decided = request(
        "POST",
        f"/api/actions/{a1['id']}/adjudicate",
        GM,
        {"strong_pro": 3, "coordination_bonus": True, "own_roll": 4},
    )
    assert status == 200
    assert decided["coordination_modifier"] == 1
    assert decided["modifier"] == 3


def test_coordination_is_disabled_in_basic_mode() -> None:
    status, run = request("POST", "/api/templates/vastero/start", GM, {"mode": "grund"})
    assert status == 201
    sid = run["id"]
    _, detail = request("GET", f"/api/scenarios/{sid}", GM)
    a_id, b_id = detail["actors"][0]["id"], detail["actors"][1]["id"]

    status, err = lay(a_id, partner_id=b_id, scenario_id=sid)
    assert status == 409
    assert "Samordning" in err["detail"]


def test_breaking_coordination_unlocks_stale_assessment_and_blocks_improvised_draw() -> None:
    _, a1 = lay(1, partner_id=2)
    _, a2 = lay(2, partner_id=1)
    lay(3)
    lay(4)
    assert request("POST", "/api/scenarios/1/reveal-actions", GM)[0] == 200

    # Lås bedömning med samordning +1 på aktör 1
    status, locked = request(
        "POST",
        f"/api/actions/{a1['id']}/assessment",
        GM,
        {"strong_pro": 1, "strong_counter": 0, "coordination_bonus": True},
    )
    assert status == 200
    assert locked["announced"]["coordination"] == 1

    # Improviserat händelsekort med draw=True ska nekas medan bedömning är låst
    status, _ = request(
        "POST",
        "/api/scenarios/1/cards",
        GM,
        {"title": "Plötsligt skifte", "text": "Text", "modifier": -1, "draw": True, "reason": "Test"},
    )
    assert status == 409

    # Om aktör 2 redigeras bort från samordning ska aktör 1:s ogiltiga låsning rensas
    status, _ = request(
        "PUT",
        f"/api/actions/{a2['id']}",
        GM,
        {"coordinated_with_actor_id": None},
    )
    assert status == 200
    _, detail = request("GET", "/api/scenarios/1", GM)
    updated_a1 = next(item for item in detail["actions"] if item["id"] == a1["id"])
    assert updated_a1["assessment"] is None
    assert updated_a1["announced"] is None

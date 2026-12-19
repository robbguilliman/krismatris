"""Tester för de två vyerna: vad projektorn får se, och att revision ökar vid varje ändring."""

from collections.abc import Callable
from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.routing import APIRoute
from pydantic import ValidationError

import db
import main
from roles import GM, PUBLIC, Role

SECRETS = [actor["secret_goal"] for actor in db.SEED_ACTORS]


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Exempelscenariot i en egen databas, så att det riktiga spelet inte rörs."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.init_db()
    db.seed_db()


def projector() -> main.ScenarioDetail:
    return main.get_scenario(1, PUBLIC)


def add_action(actor_id: int) -> int:
    return main.create_action(
        1,
        main.ActionCreate(
            actor_id=actor_id,
            description=f"Plan {actor_id}",
            desired_result="Resultat",
            pro_arguments="Argument",
            supporting_fact_ids=[1],
        ), GM,
    ).id


def add_secrets() -> None:
    main.update_scenario(1, main.ScenarioUpdate(gm_notes="Hemlig anteckning"))
    main.create_insight(1, main.InsightCreate(kind="risk", text="Hemlig insikt"))


def test_projector_never_gets_hidden_fields() -> None:
    add_secrets()
    sent = projector().model_dump_json()
    assert not any(text in sent for text in [*SECRETS, "Hemlig anteckning", "Hemlig insikt"])
    assert all(actor.secret_goal is None for actor in projector().actors)
    full = main.get_scenario(1, GM)
    assert [actor.secret_goal for actor in full.actors] == SECRETS
    assert (full.gm_notes, len(full.insights)) == ("Hemlig anteckning", 1)


def test_other_answers_do_not_leak_the_goals() -> None:
    add_secrets()
    action_id = add_action(1)
    with db.open_db() as connection:
        prompt = main.build_advice_prompt(connection, main.fetch_action(connection, action_id))
    answers = [
        prompt,
        main.get_report(1, GM).model_dump_json(),
        *(scenario.model_dump_json() for scenario in main.list_scenarios()),
    ]
    for answer in answers:
        assert not any(text in answer for text in [*SECRETS, "Hemlig anteckning"])
    assert main.get_report(1, GM).has_secret_goals


def test_reveal_shows_the_goals_and_reset_hides_them_again() -> None:
    add_secrets()
    assert main.reveal_goals(1).goals_revealed
    assert [actor.secret_goal for actor in projector().actors] == SECRETS
    assert projector().insights == []  # insikter och anteckningar visas aldrig
    assert projector().gm_notes is None
    assert [actor.secret_goal for actor in main.get_report(1, GM).actors] == SECRETS
    main.update_actor(1, main.ActorUpdate(goal_result="delvis"))
    assert main.get_report(1, GM).actors[0].goal_result == "delvis"

    main.reset(1)
    assert not main.get_scenario(1, GM).goals_revealed
    assert all(actor.secret_goal is None for actor in projector().actors)
    assert all(actor.goal_result is None for actor in main.get_scenario(1, GM).actors)
    assert main.get_scenario(1, GM).gm_notes == "Hemlig anteckning"


def test_goal_can_only_be_judged_when_revealed() -> None:
    with pytest.raises(HTTPException, match="inte avslöjade"):
        main.update_actor(1, main.ActorUpdate(goal_result="inte"))
    main.reveal_goals(1)
    main.update_actor(1, main.ActorUpdate(goal_result="inte"))
    assert main.update_actor(1, main.ActorUpdate(goal_result=None)).goal_result is None
    with pytest.raises(ValidationError):
        main.ActorUpdate(goal_result="kanske")
    with pytest.raises(HTTPException, match="Aktören finns inte"):
        main.update_actor(999, main.ActorUpdate(goal_result="inte"))
    other = main.create_scenario(main.ScenarioCreate(title="Eget")).id
    plain = main.create_actor(other, main.ActorCreate(name="A", color="#ffffff")).id
    main.reveal_goals(other)
    assert not main.get_report(other, GM).has_secret_goals
    with pytest.raises(HTTPException, match="inget dolt mål"):
        main.update_actor(plain, main.ActorUpdate(goal_result="inte"))


def test_actions_are_hidden_until_the_reveal() -> None:
    for actor_id in (1, 2, 3, 4):
        add_action(actor_id)
    hidden = projector().actions
    assert [action.actor_id for action in hidden] == [1, 2, 3, 4]
    assert all(
        (action.description, action.desired_result, action.pro_arguments) == ("", "", "")
        and action.supporting_fact_ids == []
        for action in hidden
    )
    assert main.get_scenario(1, GM).actions[0].description == "Plan 1"
    main.reveal_actions(1)
    assert [action.description for action in projector().actions] == [
        "Plan 1",
        "Plan 2",
        "Plan 3",
        "Plan 4",
    ]


def test_earlier_turns_stay_visible() -> None:
    for actor_id in (1, 2, 3, 4):
        add_action(actor_id)
    main.reveal_actions(1)
    for action in main.get_scenario(1, GM).actions:
        main.adjudicate_action(action.id, main.AdjudicateRequest())
    main.next_turn(1)
    add_action(1)
    assert [action.description for action in projector().actions] == [
        "Plan 1",
        "Plan 2",
        "Plan 3",
        "Plan 4",
        "",
    ]


def finish_turn() -> None:
    for action_id in (2, 3, 4):
        main.adjudicate_action(action_id, main.AdjudicateRequest())
    before = main.get_revision(1).revision
    main.next_turn(1)
    assert main.get_revision(1).revision > before


def test_every_change_raises_the_revision() -> None:
    """Går igenom alla ändrande adresser. En ny adress måste läggas till här."""
    own = main.create_scenario(main.ScenarioCreate(title="Eget")).id
    actor = main.ActorCreate(name="A", color="#ffffff")
    card = main.CapabilityCreate(name="Kort", kind="bonus", value=1)
    indicator = main.IndicatorCreate(name="I")
    notes = main.ScenarioUpdate(gm_notes="X")
    counter = main.ActionUpdate(counter_arguments="Nej")
    insight = main.InsightCreate(kind="risk", text="X")
    objection = main.PlayerCounterCreate(text="Nej")
    player = Role("player", actor_id=1, scenario_id=1)
    why = main.Motivation(reason="Felklick")
    step = main.IndicatorChangeCreate(delta=1, reason="Därför")
    # (adressens funktion, scenariot, anropet), i en ordning som följer ett spel
    steps: list[tuple[Callable, int, Callable]] = [
        (main.create_actor, own, lambda: main.create_actor(own, actor)),
        (main.create_capability, own, lambda: main.create_capability(own, 5, card)),
        (main.create_indicator, own, lambda: main.create_indicator(own, indicator)),
        (main.update_scenario, 1, lambda: main.update_scenario(1, notes)),
        (main.draw_card, 1, lambda: main.draw_card(1)),
        (main.return_card, 1, lambda: main.return_card(main.get_scenario(1, GM).cards[0].id)),
        (main.update_token, 1, lambda: main.update_token(1, main.TokenUpdate(x=1, y=1))),
        (main.confirm_token, 1, lambda: main.confirm_token(5)),
        (main.hide_token, 1, lambda: main.hide_token(5)),
        (main.create_action, 1, lambda: [add_action(actor_id) for actor_id in (1, 2, 3, 4)]),
        (main.reveal_actions, 1, lambda: main.reveal_actions(1)),
        (main.create_counter, 1, lambda: main.create_counter(2, objection, player)),
        (main.delete_counter, 1, lambda: main.delete_counter(1, player)),
        (main.update_action, 1, lambda: main.update_action(1, counter, GM)),
        (
            main.adjudicate_action,
            1,
            lambda: main.adjudicate_action(1, main.AdjudicateRequest(capability_ids=[1])),
        ),
        (main.restore_capability_use, 1, lambda: main.restore_capability_use(1, why)),
        (main.reopen_action, 1, lambda: main.reopen_action(1, why)),
        (
            main.adjudicate_action,
            1,
            lambda: main.adjudicate_action(1, main.AdjudicateRequest()),
        ),
        (main.create_insight, 1, lambda: main.create_insight(1, insight)),
        (main.delete_insight, 1, lambda: main.delete_insight(1)),
        (main.create_fact, 1, lambda: main.create_fact(1, main.FactCreate(text="Nytt"))),
        (main.delete_fact, 1, lambda: main.delete_fact(4)),
        (main.revoke_fact, 1, lambda: main.revoke_fact(2)),
        (main.restore_fact, 1, lambda: main.restore_fact(2)),
        (main.create_indicator_change, 1, lambda: main.create_indicator_change(1, step)),
        (main.delete_indicator_change, 1, lambda: main.delete_indicator_change(1)),
        (main.next_turn, 1, finish_turn),
        (main.reveal_goals, 1, lambda: main.reveal_goals(1)),
        (
            main.update_actor,
            1,
            lambda: main.update_actor(1, main.ActorUpdate(goal_result="inte")),
        ),
        (main.reset, 1, lambda: main.reset(1)),
    ]
    for endpoint, scenario_id, call in steps:
        before = main.get_revision(scenario_id).revision
        call()
        assert main.get_revision(scenario_id).revision > before, endpoint.__name__

    unchanged = {main.create_scenario, main.advise_action, main.draft_action_narrative}
    changing = {
        route.endpoint
        for route in main.app.routes
        if isinstance(route, APIRoute) and route.methods - {"GET"}
    }
    assert {endpoint for endpoint, *_ in steps} == changing - unchanged


def test_reading_does_not_change_the_revision() -> None:
    main.create_fact(1, main.FactCreate(text="Nytt"))
    revision = main.get_revision(1).revision
    assert projector().revision == main.get_scenario(1, GM).revision == revision
    main.get_report(1, GM)
    assert main.get_revision(1).revision == revision
    with pytest.raises(HTTPException) as error:
        main.get_revision(999)
    assert error.value.status_code == 404


def test_own_scenario_can_have_secret_goals() -> None:
    own = main.create_scenario(main.ScenarioCreate(title="Eget")).id
    new = main.ActorCreate(name="A", color="#ffffff", secret_goal=" Dolt ")
    assert main.create_actor(own, new).secret_goal == "Dolt"
    assert main.get_scenario(own, PUBLIC).actors[0].secret_goal is None
    assert main.get_scenario(own, GM).actors[0].secret_goal == "Dolt"


def test_older_database_is_migrated() -> None:
    own = main.create_scenario(main.ScenarioCreate(title=db.SEED_SCENARIO["title"])).id
    main.create_actor(own, main.ActorCreate(name="Kraftbolaget", color="#ffffff"))
    with db.open_db() as connection:
        for table, column in [
            ("scenarios", "gm_notes"),
            ("scenarios", "goals_revealed"),
            ("scenarios", "revision"),
            ("actors", "secret_goal"),
            ("actors", "goal_result"),
        ]:
            connection.execute(f"ALTER TABLE {table} DROP COLUMN {column}")
    db.init_db()
    db.init_db()
    migrated = main.get_scenario(1, GM)
    assert [actor.secret_goal for actor in migrated.actors] == SECRETS
    assert (migrated.gm_notes, migrated.goals_revealed, migrated.revision) == ("", False, 0)
    assert main.get_scenario(own, GM).actors[0].secret_goal == ""

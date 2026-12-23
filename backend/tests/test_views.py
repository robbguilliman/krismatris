"""Tester för de två vyerna: vad projektorn får se, och att revision ökar vid varje ändring."""

from collections.abc import Callable
from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.routing import APIRoute
from pydantic import ValidationError

import db
from fake_ai import fake_claude
from models import (
    ActionCreate,
    ActionItemCreate,
    ActionItemFields,
    ActionUpdate,
    ActorCreate,
    ActorUpdate,
    AdjudicateRequest,
    Assessment,
    AiUpdate,
    AnalysisUpdate,
    CapabilityCreate,
    CardCreate,
    FactCreate,
    GmEventCreate,
    IndicatorChangeCreate,
    IndicatorCreate,
    GmNoteFields,
    InsightCreate,
    InsightUpdate,
    MapAnnotationCreate,
    Motivation,
    PlayerCounterCreate,
    ReflectionFields,
    ReflectionUpdate,
    ScenarioCreate,
    ScenarioDetail,
    ScenarioUpdate,
    TokenCreate,
    TokenUpdate,
)
from queries import fetch_action
from roles import GM, PUBLIC, Role
from routers import ROUTERS
from routers.actions import (
    adjudicate_action,
    create_action,
    create_counter,
    delete_counter,
    lock_assessment,
    reopen_action,
    unlock_assessment,
    update_action,
)
from routers.actors import create_actor, update_actor
from routers.ai import (
    advise_action,
    build_advice_prompt,
    create_analysis,
    create_details,
    draft_action_narrative,
    fill_sketch,
    suggest_map,
    update_ai,
    update_ai_settings,
    update_analysis,
)
from routers.cards import (
    create_capability,
    draw_card,
    restore_capability_use,
    return_card,
)
from routers.debrief import (
    create_action_item,
    delete_action_item,
    exclude_reflection,
    save_reflection,
    update_action_item,
)
from routers.gm import create_qr, reveal_actions, reveal_goals, switch_to_full_mode
from routers.map import (
    clear_annotations,
    confirm_token,
    create_annotation,
    create_token,
    delete_annotation,
    hide_token,
    update_token,
    upload_map_image,
)
from routers.packages import create_card, import_scenario, preview_import, restore_run
from routers.scenarios import (
    create_scenario,
    get_report,
    get_revision,
    get_scenario,
    list_scenarios,
    next_turn,
    remove_scenario,
    reset,
    update_scenario,
)
from routers.situation import (
    create_event,
    create_fact,
    create_indicator,
    create_indicator_change,
    create_insight,
    create_note,
    delete_fact,
    delete_indicator_change,
    delete_insight,
    delete_note,
    update_insight,
    update_note,
    restore_fact,
    revoke_fact,
)
from routers.templates import delete_template, replace_template, start_template
from vastero import start_vastero, use_old_title

SECRETS = [actor["secret_goal"] for actor in db.read_example()["actors"]]


@pytest.fixture(autouse=True)
def seeded_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Exempelscenariot i en egen databas, så att det riktiga spelet inte rörs."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.init_db()
    start_vastero()


def projector() -> ScenarioDetail:
    return get_scenario(1, PUBLIC)


def add_action(actor_id: int) -> int:
    return create_action(
        1,
        ActionCreate(
            actor_id=actor_id,
            description=f"Plan {actor_id}",
            desired_result="Resultat",
            pro_arguments="Argument",
            supporting_fact_ids=[1],
        ), GM,
    ).id


def add_secrets() -> None:
    create_note(1, GmNoteFields(text="Hemlig anteckning"), GM)
    create_insight(1, InsightCreate(kind="risk", text="Hemlig insikt"), GM)


def test_projector_never_gets_hidden_fields() -> None:
    add_secrets()
    sent = projector().model_dump_json()
    assert not any(text in sent for text in [*SECRETS, "Hemlig anteckning", "Hemlig insikt"])
    assert all(actor.secret_goal is None for actor in projector().actors)
    full = get_scenario(1, GM)
    assert [actor.secret_goal for actor in full.actors] == SECRETS
    assert (full.notes[0].text, len(full.insights)) == ("Hemlig anteckning", 1)


def test_other_answers_do_not_leak_the_goals() -> None:
    add_secrets()
    action_id = add_action(1)
    with db.open_db() as connection:
        prompt = build_advice_prompt(connection, fetch_action(connection, action_id))
    answers = [
        prompt,
        get_report(1, GM).model_dump_json(),
        *(scenario.model_dump_json() for scenario in list_scenarios()),
    ]
    for answer in answers:
        assert not any(text in answer for text in [*SECRETS, "Hemlig anteckning"])
    assert get_report(1, GM).has_secret_goals


def test_reveal_shows_the_goals_and_reset_hides_them_again() -> None:
    add_secrets()
    assert reveal_goals(1).goals_revealed
    assert [actor.secret_goal for actor in projector().actors] == SECRETS
    assert projector().insights == []  # insikter och anteckningar visas aldrig
    assert projector().notes == []
    assert [actor.secret_goal for actor in get_report(1, GM).actors] == SECRETS
    update_actor(1, ActorUpdate(goal_result="delvis"))
    assert get_report(1, GM).actors[0].goal_result == "delvis"

    reset(1)
    assert not get_scenario(1, GM).goals_revealed
    assert all(actor.secret_goal is None for actor in projector().actors)
    assert all(actor.goal_result is None for actor in get_scenario(1, GM).actors)
    assert [note.text for note in get_scenario(1, GM).notes] == ["Hemlig anteckning"]


def test_goal_can_only_be_judged_when_revealed() -> None:
    with pytest.raises(HTTPException, match="inte avslöjade"):
        update_actor(1, ActorUpdate(goal_result="inte"))
    reveal_goals(1)
    update_actor(1, ActorUpdate(goal_result="inte"))
    assert update_actor(1, ActorUpdate(goal_result=None)).goal_result is None
    with pytest.raises(ValidationError):
        ActorUpdate(goal_result="kanske")
    with pytest.raises(HTTPException, match="Aktören finns inte"):
        update_actor(999, ActorUpdate(goal_result="inte"))
    other = create_scenario(ScenarioCreate(title="Eget")).id
    plain = create_actor(other, ActorCreate(name="A", color="#ffffff")).id
    reveal_goals(other)
    assert not get_report(other, GM).has_secret_goals
    with pytest.raises(HTTPException, match="inget dolt mål"):
        update_actor(plain, ActorUpdate(goal_result="inte"))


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
    assert get_scenario(1, GM).actions[0].description == "Plan 1"
    reveal_actions(1)
    assert [action.description for action in projector().actions] == [
        "Plan 1",
        "Plan 2",
        "Plan 3",
        "Plan 4",
    ]


def test_earlier_turns_stay_visible() -> None:
    for actor_id in (1, 2, 3, 4):
        add_action(actor_id)
    reveal_actions(1)
    for action in get_scenario(1, GM).actions:
        adjudicate_action(action.id, AdjudicateRequest())
    next_turn(1)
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
        adjudicate_action(action_id, AdjudicateRequest())
    before = get_revision(1).revision
    next_turn(1)
    assert get_revision(1).revision > before


def test_every_change_raises_the_revision(monkeypatch: pytest.MonkeyPatch) -> None:
    """Går igenom alla ändrande adresser. En ny adress måste läggas till här."""
    fake_claude(monkeypatch)
    finished = ScenarioUpdate(status="finished")
    own = create_scenario(ScenarioCreate(title="Eget")).id
    basic = create_scenario(ScenarioCreate(title="Grund", mode="grund")).id
    actor = ActorCreate(name="A", color="#ffffff")
    card = CapabilityCreate(name="Kort", kind="bonus", value=1)
    indicator = IndicatorCreate(name="I")
    conclusions = ScenarioUpdate(conclusions="X")
    note = GmNoteFields(text="X")
    counter = ActionUpdate(counter_arguments="Nej")
    insight = InsightCreate(kind="risk", text="X")
    objection = PlayerCounterCreate(text="Nej")
    player = Role("player", actor_id=1, scenario_id=1)
    why = Motivation(reason="Felklick")
    reflection = ReflectionFields(intent="X")
    item = ActionItemFields(text="X", owner_role="Y")
    step = IndicatorChangeCreate(delta=1, reason="Därför")
    drone = TokenCreate(label="Ny", x=5, y=5, reason="Därför")
    event = GmEventCreate(text="Något händer", reason="Därför")
    # (adressens funktion, scenariot, anropet), i en ordning som följer ett spel
    steps: list[tuple[Callable, int, Callable]] = [
        (create_actor, own, lambda: create_actor(own, actor)),
        (create_capability, own, lambda: create_capability(own, 5, card)),
        (create_indicator, own, lambda: create_indicator(own, indicator)),
        (switch_to_full_mode, basic, lambda: switch_to_full_mode(basic, why)),
        (update_scenario, 1, lambda: update_scenario(1, conclusions, GM)),
        (create_note, 1, lambda: create_note(1, note, GM)),
        (update_note, 1, lambda: update_note(1, note, GM)),
        (delete_note, 1, lambda: delete_note(1, GM)),
        (update_ai, 1, lambda: update_ai(1, AiUpdate(model="haiku"))),
        (draw_card, 1, lambda: draw_card(1)),
        (create_card, 1, lambda: create_card(1, CardCreate(title="Nytt", text="Text"))),
        (return_card, 1, lambda: return_card(get_scenario(1, GM).cards[0].id)),
        (update_token, 1, lambda: update_token(1, TokenUpdate(x=1, y=1), GM)),
        (confirm_token, 1, lambda: confirm_token(5, GM)),
        (hide_token, 1, lambda: hide_token(5, GM)),
        (
            create_annotation,
            1,
            lambda: create_annotation(
                1, MapAnnotationCreate(kind="arrow", x1=10, y1=10, x2=50, y2=50), GM
            ),
        ),
        (delete_annotation, 1, lambda: delete_annotation(1, GM)),
        (clear_annotations, 1, lambda: clear_annotations(1, GM)),
        (create_action, 1, lambda: [add_action(actor_id) for actor_id in (1, 2, 3, 4)]),
        (reveal_actions, 1, lambda: reveal_actions(1)),
        (create_counter, 1, lambda: create_counter(2, objection, player)),
        (delete_counter, 1, lambda: delete_counter(1, player)),
        (update_action, 1, lambda: update_action(1, counter, GM)),
        (
            adjudicate_action,
            1,
            lambda: adjudicate_action(1, AdjudicateRequest(capability_ids=[1])),
        ),
        (lock_assessment, 1, lambda: lock_assessment(2, Assessment(strong_pro=1))),
        (unlock_assessment, 1, lambda: unlock_assessment(2)),
        (restore_capability_use, 1, lambda: restore_capability_use(1, why)),
        (reopen_action, 1, lambda: reopen_action(1, why)),
        (
            adjudicate_action,
            1,
            lambda: adjudicate_action(1, AdjudicateRequest()),
        ),
        (create_token, 1, lambda: create_token(1, drone)),
        (create_event, 1, lambda: create_event(1, event)),
        (create_insight, 1, lambda: create_insight(1, insight, GM)),
        (update_insight, 1, lambda: update_insight(1, InsightUpdate(kind="risk", text="Y"), GM)),
        (delete_insight, 1, lambda: delete_insight(1, GM)),
        (create_fact, 1, lambda: create_fact(1, FactCreate(text="Nytt"), GM)),
        (delete_fact, 1, lambda: delete_fact(4, GM)),
        (revoke_fact, 1, lambda: revoke_fact(2, GM)),
        (restore_fact, 1, lambda: restore_fact(2, GM)),
        (create_indicator_change, 1, lambda: create_indicator_change(1, step, GM)),
        (delete_indicator_change, 1, lambda: delete_indicator_change(1, GM)),
        (next_turn, 1, finish_turn),
        (update_scenario, 1, lambda: update_scenario(1, finished, GM)),
        (save_reflection, 1, lambda: save_reflection(1, 1, reflection, player)),
        (reveal_goals, 1, lambda: reveal_goals(1)),
        (exclude_reflection, 1, lambda: exclude_reflection(1, ReflectionUpdate(excluded=True))),
        (
            create_action_item,
            1,
            lambda: create_action_item(1, ActionItemCreate(text="X", owner_role="Y"), GM),
        ),
        (update_action_item, 1, lambda: update_action_item(1, item, GM)),
        (delete_action_item, 1, lambda: delete_action_item(1, GM)),
        (
            update_actor,
            1,
            lambda: update_actor(1, ActorUpdate(goal_result="inte")),
        ),
        (update_scenario, 1, lambda: update_scenario(1, finished, GM)),
        (create_analysis, 1, lambda: create_analysis(1)),
        (update_analysis, 1, lambda: update_analysis(1, AnalysisUpdate(status="godkänd"))),
        (reset, 1, lambda: reset(1)),
    ]
    for endpoint, scenario_id, call in steps:
        before = get_revision(scenario_id).revision
        call()
        assert get_revision(scenario_id).revision > before, endpoint.__name__

    unchanged = {
        create_scenario,
        create_qr,  # ritar bara
        upload_map_image,  # sparar bara bildfil tills den kopplas till ett scenario
        update_ai_settings,  # gäller hela appen, sparas i .env
        import_scenario,
        preview_import,  # sparar inget
        restore_run,  # skapar en ny omgång
        start_template,
        delete_template,
        replace_template,  # en mall, inte en omgång. Startade omgångar ändras inte
        remove_scenario,  # det finns inget kvar att räkna upp
        advise_action,
        draft_action_narrative,
        fill_sketch,  # inget scenario finns än
        suggest_map,
        create_details,
    }
    changing = {
        route.endpoint
        for router in ROUTERS
        for route in router.routes
        if isinstance(route, APIRoute) and route.methods - {"GET"}
    }
    assert {endpoint for endpoint, *_ in steps} == changing - unchanged


def test_reading_does_not_change_the_revision() -> None:
    create_fact(1, FactCreate(text="Nytt"), GM)
    revision = get_revision(1).revision
    assert projector().revision == get_scenario(1, GM).revision == revision
    get_report(1, GM)
    assert get_revision(1).revision == revision
    with pytest.raises(HTTPException) as error:
        get_revision(999)
    assert error.value.status_code == 404


def test_own_scenario_can_have_secret_goals() -> None:
    own = create_scenario(ScenarioCreate(title="Eget")).id
    new = ActorCreate(name="A", color="#ffffff", secret_goal=" Dolt ")
    assert create_actor(own, new).secret_goal == "Dolt"
    assert get_scenario(own, PUBLIC).actors[0].secret_goal is None
    assert get_scenario(own, GM).actors[0].secret_goal == "Dolt"


def test_older_database_is_migrated() -> None:
    own = create_scenario(ScenarioCreate(title=db.read_example()["title"])).id
    create_actor(own, ActorCreate(name="Kraftbolaget", color="#ffffff"))
    with db.open_db() as connection:
        for table, column in [
            ("scenarios", "map_template"),
            ("scenarios", "gm_notes"),
            ("scenarios", "goals_revealed"),
            ("scenarios", "revision"),
            ("actors", "secret_goal"),
            ("actors", "goal_result"),
        ]:
            connection.execute(f"ALTER TABLE {table} DROP COLUMN {column}")
    use_old_title()
    db.init_db()
    db.init_db()
    migrated = get_scenario(1, GM)
    assert [actor.secret_goal for actor in migrated.actors] == SECRETS
    assert (migrated.notes, migrated.goals_revealed, migrated.revision) == ([], False, 0)
    assert get_scenario(own, GM).actors[0].secret_goal == ""

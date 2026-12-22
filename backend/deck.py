"""Bildleken: efterhandsanalysen som bilder. Presentationen, PDF:en, PowerPoint och Markdown ritas alla
från samma lek, så innehållet skiljer sig aldrig mellan formaten.

Ordningen följer frågorna i en AAR: vad ville vi (spelarna), vad hände (speldatan), varför (AI-analysen)
och vad gör vi nu (slutsatser, lärdomar och åtgärder). Varje bild är märkt med sin källa, och speldatans
bilder ändras aldrig av de andra källorna.

Leken bygger på rapporten, som redan döljer det som inte är avslöjat. Det som är avslaget i läget saknas
i rapporten och ger därför inga bilder. Det som inte får plats på en bild står i bildens anteckningar.
Ingen databas.
"""

import re
import textwrap
from typing import NamedTuple

from features import MODE_NAMES, is_on
from game_logic import outcome_grade, success_chance
from zones import zone_name
from models import (
    Action,
    ActionItem,
    ActorResult,
    AdvisorAgreement,
    AnalysisPart,
    Block,
    ChartBlock,
    ChartSeries,
    Deck,
    ListBlock,
    MapBlock,
    MapBlockActor,
    Reflection,
    Report,
    ReportTurn,
    Slide,
    SlideSource,
    TableBlock,
    TextBlock,
)

DEFAULT_METHOD = """\
Ett matrisspel visar hur argument och beslut samspelar. Det visar inte vad som kommer att hända.

Det här är en enda omgång, med just de här spelarna. En annan grupp kan komma fram till något annat.

Utfallen bygger på spelledarens bedömning av argumenten och på tärning. Slumpen avgjorde därför delar \
av förloppet."""

# Etiketten och sidfoten som visar varifrån en bild kommer. Etiketten är också avsnittet i PowerPoint.
DATA_LABEL = "Speldata"
DATA_FOOTER = "Källa: spelets logg"
ACTION_FOOTER = "Källa: spelledarens åtgärdslista"
PLAYERS_LABEL = "Spelarna"
PLAYERS_FOOTER = "Källa: spelarnas svar efter spelet"
AI_LABEL = "AI-analys"
AI_FOOTER = "AI-utkast, granskat av spelledaren. Modell: {model}"
AI_CELL_LIMIT = 600  # ett påstående ska få plats utan att kapas
AI_ORIGIN = "förslag från AI-analysen, godkänt av spelledaren"  # åtgärder som bygger på AI:n
NO_ANSWER = "Inget svar"

# Ett utfall gick mot oddsen om en trolig handling misslyckades eller en otrolig lyckades.
LIKELY = 0.72
UNLIKELY = 0.42

INTERVENTION_NAMES = {
    "justering": "Justering",
    "utan tärning": "Avgjort utan tärning",
    "regel": "Gick förbi en regel",
    "återöppnat": "Återöppnat avgörande",
    "kort tillbaka": "Kort tillbaka",
    "improviserat": "Improviserat",
    "händelse": "Spelledarhändelse",
    "läge": "Byte av läge",
}
GOAL_RESULTS = {"uppnått": "Uppnått", "delvis": "Delvis uppnått", "inte": "Inte uppnått"}
# agy: Fem nivåer i fullt läge, se outcome_grade i game_logic.py.
GRADE_NAMES = {
    "strong_success": "Klar framgång",
    "success": "Lyckad",
    "partial_success": "Lyckad med förbehåll",
    "failure": "Misslyckad",
    "setback": "Bakslag",
}

ANNOTATION_NAMES = {
    "arrow": "Pil",
    "line": "Spärrlinje",
    "circle": "Område",
    "cross": "Kryss",
}

MAX_TURNING_POINTS = 5
CELL_LIMIT = 220  # tecken i en ruta. Hela texten står i anteckningarna

# Bilden är 1280 x 720 punkter i alla format. Måtten här är ungefärliga och delar upp innehållet.
SLIDE_WIDTH = 1160  # innanför marginalerna
TABLE_HEIGHT = 480  # utan rubrikraden
EXTRA_HEIGHT = 80  # texten under en tabell
LEAD_HEIGHT = 50  # raden över en tabell
TABLE_LINE = 29
TABLE_CHAR = 10.5
ROW_PADDING = 16
TEXT_LINES = 12
TEXT_CHARS = 80


class Row(NamedTuple):
    """En tabellrad. note är det som ska stå i anteckningarna för bilden där raden hamnar."""

    cells: list[str]
    color: str = ""  # aktörens färg
    note: str = ""


def build_deck(
    report: Report,
    method_note: str,
    agreement: AdvisorAgreement,
    sources: tuple[SlideSource, ...] = ("data",),
    analysis: list[AnalysisPart] | None = None,
) -> Deck:
    """Bilderna från de valda källorna, i den ordning de visas. Titeln och metoden är alltid med."""
    method = method_note.strip() or DEFAULT_METHOD
    has_data = "data" in sources
    slides = [title_slide(report)]
    if has_data:
        parts = [report.scenario.background]
        if report.scenario.time_scale:
            parts.append(f"Tidsram: {report.scenario.time_scale}")
        slides += text_slides("scenario", "Scenario", "\n\n".join(part for part in parts if part))
        slides += actor_slides(report)
    if "players" in sources:
        slides += player_slides(report)
    if has_data:
        slides += [
            *turn_slides(report),
            *map_slides(report),
            *turning_point_slides(report),
            *goal_slides(report),
            *indicator_slides(report),
            *intervention_slides(report),
            *number_slides(report, agreement),
            *odds_slides(report),
        ]
    if "ai" in sources:
        slides += ai_slides(analysis or [], sources.index("ai") + 1)
    if has_data:
        slides += text_slides("conclusions", "Slutsatser", report.scenario.conclusions)
        slides += insight_slides(report)
        slides += action_item_slides(report)
    slides += text_slides("method", "Metod och begränsningar", method)
    return Deck(title=report.scenario.title, method_note=method, slides=slides)


def make_slide(kind: str, title: str, blocks: list[Block], notes: str = "") -> Slide:
    return Slide(
        kind=kind,
        title=title,
        blocks=blocks,
        notes=notes,
        source="data",
        label=DATA_LABEL,
        footer=DATA_FOOTER,
    )


# --- Bilderna ---


def title_slide(report: Report) -> Slide:
    scenario = report.scenario
    count = len(shown_turns(report))
    played = f"{count} drag" if count else "Inga drag spelade"
    blocks = [TextBlock(text=f"Efterhandsanalys. {played}, {MODE_NAMES[scenario.mode]}.")]
    if scenario.question:
        blocks.insert(0, TextBlock(text=scenario.question))
    return make_slide("title", scenario.title, blocks)


def actor_slides(report: Report) -> list[Slide]:
    rows = []
    for actor in report.actors:
        played_by = "Spelledaren" if actor.gm_controlled else "Spelare"
        rows.append(Row([actor.name, actor.goal or "Inget angivet", played_by], actor.color))
    return table_slides("actors", "Aktörer", ["Aktör", "Mål", "Styrdes av"], [27, 55, 18], rows)


def turn_slides(report: Report) -> list[Slide]:
    """Tidslinjen, minst en bild per drag."""
    slides = []
    for turn in shown_turns(report):
        rows = [Row(["Händelse", event.text, "", ""]) for event in turn.events]
        rows += [Row(["Händelsekort", f"{c.title}. {c.text}", "", ""]) for c in turn.cards]
        rows += [action_row(action, report) for action in shown_actions(turn, report)]
        rows += [Row(["Nytt faktum", fact.text, "", ""]) for fact in turn.new_facts]
        rows += [Row(["Gäller inte längre", fact.text, "", ""]) for fact in turn.revoked_facts]
        columns = ["Vem", "Handling", "Utfall", "Vad som hände"]
        label = report.scenario.turn_labels.get(str(turn.turn))
        title = f"Drag {turn.turn} · {label}" if label else f"Drag {turn.turn}"
        slides += table_slides("turn", title, columns, [19, 33, 17, 31], rows)
    return slides


def action_row(action: Action, report: Report) -> Row:
    actor = actor_of(action, report)
    graded = is_on(report.scenario.mode, "graded_outcome")
    cells = [actor.name, action.description, describe_outcome(action, graded), action.narrative]
    return Row(cells, actor.color, action_note(action, actor, report))


def action_note(action: Action, actor: ActorResult, report: Report) -> str:
    """Hela handlingen med argumenten, som inte får plats på bilden."""
    graded = is_on(report.scenario.mode, "graded_outcome")
    counters = [action.counter_arguments] if action.counter_arguments else []
    counters += [f"{item.actor_name}: {item.text}" for item in action.player_counters]
    labels = {token.id: token.label for token in report.tokens}
    moves = [
        f"{labels[move.token_id]}, {move.from_zone} till {move.to_zone}"
        for turn in report.turns
        for move in turn.moves
        if move.action_id == action.id and move.token_id in labels
    ]
    target = next(
        (item for item in report.actors if item.id == action.coordinated_with_actor_id), None
    )
    coordination_text = ""
    if target is not None:
        turn_actions = next(
            (t.actions for t in report.turns if t.turn == action.turn), []
        )
        mutual = any(
            other.actor_id == target.id and other.coordinated_with_actor_id == action.actor_id
            for other in turn_actions
        )
        if mutual:
            bonus = " (+1 godkänd)" if action.coordination_modifier > 0 else ""
            coordination_text = f"Ömsesidigt samordnad med {target.name}{bonus}"
        else:
            coordination_text = f"Förutsatte stöd från {target.name} (inte bekräftat)"
    parts = [
        ("Handling", action.description),
        ("Önskat resultat", action.desired_result),
        ("Samordning", coordination_text),
        ("Argument för", action.pro_arguments),
        ("Motargument", "; ".join(counters)),
        ("Förmågekort", ", ".join(card.name for card in action.capabilities)),
        ("Utfall", describe_outcome(action, graded)),
        ("Vad som hände", action.narrative),
        ("Förflyttning", "; ".join(moves)),
    ]
    return "\n".join([actor.name, *(f"{name}: {text}" for name, text in parts if text)])


def map_slides(report: Report) -> list[Slide]:
    """agy: Slutkartan med synliga markörer och taktiska ritningar. Tom när spelet körs utan karta."""
    if not report.tokens and not report.annotations:
        return []
    scenario = report.scenario
    actor_names = {actor.id: actor.name for actor in report.actors}
    block = MapBlock(
        map_template=scenario.map_template,
        map_image_id=scenario.map_image_id,
        map_overlay=scenario.map_overlay,
        zones=report.zones,
        tokens=report.tokens,
        annotations=report.annotations,
        actors=[
            MapBlockActor(id=actor.id, name=actor.name, color=actor.color)
            for actor in report.actors
        ],
    )
    notes: list[str] = []
    if report.tokens:
        notes.append("Markörer vid spelets slut:")
        for token in report.tokens:
            owner = actor_names.get(token.actor_id, "Neutral")
            place = zone_name(report.zones, token.x, token.y) if report.zones else "fri placering"
            hidden = " (dold)" if not token.confirmed else ""
            notes.append(f"- {token.label} ({owner}): {place}{hidden}")
    if report.annotations:
        if notes:
            notes.append("")
        notes.append("Ritningar på kartan:")
        for item in report.annotations:
            kind = ANNOTATION_NAMES.get(item.kind, item.kind)
            text = f" – {item.label}" if item.label else ""
            notes.append(f"- {kind}{text} (drag {item.created_turn})")
    return [make_slide("map", "Kartans läge", [block], "\n".join(notes))]


def turning_point_slides(report: Report) -> list[Slide]:
    """Det som avgjordes utan tärning och det med störst modifierare, i den ordning det hände."""
    graded = is_on(report.scenario.mode, "graded_outcome")
    decided = [action for action in all_actions(report) if action.success is not None]
    moments = [item for item in decided if item.forced_outcome or item.modifier]
    moments.sort(key=lambda item: (item.forced_outcome is None, -abs(item.modifier or 0)))
    rows = []
    for action in sorted(moments[:MAX_TURNING_POINTS], key=lambda item: (item.turn, item.id)):
        actor = actor_of(action, report)
        reason = f"Modifierare {signed(action.modifier or 0)}"
        if action.forced_outcome:
            reason = "Avgjord utan tärning"
        cells = [
            str(action.turn),
            actor.name,
            action.description,
            reason,
            outcome_word(action, graded),
        ]
        rows.append(Row(cells, actor.color))
    columns = ["Drag", "Aktör", "Handling", "Varför den sticker ut", "Utfall"]
    # Kortare texter, så att de får plats på en bild. Hela handlingen står på bilden för sitt drag.
    return table_slides(
        "turning_points", "Vändpunkter", columns, [8, 22, 34, 22, 14], rows, color_column=1, limit=90
    )


def goal_slides(report: Report) -> list[Slide]:
    revealed = report.scenario.goals_revealed and report.has_secret_goals
    columns, widths = ["Aktör", "Öppet mål", "Lyckade handlingar"], [25, 52, 23]
    if revealed:
        columns = ["Aktör", "Öppet mål", "Lyckade", "Dolt mål", "Bedömning"]
        widths = [19, 26, 15, 26, 14]
    rows = []
    for actor in report.actors:
        won = share_of(actor.successes, actor.successes + actor.failures)
        cells = [actor.name, actor.goal or "Inget angivet", won]
        if revealed and actor.secret_goal:
            cells += [actor.secret_goal, GOAL_RESULTS.get(actor.goal_result or "", "Inte bedömt")]
        elif revealed:
            cells += ["Inget", ""]
        rows.append(Row(cells, actor.color))
    hidden = ["Aktörerna har dolda mål som inte är avslöjade."] if report.has_secret_goals else []
    return table_slides(
        "goals", "Måluppfyllelse", columns, widths, rows, extra=[] if revealed else hidden
    )


def indicator_slides(report: Report) -> list[Slide]:
    if not report.indicators:
        return []
    first = report.indicators[0]
    chart = ChartBlock(
        categories=["Start" if p.turn == 0 else f"Drag {p.turn}" for p in first.values],
        series=[
            ChartSeries(name=item.name, values=[point.value for point in item.values])
            for item in report.indicators
        ],
        min=first.min_value,
        max=first.max_value,
    )
    summary = ListBlock(
        items=[
            f"{item.name}: {item.start_value} till {item.value}. "
            f"Högt värde är {'bra' if item.higher_is_better else 'dåligt'}."
            for item in report.indicators
        ]
    )
    changes = [(change, item.name) for item in report.indicators for change in item.changes]
    changes.sort(key=lambda pair: (pair[0].turn, pair[0].id))
    rows = [
        Row([str(change.turn), name, signed(change.delta), change.reason])
        for change, name in changes
    ]
    columns = ["Drag", "Indikator", "Ändring", "Motivering"]
    title = "Varför indikatorerna ändrades"
    return [
        make_slide("indicators", "Indikatorer över tid", [chart, summary]),
        *table_slides("indicator_changes", title, columns, [8, 27, 13, 52], rows),
    ]


def intervention_slides(report: Report) -> list[Slide]:
    title = "Spelledarens ingrepp"
    if not report.interventions:
        none = TextBlock(text="Spelledaren gjorde inga ingrepp.")
        return [make_slide("interventions", title, [none])]
    rows = [
        Row([str(item.turn), INTERVENTION_NAMES[item.kind], item.description, item.reason])
        for item in report.interventions
    ]
    columns = ["Drag", "Ingrepp", "Vad som gjordes", "Motivering"]
    return table_slides("interventions", title, columns, [8, 22, 35, 35], rows)


def number_slides(report: Report, agreement: AdvisorAgreement) -> list[Slide]:
    actions = all_actions(report)
    rows = [
        number_row(actor.name, [a for a in actions if a.actor_id == actor.id], actor.color)
        for actor in report.actors
    ]
    rows.append(number_row("Alla", actions))
    extra = ["Snittet räknas bara på handlingar som avgjordes med tärning."]
    if agreement.judged:
        extra.append(
            "Spelledaren bedömde argumenten likadant som AI-rådgivaren "
            f"{share_of(agreement.agreed, agreement.judged)}."
        )
    columns = ["Aktör", "Lyckade handlingar", "Modifierare i snitt", "Motargument mot aktören"]
    return table_slides("numbers", "Nyckeltal", columns, [28, 23, 22, 27], rows, extra=extra)


def number_row(name: str, actions: list[Action], color: str = "") -> Row:
    decided = [action for action in actions if action.success is not None]
    rolled = [action.modifier or 0 for action in decided if action.roll is not None]
    average = f"{sum(rolled) / len(rolled):+.1f}".replace(".", ",") if rolled else "–"
    # Spelledarens fält räknas som ett motargument, även om det innehåller flera.
    counters = sum(a.counter_count + bool(a.counter_arguments.strip()) for a in actions)
    won = sum(action.success is True for action in decided)
    return Row([name, share_of(won, len(decided)), average, str(counters)], color)


def insight_slides(report: Report) -> list[Slide]:
    rows = [
        Row([str(turn.turn), item.kind.capitalize(), item.text])
        for turn in report.turns
        for item in turn.insights
    ]
    columns = ["Drag", "Typ", "Insikt"]
    return table_slides("insights", "Lärdomar under spelet", columns, [8, 14, 78], rows)


def odds_slides(report: Report) -> list[Slide]:
    """Handlingar där tärningen gick emot det troliga. Framtvingade utfall räknas inte."""
    if not is_on(report.scenario.mode, "odds"):
        return []
    title = "Gick mot oddsen"
    rolled = [
        action
        for action in all_actions(report)
        if action.success is not None and action.roll is not None and not action.forced_outcome
    ]
    against = [action for action in rolled if went_against_odds(action)]
    lead = f"{len(against)} av {len(rolled)} utfall gick mot oddsen."
    if not against:
        none = TextBlock(text="Inget utfall som avgjordes med tärning gick mot oddsen.")
        return [make_slide("odds", title, [TextBlock(text=lead), none])]
    graded = is_on(report.scenario.mode, "graded_outcome")
    rows = []
    for action in against:
        actor = actor_of(action, report)
        chance = f"{round(100 * success_chance(action.modifier or 0))} %"
        cells = [
            str(action.turn),
            actor.name,
            action.description,
            chance,
            describe_outcome(action, graded),
        ]
        rows.append(Row(cells, actor.color))
    columns = ["Drag", "Aktör", "Handling", "Chans att lyckas", "Slag och utfall"]
    extra = [
        "Minst 72 % chans men misslyckades, eller högst 42 % chans men lyckades. "
        "Utfall som spelledaren bestämde utan tärning räknas inte."
    ]
    widths = [8, 21, 33, 16, 22]
    return table_slides("odds", title, columns, widths, rows, color_column=1, extra=extra, lead=lead)


def went_against_odds(action: Action) -> bool:
    chance = success_chance(action.modifier or 0)
    return chance <= UNLIKELY if action.success else chance >= LIKELY


def action_item_slides(report: Report) -> list[Slide]:
    rows = [
        Row([item.priority.capitalize(), item.text, item.owner_role, describe_basis(item)])
        for item in report.action_items
    ]
    columns = ["Prioritet", "Åtgärd", "Ansvarig roll", "Bygger på"]
    slides = table_slides("action_items", "Åtgärder", columns, [12, 32, 25, 31], rows, limit=None)
    return [slide.model_copy(update={"footer": ACTION_FOOTER}) for slide in slides]


def describe_basis(item: ActionItem) -> str:
    """Lärdomen, dragen och ursprunget på var sin rad."""
    # AI:ns rader slutar med en hänvisning till drag. Dragen får en egen rad här i stället.
    lesson = re.sub(r"\s*\([^()]*\bdrag\s+\d[^()]*\)\.?$", "", item.lesson, flags=re.IGNORECASE)
    parts = [shorten(lesson, CELL_LIMIT)] if lesson else []
    if item.turns:
        parts.append(f"Drag {', '.join(str(turn) for turn in item.turns)}")
    if item.from_ai:
        parts.append(AI_ORIGIN[0].upper() + AI_ORIGIN[1:])
    return "\n".join(parts) or "–"


# --- Spelarnas svar ---


def player_slides(report: Report) -> list[Slide]:
    """Spelarnas egna ord, per roll. De kapas aldrig."""
    answers = {item.actor_id: item for item in report.reflections if not item.excluded}
    slides = []
    for actor in report.actors:
        if actor.id in answers:
            slides += answer_slides(actor, answers[actor.id])
    slides += belief_slides(report, answers)
    marks = {"source": "players", "label": PLAYERS_LABEL, "footer": PLAYERS_FOOTER}
    return [slide.model_copy(update=marks) for slide in slides]


def answer_slides(actor: ActorResult, answer: Reflection) -> list[Slide]:
    rows = [
        Row(["Vad ville vi uppnå?", answer.intent or NO_ANSWER]),
        Row(["Vad överraskade oss?", answer.surprise or NO_ANSWER]),
    ]
    title = f"Med egna ord: {actor.name}"
    return table_slides("reflection", title, ["Fråga", "Svar"], [28, 72], rows, limit=None)


def belief_slides(report: Report, answers: dict[int, Reflection]) -> list[Slide]:
    """Vad de andra trodde att en aktör ville, bredvid det verkliga dolda målet."""
    if not any(answer.beliefs for answer in answers.values()):
        return []
    widths = [20, 48, 32]
    rows = []
    for target in report.actors:
        beliefs = [
            f"{actor.name}: {belief.text}"
            for actor in report.actors
            if actor.id in answers
            for belief in answers[actor.id].beliefs
            if belief.actor_id == target.id
        ] or [NO_ANSWER]
        # Svar som inte får plats på en bild fortsätter på nästa rad, som hamnar på nästa bild.
        cells = [target.name, beliefs[0], target.secret_goal or "Inget dolt mål"]
        for belief in beliefs[1:]:
            longer = [cells[0], f"{cells[1]}\n{belief}", cells[2]]
            if row_height(longer, widths) > TABLE_HEIGHT:
                rows.append(Row(cells, target.color))
                cells = [f"{target.name} (forts.)", belief, cells[2]]
            else:
                cells = longer
        rows.append(Row(cells, target.color))
    columns = ["Aktör", "Vad de andra trodde att aktören ville", "Aktörens dolda mål"]
    title = "Vad trodde de om varandra?"
    return table_slides("beliefs", title, columns, widths, rows, limit=None)


# --- AI-analysen ---


def ai_slides(parts: list[AnalysisPart], number: int) -> list[Slide]:
    """De godkända delarna av AI-analysen. number är delens plats bland de valda källorna."""
    approved = [part for part in parts if part.status == "godkänd"]
    slides = [divider_slide(parts, approved, number)]
    for part in approved:
        slides += analysis_slides(part)
    return slides


def divider_slide(parts: list[AnalysisPart], approved: list[AnalysisPart], number: int) -> Slide:
    lines = [
        "Texterna i den här delen är skrivna av en AI. Den har läst spelets logg och spelledarens "
        "underlag, inget annat.",
        f"Bara det som spelledaren har granskat och godkänt visas: {len(approved)} av {len(parts)} delar.",
        "Inom parentes står draget och aktören som ett påstående bygger på. AI:n kan ha fel.",
    ]
    title = AI_LABEL if number == 1 else f"Del {number}: {AI_LABEL}"
    slide = make_slide("divider", title, [TextBlock(text=line) for line in lines])
    return mark_as_ai(slide, approved[0])


def analysis_slides(part: AnalysisPart) -> list[Slide]:
    """En del av analysen som tabell, med rubrikerna till vänster."""
    rows = [Row([heading, claim]) for heading, claim in read_claims(part.text)]
    title = f"Analys: {part.title}" if part.part == "aktör" else part.title
    columns = ["Område", "Bedömning"]
    slides = table_slides("analysis", title, columns, [22, 78], rows, limit=AI_CELL_LIMIT)
    for slide in slides:
        table = slide.blocks[0]
        # Rubriken skrivs bara ut en gång per bild.
        headings = [cells[0] for cells in table.rows]
        for cells, previous in zip(table.rows[1:], headings):
            if cells[0] == previous:
                cells[0] = ""
    return [mark_as_ai(slide, part) for slide in slides]


def mark_as_ai(slide: Slide, part: AnalysisPart) -> Slide:
    footer = AI_FOOTER.format(model=part.model)
    if part.edited and slide.kind != "divider":
        footer += ". Redigerad av spelledaren"
    return slide.model_copy(update={"source": "ai", "label": AI_LABEL, "footer": footer})


def read_claims(text: str) -> list[tuple[str, str]]:
    """(rubrik, påstående) per rad som börjar med ett streck. En rad utan streck är en rubrik, men
    följs den inte av några streck är den ett eget påstående."""
    claims = []
    heading, used = "", True
    for line in filter(None, map(str.strip, text.splitlines())):
        if line.startswith("- "):
            claims.append((heading, line[2:].strip()))
            used = True
        else:
            if not used:
                claims.append(("", heading))
            heading, used = line, False
    if not used:
        claims.append(("", heading))
    return claims


# --- Urval och ord ---


def shown_actions(turn: ReportTurn, report: Report) -> list[Action]:
    """Handlingar som inte är avslöjade visas aldrig, för leken är till för hela rummet."""
    return [item for item in turn.actions if item.turn <= report.scenario.revealed_turn]


def shown_turns(report: Report) -> list[ReportTurn]:
    return [
        turn
        for turn in report.turns
        if shown_actions(turn, report)
        or turn.events
        or turn.cards
        or turn.new_facts
        or turn.revoked_facts
    ]


def all_actions(report: Report) -> list[Action]:
    return [action for turn in report.turns for action in shown_actions(turn, report)]


def actor_of(action: Action, report: Report) -> ActorResult:
    return next(actor for actor in report.actors if actor.id == action.actor_id)


def share_of(part: int, whole: int) -> str:
    return f"{part} av {whole} ({round(100 * part / whole)} %)" if whole else "–"


def signed(number: int) -> str:
    return f"{number:+d}" if number else "0"


def outcome_word(action: Action, graded: bool = False) -> str:
    if action.lapsed:
        return "Utgick"
    if action.success is None:
        return "Inte avgjord"
    if graded and action.forced_outcome is None and action.roll is not None:
        return GRADE_NAMES[outcome_grade(action.roll, action.modifier or 0)]
    return "Lyckad" if action.success else "Misslyckad"


def describe_outcome(action: Action, graded: bool = False) -> str:
    word = outcome_word(action, graded)
    if action.forced_outcome:
        return f"{word}. Avgjordes av spelledaren"
    if action.roll is None:
        return word
    modifier = action.modifier or 0
    sign = "-" if modifier < 0 else "+"
    dice = " (egna tärningar)" if action.own_dice else ""
    return f"{word}. {action.roll}{dice} {sign} {abs(modifier)} = {action.roll + modifier}"


# --- Dela upp det som inte får plats ---


def shorten(text: str, limit: int) -> str:
    """Kapar vid ett ord och lägger till tre punkter. Radbrytningar blir mellanslag."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    return f"{cut.rsplit(' ', 1)[0] if ' ' in cut else cut}…"


def row_height(cells: list[str], widths: list[int]) -> int:
    lines = []
    for text, width in zip(cells, widths, strict=True):
        characters = max(1, int((SLIDE_WIDTH * width / 100 - 24) / TABLE_CHAR))
        wrapped = [len(textwrap.wrap(line, characters)) or 1 for line in text.split("\n")]
        lines.append(sum(wrapped))
    return max(lines) * TABLE_LINE + ROW_PADDING


def table_slides(
    kind: str,
    title: str,
    columns: list[str],
    widths: list[int],
    rows: list[Row],
    color_column: int = 0,
    extra: list[str] | None = None,
    limit: int | None = CELL_LIMIT,
    lead: str = "",
) -> list[Slide]:
    """En tabell på så många bilder som behövs. Inga rader ger ingen bild. color_column är kolumnen
    med aktörens namn, extra är rader under tabellen på den sista bilden,
    limit är högsta antalet tecken i en ruta (None = kapa aldrig) och lead är en rad över tabellen på
    den första bilden."""
    room = TABLE_HEIGHT - (EXTRA_HEIGHT if extra else 0) - (LEAD_HEIGHT if lead else 0)
    pages: list[list[Row]] = []
    used = 0
    for row in rows:
        short = row.cells if limit is None else [shorten(cell, limit) for cell in row.cells]
        note = row.note
        if not note and any(cut.endswith("…") for cut in short):
            full = zip(columns, row.cells, strict=True)
            note = "\n".join(f"{name}: {text}" for name, text in full if text)
        height = row_height(short, widths)
        if not pages or used + height > room:
            pages.append([])
            used = 0
        pages[-1].append(Row(short, row.color, note))
        used += height
    slides = []
    for number, page in enumerate(pages, 1):
        table = TableBlock(
            columns=columns,
            widths=widths,
            rows=[row.cells for row in page],
            colors=[row.color for row in page],
            color_column=color_column,
        )
        notes = "\n\n".join(row.note for row in page if row.note)
        slides.append(make_slide(kind, numbered(title, number, len(pages)), [table], notes))
    if slides and lead:
        slides[0].blocks.insert(0, TextBlock(text=lead))
    if slides and extra:
        slides[-1].blocks.append(ListBlock(items=extra))
    return slides


def text_slides(kind: str, title: str, text: str) -> list[Slide]:
    """Löpande text på så många bilder som behövs. Tom text ger ingen bild."""
    pages: list[list[str]] = []
    room = 0.0  # rader kvar på bilden
    for paragraph in text.splitlines():
        lines = textwrap.wrap(paragraph, TEXT_CHARS)
        while lines:
            if room < min(len(lines), 2):  # en ensam rad av ett längre stycke ser konstig ut
                pages.append([])
                room = TEXT_LINES
            count = min(len(lines), int(room))
            pages[-1].append(" ".join(lines[:count]))
            lines = lines[count:]
            room -= count + 0.5  # ett halvt för luften mellan stycken
    return [
        make_slide(
            kind, numbered(title, number, len(pages)), [TextBlock(text=part) for part in page]
        )
        for number, page in enumerate(pages, 1)
    ]


def numbered(title: str, number: int, count: int) -> str:
    return f"{title} ({number} av {count})" if count > 1 else title

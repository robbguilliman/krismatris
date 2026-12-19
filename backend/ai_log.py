"""Sparar vad AI:n kostade och vad den föreslog. Båda är mätdata och överlever en nollställning."""

import json
import sqlite3

from ai_advisor import Advice
from ai_cost import AiKind, Usage, to_sek
from features import MODE_NAMES
from models import AdjudicateRequest, AdvisorAgreement, AdvisorJudgment, AdvisorStats

MEASURED_CALLS = 20  # så många av de senaste anropen räknas med i det vanliga priset
MIN_MEASURED_CALLS = 3  # färre än så säger för lite


def save_usage(
    connection: sqlite3.Connection, scenario_id: int | None, kind: AiKind, usage: Usage
) -> None:
    # Omgången kan ha tagits bort medan AI:n svarade. Kostnaden ska räknas ändå.
    exists = connection.execute("SELECT 1 FROM scenarios WHERE id = ?", (scenario_id,)).fetchone()
    connection.execute(
        """INSERT INTO ai_usage (scenario_id, kind, model, input_tokens, cache_write_tokens,
                                 cache_read_tokens, output_tokens, cost)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (scenario_id if exists else None, kind, *usage),
    )


def spent_this_month(connection: sqlite3.Connection) -> float:
    """Kronor sedan den första i månaden (UTC), för alla omgångar, även borttagna."""
    row = connection.execute(
        """SELECT TOTAL(cost) AS cost FROM ai_usage
           WHERE strftime('%Y-%m', created_at) = strftime('%Y-%m', 'now')"""
    ).fetchone()
    return to_sek(row["cost"])


def spent_in_run(connection: sqlite3.Connection, scenario_id: int) -> float:
    row = connection.execute(
        "SELECT TOTAL(cost) AS cost FROM ai_usage WHERE scenario_id = ?", (scenario_id,)
    ).fetchone()
    return to_sek(row["cost"])


def measured_cost(connection: sqlite3.Connection, kind: AiKind, model_id: str) -> float | None:
    """Snittet i dollar för de senaste anropen, eller None om de är för få."""
    costs = [
        row["cost"]
        for row in connection.execute(
            "SELECT cost FROM ai_usage WHERE kind = ? AND model = ? ORDER BY id DESC LIMIT ?",
            (kind, model_id, MEASURED_CALLS),
        )
    ]
    return sum(costs) / len(costs) if len(costs) >= MIN_MEASURED_CALLS else None


def save_judgment(
    connection: sqlite3.Connection,
    scenario: sqlite3.Row,
    action: sqlite3.Row,
    model_id: str,
    advice: Advice,
) -> None:
    """Sparar AI:ns förslag. Frågar spelledaren igen gäller det nya förslaget."""
    still_open = connection.execute(
        "SELECT 1 FROM actions WHERE id = ? AND success IS NULL", (action["id"],)
    ).fetchone()
    if still_open is None:
        return  # avgjord eller borttagen medan AI:n svarade
    connection.execute("DELETE FROM advisor_judgments WHERE action_id = ?", (action["id"],))
    connection.execute(
        """INSERT INTO advisor_judgments
               (scenario_id, template_key, mode, action_id, turn, action, model, assessment,
                strong_pro, strong_counter)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            scenario["id"],
            scenario["template_key"],
            scenario["mode"],
            action["id"],
            action["turn"],
            action["description"],
            model_id,
            advice.model_dump_json(include={"arguments", "question"}),
            advice.strong_pro,
            advice.strong_counter,
        ),
    )


def decide_judgment(
    connection: sqlite3.Connection, action_id: int, request: AdjudicateRequest
) -> None:
    """Sparar vad spelledaren kom fram till. Gör inget om AI:n inte tillfrågades."""
    connection.execute(
        """UPDATE advisor_judgments
           SET final_pro = ?, final_counter = ?, forced = ?, reason = ? WHERE action_id = ?""",
        (
            request.strong_pro,
            request.strong_counter,
            request.forced_outcome is not None,
            request.advice_reason,
            action_id,
        ),
    )


def reopen_judgment(connection: sqlite3.Connection, action_id: int) -> None:
    connection.execute(
        """UPDATE advisor_judgments
           SET final_pro = NULL, final_counter = NULL, forced = 0, reason = ''
           WHERE action_id = ?""",
        (action_id,),
    )


def fetch_judgments(connection: sqlite3.Connection, template_key: str) -> list[AdvisorJudgment]:
    """Alla avgjorda bedömningar i mallens omgångar, den äldsta först."""
    rows = connection.execute(
        """SELECT * FROM advisor_judgments
           WHERE template_key = ? AND final_pro IS NOT NULL ORDER BY id""",
        (template_key,),
    )
    return [AdvisorJudgment(**dict(row) | json.loads(row["assessment"])) for row in rows]


def count_run_agreement(connection: sqlite3.Connection, scenario_id: int) -> AdvisorAgreement:
    """Samma sak för en enda omgång. Bedömningar från före en nollställning räknas inte."""
    row = connection.execute(
        """SELECT COUNT(*) AS judged,
                  TOTAL(strong_pro = final_pro AND strong_counter = final_counter) AS agreed
           FROM advisor_judgments
           WHERE scenario_id = ? AND action_id IS NOT NULL AND final_pro IS NOT NULL
                 AND forced = 0""",
        (scenario_id,),
    ).fetchone()
    return AdvisorAgreement(judged=row["judged"], agreed=int(row["agreed"]))


def count_agreement(judgments: list[AdvisorJudgment]) -> AdvisorStats:
    """Att avgöra utan tärning säger inget om argumenten, så de bedömningarna räknas för sig."""
    modes = {}
    for mode in MODE_NAMES:
        rolled = [item for item in judgments if item.mode == mode and not item.forced]
        agreed = [
            item
            for item in rolled
            if (item.strong_pro, item.strong_counter) == (item.final_pro, item.final_counter)
        ]
        modes[mode] = AdvisorAgreement(judged=len(rolled), agreed=len(agreed))
    return AdvisorStats(modes=modes, forced=sum(item.forced for item in judgments))

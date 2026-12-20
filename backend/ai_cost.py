"""Vad AI:n kostar: modellerna, priserna och månadstaket. Ingen databas.

Priserna kommer från https://platform.claude.com/docs/en/about-claude/pricing. Ändras de där ska de
ändras här och i KOSTNADER.md.
"""

from typing import Any, Literal, NamedTuple

from settings import read_setting

ModelChoice = Literal["none", "haiku", "sonnet", "opus"]
AiKind = Literal[
    "advice", "narrative", "analysis", "sketch", "map", "actors", "details", "part"
]
RUN_KINDS: tuple[AiKind, ...] = ("advice", "narrative", "analysis")  # frågorna i en omgång
CACHED_KINDS: tuple[AiKind, ...] = ("advice", "narrative")  # frågas flera gånger i rad
SETUP_KINDS: tuple[AiKind, ...] = ("sketch", "map", "actors", "details", "part")  # Nytt scenario

DEFAULT_MODEL: ModelChoice = "sonnet"
SEK_PER_USD = 10  # ungefärlig kurs, bara för att visa priset i kronor
BUDGET_NAME = "AI_MONTHLY_BUDGET"
DEFAULT_BUDGET = 50.0  # kronor per månad
CACHE_WRITE_FACTOR = 1.25  # att spara i cachen i fem minuter kostar 25 % extra


class Price(NamedTuple):
    """Dollar per miljon tokens."""

    input: float
    output: float
    cache_read: float


class AiModel(NamedTuple):
    id: str  # modellens namn i API:et
    name: str


class CallSize(NamedTuple):
    """Antagen storlek på ett anrop, i tokens. max_output är taket som skickas till API:et."""

    input: int  # utan scenariots eget underlag
    output: int
    max_input: int
    max_output: int
    timeout: int = 90  # sekunder. Ett avbrutet anrop kostar ändå, så hellre för lång tid


class Usage(NamedTuple):
    """Det som ett anrop förbrukade. cost är i dollar."""

    model: str
    input_tokens: int
    cache_write_tokens: int
    cache_read_tokens: int
    output_tokens: int
    cost: float


MODELS: dict[str, AiModel] = {
    "haiku": AiModel("claude-haiku-5-5", "Haiku 5.5"),
    "sonnet": AiModel("claude-sonnet-5-5", "Sonnet 5.5"),
    "opus": AiModel("claude-opus-5-5", "Opus 5.5"),
}
PRICES = {
    "claude-haiku-5-5": Price(0.10, 0.50, 0.01),
    "claude-sonnet-5-5": Price(2, 10, 0.10),
    "claude-opus-5-5": Price(4, 20, 0.20),
    # Reservmodeller, om säkerhetsfiltret i den valda modellen säger nej.
    "claude-sonnet-5": Price(2, 10, 0.20),
    "claude-opus-5": Price(5, 25, 0.50),
    "claude-opus-4-8": Price(5, 25, 0.50),
}
MAX_HISTORY_TOKENS = 5_000  # äldre drag än så utelämnas, så att priset inte växer med spelet
CALL_SIZES: dict[AiKind, CallSize] = {
    "advice": CallSize(input=2_500, output=1_200, max_input=10_000, max_output=6_000),
    "narrative": CallSize(input=2_500, output=600, max_input=10_000, max_output=3_000),
    "analysis": CallSize(
        input=7_000, output=5_000, max_input=16_000, max_output=20_000, timeout=400
    ),
    "sketch": CallSize(
        input=1_500, output=900, max_input=9_000, max_output=6_000, timeout=180
    ),
    "map": CallSize(
        input=2_000, output=1_200, max_input=9_000, max_output=6_000, timeout=180
    ),
    "actors": CallSize(
        input=2_000, output=2_000, max_input=9_000, max_output=10_000, timeout=250
    ),
    "details": CallSize(
        input=4_000, output=4_000, max_input=20_000, max_output=20_000, timeout=500
    ),
    "part": CallSize(  # en av delarna i steg 4
        input=3_000, output=1_200, max_input=20_000, max_output=8_000, timeout=250
    ),
}


def count_tokens(text: str) -> int:
    """Ungefärligt antal tokens i en svensk text. Det verkliga antalet står i kostnadsloggen."""
    return round(len(text) / 2.5)


def to_sek(dollars: float) -> float:
    return dollars * SEK_PER_USD


def call_cost(
    model_id: str, input_tokens: int, output_tokens: int, cache_write: int = 0, cache_read: int = 0
) -> float:
    """Kostnaden i dollar. input_tokens är det som varken skrevs till eller lästes från cachen."""
    price = PRICES[model_id]
    return (
        input_tokens * price.input
        + cache_write * price.input * CACHE_WRITE_FACTOR
        + cache_read * price.cache_read
        + output_tokens * price.output
    ) / 1_000_000


def estimate(model_id: str, kind: AiKind, material_tokens: int) -> tuple[float, float]:
    """Antagen och högsta kostnad i dollar. material_tokens är scenariots underlag och kriterier."""
    size = CALL_SIZES[kind]
    typical = call_cost(model_id, size.input, size.output, cache_write=material_tokens)
    most = call_cost(model_id, 0, size.max_output, cache_write=size.max_input + material_tokens)
    return typical, most


def read_usage(response: Any, model_id: str) -> Usage:
    """Räknar ihop ett svar. Har en reservmodell hoppat in räknas alla försök, till sina priser."""
    attempts = response.usage.iterations or [response.usage]
    counts = [0, 0, 0, 0]
    cost = 0.0
    for attempt in attempts:
        tokens = [
            getattr(attempt, name, None) or 0
            for name in (
                "input_tokens",
                "cache_creation_input_tokens",
                "cache_read_input_tokens",
                "output_tokens",
            )
        ]
        used_model = getattr(attempt, "model", None)
        priced_as = used_model if used_model in PRICES else model_id
        plain, written, read, output = tokens
        cost += call_cost(priced_as, plain, output, written, read)
        counts = [total + count for total, count in zip(counts, tokens)]
    return Usage(model_id, *counts, cost)


def read_budget() -> float:
    """Månadstaket i kronor ur .env. 0 stänger av AI:n. Går värdet inte att läsa gäller 50."""
    try:
        budget = float(read_setting(BUDGET_NAME).replace(",", "."))
    except ValueError:
        return DEFAULT_BUDGET
    return budget if budget >= 0 else DEFAULT_BUDGET  # gäller även texten nan

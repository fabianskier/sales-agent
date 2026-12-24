"""Stop calling Claude before the day costs more than DAILY_LIMIT, adding up the calls of every customer."""

from datetime import datetime
from decimal import Decimal

from psycopg import Connection

from sales_agent.agent.costs import MAX_PROMPT_TOKENS, call_cost
from sales_agent.business.deliveries import PARAGUAY

DAILY_LIMIT = Decimal(1)  # US dollars

# Anthropic rejected these before Claude started to answer. Any other failure may have been billed.
REJECTED = r" (4\d\d|529)$"


def can_call(conn: Connection, model: str, max_output_tokens: int) -> bool:
    """Say whether the most expensive call possible still fits in what is left for today.

    Calls that start at the same moment do not see each other, so together they can go slightly over.
    """
    most = call_cost(model, MAX_PROMPT_TOKENS, max_output_tokens)
    return spent_today(conn, unknown_cost=most) + most <= DAILY_LIMIT


def spent_today(conn: Connection, unknown_cost: Decimal) -> Decimal:
    """Add up the calls since midnight in Paraguay. The ones that may have been billed count as unknown_cost."""
    midnight = _now().replace(hour=0, minute=0, second=0, microsecond=0)
    row = conn.execute(
        """
        SELECT coalesce(sum(CASE WHEN error ~ %(rejected)s THEN 0 ELSE coalesce(cost_usd, %(unknown)s) END), 0)
        FROM claude_calls
        WHERE started_at >= %(midnight)s
        """,
        {"rejected": REJECTED, "unknown": unknown_cost, "midnight": midnight},
    ).fetchone()
    assert row is not None  # an aggregate always returns one row
    return Decimal(row[0])


def _now() -> datetime:
    return datetime.now(PARAGUAY)

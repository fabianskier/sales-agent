"""Make a call to Claude and record its cost, its time and its error. The conversation is not stored here."""

import time
from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal

import anthropic
from anthropic.types import Message
from psycopg import Connection

from sales_agent.agent.costs import call_cost
from sales_agent.business.users import User


def recorded_call(conn: Connection, user: User, model: str, call: Callable[[], Message]) -> tuple[Message, Decimal]:
    """Run the call and return the response with its cost. If it fails, record the error and raise it again.

    Use a connection in autocommit mode: if a transaction were undone later, the record of the spending would be lost.
    """
    started_at, clock = datetime.now(UTC), time.monotonic()
    try:
        response = call()
    except anthropic.APIError as error:
        # Only the kind of error: its message can include part of what was sent.
        status = f" {error.status_code}" if isinstance(error, anthropic.APIStatusError) else ""
        request_id = error.request_id if isinstance(error, anthropic.APIStatusError) else None
        conn.execute(
            """
            INSERT INTO claude_calls (started_at, user_id, model, duration_ms, request_id, error)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (started_at, user.id, model, _ms_since(clock), request_id, f"{type(error).__name__}{status}"),
        )
        raise

    duration_ms = _ms_since(clock)
    usage = response.usage
    cost = call_cost(model, usage.input_tokens, usage.output_tokens)
    conn.execute(
        """
        INSERT INTO claude_calls
            (started_at, user_id, model, duration_ms, request_id, input_tokens, output_tokens, cost_usd, stop_reason)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            started_at,
            user.id,
            model,
            duration_ms,
            response._request_id,
            usage.input_tokens,
            usage.output_tokens,
            cost,
            response.stop_reason,
        ),
    )
    return response, cost


def _ms_since(clock: float) -> int:
    return round((time.monotonic() - clock) * 1000)

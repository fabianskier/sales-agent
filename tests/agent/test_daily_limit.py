from datetime import datetime, timedelta
from decimal import Decimal

import pytest
from psycopg import Connection

from sales_agent.agent import daily_limit
from sales_agent.agent.daily_limit import DAILY_LIMIT, can_call, spent_today
from sales_agent.agent.loop import PAUSED, answer
from sales_agent.business.deliveries import PARAGUAY
from sales_agent.business.users import User, get_user
from scripted_claude import MODEL, ScriptedClaude, ask_tool, say

NOON = datetime(2026, 11, 9, 12, tzinfo=PARAGUAY)
MIDNIGHT = NOON.replace(hour=0)
MOST = Decimal("0.011")  # 100,000 tokens of input and 2,000 of output with Haiku


@pytest.fixture(autouse=True)
def at_noon(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(daily_limit, "_now", lambda: NOON)


def add_call(conn: Connection, user: User, cost: Decimal | None, error: str | None = None, at: datetime = NOON) -> None:
    tokens = None if cost is None else 1
    conn.execute(
        """
        INSERT INTO claude_calls (started_at, user_id, model, duration_ms, input_tokens, output_tokens, cost_usd, error)
        VALUES (%s, %s, %s, 1, %s, %s, %s, %s)
        """,
        (at, user.id, MODEL, tokens, tokens, cost, error),
    )


def test_adds_the_calls_of_every_customer(conn: Connection, lucia: User) -> None:
    sofia = get_user(conn, "sofia")
    assert sofia is not None
    add_call(conn, lucia, Decimal("0.2"))
    add_call(conn, sofia, Decimal("0.3"))

    assert spent_today(conn, unknown_cost=MOST) == Decimal("0.5")


def test_the_day_starts_at_midnight_in_paraguay(conn: Connection, lucia: User) -> None:
    add_call(conn, lucia, Decimal("0.2"), at=MIDNIGHT - timedelta(seconds=1))
    add_call(conn, lucia, Decimal("0.3"), at=MIDNIGHT)

    assert spent_today(conn, unknown_cost=MOST) == Decimal("0.3")


@pytest.mark.parametrize(
    ("error", "counted"),
    [
        ("APITimeoutError", MOST),
        ("APIConnectionError", MOST),
        ("InternalServerError 500", MOST),
        ("AuthenticationError 401", 0),
        ("RateLimitError 429", 0),
        ("OverloadedError 529", 0),
    ],
)
def test_a_failure_counts_unless_it_was_rejected(conn: Connection, lucia: User, error: str, counted: Decimal) -> None:
    add_call(conn, lucia, None, error)

    assert spent_today(conn, unknown_cost=MOST) == counted


def test_the_last_call_has_to_fit_whole(conn: Connection, lucia: User) -> None:
    add_call(conn, lucia, DAILY_LIMIT - MOST)
    assert can_call(conn, MODEL, max_output_tokens=2_000)

    add_call(conn, lucia, Decimal("0.000001"))
    assert not can_call(conn, MODEL, max_output_tokens=2_000)


def test_over_the_limit_nothing_is_sent(conn: Connection, lucia: User) -> None:
    add_call(conn, lucia, DAILY_LIMIT)
    claude = ScriptedClaude()

    reply = answer(claude.client(), conn, lucia, MODEL, [], "Hola")

    assert (reply.text, reply.stop, reply.calls) == (PAUSED, "daily_limit", 0)
    assert claude.requests == []


def test_the_limit_is_checked_before_every_call_and_not_only_before_the_message(
    conn: Connection, lucia: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("sales_agent.agent.call_log.datetime", type("Clock", (), {"now": lambda _: NOON}))
    add_call(conn, lucia, DAILY_LIMIT - MOST)  # only one more call fits
    claude = ScriptedClaude(ask_tool("lavandina"), say("Listo"))

    reply = answer(claude.client(), conn, lucia, MODEL, [], "¿Tenés lavandina?")

    assert (reply.text, reply.stop, reply.calls) == (PAUSED, "daily_limit", 1)
    assert len(claude.requests) == 1


def test_the_next_day_it_answers_again(conn: Connection, lucia: User, monkeypatch: pytest.MonkeyPatch) -> None:
    add_call(conn, lucia, DAILY_LIMIT)
    monkeypatch.setattr(daily_limit, "_now", lambda: NOON + timedelta(days=1))

    assert answer(ScriptedClaude(say("¡Hola!")).client(), conn, lucia, MODEL, [], "Hola").text == "¡Hola!"

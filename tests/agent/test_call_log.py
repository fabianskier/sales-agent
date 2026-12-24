from decimal import Decimal
from typing import Any

import anthropic
import httpx2
import psycopg
import pytest
from anthropic import Anthropic, DefaultHttpxClient
from psycopg import Connection
from psycopg.rows import dict_row

from sales_agent.agent.loop import MAX_MESSAGE_LENGTH, answer
from sales_agent.business.users import User, get_user
from scripted_claude import MODEL, ScriptedClaude, ask_tool, say


def recorded(conn: Connection) -> list[dict[str, Any]]:
    return conn.cursor(row_factory=dict_row).execute("SELECT * FROM claude_calls ORDER BY id").fetchall()


def failing_client(handler: Any) -> Anthropic:
    return Anthropic(
        api_key="test", max_retries=0, http_client=DefaultHttpxClient(transport=httpx2.MockTransport(handler))
    )


def test_every_call_is_recorded_with_its_cost(conn: Connection, lucia: User) -> None:
    claude = ScriptedClaude(ask_tool("lavandina"), say("Hay de 1 L y de 5 L."))

    reply = answer(claude.client(), conn, lucia, MODEL, [], "¿Tenés lavandina?")

    rows = recorded(conn)
    assert [row["stop_reason"] for row in rows] == ["tool_use", "end_turn"]
    assert sum(row["cost_usd"] for row in rows) == reply.cost == Decimal("0.0003")
    first = rows[0]
    assert (first["user_id"], first["model"], first["error"]) == (lucia.id, MODEL, None)
    assert (first["input_tokens"], first["output_tokens"]) == (1_000, 100)
    assert first["duration_ms"] >= 0


def test_an_api_error_is_recorded_without_its_message(conn: Connection, lucia: User) -> None:
    def overloaded(_: httpx2.Request) -> httpx2.Response:
        error = {"type": "error", "error": {"type": "overloaded_error", "message": "private text"}}
        return httpx2.Response(529, json=error, headers={"request-id": "req_1"})

    with pytest.raises(anthropic.APIStatusError):
        answer(failing_client(overloaded), conn, lucia, MODEL, [], "Hola")

    [row] = recorded(conn)
    assert row["error"].endswith(" 529")
    assert (row["request_id"], row["cost_usd"], row["stop_reason"]) == ("req_1", None, None)
    assert "private text" not in str(row)


def test_a_timeout_is_recorded(conn: Connection, lucia: User) -> None:
    def too_slow(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ReadTimeout("too slow", request=request)

    with pytest.raises(anthropic.APITimeoutError):
        answer(failing_client(too_slow), conn, lucia, MODEL, [], "Hola")

    [row] = recorded(conn)
    assert (row["error"], row["cost_usd"]) == ("APITimeoutError", None)


def test_the_conversation_is_not_stored(conn: Connection, lucia: User) -> None:
    answer(ScriptedClaude(say("respuesta-privada")).client(), conn, lucia, MODEL, [], "pregunta-privada")

    assert "privada" not in str(recorded(conn))


def test_a_message_that_is_not_sent_is_not_recorded(conn: Connection, lucia: User) -> None:
    answer(ScriptedClaude().client(), conn, lucia, MODEL, [], "a" * (MAX_MESSAGE_LENGTH + 1))

    assert recorded(conn) == []


def test_the_record_survives_when_the_chat_ends(saved_data: None, test_database: str) -> None:
    with psycopg.connect(test_database, autocommit=True) as conn:
        lucia = get_user(conn, "lucia")
        assert lucia is not None
        answer(ScriptedClaude(say("¡Hola!")).client(), conn, lucia, MODEL, [], "Hola")

    with psycopg.connect(test_database) as another:
        assert len(recorded(another)) == 1

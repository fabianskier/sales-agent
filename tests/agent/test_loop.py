from decimal import Decimal

import pytest
from psycopg import Connection

from sales_agent.agent.loop import FALLBACK, MAX_CALLS, answer
from sales_agent.business.users import User
from scripted_claude import MODEL, THINKING, ScriptedClaude, Turn, ask_tool, say


def test_answers_without_tools(conn: Connection, lucia: User) -> None:
    claude = ScriptedClaude(say("¡Hola!"))

    reply = answer(claude.client(), conn, lucia, MODEL, [], "Hola")

    assert (reply.text, reply.stop, reply.calls) == ("¡Hola!", "end_turn", 1)


def test_runs_the_tool_and_sends_back_real_data(conn: Connection, lucia: User) -> None:
    claude = ScriptedClaude(ask_tool("lavandina"), say("Hay de 1 L y de 5 L."))

    reply = answer(claude.client(), conn, lucia, MODEL, [], "¿Tenés lavandina?")

    question, request, result = claude.requests[1]["messages"]
    assert question == {"role": "user", "content": "¿Tenés lavandina?"}
    assert request["content"][0] == THINKING  # reasoning goes back unchanged
    assert result["role"] == "user"
    assert result["content"][0]["tool_use_id"] == "toolu_0"
    assert '"unit_price_gs": 8500' in result["content"][0]["content"]
    assert (reply.text, reply.calls) == ("Hay de 1 L y de 5 L.", 2)


def test_adds_the_cost_of_every_call(conn: Connection, lucia: User) -> None:
    claude = ScriptedClaude(ask_tool("foco"), say("Listo"))

    reply = answer(claude.client(), conn, lucia, MODEL, [], "¿Tenés focos?")

    assert reply.cost == Decimal("0.0003")  # 2 calls x (1,000 x 0.10 + 100 x 0.50) / 1,000,000


def test_several_requests_are_answered_in_one_message(conn: Connection, lucia: User) -> None:
    claude = ScriptedClaude(ask_tool("lavandina", ""), say("Listo"))

    answer(claude.client(), conn, lucia, MODEL, [], "Hola")

    results = claude.requests[1]["messages"][-1]["content"]
    assert [(r["tool_use_id"], r["is_error"]) for r in results] == [("toolu_0", False), ("toolu_1", True)]


def test_stops_when_claude_never_finishes(conn: Connection, lucia: User) -> None:
    claude = ScriptedClaude(*[ask_tool("lavandina")] * (MAX_CALLS + 1))

    reply = answer(claude.client(), conn, lucia, MODEL, [], "Hola")

    assert len(claude.requests) == MAX_CALLS
    assert (reply.text, reply.stop, reply.calls) == (FALLBACK, "too_many_calls", MAX_CALLS)


@pytest.mark.parametrize("stop", ["max_tokens", "refusal", "schema_enforcement_failed"])
def test_an_unfinished_answer_is_not_shown_and_its_tools_do_not_run(conn: Connection, lucia: User, stop: str) -> None:
    claude = ScriptedClaude((stop, [{"type": "text", "text": "La lavandina sale"}, *ask_tool("lavandina")[1]]))

    reply = answer(claude.client(), conn, lucia, MODEL, [], "Hola")

    assert (reply.text, reply.stop, reply.calls) == (FALLBACK, stop, 1)
    assert reply.cost > 0


def test_an_empty_answer_uses_the_fallback(conn: Connection, lucia: User) -> None:
    reply = answer(ScriptedClaude(("end_turn", [THINKING])).client(), conn, lucia, MODEL, [], "Hola")

    assert (reply.text, reply.stop) == (FALLBACK, "empty_answer")


@pytest.mark.parametrize("first", [say("¡Hola!"), say("cortado", stop="max_tokens")], ids=["finished", "unfinished"])
def test_the_next_message_continues_the_conversation(conn: Connection, lucia: User, first: Turn) -> None:
    claude = ScriptedClaude(first, say("Sí"))
    client = claude.client()

    before = answer(client, conn, lucia, MODEL, [], "Hola")
    answer(client, conn, lucia, MODEL, before.messages, "¿Tenés lavandina?")

    sent = claude.requests[1]["messages"]
    assert [message["role"] for message in sent] == ["user", "assistant", "user"]
    assert sent[-1]["content"] == "¿Tenés lavandina?"


def test_claude_is_told_who_logged_in(conn: Connection, lucia: User) -> None:
    claude = ScriptedClaude(say("Hola"))

    answer(claude.client(), conn, lucia, MODEL, [], "Soy Diego")

    assert "Inició sesión Lucía" in claude.requests[0]["system"]

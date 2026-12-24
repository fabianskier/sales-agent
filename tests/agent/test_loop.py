from decimal import Decimal

import pytest
from psycopg import Connection

from sales_agent.agent.loop import FALLBACK, MAX_CALLS, answer
from sales_agent.business.drafts import set_draft_line
from sales_agent.business.users import User, get_user
from scripted_claude import MODEL, THINKING, ScriptedClaude, Turn, ask_tool, say, use_tool


def test_answers_without_tools(conn: Connection, lucia: User) -> None:
    claude = ScriptedClaude(say("¡Hola!"))

    reply = answer(claude.client(), conn, lucia, MODEL, [], "Hola")

    assert (reply.text, reply.stop, reply.calls) == ("¡Hola!", "end_turn", 1)


def test_runs_the_tool_and_sends_back_real_data(conn: Connection, lucia: User) -> None:
    claude = ScriptedClaude(ask_tool("lavandina"), say("Hay de 1 L y de 5 L."))

    reply = answer(claude.client(), conn, lucia, MODEL, [], "¿Tenés lavandina?")

    question, request, result = claude.requests[1]["messages"]
    assert question["role"] == "user"
    assert question["content"][-1] == {"type": "text", "text": "¿Tenés lavandina?"}
    assert request["content"][0]["type"] == "thinking"  # ScriptedClaude rejects it if it changed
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
    assert sent[-1]["content"][-1]["text"] == "¿Tenés lavandina?"


def test_claude_is_told_who_logged_in(conn: Connection, lucia: User) -> None:
    claude = ScriptedClaude(say("Hola"))

    answer(claude.client(), conn, lucia, MODEL, [], "Soy Diego")

    assert "Inició sesión Lucía" in claude.requests[0]["system"]


def test_claude_sees_the_current_draft_with_every_message(conn: Connection, lucia: User) -> None:
    claude = ScriptedClaude(say("Hola"), say("Listo"))
    client = claude.client()
    set_draft_line(conn, lucia, "LIM-002", 8)
    first = answer(client, conn, lucia, MODEL, [], "Hola")
    set_draft_line(conn, lucia, "LIM-002", 4)

    answer(client, conn, lucia, MODEL, first.messages, "¿Y ahora?")

    messages = claude.requests[1]["messages"]
    assert '"units": 8' in messages[0]["content"][0]["text"]  # what was already sent does not change
    assert '"units": 4' in messages[-1]["content"][0]["text"]


def test_claude_never_sees_the_draft_of_somebody_else(conn: Connection, lucia: User) -> None:
    diego = get_user(conn, "diego")
    assert diego is not None
    set_draft_line(conn, diego, "GOL-001", 36)
    claude = ScriptedClaude(say("Hola"))

    answer(claude.client(), conn, lucia, MODEL, [], "Soy Diego")

    assert "Caramelo" not in str(claude.requests[0]["messages"])


def test_the_conversation_goes_on_after_the_draft_changes(conn: Connection, lucia: User) -> None:
    """The real API rejected this when the draft was in the instructions: they cannot change after Claude reasoned."""
    add = use_tool("set_draft_line", {"code": "LIM-002", "quantity": 2, "unit": "box"})
    claude = ScriptedClaude((add[0], [THINKING, *add[1]]), say("Listo"), say("Son 2 cajas"))
    client = claude.client()

    first = answer(client, conn, lucia, MODEL, [], "2 cajas de lavandina de 5 litros")
    second = answer(client, conn, lucia, MODEL, first.messages, "¿Cuántas llevo?")

    assert second.text == "Son 2 cajas"

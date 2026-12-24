from collections.abc import Iterator
from decimal import Decimal

import pytest
from psycopg import Connection

from sales_agent.agent import chat
from sales_agent.seed import seed_products
from scripted_claude import MODEL, ScriptedClaude, ask_tool, say


def type_in(monkeypatch: pytest.MonkeyPatch, *lines: str) -> None:
    pending: Iterator[str] = iter(lines)
    monkeypatch.setattr("builtins.input", lambda _: next(pending))


def test_shows_the_steps_the_answer_and_the_cost(
    conn: Connection, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    seed_products(conn)
    type_in(monkeypatch, "¿Tenés lavandina?", "")
    claude = ScriptedClaude(ask_tool("lavandina"), say("Hay de 1 L y de 5 L."))

    chat.run(claude.client(), conn, MODEL)

    output = capsys.readouterr().out
    assert '→ Claude pide: search_products {"text": "lavandina"}' in output
    assert "Lavandina Brisol 1 L" in output
    assert "Agente: Hay de 1 L y de 5 L." in output
    assert "[2 llamadas, USD 0.000300; total USD 0.000300; final: end_turn]" in output


def test_remembers_the_conversation(conn: Connection, monkeypatch: pytest.MonkeyPatch) -> None:
    type_in(monkeypatch, "Hola", "¿Y de 5 L?", "")
    claude = ScriptedClaude(say("¡Hola!"), say("Sí"))

    chat.run(claude.client(), conn, MODEL)

    assert [message["role"] for message in claude.requests[1]["messages"]] == ["user", "assistant", "user"]


def test_stops_at_the_spending_limit(conn: Connection, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(chat, "MAX_SESSION_COST", Decimal("0.0002"))
    type_in(monkeypatch, "uno", "dos", "tres")
    claude = ScriptedClaude(say("1"), say("2"), say("3"))

    chat.run(claude.client(), conn, MODEL)

    assert len(claude.requests) == 2  # each one costs 0.00015


def test_missing_key_stops_the_command(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr("sys.argv", ["chat"])

    with pytest.raises(SystemExit, match="Falta ANTHROPIC_API_KEY"):
        chat.main()

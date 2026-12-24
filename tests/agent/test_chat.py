from collections.abc import Iterator
from decimal import Decimal

import pytest
from psycopg import Connection

from sales_agent.agent import chat
from sales_agent.business.users import User
from scripted_claude import MODEL, ScriptedClaude, ask_tool, say, use_tool


def type_in(monkeypatch: pytest.MonkeyPatch, *lines: str) -> None:
    pending: Iterator[str] = iter(lines)
    monkeypatch.setattr("builtins.input", lambda _: next(pending))


def test_shows_the_steps_the_answer_and_the_cost(
    conn: Connection, lucia: User, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    type_in(monkeypatch, "¿Tenés lavandina?", "")
    claude = ScriptedClaude(ask_tool("lavandina"), say("Hay de 1 L y de 5 L."))

    chat.run(claude.client(), conn, lucia, MODEL)

    output = capsys.readouterr().out
    assert '→ Claude pide: search_products {"text": "lavandina"}' in output
    assert "Lavandina Brisol 1 L" in output
    assert "Agente: Hay de 1 L y de 5 L." in output
    assert "[2 llamadas, USD 0.000300; total USD 0.000300; final: end_turn]" in output


def test_remembers_the_conversation(conn: Connection, lucia: User, monkeypatch: pytest.MonkeyPatch) -> None:
    type_in(monkeypatch, "Hola", "¿Y de 5 L?", "")
    claude = ScriptedClaude(say("¡Hola!"), say("Sí"))

    chat.run(claude.client(), conn, lucia, MODEL)

    assert [message["role"] for message in claude.requests[1]["messages"]] == ["user", "assistant", "user"]


def test_stops_at_the_spending_limit(conn: Connection, lucia: User, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(chat, "MAX_SESSION_COST", Decimal("0.0002"))
    type_in(monkeypatch, "uno", "dos", "tres")
    claude = ScriptedClaude(say("1"), say("2"), say("3"))

    chat.run(claude.client(), conn, lucia, MODEL)

    assert len(claude.requests) == 2  # each one costs 0.00015


def test_shows_the_draft_from_the_database_even_if_claude_gets_it_wrong(
    conn: Connection, lucia: User, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    type_in(monkeypatch, "2 cajas de la de 5 L", "gracias", "")
    order = use_tool("set_draft_line", {"code": "LIM-002", "quantity": 2, "unit": "box"})
    claude = ScriptedClaude(order, say("Son Gs. 25.600"), say("De nada"))

    chat.run(claude.client(), conn, lucia, MODEL)

    output = capsys.readouterr().out
    assert "8 x Lavandina Brisol 5 L: Gs. 256.000" in output
    assert output.count("Total: Gs. 256.000. Entrega: 10/11/2026") == 1  # only when the draft changes


def test_missing_key_stops_the_command(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr("sys.argv", ["chat"])

    with pytest.raises(SystemExit, match="Falta ANTHROPIC_API_KEY"):
        chat.main()


@pytest.mark.parametrize("username", ["admin", "nobody"])
def test_only_buyers_and_owners_can_chat(
    saved_data: None, test_database: str, monkeypatch: pytest.MonkeyPatch, username: str
) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setenv("DATABASE_URL", test_database)
    monkeypatch.setattr("sys.argv", ["chat", "--user", username])

    with pytest.raises(SystemExit, match="no es un comprador ni un dueño"):
        chat.main()

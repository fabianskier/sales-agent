from collections.abc import Iterator
from decimal import Decimal

import pytest
from psycopg import Connection
from psycopg.errors import LockNotAvailable

from sales_agent.agent import chat
from sales_agent.business.drafts import get_draft, set_draft_line
from sales_agent.business.orders import list_orders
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


def test_confirming_creates_the_order_without_calling_claude(
    conn: Connection, lucia: User, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    set_draft_line(conn, lucia, "LIM-002", 8)
    type_in(monkeypatch, "/confirmar", "/confirmar", "")
    claude = ScriptedClaude()

    chat.run(claude.client(), conn, lucia, MODEL)

    output = capsys.readouterr().out
    [order] = list_orders(conn, lucia)  # the second time there is nothing left to confirm
    assert output.index("8 x Lavandina Brisol 5 L") < output.index(f"Pedido N.º {order.id} creado: Gs. 256.000")
    assert "Entrega: 10/11/2026" in output
    assert "No se creó el pedido: el borrador está vacío" in output
    assert claude.requests == []


def test_over_the_daily_limit_the_draft_can_still_be_confirmed(
    conn: Connection, lucia: User, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sales_agent.agent.daily_limit.DAILY_LIMIT", Decimal(0))
    set_draft_line(conn, lucia, "LIM-002", 8)
    type_in(monkeypatch, "Hola", "/confirmar", "")
    claude = ScriptedClaude()

    chat.run(claude.client(), conn, lucia, MODEL)

    assert "Por hoy el asistente está en pausa" in capsys.readouterr().out
    assert len(list_orders(conn, lucia)) == 1
    assert claude.requests == []


def test_claude_is_told_about_the_confirmation(conn: Connection, lucia: User, monkeypatch: pytest.MonkeyPatch) -> None:
    set_draft_line(conn, lucia, "LIM-002", 8)
    type_in(monkeypatch, "/confirmar", "¿Cuándo llega?", "")
    claude = ScriptedClaude(say("El martes 10/11."))

    chat.run(claude.client(), conn, lucia, MODEL)

    note, question = claude.requests[0]["messages"]
    assert "Pedido N.º" in note["content"]
    assert question["content"][-1]["text"] == "¿Cuándo llega?"


def test_writing_that_you_confirm_does_not_create_an_order(
    conn: Connection, lucia: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_draft_line(conn, lucia, "LIM-002", 8)
    type_in(monkeypatch, "sí, confirmo", "")

    chat.run(ScriptedClaude(say("Pedido creado")).client(), conn, lucia, MODEL)

    assert list_orders(conn, lucia) == []


def test_a_new_price_is_shown_and_has_to_be_confirmed_again(
    conn: Connection, lucia: User, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    set_draft_line(conn, lucia, "LIM-002", 8)
    conn.execute("UPDATE products SET unit_price = 33000 WHERE code = 'LIM-002'")
    type_in(monkeypatch, "/confirmar", "/confirmar", "")

    chat.run(ScriptedClaude().client(), conn, lucia, MODEL)

    output = capsys.readouterr().out
    rejected = output.index("No se creó el pedido: cambió un precio")
    assert rejected < output.index("Total: Gs. 264.000") < output.index("creado: Gs. 264.000")
    assert len(list_orders(conn, lucia)) == 1


def test_says_how_much_stock_is_left(conn: Connection, lucia: User) -> None:
    draft = set_draft_line(conn, lucia, "LIM-002", 8)
    conn.execute("UPDATE products SET stock_units = 3 WHERE code = 'LIM-002'")

    message = chat.confirm(conn, lucia, draft.version)

    assert "De Lavandina Brisol 5 L pediste 8 unidades y quedan 3." in message
    assert list_orders(conn, lucia) == []


def test_does_not_confirm_a_draft_that_changed_somewhere_else(conn: Connection, lucia: User) -> None:
    seen = set_draft_line(conn, lucia, "LIM-002", 8)
    set_draft_line(conn, lucia, "LIM-002", 12)

    assert "el borrador cambió" in chat.confirm(conn, lucia, seen.version)
    assert list_orders(conn, lucia) == []


def test_a_product_locked_by_someone_else_does_not_end_the_chat(
    conn: Connection, lucia: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    draft = set_draft_line(conn, lucia, "LIM-002", 8)

    def locked(*_: object) -> None:
        raise LockNotAvailable

    monkeypatch.setattr(chat, "confirm_draft", locked)

    assert "Probá /confirmar de nuevo" in chat.confirm(conn, lucia, draft.version)
    assert get_draft(conn, lucia) == draft


def test_a_mistyped_command_is_not_sent_to_claude(
    conn: Connection, lucia: User, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    type_in(monkeypatch, "/confirma", "")
    claude = ScriptedClaude()

    chat.run(claude.client(), conn, lucia, MODEL)

    assert "Ese comando no existe" in capsys.readouterr().out
    assert claude.requests == []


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

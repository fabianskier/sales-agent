from collections.abc import Iterator
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient

from sales_agent.agent import daily_limit
from sales_agent.web import chat
from sales_agent.web.chat import Assistant, get_assistant
from sales_agent.web.server import app
from scripted_claude import ScriptedClaude, Turn, ask_tool, say, use_tool

PASSWORD = "una clave de señora"
TWO_BOXES = use_tool("set_draft_line", {"code": "LIM-002", "quantity": 2, "unit": "box"})


@pytest.fixture
def lucia(client: TestClient) -> Iterator[TestClient]:
    log_in(client, "lucia")
    yield client
    app.dependency_overrides.clear()


def log_in(client: TestClient, username: str) -> None:
    assert client.post("/api/login", json={"username": username, "password": PASSWORD}).status_code == 200


def script(*turns: Turn) -> ScriptedClaude:
    claude = ScriptedClaude(*turns)
    app.dependency_overrides[get_assistant] = lambda: Assistant(claude.client())
    return claude


def send(client: TestClient, text: str) -> dict[str, Any]:
    answer = client.post("/api/chat", json={"text": text})
    assert answer.status_code == 200
    result: dict[str, Any] = answer.json()
    return result


def test_a_message_builds_the_draft_and_shows_the_steps(lucia: TestClient) -> None:
    script(ask_tool("lavandina 5 L"), TWO_BOXES, say("Listo, revisá la nota."))

    result = send(lucia, "2 cajas de lavandina de 5 litros")

    customer, agent = result["entries"]
    assert (customer["kind"], customer["text"]) == ("customer", "2 cajas de lavandina de 5 litros")
    assert (agent["kind"], agent["text"]) == ("agent", "Listo, revisá la nota.")
    assert [step["tool"] for step in agent["steps"]] == ["search_products", "set_draft_line"]
    assert result["draft"]["total"] == 256_000
    assert lucia.get("/api/chat").json() == result


def test_remembers_the_conversation_with_its_reasoning(lucia: TestClient) -> None:
    claude = script(ask_tool("lavandina"), say("¿De 1 L o de 5 L?"), TWO_BOXES, say("Listo."))

    send(lucia, "2 cajas de lavandina")
    result = send(lucia, "de 5")  # The simulated Claude rejects a reasoning block that came back changed.

    assert len(result["entries"]) == 4
    assert len(claude.requests[2]["messages"]) == 5


def test_an_order_stays_in_the_chat_and_claude_knows(lucia: TestClient) -> None:
    claude = script(TWO_BOXES, say("Listo."), say("Ya está confirmado."))
    version = send(lucia, "2 cajas de la de 5")["draft"]["version"]

    for _ in range(2):
        order = lucia.post("/api/draft/confirm", json={"version": version}).json()["order"]

    entries = send(lucia, "gracias")["entries"]
    assert [entry["kind"] for entry in entries] == ["customer", "agent", "order", "customer", "agent"]
    assert entries[2]["order"] == order
    assert f"Pedido N.º {order['number']} creado" in str(claude.requests[2]["messages"])


def test_writing_yes_does_not_create_an_order(lucia: TestClient) -> None:
    script(TWO_BOXES, say("Listo."), say("Apretá el botón Confirmar."))
    send(lucia, "2 cajas de la de 5")

    result = send(lucia, "sí, confirmo")

    assert [entry["kind"] for entry in result["entries"]] == ["customer", "agent"] * 2
    assert len(result["draft"]["lines"]) == 1


def test_starting_again_keeps_the_draft(lucia: TestClient) -> None:
    claude = script(TWO_BOXES, say("Listo."), say("¡Hola!"))
    send(lucia, "2 cajas de la de 5")

    result = lucia.delete("/api/chat").json()

    assert result["entries"] == []
    assert result["draft"]["total"] == 256_000
    send(lucia, "hola")
    assert len(claude.requests[-1]["messages"]) == 1


def test_nobody_sees_the_conversation_of_someone_else(lucia: TestClient) -> None:
    script(say("¡Hola!"))
    send(lucia, "hola")

    log_in(lucia, "sofia")

    assert lucia.get("/api/chat").json()["entries"] == []


def test_previous_conversations_can_be_read_again(lucia: TestClient) -> None:
    script(TWO_BOXES, say("Listo."), say("¡Hola!"))
    first = send(lucia, "2 cajas de la de 5")
    order = lucia.post("/api/draft/confirm", json={"version": first["draft"]["version"]}).json()["order"]
    assert first["previous"] == []

    [previous] = lucia.delete("/api/chat").json()["previous"]

    assert (previous["title"], previous["order_number"]) == ("2 cajas de la de 5", order["number"])
    entries = lucia.get(f"/api/chat/{previous['id']}").json()
    assert [entry["kind"] for entry in entries] == ["customer", "agent", "order"]
    assert send(lucia, "hola")["previous"] == [previous]  # The open one is not in the list.


def test_nobody_reads_the_previous_conversations_of_someone_else(lucia: TestClient) -> None:
    script(say("¡Hola!"))
    send(lucia, "hola")
    [previous] = lucia.delete("/api/chat").json()["previous"]

    log_in(lucia, "sofia")

    assert lucia.get("/api/chat").json()["previous"] == []
    assert lucia.get(f"/api/chat/{previous['id']}").status_code == 404


def test_previous_conversations_disappear_after_30_days(lucia: TestClient, test_database: str) -> None:
    script(say("¡Hola!"))
    send(lucia, "hola")
    [previous] = lucia.delete("/api/chat").json()["previous"]
    with psycopg.connect(test_database) as conn:
        conn.execute("UPDATE conversations SET updated_at = now() - interval '31 days'")

    assert lucia.get("/api/chat").json()["previous"] == []
    assert lucia.get(f"/api/chat/{previous['id']}").status_code == 404


def test_starts_another_conversation_when_our_instructions_change(
    lucia: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    claude = script(say("¡Hola!"), say("¡Hola de nuevo!"))
    send(lucia, "hola")
    monkeypatch.setattr(chat, "instructions", lambda user: "other instructions")

    send(lucia, "hola")

    assert len(claude.requests[1]["messages"]) == 1


def test_a_conversation_has_a_spending_limit(lucia: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    claude = script(say("1"), say("2"))
    monkeypatch.setattr(chat, "MAX_SESSION_COST", 0.0001)
    assert send(lucia, "uno")["is_full"]

    result = send(lucia, "dos")

    assert len(claude.requests) == 1
    assert len(result["entries"]) == 2
    assert not lucia.delete("/api/chat").json()["is_full"]


def test_pauses_at_the_daily_limit_and_ordering_still_works(lucia: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    claude = script()
    monkeypatch.setattr(daily_limit, "DAILY_LIMIT", 0)

    result = send(lucia, "hola")

    assert claude.requests == []
    assert result["is_paused"]
    assert "en pausa" in result["entries"][-1]["text"]
    assert lucia.put("/api/draft/lines/LIM-002", json={"quantity": 1, "unit": "box"}).status_code == 200


def test_without_an_api_key_only_the_chat_is_off(lucia: TestClient) -> None:
    app.dependency_overrides[get_assistant] = lambda: Assistant(None)

    assert lucia.get("/api/chat").json()["is_paused"]
    assert lucia.post("/api/chat", json={"text": "hola"}).status_code == 503


def test_a_failure_of_claude_does_not_break_the_conversation(lucia: TestClient) -> None:
    script(say("¡Hola!"))
    before = send(lucia, "hola")
    script(("end_turn", [{"type": "thinking", "thinking": "", "signature": "x"}])).turns.clear()

    # The simulated Claude has nothing to answer, like a network that fails.
    assert lucia.post("/api/chat", json={"text": "¿seguís ahí?"}).status_code == 503

    assert lucia.get("/api/chat").json() == before


def test_one_message_at_a_time(lucia: TestClient, test_database: str) -> None:
    claude = script(say("¡Hola!"))
    with psycopg.connect(test_database) as other:
        other.execute("SELECT pg_advisory_lock(1, id::integer) FROM users WHERE username = 'lucia'")
        assert lucia.post("/api/chat", json={"text": "hola"}).status_code == 429

    assert claude.requests == []
    assert len(send(lucia, "hola")["entries"]) == 2


@pytest.mark.parametrize("text", ["", "   ", "x" * 1_001])
def test_rejects_an_empty_or_huge_message(lucia: TestClient, text: str) -> None:
    claude = script()

    assert lucia.post("/api/chat", json={"text": text}).status_code == 422
    assert claude.requests == []


def test_old_conversations_are_deleted(lucia: TestClient, test_database: str) -> None:
    script(say("¡Hola!"), say("¡Hola!"))
    send(lucia, "hola")
    with psycopg.connect(test_database) as conn:
        conn.execute("UPDATE conversations SET updated_at = now() - interval '31 days'")
    assert lucia.get("/api/chat").json()["entries"] == []

    send(lucia, "hola")

    with psycopg.connect(test_database) as conn:
        assert conn.execute("SELECT count(*) FROM conversations").fetchone() == (1,)


def test_the_chat_is_only_for_shops(client: TestClient) -> None:
    assert client.get("/api/chat").status_code == 401
    log_in(client, "admin")
    assert client.post("/api/chat", json={"text": "hola"}).status_code == 403


@pytest.mark.parametrize("username", ["oscar", "admin"])
def test_the_distributor_and_the_admin_cannot_order(client: TestClient, username: str) -> None:
    log_in(client, username)

    assert client.put("/api/draft/lines/LIM-002", json={"quantity": 1, "unit": "box"}).status_code == 403


def test_the_distributor_asks_about_sales_and_the_admin_can_read_it(lucia: TestClient) -> None:
    log_in(lucia, "oscar")
    script(use_tool("sum_sales", {"period": "today"}), say("Hoy no hubo ventas."))

    result = send(lucia, "¿Cuánto vendimos hoy?")

    assert result["draft"] is None
    assert [step["tool"] for step in result["entries"][1]["steps"]] == ["sum_sales"]
    log_in(lucia, "admin")
    [found] = lucia.get("/api/all-chats").json()
    assert (found["buyer"], found["shop"]) == ("Oscar", None)


def test_only_the_admin_reads_every_conversation(lucia: TestClient) -> None:
    script(ask_tool("lavandina"), say("¿De 1 L o de 5 L?"))
    entries = send(lucia, "2 cajas de lavandina")["entries"]

    log_in(lucia, "admin")
    [found] = lucia.get("/api/all-chats").json()
    assert (found["title"], found["buyer"], found["shop"]) == (
        "2 cajas de lavandina",
        "Lucía",
        "Autoservicio Las Lomas",
    )
    assert float(found["cost_usd"]) > 0
    assert lucia.get(f"/api/all-chats/{found['id']}").json() == entries
    assert lucia.get("/api/all-chats/00000000-0000-0000-0000-000000000000").status_code == 404

    # Not even Lucía's boss, the owner of the distributor or Lucía.
    for username in ("benjamin", "oscar", "diana", "lucia"):
        log_in(lucia, username)
        assert lucia.get("/api/all-chats").status_code == 403
        assert lucia.get(f"/api/all-chats/{found['id']}").status_code == 403

    lucia.post("/api/logout")
    assert lucia.get("/api/all-chats").status_code == 401

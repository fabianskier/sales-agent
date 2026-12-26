"""Talk to the agent in the terminal and see each tool it uses. Every message is billed."""

import argparse
import json
import os
import sys
from collections.abc import Mapping
from decimal import Decimal

import anthropic
import psycopg
from anthropic import Anthropic
from anthropic.types import MessageParam
from psycopg import Connection
from psycopg.errors import LockNotAvailable

from sales_agent.agent.costs import PRICES
from sales_agent.agent.loop import answer
from sales_agent.agent.tools import ToolResult
from sales_agent.agent.tracing import NO_TRACING, Tracing, tracing_from_env
from sales_agent.business.drafts import Draft, get_draft
from sales_agent.business.orders import Confirmed, NotConfirmed, confirm_draft
from sales_agent.business.users import User, get_user
from sales_agent.database import database_url

DEFAULT_MODEL = "claude-haiku-5-5"

CONFIRM = "/confirmar"

# Checked before each message, so the last one can go slightly over.
MAX_SESSION_COST = Decimal("0.05")


def show_tool(name: str, tool_input: Mapping[str, object], result: ToolResult) -> None:
    print(f"  → Claude pide: {name} {json.dumps(tool_input, ensure_ascii=False)}")
    print(f"  ← {'Error' if result.is_error else 'Resultado'}: {result.content}")


def show_draft(draft: Draft) -> None:
    """Show the draft from the database, so a number that Claude copies wrong cannot mislead the customer."""
    if not draft.lines:
        print("  [La nota de pedido está vacía]")
        return
    print("  ┌ Nota de pedido")
    for line in draft.lines:
        print(f"  │ {line.units} x {line.name}: {guaranies(line.total)}")
    print(f"  └ Total: {guaranies(draft.total)}. Entrega: {draft.delivery_date:%d/%m/%Y}")
    print(f"  Para crear el pedido, escribí {CONFIRM}")


def confirm(conn: Connection, user: User, version: int) -> str:
    """Do what the Confirm button will do on the website, without Claude, and return what happened."""
    try:
        with conn.transaction():
            result = confirm_draft(conn, user, version)
    except LockNotAvailable:
        return f"No se creó el pedido: otra persona está comprando lo mismo. Probá {CONFIRM} de nuevo."
    if isinstance(result, Confirmed):
        order = result.order
        return f"Pedido N.º {order.id} creado: {guaranies(order.total)}. Entrega: {order.delivery_date:%d/%m/%Y}."
    return f"No se creó el pedido: {explain(result)}"


def explain(result: NotConfirmed) -> str:
    names = {line.code: line.name for line in result.draft.lines}
    shortages = " ".join(
        f"De {names[item.code]} pediste {item.requested} unidades y quedan {item.available}."
        for item in result.shortages
    )
    match result.reason:
        case "draft_changed":
            return "la nota cambió. Revisala y confirmá de nuevo."
        case "draft_empty":
            return "la nota está vacía o venció."
        case "delivery_changed":
            return "cambió la fecha de entrega. Revisala y confirmá de nuevo."
        case "price_changed":
            return f"cambió un precio. Revisá el nuevo total y confirmá de nuevo. {shortages}".strip()
        case "not_enough_stock":
            return f"no alcanza el stock. {shortages}"


def guaranies(amount: int) -> str:
    return "Gs. " + f"{amount:,}".replace(",", ".")


def run(client: Anthropic, conn: Connection, user: User, model: str, tracing: Tracing = NO_TRACING) -> None:
    print(f"Usuario: {user.name}. Modelo: {model}. Cada mensaje se cobra. Tope de la charla: USD {MAX_SESSION_COST}.")
    print("Para salir, apretá Enter sin escribir nada.")
    history: list[MessageParam] = []
    total = Decimal(0)
    # Confirming applies to the version on the screen, so a draft from an earlier chat is shown first.
    draft = get_draft(conn, user)
    shown_version = draft.version
    if draft.lines:
        show_draft(draft)

    while total < MAX_SESSION_COST:
        try:
            text = input("\nVos: ").strip()
        except EOFError:
            return
        if not text:
            return
        if text.lower() == CONFIRM:
            outcome = confirm(conn, user, shown_version)
            print(f"  {outcome}")
            # Claude did not see this happen. Without the note it would keep talking about the old draft.
            history = [*history, {"role": "user", "content": f"[Aviso: la persona apretó Confirmar. {outcome}]"}]
            draft = get_draft(conn, user)
            if draft.lines:
                show_draft(draft)
            shown_version = draft.version
            continue
        if text.startswith("/"):
            print(f"  Ese comando no existe. Para crear el pedido, escribí {CONFIRM}")
            continue
        reply = answer(client, conn, user, model, history, text, on_tool=show_tool, tracing=tracing)
        history = reply.messages
        total += reply.cost
        print(f"Agente: {reply.text}")
        draft = get_draft(conn, user)
        if draft.version != shown_version:
            show_draft(draft)
            shown_version = draft.version
        print(f"  [{reply.calls} llamadas, USD {reply.cost:.6f}; total USD {total:.6f}; final: {reply.stop}]")
    print("\nSe llegó al tope de gasto de esta charla.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=list(PRICES), default=DEFAULT_MODEL)
    # There is no login yet, so this command trusts whoever runs it. The website will not.
    parser.add_argument("--user", default="lucia", help="username of an example buyer or owner")
    args = parser.parse_args()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("Falta ANTHROPIC_API_KEY. Ponela en .env y ejecutá: uv run --env-file .env chat")

    try:
        # The SDK does not retry on its own, so the calls we count are the calls we pay for.
        with (
            psycopg.connect(database_url(), autocommit=True, connect_timeout=3) as conn,
            Anthropic(max_retries=0, timeout=60.0) as client,
        ):
            user = get_user(conn, args.user)
            if user is None or not user.can_order:
                sys.exit(f"{args.user} no es un comprador ni un dueño. Si falta cargar los datos: uv run setup-db")
            tracing = tracing_from_env()
            try:
                run(client, conn, user, args.model, tracing)
            finally:
                tracing.close()
    except KeyboardInterrupt:
        print()
    except psycopg.OperationalError:
        sys.exit("No se pudo usar la base. ¿Está levantada? Probá: docker compose up -d --wait")
    except anthropic.AuthenticationError:
        sys.exit("La API rechazó la clave. Revisá ANTHROPIC_API_KEY en .env.")
    except anthropic.APIStatusError as error:
        sys.exit(f"La API devolvió un error ({error.status_code}): {error.message}")
    except anthropic.APIConnectionError:
        sys.exit("No se pudo conectar con la API, o tardó demasiado.")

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

from sales_agent.agent.costs import PRICES
from sales_agent.agent.loop import answer
from sales_agent.agent.tools import ToolResult
from sales_agent.business.drafts import Draft, get_draft
from sales_agent.business.users import User, get_user
from sales_agent.database import database_url

DEFAULT_MODEL = "claude-haiku-5-5"

# Checked before each message, so the last one can go slightly over.
MAX_SESSION_COST = Decimal("0.05")


def show_tool(name: str, tool_input: Mapping[str, object], result: ToolResult) -> None:
    print(f"  → Claude pide: {name} {json.dumps(tool_input, ensure_ascii=False)}")
    print(f"  ← {'Error' if result.is_error else 'Resultado'}: {result.content}")


def show_draft(draft: Draft) -> None:
    """Show the draft from the database, so a number that Claude copies wrong cannot mislead the customer."""
    print("  ┌ Borrador")
    for line in draft.lines:
        print(f"  │ {line.units} x {line.name}: {guaranies(line.total)}")
    print(f"  └ Total: {guaranies(draft.total)}. Entrega: {draft.delivery_date:%d/%m/%Y}")


def guaranies(amount: int) -> str:
    return "Gs. " + f"{amount:,}".replace(",", ".")


def run(client: Anthropic, conn: Connection, user: User, model: str) -> None:
    print(f"Usuario: {user.name}. Modelo: {model}. Cada mensaje se cobra. Tope de la charla: USD {MAX_SESSION_COST}.")
    print("Para salir, apretá Enter sin escribir nada.")
    history: list[MessageParam] = []
    total = Decimal(0)
    shown_version = get_draft(conn, user).version

    while total < MAX_SESSION_COST:
        try:
            text = input("\nVos: ").strip()
        except EOFError:
            return
        if not text:
            return
        reply = answer(client, conn, user, model, history, text, on_tool=show_tool)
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
            if user is None or user.role == "admin":
                sys.exit(f"{args.user} no es un comprador ni un dueño. Si falta cargar los datos: uv run setup-db")
            run(client, conn, user, args.model)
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

"""Save each conversation, so that it is still there when the customer reloads the page."""

import json
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from anthropic.types import MessageParam
from psycopg import Connection
from pydantic import BaseModel, TypeAdapter

from sales_agent.business.users import User
from sales_agent.web.views import OrderView

LOCK = 1  # Separates these locks from others that the database may have some day.


@dataclass(frozen=True)
class Step:
    """A tool that Claude asked for and the code ran."""

    tool: str
    input: dict[str, Any]
    output: str
    is_error: bool


@dataclass(frozen=True)
class Entry:
    """Something on the chat screen: a message from someone, or an order that was created."""

    kind: Literal["customer", "agent", "order"]
    text: str = ""
    steps: list[Step] = field(default_factory=list)
    order: OrderView | None = None


@dataclass(frozen=True)
class Conversation:
    id: str
    setup_hash: str
    messages: list[MessageParam]
    entries: list[Entry]
    cost: Decimal


@dataclass(frozen=True)
class Summary:
    """A finished conversation, as the list of previous ones shows it."""

    id: str
    title: str  # What the customer wrote first.
    updated_at: datetime
    order_number: int | None  # The last order created in it.


@dataclass(frozen=True)
class CustomerSummary:
    """Anybody's conversation, as the admin's list shows it."""

    id: str
    title: str
    updated_at: datetime
    order_number: int | None
    buyer: str
    shop: str | None  # None for the distributor.
    cost_usd: Decimal


ENTRIES = TypeAdapter(list[Entry])


def take_turn(conn: Connection, user: User) -> bool:
    """Say whether this connection may write to the user's conversation. It holds the turn until it closes.

    Without it, two messages sent at once would each erase the other.
    """
    row = conn.execute("SELECT pg_try_advisory_lock(%s, %s::integer)", (LOCK, user.id)).fetchone()
    return row is not None and bool(row[0])


def get_open(conn: Connection, user: User) -> Conversation | None:
    """Return the conversation the user is having. One without activity for 24 hours is over, like its draft."""
    row = conn.execute(
        """
        SELECT id::text, setup_hash, messages, entries, cost_usd
        FROM conversations
        WHERE user_id = %s AND is_open AND updated_at > now() - interval '24 hours'
        """,
        (user.id,),
    ).fetchone()
    if row is None:
        return None
    conversation_id, setup_hash, messages, entries, cost = row
    return Conversation(conversation_id, setup_hash, messages, ENTRIES.validate_python(entries), cost)


def list_finished(conn: Connection, user: User) -> list[Summary]:
    """Return the user's own conversations of the last 30 days, newest first, without the one that is open."""
    rows = conn.execute(
        """
        SELECT id::text, entries->0->>'text', updated_at,
            (SELECT max((entry->'order'->>'number')::bigint) FROM json_array_elements(entries) AS entry)
        FROM conversations
        WHERE user_id = %s
            AND NOT (is_open AND updated_at > now() - interval '24 hours')
            AND updated_at > now() - interval '30 days'
            AND json_array_length(entries) > 0
        ORDER BY updated_at DESC
        LIMIT 50
        """,
        (user.id,),
    ).fetchall()
    return [Summary(*row) for row in rows]


def get_entries(conn: Connection, user: User, conversation_id: UUID) -> list[Entry] | None:
    """Return what a conversation of this user showed, or None if the user has no such conversation."""
    row = conn.execute(
        """
        SELECT entries FROM conversations
        WHERE id = %s AND user_id = %s AND updated_at > now() - interval '30 days'
        """,
        (conversation_id, user.id),
    ).fetchone()
    return None if row is None else ENTRIES.validate_python(row[0])


def list_everyones(conn: Connection) -> list[CustomerSummary]:
    """Return the latest conversations of every customer. The caller checks that an admin is asking."""
    rows = conn.execute(
        """
        SELECT conversations.id::text, entries->0->>'text', updated_at,
            (SELECT max((entry->'order'->>'number')::bigint) FROM json_array_elements(entries) AS entry),
            users.name, shops.name, cost_usd
        FROM conversations
        JOIN users ON users.id = conversations.user_id
        LEFT JOIN shops ON shops.id = users.shop_id
        WHERE updated_at > now() - interval '30 days' AND json_array_length(entries) > 0
        ORDER BY updated_at DESC, conversations.id
        LIMIT 50
        """
    ).fetchall()
    return [CustomerSummary(*row) for row in rows]


def get_anyones_entries(conn: Connection, conversation_id: UUID) -> list[Entry] | None:
    """Return what a conversation showed, whoever had it. The caller checks that an admin is asking."""
    row = conn.execute(
        "SELECT entries FROM conversations WHERE id = %s AND updated_at > now() - interval '30 days'",
        (conversation_id,),
    ).fetchone()
    return None if row is None else ENTRIES.validate_python(row[0])


def start(conn: Connection, user: User, setup_hash: str) -> Conversation:
    """Close the previous conversation, start another and delete the ones older than 30 days."""
    close(conn, user)
    conn.execute("DELETE FROM conversations WHERE updated_at < now() - interval '30 days'")
    row = conn.execute(
        """
        INSERT INTO conversations (user_id, setup_hash, messages, entries)
        VALUES (%s, %s, '[]', '[]')
        RETURNING id::text
        """,
        (user.id, setup_hash),
    ).fetchone()
    assert row is not None  # INSERT ... RETURNING always returns the new row.
    return Conversation(row[0], setup_hash, [], [], Decimal(0))


def close(conn: Connection, user: User) -> None:
    conn.execute("UPDATE conversations SET is_open = false WHERE user_id = %s AND is_open", (user.id,))


def save(
    conn: Connection, conversation: Conversation, messages: Sequence[MessageParam], entries: list[Entry], cost: Decimal
) -> None:
    conn.execute(
        "UPDATE conversations SET messages = %s, entries = %s, cost_usd = %s, updated_at = now() WHERE id = %s",
        (_to_json(messages), ENTRIES.dump_json(entries).decode(), cost, conversation.id),
    )


def add_order(conn: Connection, user: User, order: OrderView) -> None:
    """Put a confirmed order in the open conversation, if there is one, and tell Claude about it.

    Claude did not see the button. Without the note it would keep talking about the old draft.
    """
    if not take_turn(conn, user):
        return  # Claude is answering in another tab. It will see the empty draft with the next message.
    conversation = get_open(conn, user)
    if conversation is None or any(entry.order == order for entry in conversation.entries):
        return
    note: MessageParam = {
        "role": "user",
        "content": f"[Aviso: la persona apretó Confirmar. Pedido N.º {order.number} creado: Gs. {order.total}. "
        f"Entrega: {order.delivery_date:%d/%m/%Y}.]",
    }
    entries = [*conversation.entries, Entry("order", order=order)]
    save(conn, conversation, [*conversation.messages, note], entries, conversation.cost)


def _to_json(messages: Sequence[MessageParam]) -> str:
    def convert(value: object) -> object:
        # Claude's replies are objects of the Anthropic library. Keep only the fields that it sent.
        if isinstance(value, BaseModel):
            return value.model_dump(mode="json", exclude_unset=True)
        raise TypeError(f"cannot save {type(value)}")

    return json.dumps(list(messages), default=convert)

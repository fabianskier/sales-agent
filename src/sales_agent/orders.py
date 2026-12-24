from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from psycopg import Connection
from psycopg.rows import class_row

from sales_agent.drafts import Draft, get_draft
from sales_agent.pricing import line_total
from sales_agent.stock import take_stock
from sales_agent.users import User

LOCK_TIMEOUT = "3s"
IDLE_TIMEOUT = "10s"


@dataclass(frozen=True)
class OrderLine:
    code: str
    name: str
    units: int
    unit_price: int

    @property
    def total(self) -> int:
        return line_total(units=self.units, unit_price=self.unit_price)


@dataclass(frozen=True)
class Order:
    id: int
    created_at: datetime
    lines: tuple[OrderLine, ...]

    @property
    def total(self) -> int:
        return sum(line.total for line in self.lines)


@dataclass(frozen=True)
class Shortage:
    code: str
    requested: int
    available: int


@dataclass(frozen=True)
class Confirmed:
    order: Order


@dataclass(frozen=True)
class NotConfirmed:
    """No order was created. The draft is the one the customer has to review now."""

    reason: Literal["draft_changed", "draft_empty", "price_changed", "not_enough_stock"]
    draft: Draft
    shortages: tuple[Shortage, ...] = ()


def confirm_draft(conn: Connection, user: User, version: int) -> Confirmed | NotConfirmed:
    """Turn the draft version the customer saw into an order, once.

    The caller commits. Raise psycopg.errors.LockNotAvailable if another customer holds a row for too long.
    """
    if user.role == "admin":
        raise PermissionError("admins cannot order")

    # These limits last until the end of this transaction.
    conn.execute("SELECT set_config('lock_timeout', %s, true)", (LOCK_TIMEOUT,))
    conn.execute("SELECT set_config('idle_in_transaction_session_timeout', %s, true)", (IDLE_TIMEOUT,))

    # 1. Lock the draft. A second press of Confirm waits here until the first one finishes.
    row = conn.execute("SELECT version FROM drafts WHERE user_id = %s FOR UPDATE", (user.id,)).fetchone()
    current_version = 0 if row is None else row[0]

    # 2. If this version is already an order, return that order.
    row = conn.execute("SELECT id FROM orders WHERE user_id = %s AND draft_version = %s", (user.id, version)).fetchone()
    if row is not None:
        return Confirmed(_read_order(conn, row[0]))

    # 3. The draft must be the one on the customer's screen.
    draft = get_draft(conn, user)
    if version != current_version:
        return NotConfirmed("draft_changed", draft)
    if not draft.lines:
        return NotConfirmed("draft_empty", draft)

    # 4. Lock the products, always in the same order, so two customers cannot block each other forever.
    current = conn.execute(
        """
        SELECT products.code, products.unit_price, products.stock_units
        FROM products
        JOIN draft_lines ON draft_lines.product_id = products.id
        WHERE draft_lines.user_id = %s
        ORDER BY products.code
        FOR NO KEY UPDATE OF products
        """,
        (user.id,),
    ).fetchall()
    prices = {code: unit_price for code, unit_price, _ in current}
    stock = {code: stock_units for code, _, stock_units in current}

    # 5. Check everything before changing any stock.
    shortages = tuple(
        Shortage(line.code, requested=line.units, available=stock[line.code])
        for line in draft.lines
        if line.units > stock[line.code]
    )
    if any(line.unit_price != prices[line.code] for line in draft.lines):
        _use_current_prices(conn, user)
        return NotConfirmed("price_changed", get_draft(conn, user), shortages)
    if shortages:
        return NotConfirmed("not_enough_stock", draft, shortages)

    # 6. Deduct the stock, create the order and empty the draft.
    for line in draft.lines:
        if not take_stock(conn, line.code, line.units):
            raise RuntimeError(f"stock of {line.code} changed while it was locked")
    order_id = _save_order(conn, user, version)
    conn.execute("DELETE FROM draft_lines WHERE user_id = %s", (user.id,))
    _next_version(conn, user)
    return Confirmed(_read_order(conn, order_id))


def _use_current_prices(conn: Connection, user: User) -> None:
    conn.execute(
        """
        UPDATE draft_lines
        SET unit_price = products.unit_price
        FROM products
        WHERE products.id = draft_lines.product_id AND draft_lines.user_id = %s
        """,
        (user.id,),
    )
    _next_version(conn, user)


def _next_version(conn: Connection, user: User) -> None:
    conn.execute("UPDATE drafts SET version = version + 1, updated_at = now() WHERE user_id = %s", (user.id,))


def _save_order(conn: Connection, user: User, version: int) -> int:
    row = conn.execute(
        "INSERT INTO orders (user_id, shop_id, draft_version) VALUES (%s, %s, %s) RETURNING id",
        (user.id, user.shop_id, version),
    ).fetchone()
    assert row is not None  # INSERT ... RETURNING always returns the new row.
    order_id: int = row[0]
    conn.execute(
        """
        INSERT INTO order_lines (order_id, product_id, product_name, units, unit_price)
        SELECT %s, products.id, products.name, draft_lines.units, draft_lines.unit_price
        FROM draft_lines
        JOIN products ON products.id = draft_lines.product_id
        WHERE draft_lines.user_id = %s
        """,
        (order_id, user.id),
    )
    return order_id


def _read_order(conn: Connection, order_id: int) -> Order:
    """Read an order without checking who asks. Only for orders already known to belong to the user."""
    row = conn.execute("SELECT created_at FROM orders WHERE id = %s", (order_id,)).fetchone()
    assert row is not None
    with conn.cursor(row_factory=class_row(OrderLine)) as cur:
        cur.execute(
            """
            SELECT products.code, order_lines.product_name AS name, order_lines.units, order_lines.unit_price
            FROM order_lines
            JOIN products ON products.id = order_lines.product_id
            WHERE order_lines.order_id = %s
            ORDER BY products.code
            """,
            (order_id,),
        )
        return Order(id=order_id, created_at=row[0], lines=tuple(cur.fetchall()))

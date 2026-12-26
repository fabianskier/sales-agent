from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal

from psycopg import Connection

from sales_agent.business import deliveries
from sales_agent.business.drafts import Draft, get_draft
from sales_agent.business.pricing import line_total
from sales_agent.business.stock import take_stock
from sales_agent.business.users import User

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
    shop: str
    buyer: str
    delivery_date: date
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

    reason: Literal["draft_changed", "draft_empty", "delivery_changed", "price_changed", "not_enough_stock"]
    draft: Draft
    shortages: tuple[Shortage, ...] = ()


# The only place that decides who sees which orders. Every query that reads orders must use it.
VISIBLE_TO_USER = """
    (
        %(role)s IN ('distributor', 'admin')
        OR (%(role)s = 'owner' AND orders.shop_id = %(shop_id)s)
        OR (%(role)s = 'buyer' AND orders.user_id = %(user_id)s)
    )
"""


def list_orders(conn: Connection, user: User, limit: int = 20, name: str | None = None) -> list[Order]:
    """Return the latest orders the user is allowed to see, newest first. name is part of a buyer's or shop's name."""
    return _find_orders(conn, user, order_id=None, limit=limit, name=name)


def get_order(conn: Connection, user: User, order_id: int) -> Order | None:
    """Return an order, or None if it does not exist or the user is not allowed to see it.

    Both cases look the same, so nobody can find out which orders other shops have.
    """
    found = _find_orders(conn, user, order_id=order_id, limit=1)
    return found[0] if found else None


def _find_orders(
    conn: Connection, user: User, *, order_id: int | None, limit: int, name: str | None = None
) -> list[Order]:
    rows = conn.execute(
        f"""
        SELECT orders.id, orders.created_at, shops.name, users.name, orders.delivery_date
        FROM orders
        JOIN shops ON shops.id = orders.shop_id
        JOIN users ON users.id = orders.user_id
        WHERE {VISIBLE_TO_USER}
          AND (%(order_id)s::bigint IS NULL OR orders.id = %(order_id)s)
          AND (%(name)s::text IS NULL OR strpos(
            translate(lower(users.name || ' ' || shops.name), 'áéíóúüñ', 'aeiouun'),
            translate(lower(%(name)s), 'áéíóúüñ', 'aeiouun')) > 0)
        ORDER BY orders.id DESC
        LIMIT %(limit)s
        """,
        {
            "role": user.role,
            "shop_id": user.shop_id,
            "user_id": user.id,
            "order_id": order_id,
            "limit": limit,
            "name": name,
        },
    ).fetchall()

    lines: dict[int, list[OrderLine]] = {row[0]: [] for row in rows}
    for found_id, code, product_name, units, unit_price in conn.execute(
        """
        SELECT order_lines.order_id, products.code, order_lines.product_name, order_lines.units, order_lines.unit_price
        FROM order_lines
        JOIN products ON products.id = order_lines.product_id
        WHERE order_lines.order_id = ANY(%s)
        ORDER BY products.code
        """,
        (list(lines),),
    ):
        lines[found_id].append(OrderLine(code, product_name, units, unit_price))

    return [
        Order(
            id=found_id,
            created_at=created_at,
            shop=shop,
            buyer=buyer,
            delivery_date=delivery_date,
            lines=tuple(lines[found_id]),
        )
        for found_id, created_at, shop, buyer, delivery_date in rows
    ]


def confirm_draft(conn: Connection, user: User, version: int) -> Confirmed | NotConfirmed:
    """Turn the draft version the customer saw into an order, once.

    The caller commits. Raise psycopg.errors.LockNotAvailable if another customer holds a row for too long.
    """
    if not user.can_order:
        raise PermissionError("only shops can order")

    # These limits last until the end of this transaction.
    conn.execute("SELECT set_config('lock_timeout', %s, true)", (LOCK_TIMEOUT,))
    conn.execute("SELECT set_config('idle_in_transaction_session_timeout', %s, true)", (IDLE_TIMEOUT,))

    # 1. Lock the draft. A second press of Confirm waits here until the first one finishes.
    row = conn.execute("SELECT version FROM drafts WHERE user_id = %s FOR UPDATE", (user.id,)).fetchone()
    current_version = 0 if row is None else row[0]

    # 2. If this version is already an order, return that order.
    row = conn.execute("SELECT id FROM orders WHERE user_id = %s AND draft_version = %s", (user.id, version)).fetchone()
    if row is not None:
        return Confirmed(_own_order(conn, user, row[0]))

    # 3. The draft must be the one on the customer's screen.
    draft = get_draft(conn, user)
    if version != current_version:
        return NotConfirmed("draft_changed", draft)
    if not draft.lines:
        return NotConfirmed("draft_empty", draft)

    # 4. The cutoff may have passed since the customer saw the date.
    schedule, now = deliveries.get_schedule(conn, user), deliveries.current_time()
    if draft.delivery_date is None or not deliveries.can_deliver(draft.delivery_date, schedule, now):
        _next_version(conn, user, deliveries.next_delivery(schedule, now, draft.delivery_date))
        return NotConfirmed("delivery_changed", get_draft(conn, user))

    # 5. Lock the products, always in the same order, so two customers cannot block each other forever.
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

    # 6. Check everything before changing any stock.
    shortages = tuple(
        Shortage(line.code, requested=line.units, available=stock[line.code])
        for line in draft.lines
        if line.units > stock[line.code]
    )
    if any(line.unit_price != prices[line.code] for line in draft.lines):
        _use_current_prices(conn, user)
        _next_version(conn, user, draft.delivery_date)
        return NotConfirmed("price_changed", get_draft(conn, user), shortages)
    if shortages:
        return NotConfirmed("not_enough_stock", draft, shortages)

    # 7. Deduct the stock, create the order and empty the draft.
    for line in draft.lines:
        if not take_stock(conn, line.code, line.units):
            raise RuntimeError(f"stock of {line.code} changed while it was locked")
    order_id = _save_order(conn, user, version, draft.delivery_date)
    conn.execute("DELETE FROM draft_lines WHERE user_id = %s", (user.id,))
    _next_version(conn, user, delivery_date=None)
    return Confirmed(_own_order(conn, user, order_id))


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


def _next_version(conn: Connection, user: User, delivery_date: date | None) -> None:
    conn.execute(
        "UPDATE drafts SET version = version + 1, updated_at = now(), delivery_date = %s WHERE user_id = %s",
        (delivery_date, user.id),
    )


def _save_order(conn: Connection, user: User, version: int, delivery_date: date) -> int:
    row = conn.execute(
        """
        INSERT INTO orders (user_id, shop_id, draft_version, delivery_date)
        VALUES (%s, %s, %s, %s)
        RETURNING id
        """,
        (user.id, user.shop_id, version, delivery_date),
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


def _own_order(conn: Connection, user: User, order_id: int) -> Order:
    order = get_order(conn, user, order_id)
    assert order is not None  # Users can always see the orders they created.
    return order

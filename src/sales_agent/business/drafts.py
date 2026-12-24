from dataclasses import dataclass
from datetime import date

from psycopg import Connection
from psycopg.rows import class_row

from sales_agent.business import deliveries
from sales_agent.business.pricing import line_total
from sales_agent.business.users import User


class ProductNotFound(Exception):
    """The product code does not exist."""


class NotEnoughStock(Exception):
    """The customer asked for more units than there are."""

    def __init__(self, available: int) -> None:
        super().__init__(f"only {available} units available")
        self.available = available


@dataclass(frozen=True)
class DraftLine:
    code: str
    name: str
    units: int
    unit_price: int

    @property
    def total(self) -> int:
        return line_total(units=self.units, unit_price=self.unit_price)


@dataclass(frozen=True)
class Draft:
    version: int
    delivery_date: date | None
    lines: tuple[DraftLine, ...]

    @property
    def total(self) -> int:
        return sum(line.total for line in self.lines)


def get_draft(conn: Connection, user: User) -> Draft:
    """Return the user's draft. It is empty if they have none or it expired."""
    # Read the version before the lines. If the draft changes in between, the version is the old one
    # and confirming is rejected, instead of confirming lines the customer did not see.
    row = conn.execute(
        """
        SELECT version, CASE WHEN updated_at > now() - interval '24 hours' THEN delivery_date END
        FROM drafts
        WHERE user_id = %s
        """,
        (user.id,),
    ).fetchone()
    version, delivery_date = (0, None) if row is None else row

    with conn.cursor(row_factory=class_row(DraftLine)) as cur:
        cur.execute(
            """
            SELECT products.code, products.name, draft_lines.units, draft_lines.unit_price
            FROM draft_lines
            JOIN products ON products.id = draft_lines.product_id
            JOIN drafts ON drafts.user_id = draft_lines.user_id
            WHERE draft_lines.user_id = %s AND drafts.updated_at > now() - interval '24 hours'
            ORDER BY products.code
            """,
            (user.id,),
        )
        return Draft(version=version, delivery_date=delivery_date, lines=tuple(cur.fetchall()))


def set_draft_line(conn: Connection, user: User, code: str, units: int) -> Draft:
    """Set how many units of a product the draft has, adding the product if needed, and return the new draft.

    The line takes the current price. Stock is checked but not reserved.
    """
    if units < 1:
        raise ValueError(f"units must be at least 1, got {units}")

    row = conn.execute("SELECT id, unit_price, stock_units FROM products WHERE code = %s", (code,)).fetchone()
    if row is None:
        raise ProductNotFound(code)
    product_id, unit_price, stock_units = row
    if units > stock_units:
        raise NotEnoughStock(available=stock_units)

    _start_change(conn, user)
    conn.execute(
        """
        INSERT INTO draft_lines (user_id, product_id, units, unit_price)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (user_id, product_id)
        DO UPDATE SET units = EXCLUDED.units, unit_price = EXCLUDED.unit_price
        """,
        (user.id, product_id, units, unit_price),
    )
    return get_draft(conn, user)


def remove_draft_line(conn: Connection, user: User, code: str) -> Draft:
    """Remove a product from the draft, if it is there, and return the new draft."""
    _start_change(conn, user)
    conn.execute(
        """
        DELETE FROM draft_lines
        USING products
        WHERE products.id = draft_lines.product_id AND draft_lines.user_id = %s AND products.code = %s
        """,
        (user.id, code),
    )
    return get_draft(conn, user)


def set_delivery_date(conn: Connection, user: User, requested: date) -> Draft:
    """Set the delivery date and return the new draft.

    If there is no delivery on the requested day, the draft takes the next one. Compare the date in the returned
    draft with the requested one to tell the customer.
    """
    delivery_date = deliveries.next_delivery(deliveries.get_schedule(conn, user), deliveries.current_time(), requested)
    _start_change(conn, user)
    conn.execute("UPDATE drafts SET delivery_date = %s WHERE user_id = %s", (delivery_date, user.id))
    return get_draft(conn, user)


def _start_change(conn: Connection, user: User) -> None:
    """Lock the user's draft, empty it if it expired and move it to the next version.

    A draft without a delivery date gets the first possible one.
    """
    if user.role == "admin":
        raise PermissionError("admins cannot order")

    conn.execute("INSERT INTO drafts (user_id) VALUES (%s) ON CONFLICT DO NOTHING", (user.id,))
    row = conn.execute(
        "SELECT updated_at <= now() - interval '24 hours', delivery_date FROM drafts WHERE user_id = %s FOR UPDATE",
        (user.id,),
    ).fetchone()
    assert row is not None  # The row was just inserted or already existed.
    expired, delivery_date = row
    if expired:
        conn.execute("DELETE FROM draft_lines WHERE user_id = %s", (user.id,))
    if expired or delivery_date is None:
        delivery_date = deliveries.next_delivery(deliveries.get_schedule(conn, user), deliveries.current_time())
    conn.execute(
        "UPDATE drafts SET version = version + 1, updated_at = now(), delivery_date = %s WHERE user_id = %s",
        (delivery_date, user.id),
    )

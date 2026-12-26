"""How much was sold, to whom and of what. Only confirmed orders count."""

from dataclasses import dataclass
from datetime import datetime

from psycopg import Connection
from psycopg.rows import class_row

from sales_agent.business.orders import VISIBLE_TO_USER
from sales_agent.business.users import User


@dataclass(frozen=True)
class Sold:
    name: str
    orders: int
    units: int
    total: int


@dataclass(frozen=True)
class Sales:
    """Each list goes from the most money to the least."""

    orders: int
    total: int
    by_shop: list[Sold]
    by_buyer: list[Sold]
    by_product: list[Sold]


def get_sales(conn: Connection, user: User, since: datetime | None = None) -> Sales:
    """Add up the orders that the user is allowed to see, from a moment on or from the beginning."""
    by_shop = _sold_by(conn, user, since, "shops.name")
    return Sales(
        orders=sum(shop.orders for shop in by_shop),  # An order belongs to one shop, so none is counted twice.
        total=sum(shop.total for shop in by_shop),
        by_shop=by_shop,
        by_buyer=_sold_by(conn, user, since, "users.name || ', ' || shops.name"),
        by_product=_sold_by(conn, user, since, "products.name"),
    )


def _sold_by(conn: Connection, user: User, since: datetime | None, name: str) -> list[Sold]:
    """name is SQL written above, never something that came from outside."""
    with conn.cursor(row_factory=class_row(Sold)) as cur:
        cur.execute(
            f"""
            SELECT {name} AS name, count(DISTINCT orders.id) AS orders, sum(order_lines.units)::bigint AS units,
                sum(order_lines.units::bigint * order_lines.unit_price)::bigint AS total
            FROM orders
            JOIN order_lines ON order_lines.order_id = orders.id
            JOIN products ON products.id = order_lines.product_id
            JOIN shops ON shops.id = orders.shop_id
            JOIN users ON users.id = orders.user_id
            WHERE {VISIBLE_TO_USER} AND (%(since)s::timestamptz IS NULL OR orders.created_at >= %(since)s)
            GROUP BY 1
            ORDER BY total DESC, name
            """,
            {"role": user.role, "shop_id": user.shop_id, "user_id": user.id, "since": since},
        )
        return cur.fetchall()

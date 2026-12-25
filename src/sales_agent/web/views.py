"""What the screen shows of a draft or an order. Every number comes from the business code."""

from dataclasses import dataclass
from datetime import date
from typing import Literal

from psycopg import Connection

from sales_agent.business.deliveries import list_deliveries
from sales_agent.business.drafts import Draft, DraftLine
from sales_agent.business.orders import Order, OrderLine
from sales_agent.business.pricing import line_total
from sales_agent.business.products import get_product
from sales_agent.business.users import User

SHOWN_DELIVERIES = 8

type Unit = Literal["box", "unit"]


@dataclass(frozen=True)
class LineView:
    """A line in boxes when they are full, and in units when they are not."""

    code: str
    name: str
    quantity: int
    unit: Unit
    units_per_box: int
    price: int
    total: int


@dataclass(frozen=True)
class DraftView:
    version: int
    lines: list[LineView]
    total: int
    delivery_date: date | None
    delivery_options: list[date]


@dataclass(frozen=True)
class OrderView:
    number: int
    lines: list[LineView]
    total: int
    delivery_date: date


def draft_view(conn: Connection, user: User, draft: Draft) -> DraftView:
    return DraftView(
        version=draft.version,
        lines=_line_views(conn, draft.lines),
        total=draft.total,
        delivery_date=draft.delivery_date,
        delivery_options=list_deliveries(conn, user, SHOWN_DELIVERIES),
    )


def order_view(conn: Connection, order: Order) -> OrderView:
    return OrderView(order.id, _line_views(conn, order.lines), order.total, order.delivery_date)


def _line_views(conn: Connection, lines: tuple[DraftLine, ...] | tuple[OrderLine, ...]) -> list[LineView]:
    views = []
    for line in lines:
        product = get_product(conn, line.code)
        assert product is not None  # Lines point to a product that exists.
        boxes, loose = divmod(line.units, product.units_per_box)
        in_boxes = loose == 0
        views.append(
            LineView(
                code=line.code,
                name=line.name,
                quantity=boxes if in_boxes else line.units,
                unit="box" if in_boxes else "unit",
                units_per_box=product.units_per_box,
                price=line_total(units=product.units_per_box, unit_price=line.unit_price)
                if in_boxes
                else line.unit_price,
                total=line.total,
            )
        )
    return views

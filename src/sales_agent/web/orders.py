"""The orders that each person is allowed to see: their own, their shop's or all of them. Read only."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, status

from sales_agent.business.orders import Order, get_order, list_orders
from sales_agent.web.session import CurrentUser, connect
from sales_agent.web.views import OrderView, order_view

MAX_ORDERS = 50

# The largest id that Postgres can store.
type Number = Annotated[int, Path(ge=1, le=2**63 - 1)]


@dataclass(frozen=True)
class OrderSummary:
    number: int
    created_at: datetime
    shop: str
    buyer: str
    delivery_date: date
    total: int


router = APIRouter(prefix="/api/orders")


@router.get("")
def orders(user: CurrentUser) -> list[OrderSummary]:
    """Return the latest orders, newest first."""
    with connect() as conn:
        return [_summary(order) for order in list_orders(conn, user, MAX_ORDERS)]


@router.get("/{number}")
def order(number: Number, user: CurrentUser) -> OrderView:
    with connect() as conn:
        found = get_order(conn, user, number)
        if found is None:  # It does not exist, or it is not theirs: the answer is the same.
            raise HTTPException(status.HTTP_404_NOT_FOUND, "order not found")
        return order_view(conn, found)


def _summary(order: Order) -> OrderSummary:
    return OrderSummary(order.id, order.created_at, order.shop, order.buyer, order.delivery_date, order.total)

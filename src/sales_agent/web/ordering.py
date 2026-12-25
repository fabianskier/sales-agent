"""Order without AI: the catalog, the draft and the Confirm button.

The screen only shows numbers that come from here. It never calculates a price or a total.
"""

from dataclasses import dataclass
from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status
from pydantic import Field

from sales_agent.business.deliveries import DeliveryTooFar
from sales_agent.business.drafts import (
    NotEnoughStock,
    ProductNotFound,
    get_draft,
    remove_draft_line,
    set_delivery_date,
    set_draft_line,
)
from sales_agent.business.orders import Confirmed, Shortage, confirm_draft
from sales_agent.business.pricing import line_total
from sales_agent.business.products import Product, get_product, list_products, search_products
from sales_agent.business.quantities import boxes_to_units
from sales_agent.business.users import User
from sales_agent.web.conversations import add_order
from sales_agent.web.session import CurrentUser, connect
from sales_agent.web.views import DraftView, OrderView, Unit, draft_view, order_view

MAX_PRODUCTS = 50

type Code = Annotated[str, Path(pattern=r"^[A-Za-z0-9-]{1,20}$")]


@dataclass(frozen=True)
class ProductView:
    code: str
    name: str
    unit_price: int
    units_per_box: int
    box_price: int
    stock_units: int
    stock_boxes: int


@dataclass(frozen=True)
class Confirmation:
    """The order, or the reason why there is none. The draft is the one to show from now on."""

    draft: DraftView
    order: OrderView | None = None
    reason: str | None = None
    shortages: tuple[Shortage, ...] = ()


@dataclass(frozen=True)
class Quantity:
    quantity: Annotated[int, Field(ge=1)]
    unit: Unit


@dataclass(frozen=True)
class Delivery:
    date: date


@dataclass(frozen=True)
class Version:
    """The draft version that the customer has on the screen."""

    version: int


router = APIRouter(prefix="/api")


@router.get("/products")
def products(
    user: CurrentUser, search: Annotated[str, Query(max_length=100, pattern=r"^[^\x00]*$")] = ""
) -> list[ProductView]:
    with connect() as conn:
        found = search_products(conn, search, MAX_PRODUCTS) if search.strip() else list_products(conn)
    return [_product_view(product) for product in found]


@router.get("/draft")
def draft(user: CurrentUser) -> DraftView:
    with connect() as conn:
        return draft_view(conn, user, get_draft(conn, user))


@router.put("/draft/lines/{code}")
def set_line(code: Code, wanted: Quantity, user: CurrentUser) -> DraftView:
    with connect() as conn:
        product = get_product(conn, code)
        if product is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "product not found")
        units = boxes_to_units(wanted.quantity, product.units_per_box) if wanted.unit == "box" else wanted.quantity
        try:
            changed = set_draft_line(conn, user, code, units)
        except ProductNotFound:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "product not found") from None
        except NotEnoughStock as error:
            raise HTTPException(status.HTTP_409_CONFLICT, {"available": error.available}) from None
        return draft_view(conn, user, changed)


@router.delete("/draft/lines/{code}")
def remove_line(code: Code, user: CurrentUser) -> DraftView:
    with connect() as conn:
        return draft_view(conn, user, remove_draft_line(conn, user, code))


@router.put("/draft/delivery")
def set_delivery(delivery: Delivery, user: CurrentUser) -> DraftView:
    with connect() as conn:
        try:
            changed = set_delivery_date(conn, user, delivery.date)
        except DeliveryTooFar:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "date too far away") from None
        return draft_view(conn, user, changed)


@router.post("/draft/confirm")
def confirm(seen: Version, user: CurrentUser) -> Confirmation:
    """Create the order. Pressing twice, or retrying after a lost connection, returns the same order."""
    confirmation = _confirm(seen, user)
    # Afterwards and apart: a problem with the chat must never undo an order.
    if confirmation.order is not None:
        with connect() as conn:
            add_order(conn, user, confirmation.order)
    return confirmation


def _confirm(seen: Version, user: User) -> Confirmation:
    with connect() as conn:
        result = confirm_draft(conn, user, seen.version)
        if not isinstance(result, Confirmed):
            return Confirmation(draft_view(conn, user, result.draft), reason=result.reason, shortages=result.shortages)
        order = order_view(conn, result.order)
        return Confirmation(draft_view(conn, user, get_draft(conn, user)), order=order)


def _product_view(product: Product) -> ProductView:
    return ProductView(
        code=product.code,
        name=product.name,
        unit_price=product.unit_price,
        units_per_box=product.units_per_box,
        box_price=line_total(units=product.units_per_box, unit_price=product.unit_price),
        stock_units=product.stock_units,
        stock_boxes=product.stock_units // product.units_per_box,
    )

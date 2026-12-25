"""The tools that Claude can ask for. Each one checks its input, calls the business code and returns the result."""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from typing import TypeIs

from anthropic.types import ToolParam
from psycopg import Connection

from sales_agent.business import deliveries
from sales_agent.business.deliveries import MAX_DAYS_AHEAD, PARAGUAY, DeliveryTooFar
from sales_agent.business.drafts import (
    Draft,
    DraftLine,
    NotEnoughStock,
    ProductNotFound,
    get_draft,
    remove_draft_line,
    set_delivery_date,
    set_draft_line,
)
from sales_agent.business.orders import OrderLine, get_order, list_orders
from sales_agent.business.pricing import line_total
from sales_agent.business.products import get_product, search_products
from sales_agent.business.quantities import boxes_to_units
from sales_agent.business.users import User

MAX_PRODUCTS = 10
MAX_ORDERS = 5
SHOWN_DELIVERIES = 5
MAX_TEXT_LENGTH = 100
WEEKDAYS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")

SEARCH_PRODUCTS: ToolParam = {
    "name": "search_products",
    "description": (
        "Search the distributor's catalog by product name. Use it whenever the customer mentions a product or asks for "
        "a price or for stock, because this is the only source of that data. Every word must be in the product name, so "
        "send only the key words, without quantities or packaging: for '2 cajas de lavandina' send 'lavandina'. Case, "
        "accents and plurals do not matter. If nothing is found, try once with fewer words or a synonym. It returns the "
        "code, the name, the price of one unit and of one full box in guaraníes, the units per box, and the stock in units "
        "and in full boxes. Use those numbers and do not work out others. When several "
        "products match, show them and let the customer choose. It does not calculate totals or give delivery dates."
    ),
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {
            "text": {"type": "string", "description": "Key words of the product name, in Spanish. Example: 'foco led'"},
        },
        "required": ["text"],
        "additionalProperties": False,
    },
}

GET_DRAFT: ToolParam = {
    "name": "get_draft",
    "description": (
        "Show the customer's current draft: its products, units, prices, total and delivery date. Use it when the "
        "customer asks what they have so far, or before changing a quantity you are not sure about. set_draft_line "
        "already returns the updated draft, so do not call this one right after it."
    ),
    "strict": True,
    "input_schema": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
}

SET_DRAFT_LINE: ToolParam = {
    "name": "set_draft_line",
    "description": (
        "Set the quantity of one product in the customer's draft, and return the whole draft with its total. The "
        "quantity replaces the previous one, it is not added to it: if the draft has 2 boxes and the customer wants 1 "
        "more, send 3. Send 0 to remove the product. Use it only when the customer has chosen the exact product and "
        "it is clear whether they mean units or boxes; otherwise ask first. The code converts boxes to units and "
        "calculates every price. If there is not enough stock, nothing changes and it says how much is available. A "
        "draft is not an order and does not reserve stock."
    ),
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {
            "code": {"type": "string", "description": "Product code from search_products. Example: 'LIM-001'"},
            "quantity": {"type": "integer", "description": "Final quantity, as a whole number. 0 removes the product"},
            "unit": {"type": "string", "enum": ["unit", "box"], "description": "What the quantity counts"},
        },
        "required": ["code", "quantity", "unit"],
        "additionalProperties": False,
    },
}

GET_DELIVERY_DATES: ToolParam = {
    "name": "get_delivery_dates",
    "description": (
        "Return today's date, the next days with delivery for the customer's shop and the last day that can be "
        "chosen. Do not work out other dates yourself. Use it when the customer asks "
        "when an order can arrive, and always before set_delivery_date, because you do not know today's date. It "
        "already leaves out holidays and days whose cutoff has passed."
    ),
    "strict": True,
    "input_schema": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
}

SET_DELIVERY_DATE: ToolParam = {
    "name": "set_delivery_date",
    "description": (
        "Change the delivery date of the customer's draft and return the whole draft. Call get_delivery_dates first to "
        "turn words such as 'mañana' or 'el viernes que viene' into a date. If there is no delivery on the requested "
        "day, the draft takes the next day that has one: compare both dates and tell the customer when they differ. It "
        f"accepts dates up to {MAX_DAYS_AHEAD} days ahead."
    ),
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {
            "date": {"type": "string", "format": "date", "description": "Requested date. Example: '2026-12-29'"},
        },
        "required": ["date"],
        "additionalProperties": False,
    },
}

LIST_ORDERS: ToolParam = {
    "name": "list_orders",
    "description": (
        f"Return the latest {MAX_ORDERS} confirmed orders that this customer is allowed to see, newest first, with "
        "their products, total and delivery date. Send order_number only to look up one order. If an order is not in "
        "the result, say that you cannot find it: the result does not tell whether it exists for somebody else. The "
        "draft is not an order; use get_draft for it."
    ),
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {
            "order_number": {"type": "integer", "description": "Only when the customer asks for a specific order"},
        },
        "required": [],
        "additionalProperties": False,
    },
}

TOOLS: list[ToolParam] = [
    SEARCH_PRODUCTS,
    GET_DRAFT,
    SET_DRAFT_LINE,
    GET_DELIVERY_DATES,
    SET_DELIVERY_DATE,
    LIST_ORDERS,
]


@dataclass(frozen=True)
class ToolResult:
    content: str
    is_error: bool = False


def run_tool(conn: Connection, user: User, name: str, tool_input: Mapping[str, object]) -> ToolResult:
    """Run the tool that Claude asked for. A bad request returns an error that Claude can read and correct.

    The user comes from the session. No tool lets Claude say who the customer is.
    """
    if name == "search_products":
        return _search_products(conn, tool_input)
    if name == "get_draft":
        return _draft_result(get_draft(conn, user))
    if name == "set_draft_line":
        return _set_draft_line(conn, user, tool_input)
    if name == "get_delivery_dates":
        return _get_delivery_dates(conn, user)
    if name == "set_delivery_date":
        return _set_delivery_date(conn, user, tool_input)
    if name == "list_orders":
        return _list_orders(conn, user, tool_input)
    return ToolResult(f"Unknown tool: {name}", is_error=True)


def _is_short_text(value: object) -> TypeIs[str]:
    # Postgres rejects the \0 character.
    return isinstance(value, str) and value.strip() != "" and len(value) <= MAX_TEXT_LENGTH and "\0" not in value


def _search_products(conn: Connection, tool_input: Mapping[str, object]) -> ToolResult:
    text = tool_input.get("text")
    if not _is_short_text(text):
        return ToolResult(f"text must have between 1 and {MAX_TEXT_LENGTH} characters", is_error=True)

    # One extra row tells us whether there are more products than we show.
    found = search_products(conn, text, limit=MAX_PRODUCTS + 1)
    result = {
        "products": [
            {
                "code": product.code,
                "name": product.name,
                "unit_price_gs": product.unit_price,
                "units_per_box": product.units_per_box,
                "box_price_gs": line_total(units=product.units_per_box, unit_price=product.unit_price),
                "stock_units": product.stock_units,
                "stock_full_boxes": product.stock_units // product.units_per_box,
            }
            for product in found[:MAX_PRODUCTS]
        ],
        "more_results": len(found) > MAX_PRODUCTS,
    }
    return ToolResult(json.dumps(result, ensure_ascii=False))


def _set_draft_line(conn: Connection, user: User, tool_input: Mapping[str, object]) -> ToolResult:
    code, quantity, unit = tool_input.get("code"), tool_input.get("quantity"), tool_input.get("unit")
    if not _is_short_text(code):
        return ToolResult("code must be a product code from search_products", is_error=True)
    if type(quantity) is not int or quantity < 0:  # isinstance would also accept True
        return ToolResult("quantity must be a whole number, 0 or more", is_error=True)
    if unit not in ("unit", "box"):
        return ToolResult("unit must be 'unit' or 'box'", is_error=True)

    product = get_product(conn, code)
    if product is None:
        return ToolResult(f"There is no product {code}. Use search_products to find the code", is_error=True)

    try:
        with conn.transaction():
            if quantity == 0:
                draft = remove_draft_line(conn, user, code)
            else:
                units = boxes_to_units(quantity, product.units_per_box) if unit == "box" else quantity
                draft = set_draft_line(conn, user, code, units)
    except ProductNotFound:
        return ToolResult(f"The product {code} no longer exists", is_error=True)
    except NotEnoughStock as error:
        boxes = error.available // product.units_per_box
        return ToolResult(
            f"Not enough stock, so the draft did not change. Available: {error.available} units, which is {boxes} full "
            f"boxes of {product.units_per_box}. Tell the customer and let them decide",
            is_error=True,
        )
    return _draft_result(draft)


def _get_delivery_dates(conn: Connection, user: User) -> ToolResult:
    result = {
        "today": _day(deliveries.current_time().date()),
        "next_deliveries": [_day(day) for day in deliveries.list_deliveries(conn, user, count=SHOWN_DELIVERIES)],
        "last_possible_delivery": _day(deliveries.last_delivery(conn, user)),
    }
    return ToolResult(json.dumps(result, ensure_ascii=False))


def _set_delivery_date(conn: Connection, user: User, tool_input: Mapping[str, object]) -> ToolResult:
    try:
        requested = date.fromisoformat(str(tool_input.get("date")))
    except ValueError:
        return ToolResult("date must be a real date written as YYYY-MM-DD", is_error=True)

    try:
        with conn.transaction():
            draft = set_delivery_date(conn, user, requested)
    except DeliveryTooFar:
        last = _day(deliveries.last_delivery(conn, user))
        return ToolResult(
            f"The draft did not change: dates can be up to {MAX_DAYS_AHEAD} days ahead. The last possible delivery is "
            f"{last}",
            is_error=True,
        )
    return _draft_result(draft)


def _list_orders(conn: Connection, user: User, tool_input: Mapping[str, object]) -> ToolResult:
    number = tool_input.get("order_number")
    if number is None:
        orders = list_orders(conn, user, limit=MAX_ORDERS)
    elif type(number) is int and 0 < number < 2**63:  # what fits in the id column
        order = get_order(conn, user, number)
        orders = [] if order is None else [order]
    else:
        return ToolResult("order_number must be a whole number, 1 or more", is_error=True)

    result = {
        "orders": [
            {
                "order_number": order.id,
                "ordered_on": _day(order.created_at.astimezone(PARAGUAY).date()),
                "buyer": order.buyer,
                "delivery_date": _day(order.delivery_date),
                "lines": _lines(order.lines),
                "total_gs": order.total,
            }
            for order in orders
        ]
    }
    return ToolResult(json.dumps(result, ensure_ascii=False))


def _day(day: date) -> str:
    """Write the weekday too, so Claude does not have to work it out."""
    return f"{WEEKDAYS[day.weekday()]} {day.isoformat()}"


def _lines(lines: Sequence[DraftLine | OrderLine]) -> list[dict[str, object]]:
    return [
        {
            "code": line.code,
            "name": line.name,
            "units": line.units,
            "unit_price_gs": line.unit_price,
            "total_gs": line.total,
        }
        for line in lines
    ]


def draft_json(draft: Draft) -> str:
    """Write the draft for Claude, with the same fields in the tools and in the instructions."""
    result = {
        "lines": _lines(draft.lines),
        "total_gs": draft.total,
        "delivery_date": None if draft.delivery_date is None else _day(draft.delivery_date),
    }
    return json.dumps(result, ensure_ascii=False)


def _draft_result(draft: Draft) -> ToolResult:
    return ToolResult(draft_json(draft))

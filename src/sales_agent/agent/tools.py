"""The tools that Claude can ask for. Each one checks its input, calls the business code and returns the result."""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import TypeIs

from anthropic.types import ToolParam
from psycopg import Connection

from sales_agent.business.drafts import (
    Draft,
    NotEnoughStock,
    ProductNotFound,
    get_draft,
    remove_draft_line,
    set_draft_line,
)
from sales_agent.business.products import get_product, search_products
from sales_agent.business.quantities import boxes_to_units
from sales_agent.business.users import User

MAX_PRODUCTS = 10
MAX_TEXT_LENGTH = 100
WEEKDAYS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")

SEARCH_PRODUCTS: ToolParam = {
    "name": "search_products",
    "description": (
        "Search the distributor's catalog by product name. Use it whenever the customer mentions a product or asks for "
        "a price or for stock, because this is the only source of that data. Every word must be in the product name, so "
        "send only the key words, without quantities or packaging: for '2 cajas de lavandina' send 'lavandina'. Case, "
        "accents and plurals do not matter. If nothing is found, try once with fewer words or a synonym. It returns the "
        "code, the name, the price of one unit in guaraníes, the units per box and the units in stock. When several "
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

TOOLS: list[ToolParam] = [SEARCH_PRODUCTS, GET_DRAFT, SET_DRAFT_LINE]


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
                "stock_units": product.stock_units,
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


def _draft_result(draft: Draft) -> ToolResult:
    day = draft.delivery_date
    result = {
        "lines": [
            {
                "code": line.code,
                "name": line.name,
                "units": line.units,
                "unit_price_gs": line.unit_price,
                "total_gs": line.total,
            }
            for line in draft.lines
        ],
        "total_gs": draft.total,
        "delivery_date": None if day is None else f"{WEEKDAYS[day.weekday()]} {day:%d/%m/%Y}",
    }
    return ToolResult(json.dumps(result, ensure_ascii=False))

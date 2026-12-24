"""The tools that Claude can ask for. Each one checks its input, calls the business code and returns the result."""

import json
from collections.abc import Mapping
from dataclasses import dataclass

from anthropic.types import ToolParam
from psycopg import Connection

from sales_agent.business.products import search_products

MAX_PRODUCTS = 10
MAX_SEARCH_LENGTH = 100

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

TOOLS: list[ToolParam] = [SEARCH_PRODUCTS]


@dataclass(frozen=True)
class ToolResult:
    content: str
    is_error: bool = False


def run_tool(conn: Connection, name: str, tool_input: Mapping[str, object]) -> ToolResult:
    """Run the tool that Claude asked for. A bad request returns an error that Claude can read and correct."""
    if name == "search_products":
        return _search_products(conn, tool_input)
    return ToolResult(f"Unknown tool: {name}", is_error=True)


def _search_products(conn: Connection, tool_input: Mapping[str, object]) -> ToolResult:
    text = tool_input.get("text")
    if not isinstance(text, str) or not text.strip() or "\0" in text or len(text) > MAX_SEARCH_LENGTH:
        return ToolResult(f"text must have between 1 and {MAX_SEARCH_LENGTH} characters", is_error=True)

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

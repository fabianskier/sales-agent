import json

import pytest
from psycopg import Connection

from sales_agent.agent.tools import MAX_PRODUCTS, TOOLS, run_tool
from sales_agent.business.products import Product, add_product
from sales_agent.seed import seed_products


def test_returns_real_prices_and_stock(conn: Connection) -> None:
    seed_products(conn)

    result = run_tool(conn, "search_products", {"text": "lavandina"})

    assert not result.is_error
    assert json.loads(result.content) == {
        "products": [
            {
                "code": "LIM-001",
                "name": "Lavandina Brisol 1 L",
                "unit_price_gs": 8_500,
                "units_per_box": 12,
                "stock_units": 240,
            },
            {
                "code": "LIM-002",
                "name": "Lavandina Brisol 5 L",
                "unit_price_gs": 32_000,
                "units_per_box": 4,
                "stock_units": 40,
            },
        ],
        "more_results": False,
    }


def test_nothing_found_is_not_an_error(conn: Connection) -> None:
    result = run_tool(conn, "search_products", {"text": "heladera"})

    assert not result.is_error
    assert json.loads(result.content) == {"products": [], "more_results": False}


@pytest.mark.parametrize(("matches", "more"), [(MAX_PRODUCTS, False), (MAX_PRODUCTS + 1, True)])
def test_long_lists_are_cut_and_say_so(conn: Connection, matches: int, more: bool) -> None:
    for number in range(matches):
        add_product(conn, Product(f"T-{number:03}", f"Trapo {number}", "cleaning", 5_000, 10, 10))

    content = json.loads(run_tool(conn, "search_products", {"text": "trapo"}).content)

    assert len(content["products"]) == MAX_PRODUCTS
    assert content["more_results"] is more


@pytest.mark.parametrize("tool_input", [{}, {"text": 5}, {"text": "  "}, {"text": "a" * 101}, {"text": "a\0"}])
def test_bad_input_returns_an_error_that_claude_can_read(conn: Connection, tool_input: dict[str, object]) -> None:
    result = run_tool(conn, "search_products", tool_input)

    assert result.is_error
    assert "text must have" in result.content


def test_unknown_tool_returns_an_error(conn: Connection) -> None:
    assert run_tool(conn, "delete_everything", {}).is_error


def test_every_offered_tool_can_run(conn: Connection) -> None:
    for tool in TOOLS:
        assert "Unknown tool" not in run_tool(conn, tool["name"], {}).content

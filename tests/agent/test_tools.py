import json

import psycopg
import pytest
from psycopg import Connection

from sales_agent.agent.tools import MAX_PRODUCTS, TOOLS, ToolResult, run_tool
from sales_agent.business.drafts import get_draft
from sales_agent.business.products import Product, add_product
from sales_agent.business.users import User, get_user


def test_returns_real_prices_and_stock(conn: Connection, lucia: User) -> None:
    result = run_tool(conn, lucia, "search_products", {"text": "lavandina"})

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


def test_nothing_found_is_not_an_error(conn: Connection, lucia: User) -> None:
    result = run_tool(conn, lucia, "search_products", {"text": "heladera"})

    assert not result.is_error
    assert json.loads(result.content) == {"products": [], "more_results": False}


@pytest.mark.parametrize(("matches", "more"), [(MAX_PRODUCTS, False), (MAX_PRODUCTS + 1, True)])
def test_long_lists_are_cut_and_say_so(conn: Connection, lucia: User, matches: int, more: bool) -> None:
    for number in range(matches):
        add_product(conn, Product(f"T-{number:03}", f"Trapo {number}", "cleaning", 5_000, 10, 10))

    content = json.loads(run_tool(conn, lucia, "search_products", {"text": "trapo"}).content)

    assert len(content["products"]) == MAX_PRODUCTS
    assert content["more_results"] is more


@pytest.mark.parametrize("tool_input", [{}, {"text": 5}, {"text": "  "}, {"text": "a" * 101}, {"text": "a\0"}])
def test_bad_input_returns_an_error_that_claude_can_read(
    conn: Connection, lucia: User, tool_input: dict[str, object]
) -> None:
    result = run_tool(conn, lucia, "search_products", tool_input)

    assert result.is_error
    assert "text must have" in result.content


def test_unknown_tool_returns_an_error(conn: Connection, lucia: User) -> None:
    assert run_tool(conn, lucia, "delete_everything", {}).is_error


def test_every_offered_tool_can_run(conn: Connection, lucia: User) -> None:
    for tool in TOOLS:
        assert "Unknown tool" not in run_tool(conn, lucia, tool["name"], {}).content


def set_line(conn: Connection, user: User, code: str, quantity: object, unit: str) -> ToolResult:
    return run_tool(conn, user, "set_draft_line", {"code": code, "quantity": quantity, "unit": unit})


def test_code_converts_boxes_and_calculates_the_total(conn: Connection, lucia: User) -> None:
    result = set_line(conn, lucia, "LIM-002", 2, "box")

    expected = {
        "lines": [
            {
                "code": "LIM-002",
                "name": "Lavandina Brisol 5 L",
                "units": 8,
                "unit_price_gs": 32_000,
                "total_gs": 256_000,
            }
        ],
        "total_gs": 256_000,
        "delivery_date": "martes 10/11/2026",
    }
    assert json.loads(result.content) == expected
    assert json.loads(run_tool(conn, lucia, "get_draft", {}).content) == expected


def test_a_new_quantity_replaces_the_old_one_and_zero_removes_it(conn: Connection, lucia: User) -> None:
    set_line(conn, lucia, "LIM-002", 2, "box")

    assert json.loads(set_line(conn, lucia, "LIM-002", 3, "unit").content)["lines"][0]["units"] == 3
    assert json.loads(set_line(conn, lucia, "LIM-002", 0, "unit").content)["lines"] == []


def test_not_enough_stock_says_what_is_available_and_changes_nothing(conn: Connection, lucia: User) -> None:
    result = set_line(conn, lucia, "LIM-002", 11, "box")

    assert result.is_error
    assert "40 units, which is 10 full boxes of 4" in result.content
    assert get_draft(conn, lucia).lines == ()


@pytest.mark.parametrize(
    ("code", "quantity", "unit"),
    [
        ("NOPE", 1, "unit"),
        ("", 1, "unit"),
        ("LIM-001", -1, "unit"),
        ("LIM-001", 1.5, "unit"),
        ("LIM-001", "2", "unit"),
        ("LIM-001", True, "unit"),
        ("LIM-001", 10**30, "box"),
        ("LIM-001", 1, "pallet"),
    ],
)
def test_bad_draft_requests_change_nothing(
    conn: Connection, lucia: User, code: str, quantity: object, unit: str
) -> None:
    assert set_line(conn, lucia, code, quantity, unit).is_error
    assert get_draft(conn, lucia).version == 0


def test_claude_cannot_choose_whose_draft_it_is(conn: Connection, lucia: User) -> None:
    diego = get_user(conn, "diego")
    assert diego is not None

    tool_input = {"code": "LIM-001", "quantity": 1, "unit": "unit", "user": "diego", "user_id": diego.id}
    run_tool(conn, lucia, "set_draft_line", tool_input)

    assert get_draft(conn, diego).lines == ()
    assert len(get_draft(conn, lucia).lines) == 1
    assert not any("user" in str(tool["input_schema"]) for tool in TOOLS)


def test_the_draft_is_saved_for_the_next_connection(saved_data: None, test_database: str) -> None:
    with psycopg.connect(test_database, autocommit=True) as conn:  # the same kind of connection as the chat
        lucia = get_user(conn, "lucia")
        assert lucia is not None
        set_line(conn, lucia, "LIM-001", 1, "box")

    with psycopg.connect(test_database) as other:
        assert [line.units for line in get_draft(other, lucia).lines] == [12]

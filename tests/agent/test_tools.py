import json

import psycopg
import pytest
from psycopg import Connection

from sales_agent.agent.tools import MAX_PRODUCTS, TOOLS, ToolResult, run_tool
from sales_agent.business.drafts import get_draft, set_draft_line
from sales_agent.business.orders import Confirmed, confirm_draft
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
                "box_price_gs": 102_000,
                "stock_units": 240,
                "stock_full_boxes": 20,
            },
            {
                "code": "LIM-002",
                "name": "Lavandina Brisol 5 L",
                "unit_price_gs": 32_000,
                "units_per_box": 4,
                "box_price_gs": 128_000,
                "stock_units": 40,
                "stock_full_boxes": 10,
            },
        ],
        "more_results": False,
    }


def test_a_box_that_is_not_full_does_not_count_as_stock(conn: Connection, lucia: User) -> None:
    conn.execute("UPDATE products SET stock_units = 7 WHERE code = 'LIM-002'")  # boxes of 4

    result = run_tool(conn, lucia, "search_products", {"text": "lavandina 5 l"})

    [product] = json.loads(result.content)["products"]
    assert (product["stock_units"], product["stock_full_boxes"]) == (7, 1)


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
        "delivery_date": "martes 2026-11-10",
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


def test_delivery_dates_come_with_today_and_weekdays(conn: Connection, lucia: User) -> None:
    assert json.loads(run_tool(conn, lucia, "get_delivery_dates", {}).content) == {
        "today": "lunes 2026-11-09",
        "next_deliveries": [
            "martes 2026-11-10",
            "viernes 2026-11-13",
            "martes 2026-11-17",
            "viernes 2026-11-20",
            "martes 2026-11-24",
        ],
        "last_possible_delivery": "martes 2026-12-08",
    }


def test_a_date_too_far_ahead_says_which_is_the_last_one(conn: Connection, lucia: User) -> None:
    result = run_tool(conn, lucia, "set_delivery_date", {"date": "2027-01-20"})

    assert result.is_error
    assert "martes 2026-12-08" in result.content


@pytest.mark.parametrize(
    ("requested", "expected"),
    [
        ("2026-11-20", "viernes 2026-11-20"),
        ("2026-11-14", "martes 2026-11-17"),  # a Saturday
        ("2020-01-01", "martes 2026-11-10"),
    ],
    ids=["delivery day", "no delivery", "past"],
)
def test_sets_the_delivery_date_or_the_next_one(conn: Connection, lucia: User, requested: str, expected: str) -> None:
    result = run_tool(conn, lucia, "set_delivery_date", {"date": requested})

    assert json.loads(result.content)["delivery_date"] == expected


@pytest.mark.parametrize("requested", ["mañana", "2026-02-30", "2027-06-01", None, 5])
def test_bad_dates_change_nothing(conn: Connection, lucia: User, requested: object) -> None:
    assert run_tool(conn, lucia, "set_delivery_date", {"date": requested}).is_error
    assert get_draft(conn, lucia).version == 0


def place_order(conn: Connection, username: str, code: str) -> int:
    user = get_user(conn, username)
    assert user is not None
    result = confirm_draft(conn, user, set_draft_line(conn, user, code, 2).version)
    assert isinstance(result, Confirmed)
    return result.order.id


def test_lists_only_the_orders_the_user_can_see(conn: Connection, lucia: User) -> None:
    own = place_order(conn, "lucia", "LIM-001")
    others = place_order(conn, "diego", "LIM-002")

    [order] = json.loads(run_tool(conn, lucia, "list_orders", {}).content)["orders"]
    assert (order["order_number"], order["buyer"], order["total_gs"]) == (own, "Lucía", 17_000)
    assert order["delivery_date"] == "martes 2026-11-10"
    assert order["lines"][0]["name"] == "Lavandina Brisol 1 L"

    assert json.loads(run_tool(conn, lucia, "list_orders", {"order_number": own}).content)["orders"] == [order]
    hidden = run_tool(conn, lucia, "list_orders", {"order_number": others})
    missing = run_tool(conn, lucia, "list_orders", {"order_number": others + 1_000})
    assert hidden == missing  # nobody can find out which orders exist


@pytest.mark.parametrize("number", [0, -1, "1", True, 2**63])
def test_bad_order_numbers_return_an_error(conn: Connection, lucia: User, number: object) -> None:
    assert run_tool(conn, lucia, "list_orders", {"order_number": number}).is_error

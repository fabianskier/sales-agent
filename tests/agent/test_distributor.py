"""The owner of the distributor asks about sales. Their agent only looks: it can never order or change anything."""

import json
from datetime import datetime
from typing import Any

import pytest
from psycopg import Connection

from sales_agent.agent.loop import answer
from sales_agent.agent.tools import DISTRIBUTOR_TOOLS, TOOLS, run_tool, tools_for
from sales_agent.business import deliveries
from sales_agent.business.drafts import set_draft_line
from sales_agent.business.orders import Confirmed, confirm_draft
from sales_agent.business.users import User, get_user
from scripted_claude import MODEL, ScriptedClaude, say, use_tool


def user_named(conn: Connection, username: str) -> User:
    user = get_user(conn, username)
    assert user is not None
    return user


def place_order(conn: Connection, username: str, code: str, units: int, moment: datetime | None = None) -> int:
    user = user_named(conn, username)
    result = confirm_draft(conn, user, set_draft_line(conn, user, code, units).version)
    assert isinstance(result, Confirmed)
    if moment is not None:
        conn.execute("UPDATE orders SET created_at = %s WHERE id = %s", (moment, result.order.id))
    return result.order.id


@pytest.fixture
def oscar(conn: Connection, lucia: User) -> User:
    return user_named(conn, "oscar")


def ask(conn: Connection, user: User, tool: str, **tool_input: object) -> dict[str, Any]:
    result = run_tool(conn, user, tool, tool_input)
    assert not result.is_error, result.content
    data: dict[str, Any] = json.loads(result.content)
    return data


def test_the_code_adds_up_the_sales(conn: Connection, oscar: User) -> None:
    now = deliveries.current_time()
    place_order(conn, "lucia", "LIM-001", 2, now)
    place_order(conn, "sofia", "ALB-001", 1, now)

    sales = ask(conn, oscar, "sum_sales", period="today")

    assert (sales["from"], sales["to"]) == ("lunes 2026-11-09", "lunes 2026-11-09")
    assert (sales["orders"], sales["total_gs"]) == (2, 39_000)
    assert "Caramelo Dulzeta menta 400 g" in sales["products_without_sales"]
    assert "Lavandina Brisol 1 L" not in sales["products_without_sales"]
    assert [shop["name"] for shop in sales["by_shop"]] == ["Ferretería El Obrador", "Autoservicio Las Lomas"]


@pytest.mark.parametrize(
    ("period", "first_day", "day_before"),
    [
        ("today", 9, 8),
        ("last_7_days", 3, 2),
        ("this_month", 1, None),
    ],
)
def test_each_period_starts_at_midnight_in_paraguay(
    conn: Connection, oscar: User, period: str, first_day: int, day_before: int | None
) -> None:
    place_order(conn, "lucia", "LIM-001", 1, datetime(2026, 11, first_day, 0, 0, tzinfo=deliveries.PARAGUAY))
    before = datetime(2026, 11, day_before, 23, 59, tzinfo=deliveries.PARAGUAY) if day_before else None
    place_order(conn, "lucia", "LIM-001", 1, before or datetime(2026, 10, 31, 23, 59, tzinfo=deliveries.PARAGUAY))

    assert ask(conn, oscar, "sum_sales", period=period)["orders"] == 1
    assert ask(conn, oscar, "sum_sales", period="all")["orders"] == 2


@pytest.mark.parametrize("name", ["diana", "DIANA", "Obrador", "ferreteria"])
def test_finds_orders_by_buyer_or_shop(conn: Connection, oscar: User, name: str) -> None:
    place_order(conn, "lucia", "LIM-001", 1)
    number = place_order(conn, "diana", "ALB-001", 1)

    [order] = ask(conn, oscar, "list_orders", name=name)["orders"]

    assert (order["order_number"], order["buyer"], order["shop"]) == (number, "Diana", "Ferretería El Obrador")


@pytest.mark.parametrize("name", ["", " ", 5, "a\0b", "a" * 101])
def test_bad_names_return_an_error(conn: Connection, oscar: User, name: object) -> None:
    assert run_tool(conn, oscar, "list_orders", {"name": name}).is_error


def test_a_shop_cannot_find_the_orders_of_another_by_name(conn: Connection, lucia: User) -> None:
    place_order(conn, "diana", "ALB-001", 1)

    assert ask(conn, lucia, "list_orders", name="Diana") == {"orders": []}


@pytest.mark.parametrize("period", [None, "yesterday", 7])
def test_bad_periods_return_an_error(conn: Connection, oscar: User, period: object) -> None:
    assert run_tool(conn, oscar, "sum_sales", {"period": period}).is_error


def test_each_role_can_only_run_its_own_tools(conn: Connection, lucia: User, oscar: User) -> None:
    assert (tools_for(lucia), tools_for(oscar)) == (TOOLS, DISTRIBUTOR_TOOLS)
    # A new tool has to be added here on purpose: none of these changes anything.
    assert {tool["name"] for tool in DISTRIBUTOR_TOOLS} == {"search_products", "list_orders", "sum_sales"}

    line = {"code": "LIM-001", "quantity": 1, "unit": "unit"}
    assert run_tool(conn, oscar, "set_draft_line", line).content == "Unknown tool: set_draft_line"
    assert run_tool(conn, lucia, "sum_sales", {"period": "all"}).content == "Unknown tool: sum_sales"


def test_the_distributor_chats_without_a_draft(conn: Connection, oscar: User) -> None:
    claude = ScriptedClaude(use_tool("sum_sales", {"period": "all"}), say("Todavía no hubo ventas."))

    reply = answer(claude.client(), conn, oscar, MODEL, [], "¿Cuánto vendimos?")

    assert reply.text == "Todavía no hubo ventas."
    request = claude.requests[0]
    assert request["messages"][0] == {"role": "user", "content": "¿Cuánto vendimos?"}
    assert "Solo podés consultar" in request["system"]
    assert [tool["name"] for tool in request["tools"]] == [tool["name"] for tool in DISTRIBUTOR_TOOLS]

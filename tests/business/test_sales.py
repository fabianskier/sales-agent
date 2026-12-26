from datetime import timedelta

import pytest
from psycopg import Connection

from sales_agent.business.drafts import set_draft_line
from sales_agent.business.orders import Confirmed, confirm_draft
from sales_agent.business.sales import Sold, get_sales
from sales_agent.business.users import User, get_user
from sales_agent.seed import seed_accounts, seed_products


def user_named(conn: Connection, username: str) -> User:
    user = get_user(conn, username)
    assert user is not None
    return user


def buy(conn: Connection, username: str, *lines: tuple[str, int], days_ago: int = 0) -> None:
    user = user_named(conn, username)
    for code, units in lines:
        draft = set_draft_line(conn, user, code, units)
    result = confirm_draft(conn, user, draft.version)
    assert isinstance(result, Confirmed)
    conn.execute("UPDATE orders SET created_at = now() - %s WHERE id = %s", (timedelta(days=days_ago), result.order.id))


@pytest.fixture
def sold(conn: Connection) -> None:
    seed_products(conn)
    seed_accounts(conn)
    buy(conn, "lucia", ("LIM-001", 2), ("ILU-001", 3))  # 17.000 + 27.000
    buy(conn, "benjamin", ("LIM-001", 1))  # 8.500
    buy(conn, "diana", ("ALB-001", 5), days_ago=40)  # 110.000


def test_adds_up_every_shop_for_the_distributor(conn: Connection, sold: None) -> None:
    sales = get_sales(conn, user_named(conn, "oscar"))

    assert (sales.orders, sales.total) == (3, 162_500)
    # An order with two products is one order.
    assert sales.by_shop == [
        Sold("Ferretería El Obrador", 1, 5, 110_000),
        Sold("Autoservicio Las Lomas", 2, 6, 52_500),
    ]
    assert [(sold.name, sold.total) for sold in sales.by_buyer] == [
        ("Diana, Ferretería El Obrador", 110_000),
        ("Lucía, Autoservicio Las Lomas", 44_000),
        ("Benjamín, Autoservicio Las Lomas", 8_500),
    ]
    assert sales.by_product[-1] == Sold("Lavandina Brisol 1 L", 2, 3, 25_500)


def test_a_period_leaves_out_what_came_before(conn: Connection, sold: None) -> None:
    now = conn.execute("SELECT now()").fetchone()
    assert now is not None

    sales = get_sales(conn, user_named(conn, "oscar"), since=now[0] - timedelta(days=30))

    assert (sales.orders, sales.total) == (2, 52_500)


@pytest.mark.parametrize(("username", "total"), [("lucia", 44_000), ("benjamin", 52_500), ("diana", 110_000)])
def test_nobody_adds_up_orders_they_cannot_see(conn: Connection, sold: None, username: str, total: int) -> None:
    assert get_sales(conn, user_named(conn, username)).total == total


def test_no_orders_is_zero(conn: Connection) -> None:
    seed_accounts(conn)

    sales = get_sales(conn, user_named(conn, "oscar"))

    assert (sales.orders, sales.total, sales.by_shop) == (0, 0, [])

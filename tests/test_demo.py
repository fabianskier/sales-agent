from collections import Counter

import pytest
from psycopg import Connection

from sales_agent import demo
from sales_agent.business.drafts import get_draft
from sales_agent.business.orders import list_orders
from sales_agent.business.products import list_products
from sales_agent.business.users import User, get_user
from sales_agent.login import log_in
from sales_agent.seed import PRODUCTS
from sales_agent.web.conversations import get_open, list_finished

PASSWORD = "demo-password-for-tests"


def find_user(conn: Connection, username: str) -> User:
    user = get_user(conn, username)
    assert user is not None
    return user


def test_the_demo_starts_with_eight_orders_from_each_buyer(conn: Connection) -> None:
    demo.add_demo_data(conn, PASSWORD)

    everyones = list_orders(conn, find_user(conn, "oscar"), limit=100)
    assert Counter(order.buyer for order in everyones) == dict.fromkeys(
        ("Benjamín", "Lucía", "Diego", "Diana", "Sofía"), 8
    )
    assert [order.created_at for order in everyones] == sorted((o.created_at for o in everyones), reverse=True)
    assert all(order.created_at.date() < order.delivery_date for order in everyones)
    assert [product.stock_units for product in list_products(conn)] == [
        product.stock_units for product in sorted(PRODUCTS, key=lambda product: (product.category, product.code))
    ]


def test_the_demo_starts_with_past_chats_and_an_empty_draft(conn: Connection) -> None:
    demo.add_demo_data(conn, PASSWORD)

    lucia = find_user(conn, "lucia")
    assert get_open(conn, lucia) is None
    assert get_draft(conn, lucia).lines == ()
    numbers = [chat.order_number for chat in list_finished(conn, lucia)]
    assert (len(numbers), numbers.count(None)) == (6, 1)
    assert [chat.title for chat in list_finished(conn, find_user(conn, "oscar"))][-1].startswith("¿Cuánto vendimos")


def test_every_demo_account_can_log_in(conn: Connection) -> None:
    demo.add_demo_data(conn, PASSWORD)

    assert all(log_in(conn, username, PASSWORD) for username in demo.USERS)


def test_starting_the_demo_twice_adds_nothing(conn: Connection) -> None:
    demo.add_demo_data(conn, PASSWORD)
    demo.add_demo_data(conn, PASSWORD)

    assert len(list_finished(conn, find_user(conn, "lucia"))) == 6


def test_the_demo_accounts_never_reach_another_database(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://nobody@127.0.0.1:1/sales_agent")
    monkeypatch.setenv("DEMO_PASSWORD", PASSWORD)

    with pytest.raises(SystemExit, match="only works with a database called sales_agent_demo"):
        demo.main()

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

import psycopg
import pytest
from psycopg import Connection
from psycopg.errors import LockNotAvailable

from sales_agent.business import orders
from sales_agent.business.drafts import get_draft, set_draft_line
from sales_agent.business.orders import Confirmed, NotConfirmed, Shortage, confirm_draft
from sales_agent.business.products import get_product
from sales_agent.business.users import User, get_user
from sales_agent.seed import seed_accounts, seed_products


def user_named(conn: Connection, username: str) -> User:
    user = get_user(conn, username)
    assert user is not None
    return user


def stock_of(conn: Connection, code: str) -> int:
    product = get_product(conn, code)
    assert product is not None
    return product.stock_units


def count_orders(conn: Connection) -> int:
    row = conn.execute("SELECT count(*) FROM orders").fetchone()
    assert row is not None
    count: int = row[0]
    return count


@pytest.fixture
def lucia(conn: Connection) -> User:
    seed_products(conn)
    seed_accounts(conn)
    return user_named(conn, "lucia")


def test_creates_the_order_and_deducts_stock(conn: Connection, lucia: User) -> None:
    set_draft_line(conn, lucia, "LIM-001", 24)
    draft = set_draft_line(conn, lucia, "ILU-001", 10)

    result = confirm_draft(conn, lucia, draft.version)

    assert isinstance(result, Confirmed)
    assert [(line.code, line.units, line.total) for line in result.order.lines] == [
        ("ILU-001", 10, 90_000),
        ("LIM-001", 24, 204_000),
    ]
    assert result.order.total == 294_000
    assert stock_of(conn, "LIM-001") == 240 - 24
    assert stock_of(conn, "ILU-001") == 500 - 10


def test_confirming_empties_the_draft_and_keeps_the_version_growing(conn: Connection, lucia: User) -> None:
    draft = set_draft_line(conn, lucia, "LIM-001", 24)

    confirm_draft(conn, lucia, draft.version)

    after = get_draft(conn, lucia)
    assert after.lines == ()
    assert after.version > draft.version


def test_pressing_twice_returns_the_same_order(conn: Connection, lucia: User) -> None:
    draft = set_draft_line(conn, lucia, "LIM-001", 24)

    first = confirm_draft(conn, lucia, draft.version)
    second = confirm_draft(conn, lucia, draft.version)

    assert isinstance(first, Confirmed)
    assert second == first
    assert count_orders(conn) == 1
    assert stock_of(conn, "LIM-001") == 240 - 24


def test_old_button_is_rejected(conn: Connection, lucia: User) -> None:
    old = set_draft_line(conn, lucia, "LIM-001", 24)
    new = set_draft_line(conn, lucia, "LIM-001", 12)

    assert confirm_draft(conn, lucia, old.version) == NotConfirmed("draft_changed", new)
    assert count_orders(conn) == 0


def test_user_without_a_draft_cannot_confirm(conn: Connection, lucia: User) -> None:
    result = confirm_draft(conn, lucia, 0)

    assert isinstance(result, NotConfirmed)
    assert result.reason == "draft_empty"


def test_expired_draft_is_rejected(conn: Connection, lucia: User) -> None:
    draft = set_draft_line(conn, lucia, "LIM-001", 24)
    conn.execute("UPDATE drafts SET updated_at = now() - interval '25 hours'")

    result = confirm_draft(conn, lucia, draft.version)

    assert isinstance(result, NotConfirmed)
    assert result.reason == "draft_empty"
    assert count_orders(conn) == 0


@pytest.mark.parametrize("new_price", [8_000, 9_000], ids=["cheaper", "more expensive"])
def test_price_change_needs_a_new_confirmation(conn: Connection, lucia: User, new_price: int) -> None:
    draft = set_draft_line(conn, lucia, "LIM-001", 10)
    conn.execute("UPDATE products SET unit_price = %s WHERE code = 'LIM-001'", (new_price,))

    result = confirm_draft(conn, lucia, draft.version)

    assert isinstance(result, NotConfirmed)
    assert result.reason == "price_changed"
    assert result.draft.total == new_price * 10
    assert count_orders(conn) == 0
    assert stock_of(conn, "LIM-001") == 240

    # The old button no longer works; the new one does.
    assert isinstance(confirm_draft(conn, lucia, draft.version), NotConfirmed)
    assert isinstance(confirm_draft(conn, lucia, result.draft.version), Confirmed)


def test_missing_stock_creates_nothing(conn: Connection, lucia: User) -> None:
    set_draft_line(conn, lucia, "ALB-001", 1)
    draft = set_draft_line(conn, lucia, "ALB-002", 6)
    conn.execute("UPDATE products SET stock_units = 4 WHERE code = 'ALB-002'")

    result = confirm_draft(conn, lucia, draft.version)

    assert result == NotConfirmed("not_enough_stock", draft, (Shortage("ALB-002", requested=6, available=4),))
    assert count_orders(conn) == 0
    assert stock_of(conn, "ALB-001") == 60
    assert stock_of(conn, "ALB-002") == 4


def test_catalog_changes_do_not_alter_past_orders(conn: Connection, lucia: User) -> None:
    draft = set_draft_line(conn, lucia, "LIM-001", 1)
    before = confirm_draft(conn, lucia, draft.version)
    conn.execute("UPDATE products SET unit_price = 99999, name = 'Otro' WHERE code = 'LIM-001'")

    assert confirm_draft(conn, lucia, draft.version) == before


def test_admin_cannot_confirm(conn: Connection, lucia: User) -> None:
    with pytest.raises(PermissionError):
        confirm_draft(conn, user_named(conn, "admin"), 1)


@pytest.mark.usefixtures("saved_data")
def test_two_presses_at_once_create_one_order(
    test_database: str, wait_until_blocked: Callable[[Connection], None]
) -> None:
    with (
        psycopg.connect(test_database) as first,
        psycopg.connect(test_database) as second,
        ThreadPoolExecutor() as pool,
    ):
        lucia = user_named(first, "lucia")
        draft = set_draft_line(first, lucia, "LIM-001", 24)
        first.commit()

        first_result = confirm_draft(first, lucia, draft.version)
        second_press = pool.submit(confirm_draft, second, lucia, draft.version)
        try:
            wait_until_blocked(second)
        finally:
            first.commit()

        assert isinstance(first_result, Confirmed)
        assert second_press.result(timeout=5) == first_result
        assert count_orders(first) == 1
        assert stock_of(first, "LIM-001") == 240 - 24


@pytest.mark.usefixtures("saved_data")
def test_last_units_go_to_the_first_customer(
    test_database: str, wait_until_blocked: Callable[[Connection], None]
) -> None:
    with (
        psycopg.connect(test_database) as first,
        psycopg.connect(test_database) as second,
        ThreadPoolExecutor() as pool,
    ):
        lucia, sofia = user_named(first, "lucia"), user_named(first, "sofia")
        lucia_draft = set_draft_line(first, lucia, "ALB-002", 6)
        sofia_draft = set_draft_line(first, sofia, "ALB-002", 6)
        first.commit()

        assert isinstance(confirm_draft(first, lucia, lucia_draft.version), Confirmed)
        sofia_press = pool.submit(confirm_draft, second, sofia, sofia_draft.version)
        try:
            wait_until_blocked(second)
        finally:
            first.commit()

        assert sofia_press.result(timeout=5) == NotConfirmed(
            "not_enough_stock", sofia_draft, (Shortage("ALB-002", requested=6, available=0),)
        )
        assert count_orders(first) == 1


@pytest.mark.usefixtures("saved_data")
def test_does_not_wait_forever(test_database: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(orders, "LOCK_TIMEOUT", "50ms")
    with psycopg.connect(test_database) as slow, psycopg.connect(test_database) as conn:
        lucia = user_named(conn, "lucia")
        draft = set_draft_line(conn, lucia, "LIM-001", 1)
        conn.commit()
        slow.execute("UPDATE products SET stock_units = 100 WHERE code = 'LIM-001'")

        with pytest.raises(LockNotAvailable):
            confirm_draft(conn, lucia, draft.version)
        conn.rollback()

        assert get_draft(conn, lucia) == draft
        assert count_orders(conn) == 0

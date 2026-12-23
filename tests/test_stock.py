import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor

import psycopg
import pytest
from psycopg import Connection

from sales_agent.products import Product, add_product, get_product
from sales_agent.stock import take_stock

TROWEL = Product("ALB-002", "Cuchara de albañil Kargo", "building", 35_000, 6, stock_units=6)


def stock_of(conn: Connection, code: str) -> int:
    product = get_product(conn, code)
    assert product is not None
    return product.stock_units


@pytest.mark.parametrize(("units", "left"), [(1, 5), (6, 0)])
def test_deducts_available_stock(conn: Connection, units: int, left: int) -> None:
    add_product(conn, TROWEL)

    assert take_stock(conn, "ALB-002", units) is True
    assert stock_of(conn, "ALB-002") == left


def test_changes_nothing_when_stock_is_not_enough(conn: Connection) -> None:
    add_product(conn, TROWEL)

    assert take_stock(conn, "ALB-002", 7) is False
    assert stock_of(conn, "ALB-002") == 6


def test_unknown_product_returns_false(conn: Connection) -> None:
    assert take_stock(conn, "NOPE", 1) is False


@pytest.mark.parametrize("units", [0, -5])
def test_rejects_less_than_one_unit(conn: Connection, units: int) -> None:
    with pytest.raises(ValueError, match="units"):
        take_stock(conn, "ALB-002", units)


@pytest.fixture
def saved_trowel(test_database: str) -> Iterator[None]:
    """Save the product for real, because two connections cannot see each other's unsaved changes."""
    with psycopg.connect(test_database) as conn:
        add_product(conn, TROWEL)
    yield
    with psycopg.connect(test_database) as conn:
        conn.execute("DELETE FROM products WHERE code = 'ALB-002'")


def wait_until_blocked(observer: Connection, pid: int) -> None:
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        row = observer.execute("SELECT cardinality(pg_blocking_pids(%s))", (pid,)).fetchone()
        if row is not None and row[0] > 0:
            return
        time.sleep(0.01)
    pytest.fail("the second customer never had to wait")


@pytest.mark.usefixtures("saved_trowel")
def test_two_customers_cannot_take_the_same_units(test_database: str) -> None:
    with (
        psycopg.connect(test_database) as first,
        psycopg.connect(test_database) as second,
        psycopg.connect(test_database, autocommit=True) as observer,
        ThreadPoolExecutor() as pool,
    ):
        assert take_stock(first, "ALB-002", 6) is True

        # The second customer asks before the first one has finished.
        second_result = pool.submit(take_stock, second, "ALB-002", 6)
        try:
            wait_until_blocked(observer, second.info.backend_pid)
        finally:
            first.commit()

        assert second_result.result(timeout=5) is False
        assert stock_of(observer, "ALB-002") == 0

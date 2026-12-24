from psycopg import Connection

from sales_agent.business.products import get_product
from sales_agent.database import apply_migrations
from sales_agent.seed import PRODUCTS, seed_accounts, seed_products


def test_migrations_run_only_once(conn: Connection) -> None:
    # The fixture already applied them.
    assert apply_migrations(conn) == []


def test_seed_adds_each_product_once(conn: Connection) -> None:
    assert seed_products(conn) == len(PRODUCTS)
    assert seed_products(conn) == 0


def test_seed_keeps_existing_stock(conn: Connection) -> None:
    seed_products(conn)
    conn.execute("UPDATE products SET stock_units = 5 WHERE code = 'LIM-001'")

    seed_products(conn)

    product = get_product(conn, "LIM-001")
    assert product is not None
    assert product.stock_units == 5


def test_seed_adds_accounts_once(conn: Connection) -> None:
    assert seed_accounts(conn) == 6
    assert seed_accounts(conn) == 0

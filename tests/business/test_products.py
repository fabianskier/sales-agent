from dataclasses import replace

import pytest
from psycopg import Connection
from psycopg.errors import CheckViolation, UniqueViolation

from sales_agent.business.products import Product, add_product, get_product, search_products
from sales_agent.seed import seed_products

BLEACH = Product(
    code="LIM-001",
    name="Lavandina Brisol 1 L",
    category="cleaning",
    unit_price=8_500,
    units_per_box=12,
    stock_units=240,
)


def test_saves_and_reads_a_product(conn: Connection) -> None:
    add_product(conn, BLEACH)

    assert get_product(conn, "LIM-001") == BLEACH


def test_unknown_code_returns_none(conn: Connection) -> None:
    assert get_product(conn, "NOPE") is None


def test_code_is_unique(conn: Connection) -> None:
    add_product(conn, BLEACH)

    with pytest.raises(UniqueViolation):
        add_product(conn, BLEACH)


@pytest.mark.parametrize(
    "invalid",
    [
        replace(BLEACH, stock_units=-1),
        replace(BLEACH, unit_price=0),
        replace(BLEACH, units_per_box=0),
        replace(BLEACH, category="toys"),
    ],
    ids=["negative stock", "free product", "empty box", "unknown category"],
)
def test_database_rejects_invalid_products(conn: Connection, invalid: Product) -> None:
    with pytest.raises(CheckViolation):
        add_product(conn, invalid)


@pytest.mark.parametrize(
    ("text", "codes"),
    [
        ("lavandina", ["LIM-001", "LIM-002"]),
        ("LAVANDINAS", ["LIM-001", "LIM-002"]),
        ("lavandina 5", ["LIM-002"]),
        ("jabon", ["LIM-003"]),
        ("jabón", ["LIM-003"]),
        ("focos led cálidos", ["ILU-002"]),
        ("caramelos de menta", ["GOL-002"]),
        ("balde albanil", ["ALB-001"]),
        ("lavandina menta", []),
        ("de la", []),
        ("%", []),
        ("' OR 1=1 --", []),
    ],
)
def test_search_ignores_case_accents_and_plurals(conn: Connection, text: str, codes: list[str]) -> None:
    seed_products(conn)

    assert [product.code for product in search_products(conn, text, limit=10)] == codes


def test_search_returns_at_most_the_limit(conn: Connection) -> None:
    seed_products(conn)

    assert [product.code for product in search_products(conn, "brisol", limit=2)] == ["LIM-001", "LIM-002"]

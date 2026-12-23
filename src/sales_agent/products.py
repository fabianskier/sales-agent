from dataclasses import dataclass

from psycopg import Connection
from psycopg.rows import class_row


@dataclass(frozen=True)
class Product:
    code: str
    name: str
    category: str
    unit_price: int
    units_per_box: int
    stock_units: int


def add_product(conn: Connection, product: Product) -> None:
    conn.execute(
        """
        INSERT INTO products (code, name, category, unit_price, units_per_box, stock_units)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            product.code,
            product.name,
            product.category,
            product.unit_price,
            product.units_per_box,
            product.stock_units,
        ),
    )


def get_product(conn: Connection, code: str) -> Product | None:
    with conn.cursor(row_factory=class_row(Product)) as cur:
        cur.execute(
            """
            SELECT code, name, category, unit_price, units_per_box, stock_units
            FROM products
            WHERE code = %s
            """,
            (code,),
        )
        return cur.fetchone()

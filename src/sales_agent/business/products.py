import re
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


def list_products(conn: Connection) -> list[Product]:
    with conn.cursor(row_factory=class_row(Product)) as cur:
        cur.execute(
            "SELECT code, name, category, unit_price, units_per_box, stock_units FROM products ORDER BY category, code"
        )
        return cur.fetchall()


# The catalog writes sizes as "5 L", "800 g" and "9 W". Customers write them in many ways.
UNIT_NAMES = {
    "l": r"litros?|lts?|l",
    "g": r"gramos?|grs?|g",
    "w": r"watts?|vatios?|w",
}


def _use_catalog_units(text: str) -> str:
    for unit, names in UNIT_NAMES.items():
        text = re.sub(rf"(\d)\s*(?:{names})\b", rf"\1 {unit}", text, flags=re.IGNORECASE)
    return text


def search_products(conn: Connection, text: str, limit: int) -> list[Product]:
    """Return the products whose name has every word in text, ignoring case, accents and plurals.

    Sizes match however they are written: '5 litros', '5 lts' and '5L' find '5 L'.
    """
    with conn.cursor(row_factory=class_row(Product)) as cur:
        cur.execute(
            """
            SELECT code, name, category, unit_price, units_per_box, stock_units
            FROM products
            WHERE to_tsvector('spanish', translate(lower(name), 'áéíóúüñ', 'aeiouun'))
                @@ plainto_tsquery('spanish', translate(lower(%s), 'áéíóúüñ', 'aeiouun'))
            ORDER BY code
            LIMIT %s
            """,
            (_use_catalog_units(text), limit),
        )
        return cur.fetchall()

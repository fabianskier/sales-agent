from psycopg import Connection


def take_stock(conn: Connection, code: str, units: int) -> bool:
    """Deduct units from a product's stock.

    Return False and change nothing if there is not enough stock or the product does not exist.
    Raise ValueError if units is less than 1.
    """
    if units < 1:
        raise ValueError(f"units must be at least 1, got {units}")

    # The check and the deduction are one statement, so two customers cannot take the same units.
    result = conn.execute(
        """
        UPDATE products
        SET stock_units = stock_units - %(units)s
        WHERE code = %(code)s AND stock_units >= %(units)s
        """,
        {"code": code, "units": units},
    )
    return result.rowcount == 1

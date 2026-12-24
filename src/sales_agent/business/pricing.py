def line_total(units: int, unit_price: int) -> int:
    """Return the total of an order line, in guaraníes.

    Raise ValueError if either number is less than 1.
    """
    if units < 1:
        raise ValueError(f"units must be at least 1, got {units}")
    if unit_price < 1:
        raise ValueError(f"unit_price must be at least 1, got {unit_price}")

    return units * unit_price

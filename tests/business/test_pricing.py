import pytest

from sales_agent.business.pricing import line_total


@pytest.mark.parametrize(
    ("units", "unit_price", "expected"),
    [
        (24, 8_500, 204_000),
        (1, 12_000, 12_000),
        (1_000, 350_000, 350_000_000),
    ],
)
def test_calculates_line_total(units: int, unit_price: int, expected: int) -> None:
    assert line_total(units=units, unit_price=unit_price) == expected


@pytest.mark.parametrize("units", [0, -1])
def test_rejects_less_than_one_unit(units: int) -> None:
    with pytest.raises(ValueError, match="units"):
        line_total(units=units, unit_price=8_500)


@pytest.mark.parametrize("unit_price", [0, -8_500])
def test_rejects_price_below_one_guarani(unit_price: int) -> None:
    with pytest.raises(ValueError, match="unit_price"):
        line_total(units=24, unit_price=unit_price)

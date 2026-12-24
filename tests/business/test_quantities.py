import pytest

from sales_agent.business.quantities import boxes_to_units


@pytest.mark.parametrize(
    ("boxes", "units_per_box", "expected"),
    [
        (2, 12, 24),
        (1, 50, 50),
        (3, 1, 3),
    ],
)
def test_converts_boxes_to_units(boxes: int, units_per_box: int, expected: int) -> None:
    assert boxes_to_units(boxes, units_per_box) == expected


@pytest.mark.parametrize("boxes", [0, -1])
def test_rejects_less_than_one_box(boxes: int) -> None:
    with pytest.raises(ValueError):
        boxes_to_units(boxes, 12)


@pytest.mark.parametrize("units_per_box", [0, -12])
def test_rejects_box_without_units(units_per_box: int) -> None:
    with pytest.raises(ValueError):
        boxes_to_units(2, units_per_box)

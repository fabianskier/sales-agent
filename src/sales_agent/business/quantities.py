def boxes_to_units(boxes: int, units_per_box: int) -> int:
    """Return how many units are in the given number of boxes.

    Raise ValueError if either number is less than 1.
    """
    if boxes < 1:
        raise ValueError(f"boxes must be at least 1, got {boxes}")
    if units_per_box < 1:
        raise ValueError(f"units_per_box must be at least 1, got {units_per_box}")

    return boxes * units_per_box

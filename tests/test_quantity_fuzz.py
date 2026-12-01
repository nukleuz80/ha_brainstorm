"""Odd quantities never break a list (2.0)."""

from __future__ import annotations

import pytest

from custom_components.brainstorm import battery_notes, mealie

ODD = [None, "", "x", "inf", "-inf", "nan", "1e400", -3, 0, "2.5", 3, "  4 ", [], {}]


@pytest.mark.parametrize("value", ODD)
def test_odd_quantities_are_read(value: object) -> None:
    """Battery counts stay at least one; Mealie shows no inf or nan."""
    assert battery_notes._quantity(value) >= 1
    text = mealie._quantity(value)
    assert "inf" not in text
    assert "nan" not in text

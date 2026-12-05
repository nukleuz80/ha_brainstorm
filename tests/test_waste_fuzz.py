"""Odd calendar values never break the waste pickup (2.0)."""

from __future__ import annotations

from datetime import date, time

import pytest

from custom_components.brainstorm import waste

ODD = [None, "", "x", "25:00", "18:30", "7", "-1", 0, 3.5, [], {}, "2026-13-40"]
ODD += [{"date": "2026-12-24"}, {"dateTime": "2026-12-24T07:00:00+01:00"}]
ODD += [{"date": None}, {"dateTime": "kaputt"}, "2026-12-24T23:30:00Z", "😀"]


@pytest.mark.parametrize("value", ODD)
def test_odd_values_are_read(value: object) -> None:
    """A time is always given back; a day is a date or nothing."""
    assert isinstance(waste.parse_time(value), time)
    day = waste._event_day(value)
    assert day is None or isinstance(day, date)

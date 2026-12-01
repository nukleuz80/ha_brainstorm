"""A repeating note always comes back at a sound time (2.0)."""

from __future__ import annotations

import calendar
import random
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.brainstorm.const import REPEAT_RULES
from custom_components.brainstorm.store import next_repeat_due


@pytest.mark.parametrize("rule", REPEAT_RULES)
def test_random_repeats_come_back_soundly(rule: str) -> None:
    """2000 random due dates and late ticks give the next round after now."""
    rnd = random.Random(rule)
    zone = ZoneInfo("Europe/Berlin")
    for _ in range(2000):
        due = datetime(
            rnd.randint(2024, 2027),
            rnd.randint(1, 12),
            rnd.randint(1, 28),
            rnd.randint(0, 23),
            rnd.choice([0, 15, 30, 45]),
            tzinfo=zone,
        )
        if rnd.random() < 0.3:
            last = calendar.monthrange(due.year, due.month)[1]
            due = due.replace(day=rnd.randint(28, last))
        now = due + timedelta(minutes=rnd.randint(-3000, 3 * 365 * 24 * 60))
        given = None if rnd.random() < 0.1 else due

        result = next_repeat_due(given, rule, now)

        assert result > now, (rule, given, now, result)
        assert result.tzinfo is not None
        start = given or now.replace(hour=9, minute=0, second=0, microsecond=0)
        assert (result.hour, result.minute) == (start.hour, start.minute)
        if rule == "weekdays":
            assert result.weekday() < 5, (given, now, result)
        if rule in ("weekly", "biweekly"):
            assert result.weekday() == start.weekday()
        if rule in ("monthly", "yearly"):
            last = calendar.monthrange(result.year, result.month)[1]
            assert result.day == min(start.day, last), (given, now, result)
        if rule == "yearly":
            assert result.month == start.month

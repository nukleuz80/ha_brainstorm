"""Calendar and elapsed time regressions in spoken reminders."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from custom_components.brainstorm.languages import get_pack

BERLIN = ZoneInfo("Europe/Berlin")
NOW = datetime(2026, 12, 25, 10, tzinfo=BERLIN)


@pytest.mark.parametrize(
    ("language", "spoken"),
    [
        ("de", "in zwei Stunden Sport"),
        ("en", "in two hours run"),
        ("de", "in 45 Minuten Sport"),
        ("en", "in 45 minutes run"),
    ],
)
@pytest.mark.parametrize("month,day", [(3, 29), (10, 25)])
def test_elapsed_time(
    language: str, spoken: str, month: int, day: int
) -> None:
    minutes = 45 if "45" in spoken else 120
    hour = 2 if month == 10 and minutes == 45 else 1
    now = datetime(2026, month, day, hour, 30, tzinfo=BERLIN)
    due, _ = get_pack(language).parse_due(spoken, now)
    assert due is not None
    assert due == datetime.fromtimestamp(now.timestamp() + minutes * 60, BERLIN)
    assert due.timestamp() - now.timestamp() == minutes * 60

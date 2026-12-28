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



@pytest.mark.parametrize(
    ("language", "spoken"),
    [
        ("de", "am 29. Februar 2027 um 10 Uhr feiern"),
        ("en", "on February 29, 2027 at 10 am celebrate"),
        ("de", "am 31. Februar um 13 Uhr feiern"),
        ("de", "am 29.02.2027 um 10 Uhr feiern"),
        ("en", "on February 31 at 1 pm celebrate"),
        ("en", "on 2/29/2027 at 10 am celebrate"),
    ],
)
def test_invalid_due(language: str, spoken: str) -> None:
    pack = get_pack(language)
    assert pack.parse_due(spoken, NOW) == (None, spoken)
    repeated = ("jährlich " if language == "de" else "yearly ") + spoken
    assert pack.extract_repeat(repeated, NOW) == (None, None, repeated)


@pytest.mark.parametrize(
    ("language", "spoken"),
    [
        ("de", "jährlich am 29. Februar um 10 Uhr feiern"),
        ("en", "yearly on February 29 at 10 am celebrate"),
        ("en", "yearly on 2/29/2028 at 10 am celebrate"),
    ],
)
def test_leap_day(language: str, spoken: str) -> None:
    rule, due, rest = get_pack(language).extract_repeat(spoken, NOW)
    assert rule == "yearly"
    assert due == datetime(2028, 2, 29, 10, tzinfo=BERLIN)
    assert rest == spoken.split()[-1]

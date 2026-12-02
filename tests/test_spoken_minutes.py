"""Spoken minutes like 'fünf vor eins' and 'zwölf Uhr fünfundfünfzig' (v1.30.9)."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from custom_components.brainstorm.languages.de import PACK, extract_spoken_due

# Found on the Echo: said at 12:25, Alexa answered "liegt in der Vergangenheit"
NOW = datetime(2026, 12, 1, 12, 25, tzinfo=ZoneInfo("Europe/Berlin"))


@pytest.mark.parametrize(
    ("text", "hour", "minute"),
    [
        ("um fünf vor eins heute kinder abholen", 12, 55),
        ("heute um zwölf uhr fünfundfünfzig kinder abholen", 12, 55),
        ("um zwölf uhr fünfzig kinder abholen", 12, 50),
        ("um zehn nach drei arzt", 15, 10),
        ("fünf nach halb vier kuchen", 15, 35),
        ("um fünf vor halb drei bus", 14, 25),
        ("um 10 vor 1 test", 12, 50),
        ("um zwanzig nach acht abends film", 20, 20),
    ],
)
def test_spoken_minutes(text: str, hour: int, minute: int) -> None:
    """Minutes before or after an hour and minute words up to 59 are understood."""
    due, rest = PACK.parse_due(text, NOW)

    assert due is not None
    assert (due.date(), due.hour, due.minute) == (NOW.date(), hour, minute)
    assert rest.split()[0] in {"kinder", "arzt", "kuchen", "bus", "test", "film"}


def test_today_at_a_gone_hour_means_the_evening() -> None:
    """'heute um elf' said at noon is 23:00; '9 Uhr morgens' stays in the past."""
    due, _ = PACK.parse_due("heute um elf müll", NOW)
    assert (due.hour, due.date()) == (23, NOW.date())

    due, _ = PACK.parse_due("heute um 9 uhr morgens test", NOW)
    assert due is not None and due < NOW


def test_number_before_a_holiday_is_no_time() -> None:
    """'drei Tage vor Weihnachten' is not a time of day."""
    assert PACK.parse_due("drei tage vor weihnachten", NOW)[0] is None


@pytest.mark.parametrize(
    ("spoken", "hour", "minute"),
    [
        ("morgen um zwölf uhr fünf und fünfzig kinder abholen", 12, 55),
        ("morgen um 12 uhr fünf und zwanzig müll rausbringen", 12, 25),
        ("morgen um acht Uhr drei und dreißig zum arzt", 8, 33),
        ("morgen um zwölf fünf und fünfzig kinder abholen", 12, 55),
        ("morgen um 9 vier und vierzig zum bäcker", 9, 44),
    ],
)
def test_minutes_written_apart(spoken: str, hour: int, minute: int) -> None:
    """Alexa writes 'fünfundfünfzig' as 'fünf und fünfzig' (v1.30.19)."""
    due, remaining = extract_spoken_due(spoken, datetime(2026, 12, 1, 12, 26))
    assert due is not None
    assert (due.day, due.hour, due.minute) == (2, hour, minute)
    assert "und" not in remaining.split()

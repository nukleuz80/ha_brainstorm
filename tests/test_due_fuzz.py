"""Any spoken time is read without an error (2.0)."""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.brainstorm.languages import de, en

PIECES = {
    "de": [
        "Zahnarzt",
        "anrufen",
        "morgen",
        "übermorgen",
        "heute",
        "um",
        "elf",
        "fünf",
        "vor",
        "nach",
        "halb",
        "acht",
        "Viertel",
        "eins",
        "Uhr",
        "10",
        "23:59",
        "24",
        "99",
        "am",
        "Montag",
        "nächsten",
        "Freitag",
        "in",
        "drei",
        "Tagen",
        "Stunden",
        "Minuten",
        "abends",
        "früh",
        "1.",
        "Dezember",
        "31.12.",
        "2027",
        "Mittag",
        "Mitternacht",
        "",
        "😀",
        "-",
        "0",
        "zwölf",
    ],
    "en": [
        "call",
        "dentist",
        "tomorrow",
        "today",
        "at",
        "eleven",
        "five",
        "to",
        "past",
        "half",
        "eight",
        "quarter",
        "one",
        "o'clock",
        "10",
        "23:59",
        "pm",
        "am",
        "on",
        "Monday",
        "next",
        "Friday",
        "in",
        "three",
        "days",
        "hours",
        "minutes",
        "noon",
        "midnight",
        "December",
        "1st",
        "2027",
        "",
        "😀",
        "-",
        "0",
        "twelve",
        "evening",
        "morning",
    ],
}
PARSERS = {"de": de.parse_due, "en": en.parse_due}


@pytest.mark.parametrize("language", ["de", "en"])
def test_random_times_are_read(language: str) -> None:
    """5000 random phrases give a sound time or none, never an error."""
    rnd = random.Random(language)
    zone = ZoneInfo("Europe/Berlin")
    for _ in range(5000):
        now = datetime(2026, rnd.randint(1, 12), rnd.randint(1, 28), tzinfo=zone)
        now += timedelta(minutes=rnd.randint(0, 24 * 60 - 1))
        text = " ".join(rnd.choice(PIECES[language]) for _ in range(rnd.randint(0, 8)))

        due, rest = PARSERS[language](text, now)

        assert isinstance(rest, str), text
        if due is not None:
            assert due.tzinfo is not None, (text, due)
            assert now - timedelta(days=1) <= due <= now + timedelta(days=800), (
                text,
                now,
                due,
            )


@pytest.mark.parametrize(
    ("text", "expected", "rest"),
    [
        ("Zahnarzt am 1.12. 10 Uhr", datetime(2026, 12, 1, 10, 0), "Zahnarzt"),
        ("Zahnarzt am 1.12. um 15:30", datetime(2026, 12, 1, 15, 30), "Zahnarzt"),
        ("Termin am 24.12.26", datetime(2026, 12, 24, 9, 0), "Termin"),
        ("Termin am 24.12. 2027", datetime(2027, 12, 24, 9, 0), "Termin"),
        ("Party 31.12.2026 um 20 Uhr", datetime(2026, 12, 31, 20, 0), "Party"),
    ],
)
def test_a_time_after_a_date_is_no_year(
    text: str, expected: datetime, rest: str
) -> None:
    """'1.12. 10 Uhr' is ten o'clock, not the year 2010 (v1.30.15)."""
    zone = ZoneInfo("Europe/Berlin")
    now = datetime(2026, 11, 20, 9, 0, tzinfo=zone)

    due, left = de.parse_due(text, now)

    assert due == expected.replace(tzinfo=zone)
    assert left == rest


def test_a_bare_time_after_a_date_stays_in_the_text() -> None:
    """'1.12. 15:30' no longer becomes 2015; the time stays readable."""
    zone = ZoneInfo("Europe/Berlin")
    due, left = de.parse_due(
        "Zahnarzt am 1.12. 15:30", datetime(2026, 11, 20, 9, 0, tzinfo=zone)
    )

    assert due is not None and due.year == 2026
    assert "15:30" in left


@pytest.mark.parametrize(
    ("text", "expected", "rest"),
    [
        ("dentist on 12/1 at 10", datetime(2026, 12, 1, 10, 0), "dentist"),
        ("dentist on 12/1 10 am", datetime(2026, 12, 1, 10, 0), "dentist"),
        ("party 12/31/2026 at 8 pm", datetime(2026, 12, 31, 20, 0), "party"),
        ("dentist on 12/1/27", datetime(2027, 12, 1, 9, 0), "dentist"),
        ("buy 1/2 kg flour", None, "buy 1/2 kg flour"),
        ("dentist on 13/45", None, "dentist on 13/45"),
    ],
)
def test_english_numeric_dates(text: str, expected: datetime | None, rest: str) -> None:
    """'on 12/1' is a date; '1/2 kg' stays a fraction (v1.30.16)."""
    zone = ZoneInfo("Europe/Berlin")
    due, left = en.parse_due(text, datetime(2026, 11, 20, 9, 0, tzinfo=zone))

    assert due == (expected.replace(tzinfo=zone) if expected else None)
    assert left == rest

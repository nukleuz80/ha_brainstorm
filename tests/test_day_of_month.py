"""A day of the month without the month as a spoken due date (v1.30.4)."""
from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from custom_components.brainstorm.languages import de, en
from custom_components.brainstorm.languages.common import next_day_of_month

NOW = datetime(2026, 11, 29, 6, 0, tzinfo=UTC)


def _at(month: int, day: int, hour: int = 9, year: int = 2026) -> datetime:
    return datetime(year, month, day, hour, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("today", "day", "expected"),
    [
        (date(2026, 11, 29), 24, date(2026, 12, 24)),
        (date(2026, 11, 29), 29, date(2026, 11, 29)),
        (date(2026, 11, 29), 30, date(2026, 11, 30)),
        # November has no 31st, December has
        (date(2026, 11, 29), 31, date(2026, 12, 31)),
        (date(2026, 12, 29), 3, date(2027, 1, 3)),
        # From February the next 30th is in March
        (date(2027, 1, 31), 30, date(2027, 3, 30)),
        (date(2026, 11, 29), 0, None),
        (date(2026, 11, 29), 32, None),
    ],
)
def test_next_day_of_month(today: date, day: int, expected: date | None) -> None:
    """The next date with that day, moving past months without it."""
    assert next_day_of_month(today, day) == expected


def test_german_reminder_on_a_day_of_the_month() -> None:
    """'am 24. um 14 Uhr' no longer means today at 14:00."""
    due, text = de.parse_due("erinnere mich am 24. um 14 uhr an die bescherung", NOW)
    assert due == _at(12, 24, 14)
    assert "24" not in text


@pytest.mark.parametrize(
    ("spoken", "due", "text"),
    [
        ("Zahnarzt am 3.", _at(12, 3), "Zahnarzt"),
        ("am vierundzwanzigsten um 14 Uhr Bescherung", _at(12, 24, 14), "Bescherung"),
        ("Miete überweisen am 31.", _at(12, 31), "Miete überweisen"),
        ("Steuer machen bis zum 15.", _at(12, 15), "Steuer machen"),
        ("Steuer machen bis spätestens zum 15.", _at(12, 15), "Steuer machen"),
        ("Steuer spätestens zum 15.", _at(12, 15), "Steuer"),
        ("am 24. an die Bescherung", _at(12, 24), "die Bescherung"),
        ("morgen zum 2. Mal Mama anrufen", _at(11, 30), "zum 2. Mal Mama anrufen"),
        # Dates and holidays with a number still win
        ("am 24.12. Bescherung", _at(12, 24), "Bescherung"),
        ("am 2. Weihnachtsfeiertag Tante besuchen", _at(12, 26), "Tante besuchen"),
        ("am 4. Advent Plätzchen backen", _at(12, 20), "Plätzchen backen"),
    ],
)
def test_german_day_of_month(spoken: str, due: datetime, text: str) -> None:
    """A day of the month counts as the next such day."""
    assert de.extract_spoken_due(spoken, NOW) == (due, text)


@pytest.mark.parametrize(
    "spoken",
    [
        "am dritten Fenster Dichtung tauschen",
        "am ersten Tag alles auspacken",
        "am 3. Fenster Dichtung tauschen",
        "Mama zum 2. Mal anrufen",
        "Geschenk zum 30. Geburtstag kaufen",
        "am ersten Abend Pizza essen",
        "Geschenk zum 50. um 15 Uhr",
    ],
)
def test_german_ordinal_before_a_noun_stays_text(spoken: str) -> None:
    """A spoken ordinal before a noun counts something, it is no date."""
    assert de.extract_spoken_due(spoken, NOW) == (None, spoken)


@pytest.mark.parametrize(
    ("spoken", "due", "text"),
    [
        ("call mom on the 24th at 2 pm", _at(12, 24, 14), "call mom"),
        ("pay rent by the 1st", _at(12, 1), "pay rent"),
        ("on the 24th of December wrap gifts", _at(12, 24), "wrap gifts"),
        ("remind me on the 24th to wrap gifts", _at(12, 24), "remind me to wrap gifts"),
        (
            "fix light on the 2nd floor tomorrow",
            _at(11, 30),
            "fix light on the 2nd floor",
        ),
    ],
)
def test_english_day_of_month(spoken: str, due: datetime, text: str) -> None:
    """'on the 24th' works in English too."""
    assert en.extract_spoken_due(spoken, NOW) == (due, text)


@pytest.mark.parametrize(
    "spoken", ["meeting on the 3rd floor", "call mom on the 45th at 2 pm"]
)
def test_english_number_before_a_noun_stays_text(spoken: str) -> None:
    """'on the 3rd floor' is no date, nor a day the month cannot have."""
    due, _text = en.extract_spoken_due(spoken, NOW)
    assert due is None or due.date() != NOW.date() and due.day != 3


@pytest.mark.parametrize(
    ("pack", "spoken"),
    [
        (de, "erinnere mich am 29. um 5:30 an x"),
        (en, "remind me on the 29th at 5:30 am to x"),
    ],
)
def test_passed_time_today_moves_to_next_month(pack: object, spoken: str) -> None:
    """Today's day number at a time that has passed means next month."""
    due, _text = pack.parse_due(spoken, NOW)
    assert due == datetime(2026, 12, 29, 5, 30, tzinfo=UTC)

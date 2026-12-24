"""Rough German dates and recurring phrases (2.0 beta)."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from custom_components.brainstorm.languages import de, en

# A Wednesday
NOW = datetime(2026, 12, 23, 10, 0, tzinfo=ZoneInfo("Europe/Berlin"))


def _at(year: int, month: int, day: int, hour: int = 9) -> datetime:
    return datetime(year, month, day, hour, 0, tzinfo=NOW.tzinfo)


@pytest.mark.parametrize(
    ("spoken", "due", "text"),
    [
        ("Bericht Ende des Monats", _at(2026, 12, 31), "Bericht"),
        ("Bericht bis Ende des Monats", _at(2026, 12, 31), "Bericht"),
        ("Bericht Ende nächsten Monats", _at(2027, 1, 31), "Bericht"),
        ("Bericht Anfang nächsten Monats", _at(2027, 1, 1), "Bericht"),
        ("Bericht Mitte des Monats", _at(2027, 1, 15), "Bericht"),
        ("Rechnung nächsten Monat", _at(2027, 1, 23), "Rechnung"),
        ("Treffen Mitte nächster Woche", _at(2026, 12, 30), "Treffen"),
        ("Bericht Ende der Woche", _at(2026, 12, 25), "Bericht"),
        ("Urlaub nächstes Jahr", _at(2027, 12, 23), "Urlaub"),
        ("Steuer Ende nächsten Jahres", _at(2027, 12, 31), "Steuer"),
        ("Termin Ende des Monats um 15 Uhr", _at(2026, 12, 31, 15), "Termin"),
        # 'morgen Nacht' is the night after tomorrow, 'heute Nacht' the coming one
        ("Wecker heute Nacht um drei", _at(2026, 12, 24, 3), "Wecker"),
        ("Wecker morgen Nacht um drei", _at(2026, 12, 25, 3), "Wecker"),
    ],
)
def test_rough_dates(spoken: str, due: datetime, text: str) -> None:
    """Rough dates become a day and leave the note as it was."""
    assert de.extract_spoken_due(spoken, NOW) == (due, text)


def test_month_end_in_a_short_month() -> None:
    """'nächsten Monat' on the 31st lands on the last day of a shorter month."""
    now = datetime(2027, 1, 31, 10, 0, tzinfo=NOW.tzinfo)

    due, text = de.extract_spoken_due("Rechnung nächsten Monat", now)

    assert due == datetime(2027, 2, 28, 9, 0, tzinfo=NOW.tzinfo)
    assert text == "Rechnung"


@pytest.mark.parametrize(
    "spoken",
    [
        "jeden Montag Sport",
        "jeden Montagabend Sport",
        "jeden Montag um 18 Uhr Sport",
        "Sport jeden Montagabend",
        "jeden Abend um 8 Tabletten",
        "jeden Tag um 8 Medikamente",
        "alle zwei Wochen Montag Müll raus",
        "freitags um 17 Uhr Wochenbericht",
        "werktags um 7 Uhr aufstehen",
        "täglich Tabletten",
    ],
)
def test_recurring_phrase_is_no_one_time_date(spoken: str) -> None:
    """A recurring phrase gives no date and keeps the sentence whole."""
    assert de.parse_due(spoken, NOW) == (None, spoken)


def test_recurring_phrase_in_english() -> None:
    """The same goes for 'every Monday'."""
    assert en.parse_due("every Monday gym", NOW) == (None, "every Monday gym")

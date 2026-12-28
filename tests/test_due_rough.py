"""Rough dates are read: months and years ahead, 'Mitte Januar', nights (2.0)."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from custom_components.brainstorm.languages import de

TZ = ZoneInfo("Europe/Berlin")
MONDAY = datetime(2026, 12, 28, 10, 0, tzinfo=TZ)
NIGHT = datetime(2026, 12, 29, 1, 0, tzinfo=TZ)


def _read(text: str, now: datetime) -> tuple[str | None, str]:
    due, rest = de.parse_due(text, now)
    return (due.strftime("%Y-%m-%d %H:%M") if due else None), rest


@pytest.mark.parametrize(
    ("text", "due", "rest"),
    [
        ("in einem Monat Vertrag prüfen", "2027-01-28 09:00", "Vertrag prüfen"),
        ("in 2 Monaten Arzt", "2027-02-28 09:00", "Arzt"),
        ("in einem Jahr Rückblick", "2027-12-28 09:00", "Rückblick"),
        ("in 3 Jahren Rente", "2029-12-28 09:00", "Rente"),
        ("Wecker in einem Monat um 8 Uhr", "2027-01-28 08:00", "Wecker"),
        ("übernächsten Monat Urlaub", "2027-02-28 09:00", "Urlaub"),
        ("übernächstes Jahr Umzug", "2028-12-28 09:00", "Umzug"),
        ("Ende des nächsten Monats Zahlen", "2027-01-31 09:00", "Zahlen"),
        ("Anfang des nächsten Jahres Plan", "2027-01-01 09:00", "Plan"),
        ("Anfang des Jahres Plan", "2027-01-01 09:00", "Plan"),
        ("Mitte des Jahres Review", "2027-07-01 09:00", "Review"),
        ("Mitte Januar Messe", "2027-01-15 09:00", "Messe"),
        ("Ende Februar Abgabe", "2027-02-28 09:00", "Abgabe"),
        ("Anfang Dezember Markt", "2027-12-01 09:00", "Markt"),
        ("diese Nacht um drei Wecker", "2026-12-29 03:00", "Wecker"),
        ("morgen Nacht um drei Wecker", "2026-12-30 03:00", "Wecker"),
        ("Ende des Monats Steuer", "2026-12-31 09:00", "Steuer"),
        ("nächsten Monat Urlaub", "2027-01-28 09:00", "Urlaub"),
    ],
)
def test_rough_dates(text: str, due: str, rest: str) -> None:
    assert _read(text, MONDAY) == (due, rest)


@pytest.mark.parametrize(
    ("now", "text", "due"),
    [
        (datetime(2027, 1, 31, 10, 0, tzinfo=TZ), "in einem Monat Vertrag", "2027-02-28 09:00"),
        (datetime(2028, 2, 29, 10, 0, tzinfo=TZ), "in einem Jahr Rückblick", "2029-02-28 09:00"),
        (datetime(2027, 1, 31, 10, 0, tzinfo=TZ), "übernächsten Monat Urlaub", "2027-03-31 09:00"),
        (datetime(2026, 11, 30, 10, 0, tzinfo=TZ), "übernächsten Monat Urlaub", "2027-01-30 09:00"),
    ],
)
def test_months_ahead_stop_at_the_end_of_a_short_month(now: datetime, text: str, due: str) -> None:
    assert _read(text, now)[0] == due


@pytest.mark.parametrize(
    ("text", "due"),
    [
        ("heute Nacht um drei Wecker", "2026-12-29 03:00"),
        ("diese Nacht um drei Wecker", "2026-12-29 03:00"),
        ("morgen Nacht um drei Wecker", "2026-12-30 03:00"),
    ],
)
def test_nights_said_after_midnight_stay_in_step(text: str, due: str) -> None:
    """The night of today and the night of tomorrow are one day apart at any hour."""
    assert _read(text, NIGHT) == (due, "Wecker")


def test_text_with_months_stays_a_note() -> None:
    """Words that only look like a date are no date."""
    assert _read("Milch kaufen", MONDAY) == (None, "Milch kaufen")
    assert _read("Jahresbericht schreiben", MONDAY) == (None, "Jahresbericht schreiben")

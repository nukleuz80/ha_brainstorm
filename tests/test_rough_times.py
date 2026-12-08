"""Rough times like 'gegen acht' or 'kurz vor acht' (v1.30.26)."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from custom_components.brainstorm.languages import de, en

TZ = ZoneInfo("Europe/Berlin")
# Tuesday, 06:00
NOW = datetime(2026, 12, 8, 6, 0, tzinfo=TZ)


def at(day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, day, hour, minute, tzinfo=TZ)


@pytest.mark.parametrize(
    ("text", "due", "rest"),
    [
        ("gegen acht an den Müll", at(8, 8), "den Müll"),
        ("so gegen 8 Uhr Müll", at(8, 8), "Müll"),
        ("morgen gegen acht Mama anrufen", at(9, 8), "Mama anrufen"),
        ("gegen halb neun an den Bus", at(8, 8, 30), "den Bus"),
        ("gegen drei an die Wäsche", at(8, 15), "die Wäsche"),
        ("kurz vor acht an den Müll", at(8, 7, 55), "den Müll"),
        ("kurz nach acht Uhr Müll", at(8, 8, 5), "Müll"),
        ("morgen um kurz vor halb neun Bus", at(9, 8, 25), "Bus"),
        ("kurz vor 20 Uhr Tagesschau", at(8, 19, 55), "Tagesschau"),
        ("kurz nach 20 Uhr Anruf", at(8, 20, 5), "Anruf"),
        ("kurz vor eins Mittagessen", at(8, 12, 55), "Mittagessen"),
    ],
)
def test_german(text: str, due: datetime, rest: str) -> None:
    assert de.parse_due(text, NOW) == (due, rest)


@pytest.mark.parametrize(
    "text",
    [
        "Mittel gegen drei Arten Läuse kaufen",
        "Spiel gegen 8 Mannschaften planen",
        "kurz vor 2 Wochen Urlaub packen",
        "etwas gegen die Mäuse tun",
    ],
)
def test_german_stays_text(text: str) -> None:
    assert de.parse_due(text, NOW) == (None, text)


def test_german_appointment_with_rough_time() -> None:
    due, rest = de.extract_spoken_due("Termin Zahnarzt gegen acht Uhr", NOW)
    assert due == at(8, 8)
    assert "gegen" not in rest


@pytest.mark.parametrize(
    ("text", "due", "rest"),
    [
        ("around eight to feed the cat", at(8, 8), "feed the cat"),
        ("tomorrow around 8 call mum", at(9, 8), "call mum"),
        ("just before 8 pm lock the door", at(8, 19, 55), "lock the door"),
        ("shortly after eight check the oven", at(8, 8, 5), "check the oven"),
        ("shortly before 12 pm lunch", at(8, 11, 55), "lunch"),
    ],
)
def test_english(text: str, due: datetime, rest: str) -> None:
    assert en.parse_due(text, NOW) == (due, rest)


@pytest.mark.parametrize(
    "text", ["walk around 3 blocks", "just after 2 weeks of rain clean the gutter"]
)
def test_english_stays_text(text: str) -> None:
    assert en.parse_due(text, NOW) == (None, text)

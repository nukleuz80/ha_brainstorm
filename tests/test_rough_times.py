"""Rough times like 'gegen acht' or 'kurz vor acht' (v1.30.26)."""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock
from zoneinfo import ZoneInfo

import pytest
from homeassistant.core import HomeAssistant

from custom_components.brainstorm.languages import de, en
from custom_components.brainstorm.store import BrainstormStore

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
        (
            "Morgen nicht gegen acht, sondern um zehn den Zahnarzt anrufen",
            at(9, 10),
            "den Zahnarzt anrufen",
        ),
        ("Morgen kurz vor 06 Uhr den Wecker stellen", at(9, 5, 55), "den Wecker stellen"),
        ("Morgen kurz nach 8 Uhr 30 den Bus nehmen", at(9, 8, 35), "den Bus nehmen"),
        ("Morgen kurz nach 8:30 Uhr den Bus nehmen", at(9, 8, 35), "den Bus nehmen"),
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
        "Kurz nach einer Impfung die Einstichstelle kühlen",
        "jeden Tag gegen acht an die Medikamente",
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
        ("Am 18. um kurz vor acht den Zahnarzt anrufen", at(18, 7, 55), "den Zahnarzt anrufen"),
        ("Am achtzehnten kurz vor acht den Zahnarzt anrufen", at(18, 7, 55), "den Zahnarzt anrufen"),
        ("Morgen gegen drei Mannschaften spielen", at(9, 9), "gegen drei Mannschaften spielen"),
        ("Termin Zahnarzt kurz vor acht Uhr", at(8, 7, 55), "Zahnarzt"),
    ],
)
def test_german_spoken_due(text: str, due: datetime, rest: str) -> None:
    assert de.extract_spoken_due(text, NOW) == (due, rest)


@pytest.mark.parametrize(
    ("text", "due", "rest"),
    [
        ("around eight to feed the cat", at(8, 8), "feed the cat"),
        ("tomorrow around 8 call mum", at(9, 8), "call mum"),
        ("just before 8 pm lock the door", at(8, 19, 55), "lock the door"),
        ("shortly after eight check the oven", at(8, 8, 5), "check the oven"),
        ("shortly before 12 pm lunch", at(8, 11, 55), "lunch"),
        ("tomorrow just after eight thirty pm call Mom", at(9, 20, 35), "call Mom"),
    ],
)
def test_english(text: str, due: datetime, rest: str) -> None:
    assert en.parse_due(text, NOW) == (due, rest)


@pytest.mark.parametrize(
    "text",
    [
        "walk around 3 blocks",
        "just after 2 weeks of rain clean the gutter",
        "check the results shortly after one of the tests finishes",
        "walk around 3 to 5 blocks",
        "water the plants every day around eight",
        "every Friday shortly before eight water the plants",
    ],
)
def test_english_stays_text(text: str) -> None:
    assert en.parse_due(text, NOW) == (None, text)


@pytest.mark.parametrize(
    ("text", "due", "rest"),
    [
        ("this weekend shortly before seven feed the cat", at(12, 6, 55), "feed the cat"),
        ("on the 15th shortly before eight call the doctor", at(15, 7, 55), "call the doctor"),
        ("tomorrow around eight people are coming", at(9, 9), "around eight people are coming"),
    ],
)
def test_english_spoken_due(text: str, due: datetime, rest: str) -> None:
    assert en.extract_spoken_due(text, NOW) == (due, rest)


@pytest.mark.parametrize(
    ("text", "due", "rest"),
    [
        ("Termin beim Zahnarzt gegen acht erst ab März", None, "Termin beim Zahnarzt gegen acht"),
        (
            "Termin beim Zahnarzt am 2. März gegen acht Uhr erst ab März",
            "2027-03-02T08:00:00+01:00",
            "Beim Zahnarzt",
        ),
    ],
)
def test_snoozed_note_has_no_due_before_its_return(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    text: str,
    due: str | None,
    rest: str,
) -> None:
    async def check() -> None:
        hass = HomeAssistant(str(tmp_path))
        hass.config.language = "de"
        store = BrainstormStore(hass)
        monkeypatch.setattr("custom_components.brainstorm.store.dt_util.now", lambda: NOW)
        monkeypatch.setattr(store, "async_save", AsyncMock())

        preview = store.preview_idea(text, mode="voice")
        idea = await store.async_add_idea(text, source="alexa_skill")
        for result in (preview, idea):
            assert result["snoozed_until"] == "2027-03-01"
            assert result["due"] == due
            assert result["text"] == rest

    asyncio.run(check())


def test_time_only_offset_crossing_midnight() -> None:
    now = at(8, 23, 56)
    assert de.parse_due("kurz vor 00 Uhr den Server herunterfahren", now) == (
        at(9, 23, 55),
        "den Server herunterfahren",
    )
    assert en.parse_due("just before 12 am check the oven", now) == (
        at(9, 23, 55),
        "check the oven",
    )


@pytest.mark.parametrize(
    ("module", "text", "due", "rest"),
    [
        (de, "kurz vor acht Tabletten nehmen", at(8, 7, 55), "Tabletten nehmen"),
        (de, "Zahnarzt kurz vor acht anrufen", at(8, 7, 55), "Zahnarzt anrufen"),
        (en, "just after seven fetch bread", at(8, 7, 5), "fetch bread"),
    ],
)
def test_shortly_before_any_task(module, text: str, due: datetime, rest: str) -> None:
    assert module.parse_due(text, NOW) == (due, rest)

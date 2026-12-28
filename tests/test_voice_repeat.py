"""Spoken repetition: 'jeden Montag Müll raus' comes back every week."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from custom_components.brainstorm.languages import get_pack

NOW = datetime(2026, 12, 23, 10, 0, tzinfo=ZoneInfo("Europe/Berlin"))


def _local(*args: int) -> datetime:
    return datetime(*args, tzinfo=ZoneInfo("Europe/Berlin"))


@pytest.mark.parametrize(
    ("language", "spoken", "rule", "due", "rest"),
    [
        ("de", "jeden Montag Müll raus", "weekly", _local(2026, 12, 28, 9), "Müll raus"),
        ("de", "freitags um 17 Uhr Sport", "weekly", _local(2026, 12, 25, 17), "Sport"),
        ("de", "täglich Tabletten nehmen", "daily", _local(2026, 12, 24, 9), "Tabletten nehmen"),
        ("de", "jeden Abend Tabletten", "daily", _local(2026, 12, 23, 19), "Tabletten"),
        ("de", "werktags um 7 Uhr Wecker", "weekdays", _local(2026, 12, 24, 7), "Wecker"),
        ("de", "alle 2 Wochen Rasen mähen", "biweekly", _local(2026, 12, 24, 9), "Rasen mähen"),
        ("de", "jeden Montagabend Training", "weekly", _local(2026, 12, 28, 19), "Training"),
        ("de", "monatlich Miete zahlen", "monthly", _local(2026, 12, 24, 9), "Miete zahlen"),
        ("de", "jährlich Versicherung prüfen", "yearly", _local(2026, 12, 24, 9), "Versicherung prüfen"),
        ("en", "every Monday gym", "weekly", _local(2026, 12, 28, 9), "gym"),
        ("en", "daily take pills", "daily", _local(2026, 12, 24, 9), "take pills"),
        ("en", "every other week mow lawn", "biweekly", _local(2026, 12, 24, 9), "mow lawn"),
        ("en", "every evening pills", "daily", _local(2026, 12, 23, 19), "pills"),
    ],
)
def test_repetition_is_found(language, spoken, rule, due, rest):
    assert get_pack(language).extract_repeat(spoken, NOW) == (rule, due, rest)


@pytest.mark.parametrize(
    ("language", "spoken"),
    [
        ("de", "Milch kaufen"),
        ("de", "jeden Montag"),
        ("de", "jeden Montag!"),
        ("en", "every Monday!"),
        ("de", "am Freitag Sport"),
        ("en", "buy milk"),
        ("en", "every Monday"),
    ],
)
def test_no_repetition_leaves_the_sentence(language, spoken):
    assert get_pack(language).extract_repeat(spoken, NOW) == (None, None, spoken)


async def test_spoken_note_is_stored_as_repeating(hass, setup_entry) -> None:
    """'jeden Montag Müll raus' becomes a weekly entry with the first Monday."""
    entry = await setup_entry()
    store = entry.runtime_data

    idea = await store.async_add_idea(
        "jeden Montag Müll raus", source="alexa_skill", language="de"
    )

    assert idea["text"] == "Müll raus"
    assert idea["repeat"] == "weekly"
    assert idea["due"]
    assert datetime.fromisoformat(idea["due"]).weekday() == 0


async def test_typed_text_is_not_read_for_repetition(hass, setup_entry) -> None:
    """Typing keeps the text as it is."""
    entry = await setup_entry()
    idea = await entry.runtime_data.async_add_idea(
        "jeden Montag Müll raus", source="dashboard", language="de"
    )

    assert idea["text"] == "Jeden Montag Müll raus"
    assert "repeat" not in idea


async def test_reminder_request_carries_the_repetition(hass, setup_entry) -> None:
    """'erinnere mich jeden Freitag an ...' hands the rule on."""
    from custom_components.brainstorm.reminders import build_reminder_request

    entry = await setup_entry()
    request = build_reminder_request(
        hass, entry.runtime_data.options, "jeden Freitag um 8 Uhr Müll raus", NOW, "de"
    )

    assert request.repeat == "weekly"
    assert request.due == _local(2026, 12, 25, 8)
    assert request.text == "Müll raus"


def test_skill_speaks_the_repetition() -> None:
    """The answer of the skill says that the entry comes back."""
    from custom_components.brainstorm.alexa_skill import AlexaSkill

    for language, rule, words in (
        ("de", "weekly", "jede Woche"),
        ("de", "weekdays", "werktags"),
        ("en", "daily", "every day"),
    ):
        said = AlexaSkill._repeat_words(rule, get_pack(language))
        assert words in said
    assert AlexaSkill._repeat_words(None, get_pack("de")) == ""


@pytest.mark.parametrize(
    ("language", "spoken", "rest"),
    [
        ("de", "werktags um 7 Uhr Wecker", "Wecker"),
        ("en", "every weekday at 7 am alarm", "alarm"),
    ],
)
def test_first_weekday_skips_weekend(language: str, spoken: str, rest: str) -> None:
    friday = _local(2026, 12, 25, 10)
    assert get_pack(language).extract_repeat(spoken, friday) == (
        "weekdays", _local(2026, 12, 28, 7), rest
    )


@pytest.mark.parametrize(
    ("language", "spoken", "rule", "due", "rest"),
    [
        ("de", "jede Nacht Müll", "daily", _local(2026, 12, 23, 22), "Müll"),
        ("de", "jeden Abend um acht lesen", "daily", _local(2026, 12, 23, 20), "lesen"),
        ("de", "jeden Morgen um fünf Sport", "daily", _local(2026, 12, 24, 5), "Sport"),
        ("en", "every morning at five run", "daily", _local(2026, 12, 24, 5), "run"),
        ("en", "every evening at 7 am run", "daily", _local(2026, 12, 24, 7), "run"),
        (
            "en", "every Monday evening at seven read", "weekly",
            _local(2026, 12, 28, 19), "read",
        ),
        (
            "en", "every morning at half past eight read", "daily",
            _local(2026, 12, 24, 8, 30), "read",
        ),
        (
            "en", "every night at midnight sleep", "daily",
            _local(2026, 12, 24, 0), "sleep",
        ),
    ],
)
def test_repeat_day_part(
    language: str, spoken: str, rule: str, due: datetime, rest: str
) -> None:
    assert get_pack(language).extract_repeat(spoken, NOW) == (rule, due, rest)


def test_snooze_before_repeat(hass) -> None:
    from custom_components.brainstorm.reminders import build_reminder_request

    request = build_reminder_request(hass, {}, "ab März täglich Sport", NOW, "de")
    assert request.due == _local(2027, 3, 1, 9)
    assert request.snoozed == "2027-03-01"
    assert request.text == "Sport"

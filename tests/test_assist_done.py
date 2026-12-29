"""Tick off entries by voice with Assist (v2.0.0-beta.6)."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
import yaml
from hassil import Intents, recognize_best
from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers import intent
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_capture_events

from custom_components.brainstorm import assist
from custom_components.brainstorm.const import EVENT_IDEA_COMPLETED

from .conftest import SetupEntry

EXAMPLES = Path(__file__).parent.parent / "examples" / "custom_sentences"


def _intents(language: str) -> Intents:
    """Return the example sentences of a language."""
    with (EXAMPLES / language / "brainstorm.yaml").open(encoding="utf-8") as file:
        return Intents.from_dict(yaml.safe_load(file))


@pytest.mark.parametrize(
    ("language", "sentence", "intent_name", "slots"),
    [
        (
            "de",
            "zahnarzt anrufen erledigt",
            "BrainstormDone",
            {"text": "zahnarzt anrufen"},
        ),
        (
            "de",
            "liste alltag zahnarzt erledigt",
            "BrainstormDone",
            {"text": "liste alltag zahnarzt"},
        ),
        ("de", "brainstorm zahnarzt erledigt", "BrainstormDone", {"text": "zahnarzt"}),
        ("de", "erledige den müll", "BrainstormDone", {"text": "den müll"}),
        ("de", "rückgängig", "BrainstormUndo", {}),
        ("de", "was steht heute an", "BrainstormDailyOverview", {}),
        ("de", "was liegt heute an", "BrainstormDailyOverview", {}),
        ("de", "tagesübersicht", "BrainstormDailyOverview", {}),
        ("en", "what's on today", "BrainstormDailyOverview", {}),
        ("en", "what is on today", "BrainstormDailyOverview", {}),
        ("de", "erledigt", "BrainstormDone", {}),
        ("de", "brainstorm erledigt", "BrainstormDone", {}),
        ("en", "done", "BrainstormDone", {}),
        ("de", "ja", "BrainstormAnswer", {"answer": "yes"}),
        ("de", "die zweite", "BrainstormAnswer", {"answer": "zweite"}),
        ("de", "liste alltag", "BrainstormAnswer", {"brainstorm_list": "alltag"}),
        ("de", "liste einkauf", "BrainstormAnswer", {"brainstorm_list": "einkauf"}),
        ("de", "alltag", "BrainstormAnswer", {"brainstorm_category": "Alltag"}),
        (
            "de",
            "liste einkauf milch erledigt",
            "BrainstormDone",
            {"text": "liste einkauf milch"},
        ),
        (
            "en",
            "the list shopping",
            "BrainstormAnswer",
            {"brainstorm_list": "shopping"},
        ),
        ("de", "notiere zahnarzt", "BrainstormAddIdea", {"text": "zahnarzt"}),
        ("de", "milch gekauft", "BrainstormDone", {"text": "milch"}),
        (
            "de",
            "ich habe den zahnarzt angerufen",
            "BrainstormDone",
            {"text": "den zahnarzt"},
        ),
        ("en", "i bought milk", "BrainstormDone", {"text": "milk"}),
        ("en", "mark dentist as done", "BrainstormDone", {"text": "dentist"}),
        ("en", "brainstorm dentist done", "BrainstormDone", {"text": "dentist"}),
        ("en", "the second one", "BrainstormAnswer", {"answer": "second"}),
        ("en", "undo", "BrainstormUndo", {}),
        ("de", "auto gewaschen", "BrainstormDone", {"text": "auto"}),
        ("de", "müll rausgebracht", "BrainstormDone", {"text": "müll"}),
        ("de", "fertig mit der wäsche", "BrainstormDone", {"text": "der wäsche"}),
        ("en", "called the dentist", "BrainstormDone", {"text": "the dentist"}),
        ("en", "i cleaned the bathroom", "BrainstormDone", {"text": "the bathroom"}),
        ("en", "took out the trash", "BrainstormDone", {"text": "the trash"}),
    ],
)
def test_example_sentences(
    language: str, sentence: str, intent_name: str, slots: dict[str, str]
) -> None:
    """The example sentences reach the right intent with the right slots."""
    result = recognize_best(sentence, _intents(language))

    assert result is not None
    assert result.intent.name == intent_name
    assert {name: entity.value for name, entity in result.entities.items()} == slots


async def _say(
    hass: HomeAssistant,
    intent_type: str,
    language: str = "de",
    device_id: str = "satellite-kueche",
    **slots: str,
) -> str:
    """Handle an intent like Assist does and return the spoken answer."""
    response = await intent.async_handle(
        hass,
        "conversation",
        intent_type,
        {name: {"value": value} for name, value in slots.items()},
        context=Context(),
        language=language,
        device_id=device_id,
    )
    speech: dict[str, Any] = response.speech["plain"]
    return str(speech["speech"])


async def test_done_and_undo(hass: HomeAssistant, setup_entry: SetupEntry) -> None:
    """A clear match is ticked off at once and comes back with undo."""
    entry = await setup_entry()
    store = entry.runtime_data
    idea = await store.async_add_idea("Zahnarzt anrufen", category="Alltag")

    answer = await _say(hass, assist.INTENT_DONE, text="zahnarzt")
    assert "Zahnarzt anrufen" in answer
    assert store.get_idea(idea["id"])["status"] == "completed"

    await _say(hass, assist.INTENT_UNDO)
    assert store.get_idea(idea["id"])["status"] == "active"


async def test_question_keeps_listening_and_takes_the_answer(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Two lists with the same word: Assist asks with a question mark."""
    entry = await setup_entry()
    store = entry.runtime_data
    await store.async_add_category("Arbeit")
    home = await store.async_add_idea("Licht im Flur reparieren", category="Alltag")
    work = await store.async_add_idea("Licht im Büro reparieren", category="Arbeit")

    question = await _say(hass, assist.INTENT_DONE, text="licht")
    assert question.rstrip().endswith("?")

    await _say(hass, assist.INTENT_ANSWER, brainstorm_category="Arbeit")
    assert store.get_idea(work["id"])["status"] == "completed"
    assert store.get_idea(home["id"])["status"] == "active"


async def test_answer_without_question(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """A lone 'ja' changes nothing."""
    entry = await setup_entry()
    idea = await entry.runtime_data.async_add_idea(
        "Zahnarzt anrufen", category="Alltag"
    )

    assert await _say(hass, assist.INTENT_ANSWER, answer="yes") == "Okay."
    assert entry.runtime_data.get_idea(idea["id"])["status"] == "active"


async def test_english(hass: HomeAssistant, setup_entry: SetupEntry) -> None:
    """The answers follow the language of Assist."""
    entry = await setup_entry()
    idea = await entry.runtime_data.async_add_idea(
        "Call the dentist", category="Alltag"
    )

    answer = await _say(hass, assist.INTENT_DONE, language="en", text="dentist")
    assert "Call the dentist" in answer
    assert entry.runtime_data.get_idea(idea["id"])["status"] == "completed"


async def test_intents_go_away_on_unload(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Unloading Brainstorm removes its intents."""
    entry = await setup_entry()
    assert assist.INTENT_DONE in {h.intent_type for h in intent.async_get(hass)}

    await hass.config_entries.async_unload(entry.entry_id)

    assert assist.INTENT_DONE not in {h.intent_type for h in intent.async_get(hass)}


async def test_list_name_without_question_reads_the_list(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """'Liste Alltag' on its own reads the list, as on an Echo."""
    entry = await setup_entry()
    await entry.runtime_data.async_add_idea("Zahnarzt anrufen", category="Alltag")

    answer = await _say(hass, assist.INTENT_ANSWER, brainstorm_category="Alltag")

    assert "Zahnarzt anrufen" in answer


async def test_any_list_name_after_liste_reads_that_list(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """'Liste Einkauf' works for a list the sentence file does not know."""
    entry = await setup_entry()
    await entry.runtime_data.async_add_category("Einkauf")
    await entry.runtime_data.async_add_idea("Milch", category="Einkauf")

    answer = await _say(hass, assist.INTENT_ANSWER, brainstorm_list="einkauf")

    assert "Milch" in answer


async def test_ticking_off_by_voice_names_the_person(
    hass: HomeAssistant, setup_entry: SetupEntry, hass_admin_user: Any
) -> None:
    """The completed event carries who spoke, so the logbook can show it."""
    entry = await setup_entry()
    await entry.runtime_data.async_add_idea("Zahnarzt anrufen", category="Alltag")
    events = async_capture_events(hass, EVENT_IDEA_COMPLETED)

    await intent.async_handle(
        hass,
        "test",
        assist.INTENT_DONE,
        {"text": {"value": "zahnarzt anrufen"}},
        language="de",
        context=Context(user_id=hass_admin_user.id),
    )
    await hass.async_block_till_done()

    assert len(events) == 1
    assert events[0].context.user_id == hass_admin_user.id


async def test_done_alone_ticks_off_the_last_reminder(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """'Erledigt' on its own ticks off what was last reminded of, as with Alexa."""
    entry = await setup_entry()
    store = entry.runtime_data
    idea = await store.async_add_idea("Müll rausbringen", category="Alltag")
    with patch.object(store, "last_reminded_idea", return_value=idea):
        answer = await _say(hass, assist.INTENT_DONE)

    assert "Müll rausbringen" in answer
    assert store.get_idea(idea["id"])["status"] == "completed"


async def test_done_alone_without_reminder_says_how(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Without a reminder, a lone 'erledigt' explains how to name the entry."""
    await setup_entry()

    answer = await _say(hass, assist.INTENT_DONE)

    assert "Milch erledigt" in answer


async def test_done_says_when_a_repeating_entry_comes_back(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Ticking off a weekly entry tells when it is due next."""
    entry = await setup_entry()
    store = entry.runtime_data
    due = dt_util.now() + timedelta(days=1)
    idea = await store.async_add_idea("Müll rausbringen", category="Alltag", due=due)
    await store.async_update_idea(idea["id"], repeat="weekly", update_repeat=True)

    answer = await _say(hass, assist.INTENT_DONE, text="müll rausbringen")

    assert answer.startswith("Erledigt: Müll rausbringen.")
    assert "Nächstes Mal" in answer


async def test_done_without_repeat_says_no_next_time(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """A one-off entry gets no 'next time'."""
    entry = await setup_entry()
    await entry.runtime_data.async_add_idea("Zahnarzt anrufen", category="Alltag")

    answer = await _say(hass, assist.INTENT_DONE, text="zahnarzt anrufen")

    assert "Nächstes Mal" not in answer


async def test_two_satellites_keep_their_own_questions(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """A 'ja' in the kitchen answers the kitchen, not the living room."""
    entry = await setup_entry()
    store = entry.runtime_data
    await store.async_add_category("Arbeit")
    home = await store.async_add_idea("Licht im Flur reparieren", category="Alltag")
    work = await store.async_add_idea("Licht im Büro reparieren", category="Arbeit")

    await _say(hass, assist.INTENT_DONE, text="licht")
    await _say(hass, assist.INTENT_DONE, device_id="satellite-wohnzimmer", text="licht")
    await _say(
        hass,
        assist.INTENT_ANSWER,
        device_id="satellite-wohnzimmer",
        brainstorm_category="Arbeit",
    )

    assert store.get_idea(work["id"])["status"] == "completed"
    assert store.get_idea(home["id"])["status"] == "active"
    # The kitchen still waits for its own answer
    await _say(hass, assist.INTENT_ANSWER, brainstorm_category="Alltag")
    assert store.get_idea(home["id"])["status"] == "completed"


async def test_daily_overview_uses_assist_identity(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Assist respects the logged-in user and the satellite's default owner."""
    entry = await setup_entry(options={"privacy_enabled": True, "privacy_owner": "a"})
    store = entry.runtime_data
    assert "Nothing on today" in await _say(hass, assist.INTENT_DAILY_OVERVIEW, "en")
    await store.async_add_idea("Anna", due=dt_util.now(), owner="a")
    await store.async_add_idea("Ben", due=dt_util.now(), owner="b")
    speech = await _say(hass, assist.INTENT_DAILY_OVERVIEW)
    assert "Anna" in speech and "Ben" not in speech
    response = await intent.async_handle(
        hass,
        "conversation",
        assist.INTENT_DAILY_OVERVIEW,
        {},
        context=Context(user_id="b"),
        language="en",
    )
    speech = response.speech["plain"]["speech"]
    assert "Ben" in speech and "Anna" not in speech and "Today at" in speech

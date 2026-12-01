"""Tests for ticking off entries by voice: matching, questions and undo."""

from __future__ import annotations

import json
import time
from datetime import timedelta
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.typing import ClientSessionGenerator

from custom_components.brainstorm import voice_dialog, voice_done
from custom_components.brainstorm.languages.de import PACK as GERMAN
from custom_components.brainstorm.languages.en import PACK as ENGLISH

from .conftest import SetupEntry

SKILL_ID = "amzn1.ask.skill.mine"
WORDS = voice_done.DoneWords.from_messages(GERMAN.messages)
CATEGORIES = ["Alltag", "Arbeit", "Haus & Garten", "Einkauf"]


def _ideas(*entries: tuple[str, str]) -> list[dict[str, Any]]:
    return [
        {"id": str(index), "text": text, "category": category, "status": "active"}
        for index, (text, category) in enumerate(entries)
    ]


IDEAS = _ideas(
    ("Zahnarzt anrufen", "Alltag"),
    ("Zahnarzt bezahlen", "Alltag"),
    ("Steuererklärung machen", "Alltag"),
    ("Garten gießen", "Haus & Garten"),
    ("Rasen mähen", "Haus & Garten"),
    ("Bericht schreiben", "Arbeit"),
    ("Bank anrufen", "Alltag"),
    ("Bank anrufen", "Arbeit"),
)


@pytest.mark.parametrize(
    ("spoken", "text", "category"),
    [
        ("alltag zahnarzt anrufen", "Zahnarzt anrufen", "Alltag"),
        ("liste alltag zahnarzt anrufen", "Zahnarzt anrufen", "Alltag"),
        ("zahnarzt anrufen in der liste alltag", "Zahnarzt anrufen", "Alltag"),
        # Misheard by Alexa
        ("zahnartz anrufen", "Zahnarzt anrufen", None),
        # Less said than the entry holds
        ("bericht", "Bericht schreiben", None),
        ("steuer", "Steuererklärung machen", None),
        # A list name inside the entry stays part of it
        ("garten gießen", "Garten gießen", "Haus & Garten"),
        ("rasen mehen in haus und garten", "Rasen mähen", "Haus & Garten"),
        ("arbeit bank anrufen", "Bank anrufen", "Arbeit"),
    ],
)
def test_clear_match_is_done_at_once(
    spoken: str, text: str, category: str | None
) -> None:
    """A match that stands out needs no question."""
    decision = voice_done.decide(IDEAS, spoken, CATEGORIES, WORDS)

    assert decision.kind == voice_done.KIND_DONE
    assert decision.matches[0].text == text
    assert decision.category == category


def test_two_alike_entries_in_one_list_are_offered() -> None:
    """'Zahnarzt' fits two entries of the same list: which one?"""
    decision = voice_done.decide(IDEAS, "zahnarzt", CATEGORIES, WORDS)

    assert decision.kind == voice_done.KIND_CHOOSE_ITEM
    assert [m.text for m in decision.matches] == [
        "Zahnarzt anrufen",
        "Zahnarzt bezahlen",
    ]


def test_without_a_list_the_list_is_asked_for() -> None:
    """The same entry in two lists makes the list the question."""
    decision = voice_done.decide(IDEAS, "bank anrufen", CATEGORIES, WORDS)

    assert decision.kind == voice_done.KIND_CHOOSE_LIST
    assert decision.lists == ["Alltag", "Arbeit"]


def test_entry_in_another_list_is_confirmed() -> None:
    """Named the wrong list, the entry from the other list is offered."""
    decision = voice_done.decide(IDEAS, "alltag rasen mähen", CATEGORIES, WORDS)

    assert decision.kind == voice_done.KIND_CONFIRM
    assert decision.other_list
    assert decision.matches[0].category == "Haus & Garten"


def test_vague_match_is_confirmed() -> None:
    """A single, vague match is asked about."""
    ideas = _ideas(("Zahnarzt anrufen", "Alltag"))

    decision = voice_done.decide(ideas, "zahnarzt termin", CATEGORIES, WORDS)

    assert decision.kind == voice_done.KIND_CONFIRM


def test_nothing_fits() -> None:
    """Nothing close is found, nothing is offered."""
    decision = voice_done.decide(IDEAS, "fenster putzen", CATEGORIES, WORDS)

    assert decision.kind == voice_done.KIND_NONE
    assert decision.spoken == "fenster putzen"


def test_done_entries_are_not_offered() -> None:
    """Only open entries count."""
    ideas = _ideas(("Milch", "Einkauf"))
    ideas[0]["status"] = "completed"

    assert (
        voice_done.decide(ideas, "milch", CATEGORIES, WORDS).kind
        == voice_done.KIND_NONE
    )


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        ("arbeit", "Arbeit"),
        ("in der arbeit", "Arbeit"),
        ("die zweite", "Arbeit"),
        ("alltag", "Alltag"),
    ],
)
def test_pick_list(answer: str, expected: str) -> None:
    """A list is chosen by name or by its place."""
    assert voice_done.pick_list(answer, ["Alltag", "Arbeit"], WORDS) == expected


def test_pick_item_and_answers() -> None:
    """An entry is chosen by its place or its words, yes and no are understood."""
    matches = [voice_done.Match(i, 1.0) for i in IDEAS[:2]]

    assert voice_done.pick_item("der erste", matches, WORDS) is matches[0]
    assert voice_done.pick_item("bezahlen", matches, WORDS) is matches[1]
    assert voice_done.pick_item("zahnarzt", matches, WORDS) is None
    assert voice_done.is_yes("ja genau", WORDS)
    assert not voice_done.is_yes("nein", WORDS)
    assert voice_done.is_no("nein danke", WORDS)


def test_english_words() -> None:
    """English works the same way."""
    words = voice_done.DoneWords.from_messages(ENGLISH.messages)
    ideas = _ideas(("Call the dentist", "Everyday"), ("Water the garden", "Home"))

    decision = voice_done.decide(
        ideas, "everyday call dentist", ["Everyday", "Home"], words
    )

    assert decision.kind == voice_done.KIND_DONE
    assert decision.matches[0].text == "Call the dentist"
    assert voice_done.pick_ordinal("the second one", words) == 1


# --- Through the Alexa skill -------------------------------------------------


async def _setup(hass: HomeAssistant, setup_entry: SetupEntry) -> Any:
    assert await async_setup_component(hass, "http", {})
    entry = await setup_entry(options={"voice_mode": "skill"})
    store = entry.runtime_data
    await store.async_set_categories([*store.categories, "Arbeit"])
    return entry


async def _say(client: Any, entry: Any, action: str, text: str = "") -> dict[str, Any]:
    skill = entry.runtime_data.alexa_skill
    response = await client.post(
        f"/api/webhook/{skill._webhook_id}",
        json={
            "application_id": SKILL_ID,
            "action": action,
            "text": text,
            "locale": "de-DE",
        },
    )
    assert response.status == 200
    return await response.json()


async def test_skill_ticks_off_and_undoes(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """A clear match is done at once, 'rückgängig' opens it again."""
    entry = await _setup(hass, setup_entry)
    store = entry.runtime_data
    idea = await store.async_add_idea("Zahnarzt anrufen", category="Alltag")
    client = await hass_client_no_auth()

    answer = await _say(client, entry, "done", "alltag zahnarzt anrufen")

    assert answer["speech"].startswith("Erledigt")
    assert store.get_idea(idea["id"])["status"] == "completed"

    answer = await _say(client, entry, "undo")

    assert "wieder offen" in answer["speech"]
    assert store.get_idea(idea["id"])["status"] == "active"
    assert "nichts" in (await _say(client, entry, "undo"))["speech"]


async def test_skill_asks_for_the_list(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """The same entry in two lists: the list is asked for and the answer counts."""
    entry = await _setup(hass, setup_entry)
    store = entry.runtime_data
    home = await store.async_add_idea("Bank anrufen", category="Alltag")
    work = await store.async_add_idea("Bank anrufen", category="Arbeit")
    client = await hass_client_no_auth()

    answer = await _say(client, entry, "done", "bank anrufen")

    assert answer["end_session"] is False
    assert "Welche Liste" in answer["speech"]

    answer = await _say(client, entry, "answer", "arbeit")

    assert answer["speech"].startswith("Erledigt")
    assert store.get_idea(work["id"])["status"] == "completed"
    assert store.get_idea(home["id"])["status"] == "active"


async def test_skill_confirms_and_takes_no(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """A vague match is asked about; no leaves it, yes ticks it off."""
    entry = await _setup(hass, setup_entry)
    store = entry.runtime_data
    idea = await store.async_add_idea("Zahnarzt anrufen", category="Alltag")
    client = await hass_client_no_auth()

    assert (await _say(client, entry, "done", "zahnarzt termin"))["speech"].startswith(
        "Meinst du"
    )
    assert "offen" in (await _say(client, entry, "no"))["speech"]
    assert store.get_idea(idea["id"])["status"] == "active"

    await _say(client, entry, "done", "zahnarzt termin")
    answer = await _say(client, entry, "yes")

    assert answer["speech"].startswith("Erledigt")
    assert store.get_idea(idea["id"])["status"] == "completed"


async def test_skill_asks_once_more_then_gives_up(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """An answer that fits nothing repeats the question once, then stops."""
    entry = await _setup(hass, setup_entry)
    store = entry.runtime_data
    await store.async_add_idea("Zahnarzt anrufen", category="Alltag")
    await store.async_add_idea("Zahnarzt bezahlen", category="Alltag")
    client = await hass_client_no_auth()

    await _say(client, entry, "done", "zahnarzt")
    again = await _say(client, entry, "yes")

    assert again["speech"].startswith("Das habe ich nicht verstanden")
    assert again["end_session"] is False
    assert "offen" in (await _say(client, entry, "yes"))["speech"]


async def test_question_expires(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """A late yes does not tick anything off."""
    entry = await _setup(hass, setup_entry)
    store = entry.runtime_data
    idea = await store.async_add_idea("Zahnarzt anrufen", category="Alltag")
    client = await hass_client_no_auth()
    await _say(client, entry, "done", "zahnarzt termin")

    later = time.monotonic() + voice_dialog.DONE_QUESTION_SECONDS + 1
    with patch.object(voice_dialog.time, "monotonic", return_value=later):
        answer = await _say(client, entry, "yes")

    assert answer["speech"] == "Okay."
    assert store.get_idea(idea["id"])["status"] == "active"


async def test_list_name_without_question_reads_the_list(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Only a list name, with no question open, reads that list."""
    entry = await _setup(hass, setup_entry)
    await entry.runtime_data.async_add_idea("Bericht schreiben", category="Arbeit")
    client = await hass_client_no_auth()

    answer = await _say(client, entry, "answer", "arbeit")

    assert "Bericht schreiben" in answer["speech"]


async def test_interaction_model_holds_the_lists(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """The answers Alexa listens for include the lists of the installation."""
    entry = await _setup(hass, setup_entry)
    skill = entry.runtime_data.alexa_skill

    model = json.loads(skill.get_interaction_model("de"))
    types = model["interactionModel"]["languageModel"]["types"]
    values = {v["name"]["value"] for t in types for v in t["values"]}

    assert {"Arbeit", "erste"} <= values
    assert all("&" not in value for value in values)
    # The pack itself stays untouched
    assert {
        v["name"]["value"]
        for v in GERMAN.skill_model["interactionModel"]["languageModel"]["types"][0][
            "values"
        ]
    } == {"erste", "zweite", "dritte"}


def test_said_more_is_not_said_less() -> None:
    """'Spielhaus' does not fit 'Haus', 'Zahnarzt' does fit 'Zahnarzttermin'."""
    ideas = _ideas(
        ("Spielhaus wasserdicht machen", "Garten"),
        ("Lichter am Haus wechseln", "Garten"),
    )

    decision = voice_done.decide(ideas, "spielhaus", CATEGORIES, WORDS)

    assert decision.kind == voice_done.KIND_DONE
    assert decision.matches[0].text == "Spielhaus wasserdicht machen"


def test_details_are_not_read_aloud() -> None:
    """Battery details in brackets and after the dot are left out when spoken."""
    assert (
        voice_done.spoken_text("Batterie wechseln: Bewässerung (5 %) · 2× AA")
        == "Batterie wechseln: Bewässerung"
    )


def test_spelled_letters_become_one_word() -> None:
    """Alexa writes 'TRV' as 't. r. v.' (found on the Echo, v2.0.0-beta.3)."""
    ideas = _ideas(
        ("TRV Joni anschrauben", "Aufgaben"), ("Lüften mit Taupunkt", "Aufgaben")
    )

    decision = voice_done.decide(ideas, "t. r. v.", CATEGORIES, WORDS)

    assert decision.kind == voice_done.KIND_DONE
    assert decision.matches[0].text == "TRV Joni anschrauben"
    assert voice_done.words_of("W. l. e. d. Matrix") == ["wled", "matrix"]


def test_misheard_abbreviation_is_asked_about() -> None:
    """'TAV' for 'TRV' is not ticked off, but offered."""
    ideas = _ideas(
        ("TRV Joni anschrauben", "Aufgaben"), ("Lüften mit Taupunkt", "Aufgaben")
    )

    decision = voice_done.decide(ideas, "tav", CATEGORIES, WORDS)

    assert decision.kind == voice_done.KIND_CONFIRM
    assert decision.matches[0].text == "TRV Joni anschrauben"


NATURAL = _ideas(
    ("Zahnarzttermin vereinbaren", "Alltag"),
    ("Zahnarzt anrufen", "Alltag"),
    ("Milch", "Einkauf"),
    ("2 Batterien AA kaufen", "Einkauf"),
    ("Rasen mähen", "Haus & Garten"),
    ("Hecke schneiden", "Haus & Garten"),
    ("Rechnung bezahlen", "Alltag"),
    ("Heizung reparieren", "Arbeit"),
)


@pytest.mark.parametrize(
    ("said", "entry"),
    [
        ("milch gekauft", "Milch"),
        ("den rasen gemäht", "Rasen mähen"),
        ("hecke geschnitten", "Hecke schneiden"),
        ("rechnung bezahlt", "Rechnung bezahlen"),
        ("heizung repariert", "Heizung reparieren"),
        ("zahnarzt angerufen", "Zahnarzt anrufen"),
        ("rasenmähen", "Rasen mähen"),
        ("zwei batterien", "2 Batterien AA kaufen"),
    ],
)
def test_natural_ways_of_saying_it(said: str, entry: str) -> None:
    """'Milch gekauft', 'Rasenmähen', 'zwei' for '2' (v2.0.0-beta.7)."""
    decision = voice_done.decide(NATURAL, said, CATEGORIES, WORDS)

    assert decision.kind == voice_done.KIND_DONE
    assert decision.matches[0].text == entry


def test_participle_alone_finds_nothing() -> None:
    """'gekauft' on its own names no entry."""
    decision = voice_done.decide(NATURAL, "gekauft", CATEGORIES, WORDS)

    assert decision.kind == voice_done.KIND_NONE


def test_zahnarzt_alone_still_asks() -> None:
    """Two entries with Zahnarzt: the question stays."""
    decision = voice_done.decide(NATURAL, "zahnarzt", CATEGORIES, WORDS)

    assert decision.kind == voice_done.KIND_CHOOSE_ITEM


def test_english_participles_and_numbers() -> None:
    """'milk bought', 'two batteries'."""
    words = voice_done.DoneWords.from_messages(ENGLISH.messages)
    ideas = _ideas(
        ("Milk", "Shopping"),
        ("Buy 2 AA batteries", "Shopping"),
        ("Mow the lawn", "Garden"),
    )

    for said, entry in (
        ("milk bought", "Milk"),
        ("two batteries", "Buy 2 AA batteries"),
        ("lawn mowed", "Mow the lawn"),
    ):
        decision = voice_done.decide(ideas, said, ["Shopping", "Garden"], words)
        assert decision.kind == voice_done.KIND_DONE, said
        assert decision.matches[0].text == entry


@pytest.mark.parametrize(
    ("pack", "sample"),
    [
        (GERMAN, "{text} gekauft"),
        (GERMAN, "ich habe {text} angerufen"),
        (ENGLISH, "i bought {text}"),
    ],
)
def test_skill_knows_natural_done_sentences(pack: Any, sample: str) -> None:
    """'Milch gekauft' reaches the done intent, not a new note (v2.0.0-beta.9)."""
    intents = pack.skill_model["interactionModel"]["languageModel"]["intents"]
    done = next(intent for intent in intents if intent["name"] == "DoneIntent")

    assert sample in done["samples"]


def test_participle_of_another_entry_does_not_hide_the_named_one() -> None:
    """'Toast angerufen' is the toast, though 'Zahnarzt anrufen' fits 'angerufen'."""
    ideas = _ideas(
        ("Toast", "Einkauf"),
        ("Zahnarzt anrufen", "Alltag"),
        ("Zahnarzttermin vereinbaren", "Alltag"),
    )

    toast = voice_done.decide(ideas, "toast angerufen", CATEGORIES, WORDS)
    dentist = voice_done.decide(ideas, "zahnarzt angerufen", CATEGORIES, WORDS)

    assert toast.kind == voice_done.KIND_DONE
    assert toast.matches[0].text == "Toast"
    assert dentist.kind == voice_done.KIND_DONE
    assert dentist.matches[0].text == "Zahnarzt anrufen"


def test_whole_wording_wins_over_a_longer_entry() -> None:
    """'Milch' is the entry 'Milch', not 'Hafermilch'; twins in two lists still ask."""
    ideas = _ideas(("Milch", "Einkauf"), ("Hafermilch", "Einkauf"))
    twins = _ideas(("Milch", "Einkauf"), ("Milch", "Alltag"))

    milk = voice_done.decide(ideas, "milch gekauft", CATEGORIES, WORDS)
    oat = voice_done.decide(ideas, "hafermilch", CATEGORIES, WORDS)
    either = voice_done.decide(twins, "milch", CATEGORIES, WORDS)

    assert milk.kind == voice_done.KIND_DONE
    assert milk.matches[0].text == "Milch"
    assert oat.matches[0].text == "Hafermilch"
    assert either.kind == voice_done.KIND_CHOOSE_LIST


@pytest.mark.parametrize(
    ("pack", "spoken", "entry"),
    [
        (GERMAN, "angerufen", "Zahnarzt anrufen"),
        (ENGLISH, "called", "Call the dentist"),
    ],
)
def test_a_done_form_alone_is_never_ticked_off_at_once(
    pack: Any, spoken: str, entry: str
) -> None:
    """'Angerufen' on its own asks first, even with a single fitting entry."""
    words = voice_done.DoneWords.from_messages(pack.messages)
    ideas = _ideas((entry, "Alltag"), ("Milch", "Einkauf"))

    decision = voice_done.decide(ideas, spoken, CATEGORIES, words)

    assert decision.kind != voice_done.KIND_DONE


def test_the_done_form_of_the_entry_verb_counts_in_full() -> None:
    """'Bathroom cleaned' is 'Clean the bathroom' without asking."""
    words = voice_done.DoneWords.from_messages(ENGLISH.messages)
    ideas = _ideas(("Clean the bathroom", "Home"), ("Milk", "Shopping"))

    decision = voice_done.decide(ideas, "bathroom cleaned", ["Home", "Shopping"], words)

    assert decision.kind == voice_done.KIND_DONE


@pytest.mark.parametrize(
    ("spoken", "entry"),
    [
        ("gericht anrufen", "Bank anrufen"),
        ("gesicht waschen", "Auto waschen"),
        ("bericht bezahlen", "Rechnung bezahlen"),
    ],
)
def test_a_noun_that_looks_like_a_done_form_is_no_wildcard(
    spoken: str, entry: str
) -> None:
    """'Gericht anrufen' only shares the verb with 'Bank anrufen': ask first."""
    words = voice_done.DoneWords.from_messages(GERMAN.messages)
    ideas = _ideas((entry, "Alltag"), ("Milch", "Einkauf"))

    decision = voice_done.decide(ideas, spoken, CATEGORIES, words)

    assert decision.kind == voice_done.KIND_CONFIRM


@pytest.mark.parametrize(
    ("pack", "spoken", "entry"),
    [
        (GERMAN, "bank angerufen", "Bank anrufen"),
        (GERMAN, "zahnarzt angerufen", "Zahnarzt Termin machen"),
        (ENGLISH, "light bulbs bought", "Buy 2 light bulbs"),
        (ENGLISH, "bought milk", "Milk"),
    ],
)
def test_naming_the_thing_with_a_done_form_ticks_off(
    pack: Any, spoken: str, entry: str
) -> None:
    """The guard against nouns leaves the usual sentences alone."""
    words = voice_done.DoneWords.from_messages(pack.messages)
    ideas = _ideas((entry, "Alltag"), ("Toast", "Einkauf"))

    decision = voice_done.decide(ideas, spoken, CATEGORIES, words)

    assert decision.kind == voice_done.KIND_DONE


def test_every_language_says_where_its_verb_stands() -> None:
    """German entries end with the verb, English ones start with it."""
    assert GERMAN.messages["done_verb_position"] == "last"
    assert ENGLISH.messages["done_verb_position"] == "first"


@pytest.mark.parametrize(
    ("spoken", "entry"),
    [("clean the shed", "Clean the bathroom"), ("fix the bed", "Fix the garage door")],
)
def test_english_nouns_ending_in_ed_are_no_wildcard(spoken: str, entry: str) -> None:
    """'Shed' or 'bed' look like done forms but never tick off another entry."""
    words = voice_done.DoneWords.from_messages(ENGLISH.messages)
    ideas = _ideas((entry, "Home"), ("Milk", "Shopping"))

    decision = voice_done.decide(ideas, spoken, ["Home", "Shopping"], words)

    assert decision.kind != voice_done.KIND_DONE


@pytest.mark.parametrize(
    ("pack", "spoken", "entry"),
    [
        (GERMAN, "müll rausgebracht", "Müll rausbringen"),
        (GERMAN, "blumen gegossen", "Blumen gießen"),
        (ENGLISH, "took out the trash", "Take out the trash"),
        (ENGLISH, "picked up the parcel", "Pick up the parcel"),
    ],
)
def test_free_text_with_a_done_form_ticks_off(
    pack: Any, spoken: str, entry: str
) -> None:
    """Whole sentences, as done_by_text gets them, tick off without asking."""
    words = voice_done.DoneWords.from_messages(pack.messages)
    ideas = _ideas((entry, "Alltag"), ("Toast", "Einkauf"))

    decision = voice_done.decide(ideas, spoken, CATEGORIES, words)

    assert decision.kind == voice_done.KIND_DONE


async def test_undo_expires_after_five_minutes(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """A late 'rückgängig' leaves the entry ticked off."""
    entry = await _setup(hass, setup_entry)
    store = entry.runtime_data
    idea = await store.async_add_idea("Zahnarzt anrufen", category="Alltag")
    client = await hass_client_no_auth()
    await _say(client, entry, "done", "zahnarzt anrufen")

    later = time.monotonic() + voice_dialog.UNDO_SECONDS + 1
    with patch.object(voice_dialog.time, "monotonic", return_value=later):
        answer = await _say(client, entry, "undo")

    assert "nichts" in answer["speech"]
    assert store.get_idea(idea["id"])["status"] == "completed"


async def test_undo_after_the_entry_was_deleted(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Undo of an entry deleted meanwhile answers instead of failing."""
    entry = await _setup(hass, setup_entry)
    store = entry.runtime_data
    idea = await store.async_add_idea("Zahnarzt anrufen", category="Alltag")
    client = await hass_client_no_auth()
    await _say(client, entry, "done", "zahnarzt anrufen")
    await store.async_delete_idea(idea["id"])

    answer = await _say(client, entry, "undo")

    assert answer["speech"]
    assert store.get_idea(idea["id"]) is None


async def test_undo_of_a_repeating_entry_takes_back_the_next_round(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """'Rückgängig' after a weekly entry leaves one open entry, not two."""
    entry = await _setup(hass, setup_entry)
    store = entry.runtime_data
    idea = await store.async_add_idea(
        "Müll rausbringen", category="Alltag", due=dt_util.now() + timedelta(days=1)
    )
    await store.async_update_idea(idea["id"], repeat="weekly", update_repeat=True)
    client = await hass_client_no_auth()

    await _say(client, entry, "done", "müll rausbringen")
    await _say(client, entry, "undo")

    open_ones = [
        i
        for i in store.ideas
        if i["text"] == "Müll rausbringen" and i["status"] == "active"
    ]
    assert [i["id"] for i in open_ones] == [idea["id"]]

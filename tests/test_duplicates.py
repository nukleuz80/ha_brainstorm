"""Tests for notes that are captured a second time."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.brainstorm.const import CONF_MERGE_DUPLICATES
from custom_components.brainstorm.store import BrainstormStore

from .conftest import SetupEntry


@pytest.fixture
async def store(hass: HomeAssistant, hass_storage: dict[str, Any]) -> BrainstormStore:
    """Return a loaded store with a shopping category of its own."""
    instance = BrainstormStore(hass, {})
    await instance.async_load()
    await instance.async_set_categories([*instance.categories, "Einkauf"])
    return instance


def _open(store: BrainstormStore, category: str) -> list[str]:
    return [
        i["text"]
        for i in store.get_overview_attributes()["ideas"]
        if i["category"] == category and i["status"] == "active"
    ]


async def test_the_same_note_is_not_added_twice(store: BrainstormStore) -> None:
    """Case, punctuation and tags do not count, the note moves to the top."""
    first = await store.async_add_idea("Milch", category="Einkauf", source="manual")
    await store.async_add_idea("Brot", category="Einkauf", source="manual")

    again = await store.async_add_idea("milch. #bio", category="Einkauf", source="manual")
    assert again["duplicate"] is True
    assert again["id"] == first["id"]
    assert _open(store, "Einkauf").count("Milch") == 1
    assert store.get_idea(first["id"])["order"] < store.get_idea(
        next(i["id"] for i in store.get_overview_attributes()["ideas"] if i["text"] == "Brot")
    )["order"]
    assert "duplicate" not in store.get_idea(first["id"])


async def test_spoken_items_skip_what_is_there(store: BrainstormStore) -> None:
    """Only the new item of 'Butter und Milch' is added."""
    await store.async_add_idea("Milch", category="Einkauf", source="manual")
    added = await store.async_add_idea("Butter und Milch", category="Einkauf")
    assert added["text"] == "Butter"
    assert "duplicate" not in added
    assert sorted(_open(store, "Einkauf")) == ["Butter", "Milch"]


async def test_when_a_note_is_added_anyway(store: BrainstormStore) -> None:
    """Another category, a done note, a subtask or a due date mean a new note."""
    milk = await store.async_add_idea("Milch", category="Einkauf", source="manual")
    other = await store.async_add_idea("Milch", category="Alltag", source="manual")
    assert "duplicate" not in other

    child = await store.async_add_idea(
        "Milch", category="Einkauf", source="manual", parent_id=other["id"]
    )
    assert "duplicate" not in child

    due = await store.async_add_idea(
        "Milch",
        category="Einkauf",
        source="manual",
        due=dt_util.now() + timedelta(days=1),
    )
    assert "duplicate" not in due

    synced = await store.async_add_idea(
        "Milch", category="Einkauf", source="bring", verbatim=True
    )
    assert "duplicate" not in synced

    await store.async_update_idea(milk["id"], status="completed")
    await store.async_update_idea(due["id"], status="completed")
    await store.async_update_idea(synced["id"], status="completed")
    fresh = await store.async_add_idea("Milch", category="Einkauf", source="manual")
    assert "duplicate" not in fresh


async def test_merging_can_be_turned_off(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """With the option off every note is added."""
    store = BrainstormStore(hass, {CONF_MERGE_DUPLICATES: False})
    await store.async_load()
    await store.async_add_idea("Milch", category="Alltag", source="manual")
    again = await store.async_add_idea("Milch", category="Alltag", source="manual")
    assert "duplicate" not in again
    assert _open(store, "Alltag").count("Milch") == 2


async def test_a_private_note_of_someone_else_is_no_twin(
    hass: HomeAssistant, setup_entry: SetupEntry, hass_admin_user: Any
) -> None:
    """A note the user cannot change is not merged with, it would vanish for them."""
    entry = await setup_entry(
        options={"privacy_enabled": True, "privacy_owner": hass_admin_user.id}
    )
    store = entry.runtime_data
    mine = await store.async_add_idea(
        "Milch", category="Alltag", source="manual", owner=hass_admin_user.id
    )
    theirs = await store.async_add_idea(
        "Milch", category="Alltag", source="manual", owner="someone-else"
    )
    assert theirs["id"] != mine["id"]
    assert "duplicate" not in theirs


async def test_the_service_answers_with_the_twin(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """The card learns from the answer that the note was already there."""
    await setup_entry()
    data = {"text": "Milch", "category": "Alltag", "source": "dashboard"}
    first = await hass.services.async_call(
        "brainstorm", "add_idea", data, blocking=True, return_response=True
    )
    again = await hass.services.async_call(
        "brainstorm", "add_idea", data, blocking=True, return_response=True
    )
    assert again["idea"]["duplicate"] is True
    assert again["idea"]["id"] == first["idea"]["id"]


async def test_the_same_reminder_is_not_added_twice(store: BrainstormStore) -> None:
    """Said three times in a row: one reminder with that due date (v1.30.21)."""
    due = (dt_util.now() + timedelta(days=1)).replace(
        hour=8, minute=0, second=0, microsecond=0
    )
    first = await store.async_add_idea("Müll", category="Alltag", due=due)
    again = await store.async_add_idea("müll", category="Alltag", due=due)
    assert again["duplicate"] is True
    assert again["id"] == first["id"]
    # seconds do not count, it is the same minute
    third = await store.async_add_idea(
        "Müll", category="Alltag", due=due + timedelta(seconds=20)
    )
    assert third["id"] == first["id"]
    assert _open(store, "Alltag").count("Müll") == 1


async def test_a_reminder_at_another_time_is_a_new_note(store: BrainstormStore) -> None:
    """Another due date or another person keeps both notes apart."""
    due = (dt_util.now() + timedelta(days=1)).replace(
        hour=8, minute=0, second=0, microsecond=0
    )
    first = await store.async_add_idea("Müll", category="Alltag", due=due)
    later = await store.async_add_idea(
        "Müll", category="Alltag", due=due + timedelta(hours=1)
    )
    assert "duplicate" not in later
    assert later["id"] != first["id"]
    dated_next_day = await store.async_add_idea(
        "Müll", category="Alltag", due=due + timedelta(days=1)
    )
    assert "duplicate" not in dated_next_day


async def test_a_reminder_said_again_across_a_full_minute(
    store: BrainstormStore,
) -> None:
    """'In 10 Minuten' said at :50 and again at :05 is still one note."""
    due = (dt_util.now() + timedelta(days=1)).replace(
        hour=10, minute=10, second=50, microsecond=0
    )
    first = await store.async_add_idea("Pizza", category="Alltag", due=due)
    again = await store.async_add_idea(
        "Pizza", category="Alltag", due=due + timedelta(seconds=15)
    )
    assert again["id"] == first["id"]
    # a naive time means local time
    naive = await store.async_add_idea(
        "Pizza", category="Alltag", due=dt_util.as_local(due).replace(tzinfo=None)
    )
    assert naive["id"] == first["id"]


async def test_a_reminder_for_someone_else_is_a_new_note(
    store: BrainstormStore,
) -> None:
    """The same reminder for Lenja does not vanish into the one for Jan."""
    due = (dt_util.now() + timedelta(days=1)).replace(
        hour=8, minute=0, second=0, microsecond=0
    )
    mine = await store.async_add_idea("Müll", category="Alltag", due=due)
    hers = await store.async_add_idea(
        "Müll", category="Alltag", due=due, assignee="person.lenja"
    )
    assert "duplicate" not in hers
    assert hers["id"] != mine["id"]
    again = await store.async_add_idea(
        "Müll", category="Alltag", due=due, assignee="person.lenja"
    )
    assert again["id"] == hers["id"]


async def test_distinct_repeat_rules(store: BrainstormStore) -> None:
    due = dt_util.now() + timedelta(days=1)
    once = await store.async_add_idea("Laufen", due=due)
    weekly = await store.async_add_idea("Laufen", due=due, repeat="weekly")
    again = await store.async_add_idea("Laufen", due=due, repeat="weekly")
    assert once["id"] != weekly["id"] == again["id"]

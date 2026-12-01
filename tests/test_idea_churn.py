"""Counters and lists always show what the store holds (2.0)."""

from __future__ import annotations

import random
from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from custom_components.brainstorm.const import OVERVIEW_ENTITY_ID

from .conftest import SetupEntry

CATEGORIES = ["Inbox", "Alltag", "Projekte", "Einkauf"]


def _state(hass: HomeAssistant, entity_id: str) -> str:
    state = hass.states.get(entity_id)
    assert state is not None, entity_id
    return state.state


def _check(hass: HomeAssistant, entry_id: str, store: object, step: str) -> None:
    registry = er.async_get(hass)
    today = dt_util.now().date().isoformat()

    def is_open(idea: dict) -> bool:
        return idea["status"] == "active" and not (
            idea.get("snoozed_until") and idea["snoozed_until"] > today
        )

    ideas = store.ideas
    assert _state(hass, OVERVIEW_ENTITY_ID) == str(
        sum(1 for i in ideas if is_open(i))
    ), step
    for category in store.categories:
        safe = category.lower().replace(" ", "_").replace("&", "und")
        counter = registry.async_get_entity_id(
            "sensor", "brainstorm", f"{entry_id}_count_{safe}"
        )
        todo = registry.async_get_entity_id(
            "todo", "brainstorm", f"{entry_id}_todo_{safe}"
        )
        mine = [i for i in ideas if i["category"] == category]
        assert _state(hass, counter) == str(sum(1 for i in mine if is_open(i))), (
            step,
            category,
        )
        # A note put off until later leaves the to-do list until it is back
        assert _state(hass, todo) == str(sum(1 for i in mine if is_open(i))), (
            step,
            category,
        )


async def test_counters_follow_any_sequence(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Sixty seeded random steps keep every counter and list right."""
    entry = await setup_entry()
    store = entry.runtime_data
    for category in CATEGORIES[1:]:
        await store.async_add_category(category)
    rnd = random.Random(1201)
    tomorrow = (dt_util.now() + timedelta(days=1)).date()

    for number in range(60):
        ids = [i["id"] for i in store.ideas]
        action = rnd.choice(
            ["add", "add", "subtask", "done", "reopen", "move", "snooze", "wake"]
            + ["delete"]
        )
        if action == "add" or not ids:
            await store.async_add_idea(
                f"Notiz {number}", category=rnd.choice(CATEGORIES), verbatim=True
            )
        elif action == "subtask":
            await store.async_add_idea(
                f"Teil {number}", parent_id=rnd.choice(ids), verbatim=True
            )
        elif action == "done":
            await store.async_update_idea(rnd.choice(ids), status="completed")
        elif action == "reopen":
            await store.async_update_idea(rnd.choice(ids), status="active")
        elif action == "move":
            await store.async_update_idea(
                rnd.choice(ids), category=rnd.choice(CATEGORIES)
            )
        elif action == "snooze":
            await store.async_update_idea(
                rnd.choice(ids), snoozed=tomorrow, update_snoozed=True
            )
        elif action == "wake":
            await store.async_update_idea(
                rnd.choice(ids), snoozed=None, update_snoozed=True
            )
        else:
            await store.async_delete_idea(rnd.choice(ids))
        await hass.async_block_till_done()
        _check(hass, entry.entry_id, store, f"{number}: {action}")

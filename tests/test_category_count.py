"""One counter per category with its open entries (2.0)."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .conftest import SetupEntry


def _counter(hass: HomeAssistant, entry_id: str, category: str) -> str | None:
    """Return the entity ID of a category's counter."""
    safe = category.lower().replace(" ", "_").replace("&", "und")
    return er.async_get(hass).async_get_entity_id(
        "sensor", "brainstorm", f"{entry_id}_count_{safe}"
    )


async def test_each_category_counts_its_open_entries(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Active entries count, done and put-off ones do not; urgent is listed."""
    entry = await setup_entry()
    store = entry.runtime_data
    await store.async_add_idea("Zahnarzt anrufen", category="Alltag", priority="urgent")
    await store.async_add_idea("Müll rausbringen", category="Alltag")
    done = await store.async_add_idea("Bank anrufen", category="Alltag")
    await store.async_update_idea(done["id"], status="completed")
    await hass.async_block_till_done()

    entity_id = _counter(hass, entry.entry_id, "Alltag")
    assert entity_id is not None
    state = hass.states.get(entity_id)
    assert state.state == "2"
    assert state.attributes["urgent"] == 1
    assert state.attributes["category"] == "Alltag"
    assert state.attributes["state_class"] == "measurement"
    assert hass.states.get(_counter(hass, entry.entry_id, "Inbox")).state == "0"


async def test_private_entries_count_as_well(
    hass: HomeAssistant, setup_entry: SetupEntry, hass_admin_user: Any
) -> None:
    """Under privacy the counter still counts every entry, but shows no text."""
    entry = await setup_entry(options={"privacy_enabled": True})
    store = entry.runtime_data
    await store.async_add_idea("Geheim", category="Alltag", owner=hass_admin_user.id)
    await hass.async_block_till_done()

    state = hass.states.get(_counter(hass, entry.entry_id, "Alltag"))
    assert state.state == "1"
    assert "Geheim" not in str(state.attributes)


async def test_counters_follow_new_and_deleted_categories(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """A new category gets a counter, a deleted one loses it."""
    entry = await setup_entry()
    store = entry.runtime_data
    await store.async_add_category("Reisen")
    await hass.async_block_till_done()
    assert _counter(hass, entry.entry_id, "Reisen") is not None

    await store.async_set_categories([c for c in store.categories if c != "Reisen"])
    await hass.async_block_till_done()
    assert _counter(hass, entry.entry_id, "Reisen") is None

"""One category per name, whatever the capitals (v1.30.13)."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .conftest import SetupEntry


async def test_a_rename_cannot_clash_in_other_capitals(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """'Projekte' cannot become 'einkauf' while 'Einkauf' exists."""
    entry = await setup_entry()
    store = entry.runtime_data
    await store.async_add_category("Einkauf")
    await store.async_add_category("Projekte")

    assert not await store.async_rename_category("Projekte", "einkauf")
    assert await store.async_rename_category("Projekte", "projekte")
    assert "projekte" in store.categories


async def test_a_note_finds_the_category_in_other_capitals(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Adding or moving to 'einkauf' uses 'Einkauf' instead of a second one."""
    entry = await setup_entry()
    store = entry.runtime_data
    await store.async_add_category("Einkauf")
    count = len(store.categories)

    added = await store.async_add_idea("Milch", category="einkauf", verbatim=True)
    parsed = await store.async_add_idea("Butter", category="einkauf")
    other = await store.async_add_idea("Brot", category="Alltag")
    await store.async_update_idea(other["id"], category="EINKAUF")
    await hass.async_block_till_done()

    assert len(store.categories) == count
    assert store.get_idea(added["id"])["category"] == "Einkauf"
    assert store.get_idea(parsed["id"])["category"] == "Einkauf"
    assert store.get_idea(other["id"])["category"] == "Einkauf"
    todo = [
        e
        for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        if e.domain == "todo"
    ]
    assert len(todo) == len(store.categories)


async def test_the_comma_list_keeps_one_of_each(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """'Einkauf, einkauf' in the settings list is one category."""
    entry = await setup_entry()
    store = entry.runtime_data

    await store.async_set_categories(["Inbox", "Einkauf", "einkauf", "Reisen"])

    assert store.categories == ["Inbox", "Einkauf", "Reisen"]

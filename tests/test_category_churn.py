"""Adding, renaming and removing categories in any order keeps things whole (2.0)."""

from __future__ import annotations

import random

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .conftest import SetupEntry

NAMES = ["Projekte", "Vorhaben", "Pläne", "einkauf", "Einkauf", "Reisen", "Garten"]


def _check(hass: HomeAssistant, entry_id: str, store: object, step: str) -> None:
    categories = store.categories
    registry = er.async_get(hass)
    entries = er.async_entries_for_config_entry(registry, entry_id)
    todo = [e for e in entries if e.domain == "todo"]
    counters = [e for e in entries if "_count_" in e.unique_id]

    assert len(set(categories)) == len(categories), step
    for idea in store.ideas:
        assert idea["category"] in categories, (step, idea["text"])
    assert len(todo) == len(categories), (step, [e.entity_id for e in todo])
    assert len(counters) == len(categories), step
    assert len({e.entity_id for e in todo}) == len(todo), step
    for entity in todo:
        assert hass.states.get(entity.entity_id) is not None, (step, entity)


async def test_categories_survive_any_sequence(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Fifty seeded random steps never lose a note, list or counter."""
    entry = await setup_entry()
    store = entry.runtime_data
    rnd = random.Random(20261201)
    notes = 0

    for number in range(50):
        own = [c for c in store.categories if c != "Inbox"]
        action = rnd.choice(["add", "rename", "rename", "remove", "note"])
        if action == "add" or not own:
            name = rnd.choice(NAMES)
            await store.async_add_category(name)
            step = f"{number}: add {name}"
        elif action == "rename":
            old, new = rnd.choice(own), rnd.choice(NAMES)
            await store.async_rename_category(old, new)
            step = f"{number}: rename {old} -> {new}"
        elif action == "remove":
            old = rnd.choice(own)
            await store.async_remove_category(old)
            step = f"{number}: remove {old}"
        else:
            category = rnd.choice(store.categories)
            notes += 1
            await store.async_add_idea(f"Notiz {notes}", category=category)
            step = f"{number}: note in {category}"
        await hass.async_block_till_done()
        _check(hass, entry.entry_id, store, step)

    assert len(store.ideas) == notes


async def test_a_list_keeps_its_id_through_many_renames(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Renamed again and again, the list keeps its first entity ID."""
    entry = await setup_entry()
    store = entry.runtime_data
    await store.async_add_category("Projekte")
    await hass.async_block_till_done()
    registry = er.async_get(hass)
    todo_id = registry.async_get_entity_id(
        "todo", "brainstorm", f"{entry.entry_id}_todo_projekte"
    )

    current = "Projekte"
    for new in ["Vorhaben", "Pläne", "projekte", "Ziele", "Projekte"]:
        assert await store.async_rename_category(current, new)
        await hass.async_block_till_done()
        current = new

    assert (
        registry.async_get_entity_id(
            "todo", "brainstorm", f"{entry.entry_id}_todo_projekte"
        )
        == todo_id
    )
    assert hass.states.get(todo_id).name.endswith("Projekte")

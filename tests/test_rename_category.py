"""Renaming a category keeps its notes and settings (v1.30.10)."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from custom_components.brainstorm.config_flow import (
    rename_in_options,
    renamed_categories,
)

from .conftest import SetupEntry
from .test_config_flow import _submit_categories


async def test_renaming_in_the_list_keeps_the_notes(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Changing 'Projekte' to 'Vorhaben' in the comma list keeps its notes there."""
    entry = await setup_entry(options={"default_category": "Projekte"})
    store = entry.runtime_data
    await store.async_add_category("Projekte")
    await store.async_set_category_style("Projekte", icon="mdi:rocket")
    idea = await store.async_add_idea("Website bauen", category="Projekte")
    names = ", ".join(
        "Vorhaben" if name == "Projekte" else name for name in store.categories
    )

    await _submit_categories(hass, entry, edit_categories=names)

    store = entry.runtime_data
    assert "Projekte" not in store.categories
    assert store.get_idea(idea["id"])["category"] == "Vorhaben"
    assert store.category_icons["Vorhaben"] == "mdi:rocket"
    assert entry.options["default_category"] == "Vorhaben"


async def test_rename_moves_what_belongs_to_the_category(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Learned words and map tabs follow the new name."""
    entry = await setup_entry()
    store = entry.runtime_data
    await store.async_add_category("Projekte")
    store._learned["website"] = "Projekte"
    store._map_tabs.append({"id": "t1", "name": "Web", "category": "Projekte"})
    place = store.categories.index("Projekte")

    assert await store.async_rename_category("Projekte", "Vorhaben")

    assert store._learned["website"] == "Vorhaben"
    assert store._map_tabs[-1]["category"] == "Vorhaben"
    assert store.categories.index("Vorhaben") == place


async def test_rename_refuses_clashes(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """The Inbox, an unknown name or a name in use cannot be renamed to."""
    entry = await setup_entry()
    store = entry.runtime_data
    await store.async_add_category("Projekte")

    assert not await store.async_rename_category("Inbox", "Eingang")
    assert not await store.async_rename_category("Projekte", "Inbox")
    assert not await store.async_rename_category("Gibtsnicht", "Neu")
    assert not await store.async_rename_category("Projekte", "Alltag")
    assert not await store.async_rename_category("Projekte", "  ")
    assert "Projekte" in store.categories


def test_only_names_changed_in_place_are_renames() -> None:
    """A reorder, an addition or a removal is no rename."""
    old = ["Inbox", "Alltag", "Projekte"]

    assert renamed_categories(old, ["Inbox", "Alltag", "Vorhaben"]) == [
        ("Projekte", "Vorhaben")
    ]
    assert renamed_categories(old, ["Inbox", "Projekte", "Alltag"]) == []
    # Renamed and moved in one go
    assert renamed_categories(old, ["Inbox", "Vorhaben", "Alltag"]) == [
        ("Projekte", "Vorhaben")
    ]
    # One gone and two new: no way to tell which is which
    assert renamed_categories(old, ["Inbox", "Neu", "Alltag", "Vorhaben"]) == []
    assert renamed_categories(old, ["Inbox", "Alltag", "Projekte", "Neu"]) == []
    assert renamed_categories(old, ["Inbox", "Alltag"]) == []
    assert renamed_categories(old, ["Eingang", "Alltag", "Projekte"]) == []


def test_settings_follow_the_new_name() -> None:
    """Single names, lists, links and sensor rules are all renamed."""
    options = {
        "default_category": "Projekte",
        "waste_category": "Alltag",
        "calendar_categories": ["Alltag", "Projekte"],
        "todo_sync": {"Projekte": "todo.web"},
        "sensor_rules": [{"sensor_category": "Projekte", "entity_id": "sensor.x"}],
    }

    rename_in_options(options, "Projekte", "Vorhaben")

    assert options == {
        "default_category": "Vorhaben",
        "waste_category": "Alltag",
        "calendar_categories": ["Alltag", "Vorhaben"],
        "todo_sync": {"Vorhaben": "todo.web"},
        "sensor_rules": [{"sensor_category": "Vorhaben", "entity_id": "sensor.x"}],
    }


async def test_list_and_counter_keep_their_entity_ids(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Dashboards and automations keep working after a rename (2.0)."""
    entry = await setup_entry()
    store = entry.runtime_data
    await store.async_add_category("Projekte")
    await store.async_add_idea("Website bauen", category="Projekte")
    await hass.async_block_till_done()
    registry = er.async_get(hass)

    def entity_ids() -> dict[str, str]:
        return {
            reg.unique_id: reg.entity_id
            for reg in er.async_entries_for_config_entry(registry, entry.entry_id)
        }

    before = entity_ids()
    todo_id = before[f"{entry.entry_id}_todo_projekte"]
    count_id = before[f"{entry.entry_id}_count_projekte"]

    assert await store.async_rename_category("Projekte", "Vorhaben")
    await hass.async_block_till_done()

    after = entity_ids()
    assert after[f"{entry.entry_id}_todo_vorhaben"] == todo_id
    assert after[f"{entry.entry_id}_count_vorhaben"] == count_id
    assert f"{entry.entry_id}_todo_projekte" not in after
    assert len(after) == len(before)
    assert hass.states.get(todo_id).state == "1"
    assert hass.states.get(count_id).state == "1"
    assert hass.states.get(count_id).attributes["category"] == "Vorhaben"

    # And back again
    assert await store.async_rename_category("Vorhaben", "Projekte")
    await hass.async_block_till_done()
    assert entity_ids() == before


async def test_renaming_in_the_settings_keeps_the_entity_ids(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """The reload after saving the settings finds the moved entities."""
    entry = await setup_entry()
    store = entry.runtime_data
    await store.async_add_category("Projekte")
    await hass.async_block_till_done()
    registry = er.async_get(hass)
    todo_id = registry.async_get_entity_id(
        "todo", "brainstorm", f"{entry.entry_id}_todo_projekte"
    )
    names = ", ".join(
        "Vorhaben" if name == "Projekte" else name for name in store.categories
    )

    await _submit_categories(hass, entry, edit_categories=names)
    await hass.async_block_till_done()

    assert (
        registry.async_get_entity_id(
            "todo", "brainstorm", f"{entry.entry_id}_todo_vorhaben"
        )
        == todo_id
    )
    assert hass.states.get(todo_id) is not None
    assert len(hass.states.async_entity_ids("todo")) == len(
        entry.runtime_data.categories
    )


async def test_changing_only_the_case_keeps_everything(
    hass: HomeAssistant, setup_entry: SetupEntry, caplog: Any
) -> None:
    """'einkauf' to 'Einkauf' keeps list and counter without an error."""
    entry = await setup_entry()
    store = entry.runtime_data
    await store.async_add_category("einkauf")
    await store.async_add_idea("Milch", category="einkauf")
    await hass.async_block_till_done()
    registry = er.async_get(hass)
    before = len(er.async_entries_for_config_entry(registry, entry.entry_id))

    assert await store.async_rename_category("einkauf", "Einkauf")
    await hass.async_block_till_done()

    assert "Error notifying" not in caplog.text
    assert len(er.async_entries_for_config_entry(registry, entry.entry_id)) == before
    todo_id = registry.async_get_entity_id(
        "todo", "brainstorm", f"{entry.entry_id}_todo_einkauf"
    )
    assert hass.states.get(todo_id).state == "1"

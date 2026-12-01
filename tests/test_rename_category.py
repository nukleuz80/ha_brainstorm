"""Renaming a category keeps its notes and settings (v1.30.10)."""

from __future__ import annotations

import random
from typing import Any

import pytest
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import ServiceValidationError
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


async def test_the_rename_service_moves_notes_and_settings(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """brainstorm.rename_category renames like the settings do (2.0)."""
    entry = await setup_entry(options={"default_category": "Projekte"})
    store = entry.runtime_data
    await store.async_add_category("Projekte")
    idea = await store.async_add_idea("Website bauen", category="Projekte")
    registry = er.async_get(hass)
    await hass.async_block_till_done()
    todo_id = registry.async_get_entity_id(
        "todo", "brainstorm", f"{entry.entry_id}_todo_projekte"
    )

    result = await hass.services.async_call(
        "brainstorm",
        "rename_category",
        {"category": "Projekte", "name": " Vorhaben "},
        blocking=True,
        return_response=True,
    )
    await hass.async_block_till_done()

    store = entry.runtime_data
    assert "Vorhaben" in result["categories"]
    assert store.get_idea(idea["id"])["category"] == "Vorhaben"
    assert entry.options["default_category"] == "Vorhaben"
    assert (
        registry.async_get_entity_id(
            "todo", "brainstorm", f"{entry.entry_id}_todo_vorhaben"
        )
        == todo_id
    )
    assert hass.states.get(todo_id).state == "1"


async def test_the_rename_service_refuses_clashes(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """A name in use or the Inbox gives a clear error."""
    entry = await setup_entry()
    await entry.runtime_data.async_add_category("Projekte")

    for data in (
        {"category": "Projekte", "name": "Alltag"},
        {"category": "Inbox", "name": "Eingang"},
        {"category": "Gibtsnicht", "name": "Neu"},
    ):
        with pytest.raises(ServiceValidationError) as err:
            await hass.services.async_call(
                "brainstorm", "rename_category", data, blocking=True
            )
        assert err.value.translation_key == "category_not_renamable"
    assert "Projekte" in entry.runtime_data.categories


async def test_only_admins_rename_under_privacy(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Renaming moves the private notes of others, so it needs an admin."""
    owner = await hass.auth.async_create_user("Owner")
    guest = await hass.auth.async_create_user("Gast", group_ids=["system-users"])
    entry = await setup_entry(
        options={"privacy_enabled": True, "privacy_owner": owner.id}
    )
    await entry.runtime_data.async_add_category("Projekte")

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            "brainstorm",
            "rename_category",
            {"category": "Projekte", "name": "Vorhaben"},
            blocking=True,
            context=Context(user_id=guest.id),
        )
    assert "Projekte" in entry.runtime_data.categories


async def test_open_cards_learn_of_the_rename(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """The overview names renames, so a card showing the old name follows."""
    entry = await setup_entry()
    store = entry.runtime_data
    await store.async_add_category("Projekte")
    assert await store.async_rename_category("Projekte", "Vorhaben")
    assert await store.async_rename_category("Vorhaben", "Pläne")

    assert store.get_overview_attributes()["category_renames"] == {
        "Projekte": "Pläne",
        "Vorhaben": "Pläne",
    }
    assert store.get_public_attributes()["category_renames"]["Projekte"] == "Pläne"


def test_rename_detection_on_random_list_edits() -> None:
    """Only a real rename is taken for one, in 2000 seeded random edits."""
    rnd = random.Random(42)
    pool = ["Alltag", "Projekte", "Einkauf", "Reisen", "Garten", "Arbeit", "Familie"]
    for _ in range(2000):
        old = ["Inbox", *rnd.sample(pool, rnd.randint(1, 5))]
        new = list(old)
        kind = rnd.choice(["rename", "rename_move", "move", "add", "remove"])
        own = new[1:]
        if kind.startswith("rename"):
            before = rnd.choice(own)
            after = f"{before}Neu"
            new[new.index(before)] = after
            if kind == "rename_move":
                rest = new[1:]
                rnd.shuffle(rest)
                new = ["Inbox", *rest]
            expected = [(before, after)]
        elif kind == "move":
            rest = new[1:]
            rnd.shuffle(rest)
            new = ["Inbox", *rest]
            expected = []
        elif kind == "add":
            new.insert(rnd.randint(1, len(new)), "Neuland")
            expected = []
        else:
            new.remove(rnd.choice(own))
            expected = []

        assert renamed_categories(old, new) == expected, (kind, old, new)

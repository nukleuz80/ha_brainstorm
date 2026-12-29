"""Alexa Media Player lists on the general list linking page."""

from __future__ import annotations

from unittest.mock import patch

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from custom_components.brainstorm.const import ATTR_TODO_LINK

from .conftest import SetupEntry


async def test_alexa_list_options(hass: HomeAssistant, setup_entry: SetupEntry) -> None:
    """Identify by platform, show missing links and save through the normal picker."""
    registry = er.async_get(hass)
    shopping = registry.async_get_or_create("todo", "alexa_media", "pantry").entity_id
    disabled = registry.async_get_or_create(
        "todo", "alexa_media", "tasks", disabled_by=er.RegistryEntryDisabler.USER
    ).entity_id
    registry.async_get_or_create("todo", "other", "alexa_shopping")
    registry.async_get_or_create("media_player", "alexa_media", "echo")
    hass.states.async_set(shopping, "0")
    entry = await setup_entry(
        stored={"ideas": [], "categories": ["Inbox", "Einkauf"]},
        options={"todo_sync": {"Einkauf": "todo.removed"}},
    )
    flow = hass.config_entries.options
    result = await flow.async_init(entry.entry_id)
    result = await flow.async_configure(
        result["flow_id"], {"next_step_id": "todo_sync"}
    )
    assert result["description_placeholders"] == {
        "alexa_lists": shopping,
        "missing_lists": ", ".join(sorted([disabled, "todo.removed"])),
    }
    picker = result["data_schema"].schema["Einkauf"]
    assert shopping not in picker.config["exclude_entities"]
    await flow.async_configure(result["flow_id"], {"Einkauf": shopping})
    assert entry.options["todo_sync"] == {"Einkauf": shopping}
    hass.states.async_set(shopping, "unavailable")
    result = await flow.async_init(entry.entry_id)
    result = await flow.async_configure(
        result["flow_id"], {"next_step_id": "todo_sync"}
    )
    assert result["description_placeholders"]["alexa_lists"] == "—"
    assert shopping in result["description_placeholders"]["missing_lists"]


async def test_alexa_sync(hass: HomeAssistant, setup_entry: SetupEntry) -> None:
    """Match Alexa writes, including duplicate summaries and delayed echoes."""
    entity = er.async_get(hass).async_get_or_create("todo", "alexa_media", "kitchen")
    target = entity.entity_id
    entry = await setup_entry(
        stored={"ideas": [], "categories": ["Inbox", "Einkauf"]},
        options={"todo_sync": {"Einkauf": target}},
    )
    store = entry.runtime_data
    sync = store.todo_sync
    assert sync is not None
    milk = await store.async_add_idea("Milch", category="Einkauf", source="manual")
    bread = await store.async_add_idea("Brot", category="Einkauf", source="manual")
    items = {
        uid: {"uid": uid, "summary": summary, "status": "needs_action"}
        for uid, summary in (
            ("1", "milch"),
            ("2", "Milch"),
            ("3", "Eier"),
            ("4", "EIER"),
        )
    }
    with (
        patch.object(sync, "_async_get_items", return_value=items),
        patch.object(sync, "_async_call") as write,
    ):
        await sync.async_sync()
        assert store.get_idea(milk["id"])[ATTR_TODO_LINK]["uid"] == "1"
        assert sorted(i["text"] for i in store.ideas) == ["Brot", "Eier", "milch"]
        await store.async_add_idea(
            "Brot", category="Einkauf", source="manual", verbatim=True
        )
        await sync.async_sync()
        write.assert_awaited_once_with(target, "add_item", {"item": "Brot"})

        items["5"] = {"uid": "5", "summary": "Brot", "status": "needs_action"}
        items["1"]["status"] = "completed"
        del items["2"]
        await sync.async_sync()
        assert store.get_idea(milk["id"])["status"] == "completed"
        assert store.get_idea(bread["id"])[ATTR_TODO_LINK]["uid"] == "5"
        write.reset_mock()
        await store.async_update_idea(milk["id"], status="active")
        await sync.async_sync()
        write.assert_awaited_once_with(
            target, "update_item", {"item": "1", "status": "needs_action"}
        )


async def test_other_lists_keep_distinct_items(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """An Alexa-looking name alone must not change another platform's sync."""
    entity = er.async_get(hass).async_get_or_create("todo", "other", "alexa_shopping")
    entry = await setup_entry(
        stored={"ideas": [], "categories": ["Inbox"]},
        options={"todo_sync": {"Inbox": entity.entity_id}},
    )
    store = entry.runtime_data
    sync = store.todo_sync
    assert sync is not None
    items = {
        uid: {"uid": uid, "summary": "Brot", "status": "needs_action"}
        for uid in ("1", "2")
    }
    with patch.object(sync, "_async_get_items", return_value=items):
        await sync.async_sync()
    assert {idea[ATTR_TODO_LINK]["uid"] for idea in store.ideas} == {"1", "2"}

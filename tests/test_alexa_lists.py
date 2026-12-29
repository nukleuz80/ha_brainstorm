"""Alexa Media Player lists on the general list linking page."""

from __future__ import annotations


from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er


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

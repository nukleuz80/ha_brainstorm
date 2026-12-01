"""Sensor platform for Brainstorm Hub."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import Context, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import ATTR_CATEGORY, ATTR_PRIORITY, ATTR_STATUS, DOMAIN, OVERVIEW_ENTITY_ID
from .languages import get_pack
from .store import BrainstormConfigEntry, BrainstormStore, is_snoozed

PARALLEL_UPDATES = 0

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BrainstormConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Brainstorm sensor platform."""
    store = entry.runtime_data
    async_add_entities([BrainstormOverviewSensor(store, entry.entry_id)])

    # One counter per category, coming and going with the category (2.0)
    counted: set[str] = set()

    @callback
    def _remove_stale_counters() -> None:
        """Remove the counters of categories that no longer exist."""
        registry = er.async_get(hass)
        valid = {_count_unique_id(entry.entry_id, c) for c in store.categories}
        prefix = f"{entry.entry_id}_count_"
        for reg_entry in er.async_entries_for_config_entry(registry, entry.entry_id):
            if (
                reg_entry.domain == "sensor"
                and reg_entry.unique_id.startswith(prefix)
                and reg_entry.unique_id not in valid
            ):
                registry.async_remove(reg_entry.entity_id)

    counters: dict[str, BrainstormCategoryCountSensor] = {}

    @callback
    def _sync_counters() -> None:
        """Add and remove counters when the categories changed."""
        current = set(store.categories)
        # A renamed category keeps its counter, its entity ID and its history
        for old in counted - current:
            new_name = store.renamed_to.get(old)
            if new_name in current and new_name not in counted:
                counter = counters.pop(old, None)
                if counter is not None:
                    counter.follow_rename(
                        new_name, _count_unique_id(entry.entry_id, new_name)
                    )
                    counters[new_name] = counter
                    counted.discard(old)
                    counted.add(new_name)
        new = [
            BrainstormCategoryCountSensor(store, category, entry.entry_id)
            for category in store.categories
            if category not in counted
        ]
        counters.update({counter.category: counter for counter in new})
        removed = counted - current
        for gone in removed:
            counters.pop(gone, None)
        counted.clear()
        counted.update(current)
        if new:
            async_add_entities(new)
        if removed:
            _remove_stale_counters()

    _remove_stale_counters()
    _sync_counters()
    entry.async_on_unload(store.register_listener(_sync_counters))


def _count_unique_id(entry_id: str, category: str) -> str:
    """Return the unique ID of a category's counter."""
    safe = category.lower().replace(" ", "_").replace("&", "und")
    return f"{entry_id}_count_{safe}"


def _is_open(idea: dict[str, Any]) -> bool:
    """Return whether an idea counts as open: active and not put off."""
    return idea.get(ATTR_STATUS) == "active" and not is_snoozed(idea)


class BrainstormOverviewSensor(SensorEntity):
    """Overview sensor for Brainstorm statistics."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "overview"
    # The cards read these live; recording them would exceed the 16 KB recorder limit
    _unrecorded_attributes = frozenset(
        {
            "speech_overview",
            "last_action",
            "latest_idea",
            "recent_ideas",
            "ideas",
            "completed_ideas",
            "revision",
        }
    )

    def __init__(self, store: BrainstormStore, entry_id: str) -> None:
        """Initialize the sensor."""
        self._store = store
        # Cards and logbook expect this ID regardless of the device name
        self.entity_id = OVERVIEW_ENTITY_ID
        self._attr_unique_id = f"{entry_id}_sensor_overview"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Brainstorm Hub",
            manufacturer="nukleuz80",
            model="Brainstorm Hub",
            sw_version=store.integration_version,
        )

    async def async_added_to_hass(self) -> None:
        """Register listener when added to hass."""
        await super().async_added_to_hass()
        self.async_on_remove(self._store.register_listener(self._handle_store_update))

    @callback
    def _handle_store_update(self, context: Context | None = None) -> None:
        """Handle store update and preserve trigger context."""
        if context is not None:
            self.async_set_context(context)
        self.async_write_ha_state()

    @property
    def native_value(self) -> int:
        """Return the number of active ideas, without those put off until later."""
        return len([i for i in self._store.ideas if _is_open(i)])

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return statistics and ideas, which only the owners see while private."""
        if self._store.privacy_enabled:
            return self._store.get_public_attributes()
        return self._store.get_overview_attributes()


class BrainstormCategoryCountSensor(SensorEntity):
    """How many open entries a category holds, for automations and graphs.

    Only numbers, no texts: the to-do lists leave private entries out, so
    their state is too low under privacy, while this counts every entry like
    the overview does.
    """

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "category_count"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, store: BrainstormStore, category: str, entry_id: str) -> None:
        """Initialize the counter of one category."""
        self._store = store
        self._category = category
        self._attr_unique_id = _count_unique_id(entry_id, category)
        pack = get_pack(store.hass.config.language)
        self._attr_name = pack.msg("sensor_category_count", category=category)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Brainstorm Hub",
            manufacturer="nukleuz80",
            model="Brainstorm Hub",
            sw_version=store.integration_version,
        )

    @property
    def category(self) -> str:
        """Return the category that is counted."""
        return self._category

    @callback
    def follow_rename(self, category: str, unique_id: str) -> None:
        """Count a renamed category, keeping the entity ID."""
        # 'einkauf' to 'Einkauf' keeps the same unique ID
        if self.hass is not None and self.entity_id and unique_id != self.unique_id:
            er.async_get(self.hass).async_update_entity(
                self.entity_id, new_unique_id=unique_id
            )
        self._category = category
        self._attr_unique_id = unique_id
        pack = get_pack(self._store.hass.config.language)
        self._attr_name = pack.msg("sensor_category_count", category=category)
        if self.hass is not None:
            self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        """Follow the store."""
        await super().async_added_to_hass()
        self.async_on_remove(self._store.register_listener(self._handle_store_update))

    @callback
    def _handle_store_update(self, context: Context | None = None) -> None:
        """Write the new count, unless the category is gone."""
        if self._category in self._store.categories:
            self.async_write_ha_state()

    def _open(self) -> list[dict[str, Any]]:
        return [
            idea
            for idea in self._store.ideas
            if idea.get(ATTR_CATEGORY) == self._category and _is_open(idea)
        ]

    @property
    def native_value(self) -> int:
        """Return the number of open entries in the category."""
        return len(self._open())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the category and how many entries are urgent."""
        return {
            "category": self._category,
            "urgent": sum(
                1 for idea in self._open() if idea.get(ATTR_PRIORITY) == "urgent"
            ),
        }

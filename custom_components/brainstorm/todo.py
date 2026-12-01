"""Todo platform for Brainstorm Hub."""
from __future__ import annotations

from datetime import datetime, time
import logging
from typing import Any

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import (
    ATTR_DESCRIPTION,
    ATTR_DEVICE,
    ATTR_DUE,
    SHARE_ALL,
    SHARE_EDIT,
    ATTR_ID,
    ATTR_PRIORITY,
    ATTR_SOURCE,
    ATTR_STATUS,
    ATTR_TEXT,
    DOMAIN,
)
from .languages import get_pack
from .store import BrainstormConfigEntry, BrainstormStore, habit_summary

PARALLEL_UPDATES = 0

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BrainstormConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Brainstorm todo platform from a config entry."""
    store = entry.runtime_data

    existing_categories: set[str] = set()

    @callback
    def _remove_stale_entities() -> None:
        """Remove todo list entities of categories that no longer exist."""
        registry = er.async_get(hass)
        valid_ids = {_todo_unique_id(entry.entry_id, c) for c in store.categories}
        for reg_entry in er.async_entries_for_config_entry(registry, entry.entry_id):
            if reg_entry.domain == "todo" and reg_entry.unique_id not in valid_ids:
                registry.async_remove(reg_entry.entity_id)

    lists: dict[str, BrainstormTodoList] = {}

    @callback
    def _sync_entities() -> None:
        """Add and remove todo list entities when categories changed."""
        current = set(store.categories)
        # A renamed category keeps its list and entity ID
        for old in existing_categories - current:
            new_name = store.renamed_to.get(old)
            if new_name in current and new_name not in existing_categories:
                todo_list = lists.pop(old, None)
                if todo_list is not None:
                    todo_list.follow_rename(
                        new_name, _todo_unique_id(entry.entry_id, new_name)
                    )
                    lists[new_name] = todo_list
                    existing_categories.discard(old)
                    existing_categories.add(new_name)
        new_entities = [
            BrainstormTodoList(store, cat, entry.entry_id)
            for cat in store.categories
            if cat not in existing_categories
        ]
        lists.update({todo_list.category: todo_list for todo_list in new_entities})
        removed = existing_categories - current
        for gone in removed:
            lists.pop(gone, None)
        existing_categories.clear()
        existing_categories.update(current)
        if new_entities:
            async_add_entities(new_entities)
        if removed:
            _remove_stale_entities()

    # Initial registration, also cleans up entities left over from older versions
    _remove_stale_entities()
    _sync_entities()
    # Register listener to catch dynamically added categories
    entry.async_on_unload(store.register_listener(_sync_entities))


def _todo_unique_id(entry_id: str, category: str) -> str:
    """Return the unique ID of a category's todo list."""
    safe_cat = category.lower().replace(" ", "_").replace("&", "und")
    return f"{entry_id}_todo_{safe_cat}"


DUE_DATE_TIME = time(9, 0)


def _due_from_item(item: TodoItem) -> datetime | None:
    """Return when a to-do item is due, a plain date meaning 09:00."""
    if isinstance(item.due, datetime):
        return dt_util.as_local(item.due)
    if item.due is not None:
        return datetime.combine(item.due, DUE_DATE_TIME, dt_util.DEFAULT_TIME_ZONE)
    return None


class BrainstormTodoList(TodoListEntity):
    """A To-do list representing a Brainstorm category."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    # Gives the icon, the name stays the category's own name
    _attr_translation_key = "category"
    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
        | TodoListEntityFeature.SET_DUE_DATETIME_ON_ITEM
        | TodoListEntityFeature.SET_DUE_DATE_ON_ITEM
        | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
    )

    def __init__(self, store: BrainstormStore, category: str, entry_id: str) -> None:
        """Initialize the todo list."""
        self._store = store
        self._category = category
        self._attr_unique_id = _todo_unique_id(entry_id, category)
        self._attr_name = category
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Brainstorm Hub",
            manufacturer="nukleuz80",
            model="Brainstorm Hub",
            sw_version=store.integration_version,
        )

    @property
    def category(self) -> str:
        """Return the category the list shows."""
        return self._category

    @callback
    def follow_rename(self, category: str, unique_id: str) -> None:
        """Show a renamed category, keeping the entity ID."""
        # 'einkauf' to 'Einkauf' keeps the same unique ID
        if self.hass is not None and self.entity_id and unique_id != self.unique_id:
            er.async_get(self.hass).async_update_entity(
                self.entity_id, new_unique_id=unique_id
            )
        self._category = category
        self._attr_unique_id = unique_id
        self._attr_name = category
        if self.hass is not None:
            self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        """Register listener when added to hass."""
        await super().async_added_to_hass()
        self.async_on_remove(self._store.register_listener(self.async_write_ha_state))

    @property
    def todo_items(self) -> list[TodoItem] | None:
        """Return the items on this list."""
        items = self._store.get_ideas_by_category(self._category, status=None)
        # Everyone can read these lists, so private ideas must stay out of them
        if self._store.privacy_enabled:
            items = [item for item in items if self._store.is_shared_with_all(item)]
        todo_items = []
        for item in items:
            if item.get(ATTR_STATUS) == "archived":
                continue
            habit = habit_summary(item)
            # A habit ticked off today shows as done until midnight
            is_done = item.get(ATTR_STATUS) == "completed" or bool(habit and habit["today"])
            status = TodoItemStatus.COMPLETED if is_done else TodoItemStatus.NEEDS_ACTION
            todo_items.append(
                TodoItem(
                    uid=item[ATTR_ID],
                    summary=item.get(ATTR_TEXT, ""),
                    status=status,
                    # The idea's own description, otherwise where it came from
                    description=item.get(ATTR_DESCRIPTION) or self._meta(item),
                    due=dt_util.parse_datetime(item[ATTR_DUE]) if item.get(ATTR_DUE) else None,
                )
            )
        return todo_items

    def _meta(self, item: dict[str, Any]) -> str | None:
        """Return the priority and source of an idea as a line of text."""
        pack = get_pack(self.hass.config.language)
        src = item.get(ATTR_SOURCE)
        dev = item.get(ATTR_DEVICE)
        prio = item.get(ATTR_PRIORITY, "medium")

        parts = []
        if prio == "urgent":
            parts.append(pack.msg("todo_priority", label=pack.msg("prio_urgent")))
        elif prio == "high":
            parts.append(pack.msg("todo_priority", label=pack.msg("prio_high")))
        elif prio == "low":
            parts.append(pack.msg("todo_priority", label=pack.msg("prio_low")))

        if dev and src:
            parts.append(pack.msg("todo_source", value=f"{src} ({dev})"))
        elif dev:
            parts.append(pack.msg("todo_device", value=dev))
        elif src:
            parts.append(pack.msg("todo_source", value=src))

        return " • ".join(parts) if parts else None

    @property
    def _user_id(self) -> str | None:
        """Return the user calling the current action."""
        return self._context.user_id if self._context else None

    async def async_create_todo_item(self, item: TodoItem) -> None:
        """Create a new idea item in this category."""
        await self._store.async_add_idea(
            text=item.summary,
            category=self._category,
            description=item.description,
            source="todo_list",
            context=self._context,
            due=_due_from_item(item),
            # A new entry on a list everyone reads is meant for everyone
            shares={SHARE_ALL: SHARE_EDIT} if self._store.privacy_enabled else None,
        )

    async def async_update_todo_item(self, item: TodoItem) -> None:
        """Update an idea item."""
        idea = self._store.get_idea(item.uid)
        if idea is not None and not self._store.can_edit(idea, self._user_id):
            raise HomeAssistantError(
            translation_domain=DOMAIN, translation_key="no_access_entry"
        )
        new_status = (
            "completed"
            if item.status == TodoItemStatus.COMPLETED
            else "active"
        )
        # The line about the source is shown in place of a missing description
        description_changed = idea is not None and (item.description or None) not in (
            idea.get(ATTR_DESCRIPTION) or self._meta(idea),
        )
        updated = await self._store.async_update_idea(
            idea_id=item.uid,
            text=item.summary,
            category=self._category,
            status=new_status,
            context=self._context,
            due=_due_from_item(item),
            update_due=True,
            description=item.description,
            update_description=description_changed,
        )
        if updated is None:
            raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="entry_not_found", translation_placeholders={"id": str(item.uid)}
        )

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        """Delete idea items."""
        for uid in uids:
            idea = self._store.get_idea(uid)
            if idea is not None and not self._store.is_owner(idea, self._user_id):
                raise HomeAssistantError(
            translation_domain=DOMAIN, translation_key="no_access_entry"
        )
            if not await self._store.async_delete_idea(uid, context=self._context):
                raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="entry_not_found", translation_placeholders={"id": uid}
        )


"""Keep categories in step with to-do lists of other integrations.

A category can be linked to one to-do entity, such as a Google Tasks or
Todoist list. With Bring! switched on, every Bring list is linked to one main
note of a category instead, and its items are the subtasks of that note.
Both sides are compared on every change and every few minutes:

- Active ideas go to the list, and items added there come back as ideas.
- Renaming or ticking off an item on one side does the same on the other.
- Deleting an idea removes its item. An item removed from the list completes
  its idea, as shopping lists drop what was bought.

To-do lists know no subtasks. On a list linked to a whole category, a
subtask shows the text of its note in front, as in "Garten › Hecke
schneiden", so it can still be told where it belongs. The mark is dropped
again when the text comes back, and an item added there in that form becomes
a subtask of the note with that text.

Each linked idea remembers what the list said at the last sync. That tells a
change on the list from a change in Brainstorm, so neither side has to report
where a change came from, and a sync that finds nothing new calls nothing.
"""
from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

import voluptuous as vol
from homeassistant.components.todo import TodoListEntityFeature
from homeassistant.const import ATTR_RESTORED, ATTR_SUPPORTED_FEATURES
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util

from .bring import (
    BringSettings,
    async_ensure_list_notes,
    bring_activity_entities,
    bring_lists,
    bring_settings,
    chosen_lists,
    default_list,
    done_to_archive,
)
from .const import (
    ATTR_BRING_LIST,
    ATTR_CATEGORY,
    ATTR_DUE,
    ATTR_ID,
    ATTR_PARENT_ID,
    ATTR_SPEC,
    ATTR_STATUS,
    ATTR_TEXT,
    ATTR_TODO_LINK,
    CONF_TODO_SYNC,
    EVENT_IDEA_DELETED,
    SHARE_ALL,
    SHARE_EDIT,
    SOURCE_TODO_SYNC,
)
from .store import BrainstormStore

_LOGGER = logging.getLogger(__name__)

TODO_DOMAIN = "todo"
NEEDS_ACTION = "needs_action"
COMPLETED = "completed"
SYNC_INTERVAL = timedelta(minutes=5)
SYNC_COOLDOWN = 1.0
# Other integrations may still add their lists this long after the start
STARTUP_GRACE = timedelta(minutes=10)

LINK_ENTITY = "entity"
LINK_UID = "uid"
LINK_SUMMARY = "summary"
LINK_STATUS = "status"
LINK_DUE = "due"
# Between the text of the note and that of its subtask on a list
SUBTASK_MARK = " › "


@dataclass(frozen=True)
class SyncTarget:
    """A to-do list and the ideas that belong on it.

    Without a parent, all ideas of the category belong on the list. With a
    parent, only its direct subtasks do, and the list that adopts takes in
    the ideas of the category that hang on nothing.
    """

    category: str
    entity_id: str
    parent_id: str | None = None
    adopts: bool = False


def list_available(hass: HomeAssistant, entity_id: str) -> bool:
    """A restored state can stand in for a list that has not loaded yet."""
    state = hass.states.get(entity_id)
    return (
        state is not None
        and state.state != "unavailable"
        and not state.attributes.get(ATTR_RESTORED)
    )


def is_alexa_list(entry: er.RegistryEntry | None) -> bool:
    """Recognize Alexa lists even when the user has renamed the entity."""
    return (
        entry is not None
        and entry.domain == TODO_DOMAIN
        and entry.platform == "alexa_media"
    )


def sync_targets(options: dict[str, Any]) -> dict[str, str]:
    """Return the linked to-do entity of each category from the options."""
    targets = options.get(CONF_TODO_SYNC) or {}
    return {
        category: entity
        for category, entity in targets.items()
        if isinstance(entity, str) and entity.startswith(f"{TODO_DOMAIN}.")
    }


def _idea_status(idea: dict[str, Any]) -> str:
    """Return the to-do status that matches an idea."""
    return NEEDS_ACTION if idea.get(ATTR_STATUS) == "active" else COMPLETED


def _same_text(first: str | None, second: str | None) -> bool:
    """Compare two item texts the way a person would."""
    return (first or "").strip().casefold() == (second or "").strip().casefold()


def subtask_text(parent: str, text: str) -> str:
    """Return the text a subtask shows on a list without subtasks."""
    return f"{' '.join(parent.split())}{SUBTASK_MARK}{text}"


def strip_subtask_mark(parent: str | None, summary: str) -> str:
    """Return the text of a subtask without the mark of its note."""
    if parent:
        prefix = f"{' '.join(parent.split())}{SUBTASK_MARK}".casefold()
        if summary.casefold().startswith(prefix) and summary[len(prefix) :].strip():
            return summary[len(prefix) :].strip()
    return summary


class TodoSyncManager:
    """Keeps every linked category in step with its to-do entities."""

    def __init__(
        self, hass: HomeAssistant, store: BrainstormStore, options: dict[str, Any]
    ) -> None:
        """Initialize the manager."""
        self.hass = hass
        self.store = store
        self.bring: BringSettings | None = bring_settings(options)
        self.targets = sync_targets(options)
        if self.bring is not None:
            # A Bring list is synced by the Bring setting, never twice
            bring_entities = {bring.entity_id for bring in bring_lists(hass)}
            self.targets = {
                category: entity
                for category, entity in self.targets.items()
                if entity not in bring_entities and category != self.bring.category
            }
        self._lock = asyncio.Lock()
        self._unsubs: list[Callable[[], None]] = []
        self._unsub_watch: Callable[[], None] | None = None
        self._watched: frozenset[str] = frozenset()
        self._pending_removals: list[tuple[str, str]] = []
        self._started = False
        self._started_at: datetime | None = None
        self._failed: set[str] = set()
        self._debouncer = Debouncer(
            hass,
            _LOGGER,
            cooldown=SYNC_COOLDOWN,
            immediate=False,
            function=self.async_sync,
        )

    @property
    def active(self) -> bool:
        """Return whether anything is linked."""
        return bool(self.targets) or self.bring is not None

    def _target_entities(self) -> set[str]:
        """Return the lists that may be synced now, read without changing anything."""
        entities = set(self.targets.values())
        if self.bring is not None:
            entities.update(b.entity_id for b in chosen_lists(self.hass, self.bring))
        return entities

    async def async_start(self) -> None:
        """Forget links of lists no longer chosen and start watching both sides."""
        await self._async_drop_stale_links()
        if not self.active:
            return
        self._unsubs.append(self.store.register_listener(self._schedule))
        self._unsubs.append(
            self.hass.bus.async_listen(EVENT_IDEA_DELETED, self._on_deleted)
        )
        if self.bring is not None:
            # A new or removed Bring list shows up in the entity registry
            self._unsubs.append(
                self.hass.bus.async_listen(
                    er.EVENT_ENTITY_REGISTRY_UPDATED, self._on_registry_changed
                )
            )
        self._unsubs.append(
            async_track_time_interval(self.hass, self._on_interval, SYNC_INTERVAL)
        )
        self._watch(self._target_entities())
        # The other integration may still be loading while Brainstorm starts
        self._unsubs.append(async_at_started(self.hass, self._on_started))

    @callback
    def async_stop(self) -> None:
        """Stop watching and drop a sync that was about to run."""
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        if self._unsub_watch is not None:
            self._unsub_watch()
            self._unsub_watch = None
        self._debouncer.async_shutdown()

    @callback
    def _watch(self, entities: set[str]) -> None:
        """Follow the state of the linked lists and of Bring's activity events."""
        watched = set(entities)
        if self.bring is not None:
            watched.update(
                bring_activity_entities(self.hass, chosen_lists(self.hass, self.bring))
            )
        if frozenset(watched) == self._watched:
            return
        if self._unsub_watch is not None:
            self._unsub_watch()
            self._unsub_watch = None
        self._watched = frozenset(watched)
        if watched:
            self._unsub_watch = async_track_state_change_event(
                self.hass, sorted(watched), self._on_list_changed
            )

    async def _async_drop_stale_links(self) -> None:
        """Remove links to lists that are no longer linked.

        Unlinking a list in the settings leaves its items alone.
        """
        entities = self._target_entities()
        stale = {
            idea[ATTR_ID]: None
            for idea in self.store.ideas
            if (link := idea.get(ATTR_TODO_LINK))
            and link.get(LINK_ENTITY) not in entities
        }
        if stale:
            await self.store.async_set_links(stale)

    @callback
    def _on_started(self, _hass: HomeAssistant) -> None:
        """Run the first sync once Home Assistant has started."""
        self._started = True
        self._started_at = dt_util.utcnow()
        self._schedule()

    @callback
    def _schedule(self, *_args: Any) -> None:
        """Run a sync soon, several changes in a row giving one sync."""
        if self._started:
            self._debouncer.async_schedule_call()

    @callback
    def _on_list_changed(self, _event: Event) -> None:
        """React to a change of a linked list."""
        self._schedule()

    @callback
    def _on_registry_changed(self, event: Event) -> None:
        """React to a Bring list that was added or removed."""
        if (event.data.get("entity_id") or "").startswith(f"{TODO_DOMAIN}."):
            self._schedule()

    @callback
    def _on_interval(self, _now: datetime) -> None:
        """Catch renames, which do not change the state of a list."""
        self._schedule()

    @callback
    def _on_deleted(self, event: Event) -> None:
        """Remove the item of a deleted idea from its list."""
        link = event.data.get(ATTR_TODO_LINK)
        if not link or not link.get(LINK_UID):
            return
        self._pending_removals.append((link[LINK_ENTITY], link[LINK_UID]))
        # Brought back, the idea gets a new item instead of completing itself
        deleted = self.store.deleted_idea(event.data.get(ATTR_ID) or "")
        if deleted is not None:
            deleted.pop(ATTR_TODO_LINK, None)
        self._schedule()

    def _parent_text(self, idea: dict[str, Any], target: SyncTarget) -> str | None:
        """Return the text of the note that marks a subtask on this list."""
        if target.parent_id is not None or not idea.get(ATTR_PARENT_ID):
            return None
        parent = self.store.get_idea(idea[ATTR_PARENT_ID])
        if parent is None or not parent.get(ATTR_TEXT, "").strip():
            return None
        return str(parent[ATTR_TEXT])

    def _list_text(self, idea: dict[str, Any], target: SyncTarget) -> str:
        """Return what an idea is called on the list of a target."""
        parent = self._parent_text(idea, target)
        text = str(idea[ATTR_TEXT])
        return subtask_text(parent, text) if parent else text

    def _new_parent(self, summary: str, target: SyncTarget) -> tuple[str | None, str]:
        """Return the note and the text of an item added on the list as a subtask."""
        if target.parent_id is not None or SUBTASK_MARK not in summary:
            return None, summary
        for idea in self.store.ideas:
            if (
                idea.get(ATTR_CATEGORY) == target.category
                and idea.get(ATTR_STATUS) == "active"
                and not idea.get(ATTR_BRING_LIST)
            ):
                text = strip_subtask_mark(idea.get(ATTR_TEXT), summary)
                if text != summary:
                    return idea[ATTR_ID], text
        return None, summary

    def _eligible(self, idea: dict[str, Any], target: SyncTarget) -> bool:
        """Return whether an idea belongs on the list of a target."""
        if (
            idea.get(ATTR_CATEGORY) != target.category
            or idea.get(ATTR_STATUS) == "archived"
            or idea.get(ATTR_BRING_LIST)
        ):
            return False
        if target.parent_id is not None and idea.get(ATTR_PARENT_ID) != target.parent_id:
            return False
        # Everyone who can open the other list sees it, like the to-do lists here
        return not self.store.privacy_enabled or self.store.is_shared_with_all(idea)

    async def _async_build_targets(self) -> list[SyncTarget]:
        """Return all targets, keeping the notes of the Bring lists up to date."""
        targets = [
            SyncTarget(category, entity_id)
            for category, entity_id in self.targets.items()
            if category in self.store.categories
        ]
        if self.bring is not None:
            lists = chosen_lists(self.hass, self.bring)
            notes = await async_ensure_list_notes(self.store, self.bring, lists)
            fallback = default_list(lists, self.bring)
            targets.extend(
                SyncTarget(
                    self.bring.category,
                    bring.entity_id,
                    notes[bring.entity_id],
                    adopts=fallback is not None
                    and bring.entity_id == fallback.entity_id,
                )
                for bring in lists
            )
        return targets

    async def async_sync(self) -> None:
        """Compare every linked list with Brainstorm once."""
        async with self._lock:
            removals, self._pending_removals = self._pending_removals, []
            for entity_id, uid in removals:
                await self._async_call(entity_id, "remove_item", {"item": [uid]})
            if self.bring is not None:
                done = done_to_archive(self.store, self.bring, dt_util.now())
                if done:
                    await self.store.async_archive_ideas(done)
            targets = await self._async_build_targets()
            entities = {target.entity_id for target in targets}
            self._watch(entities)
            for target in targets:
                try:
                    await self._async_sync_one(target, entities)
                except HomeAssistantError as err:
                    if self._in_startup_grace():
                        # The list is still loading; its first state syncs it
                        _LOGGER.debug(
                            "Category %s waits for %s: %s",
                            target.category,
                            target.entity_id,
                            err,
                        )
                        continue
                    if target.entity_id not in self._failed:
                        _LOGGER.warning(
                            "Could not sync category %s with %s: %s",
                            target.category,
                            target.entity_id,
                            err,
                        )
                    self._failed.add(target.entity_id)
                else:
                    self._failed.discard(target.entity_id)

    def _in_startup_grace(self) -> bool:
        """Return whether Home Assistant started only a few minutes ago."""
        return (
            self._started_at is not None
            and dt_util.utcnow() - self._started_at < STARTUP_GRACE
        )

    async def _async_get_items(self, entity_id: str) -> dict[str, dict[str, Any]]:
        """Return the items of a list by their ID."""
        if not list_available(self.hass, entity_id):
            raise HomeAssistantError(f"{entity_id} is not available")
        response = await self.hass.services.async_call(
            TODO_DOMAIN,
            "get_items",
            {"status": [NEEDS_ACTION, COMPLETED]},
            target={"entity_id": entity_id},
            blocking=True,
            return_response=True,
        )
        items = (response or {}).get(entity_id, {}).get("items", [])
        return {item["uid"]: item for item in items if item.get("uid")}

    async def _async_call(
        self, entity_id: str, service: str, data: dict[str, Any]
    ) -> None:
        """Change a list, logging instead of failing the whole sync."""
        try:
            await self.hass.services.async_call(
                TODO_DOMAIN,
                service,
                data,
                target={"entity_id": entity_id},
                blocking=True,
            )
        except (HomeAssistantError, vol.Invalid, ValueError) as err:
            _LOGGER.warning("%s on %s failed: %s", service, entity_id, err)

    def _due_data(self, entity_id: str, due: str | None) -> dict[str, Any]:
        """Return the due date fields a list understands for an idea's due time."""
        when = dt_util.parse_datetime(due) if due else None
        state = self.hass.states.get(entity_id)
        if when is None or state is None:
            return {}
        features = state.attributes.get(ATTR_SUPPORTED_FEATURES, 0)
        if features & TodoListEntityFeature.SET_DUE_DATETIME_ON_ITEM:
            return {"due_datetime": dt_util.as_local(when).isoformat()}
        if features & TodoListEntityFeature.SET_DUE_DATE_ON_ITEM:
            return {"due_date": dt_util.as_local(when).date().isoformat()}
        return {}

    async def _async_adopt(self, target: SyncTarget) -> None:
        """Hang the open ideas of the category that hang on nothing on this list."""
        for idea in list(self.store.ideas):
            if (
                idea.get(ATTR_CATEGORY) == target.category
                and not idea.get(ATTR_PARENT_ID)
                and not idea.get(ATTR_BRING_LIST)
                and idea.get(ATTR_STATUS) == "active"
            ):
                await self.store.async_update_idea(
                    idea[ATTR_ID], parent_id=target.parent_id, update_parent=True
                )

    async def _async_sync_one(self, target: SyncTarget, entities: set[str]) -> None:
        """Compare one list with its ideas and settle the differences."""
        entity_id = target.entity_id
        if target.adopts:
            await self._async_adopt(target)
        items = await self._async_get_items(entity_id)
        links: dict[str, dict[str, Any] | None] = {}
        specs: dict[str, str | None] = {}
        claimed: set[str] = set()
        # Alexa can write the same shopping item independently of Brainstorm.
        # Reserve each open name once, including writes still waiting for a UID.
        alexa = is_alexa_list(er.async_get(self.hass).async_get(entity_id))
        open_names: set[str] = set()

        def reserve_name(summary: str) -> bool:
            """Only Alexa lists treat open items with equal names as one."""
            if not alexa:
                return True
            name = summary.strip().casefold()
            if name in open_names:
                return False
            open_names.add(name)
            return True

        to_add: list[dict[str, Any]] = []
        renamed: list[str] = []
        # Items of ideas ticked off, which a new idea with the same text takes over
        bought: dict[str, tuple[str, str]] = {}

        for idea in list(self.store.ideas):
            link = idea.get(ATTR_TODO_LINK)
            linked_here = bool(link) and link.get(LINK_ENTITY) == entity_id
            if not self._eligible(idea, target):
                if linked_here:
                    # Moved to another list, made private or archived
                    if link.get(LINK_UID) in items:
                        await self._async_call(
                            entity_id, "remove_item", {"item": [link[LINK_UID]]}
                        )
                    links[idea[ATTR_ID]] = None
                continue
            if link and not linked_here:
                # Moved over from another linked list, which must let it go
                if link.get(LINK_ENTITY) in entities and link.get(LINK_UID):
                    await self._async_call(
                        link[LINK_ENTITY], "remove_item", {"item": [link[LINK_UID]]}
                    )
                links[idea[ATTR_ID]] = link = None
            if not link:
                if idea.get(ATTR_STATUS) == "active":
                    to_add.append(idea)
                continue
            uid = link.get(LINK_UID)
            if uid is None:
                # Added before, but the list had not shown the new item yet
                shown = link.get(LINK_SUMMARY) or self._list_text(idea, target)
                match = self._find_unclaimed(items, claimed, shown)
                if match is None:
                    reserve_name(shown)
                    continue
                uid = match
                link = {**link, LINK_UID: uid}
            if uid not in items:
                # Removed on the list, which shopping lists do with what was bought
                if idea.get(ATTR_STATUS) == "active":
                    await self.store.async_update_idea(idea[ATTR_ID], status="completed")
                links[idea[ATTR_ID]] = None
                continue
            claimed.add(uid)
            if idea.get(ATTR_STATUS) != "active":
                bought.setdefault(idea[ATTR_TEXT].strip().casefold(), (idea[ATTR_ID], uid))
            new_link = await self._async_settle(target, idea, link, items[uid])
            links[idea[ATTR_ID]] = new_link
            if new_link[LINK_STATUS] == NEEDS_ACTION:
                reserve_name(new_link[LINK_SUMMARY])
            specs[idea[ATTR_ID]] = items[uid].get("description")
            if new_link[LINK_SUMMARY] != (items[uid].get("summary") or ""):
                renamed.append(idea[ATTR_ID])

        for idea in to_add:
            shown = self._list_text(idea, target)
            if not reserve_name(shown):
                continue
            # An item bought before comes back instead of being added twice
            match = (
                self._find_unclaimed(items, claimed, shown, NEEDS_ACTION)
                or self._find_unclaimed(items, claimed, shown, COMPLETED)
                or self._find_unclaimed(items, claimed, idea[ATTR_TEXT], NEEDS_ACTION)
            )
            previous = bought.pop(idea[ATTR_TEXT].strip().casefold(), None)
            if match is None and previous is not None:
                # The new idea takes the item over, the old one stays ticked off
                links[previous[0]] = None
                match = previous[1]
            if match is not None:
                claimed.add(match)
                # Coupled for the first time, the spelling on the list wins
                link = self._link(entity_id, items[match], idea.get(ATTR_DUE))
                link[LINK_SUMMARY] = shown
                links[idea[ATTR_ID]] = await self._async_settle(
                    target, idea, link, items[match]
                )
                specs[idea[ATTR_ID]] = items[match].get("description")
                continue
            await self._async_call(
                entity_id,
                "add_item",
                {"item": shown, **self._due_data(entity_id, idea.get(ATTR_DUE))},
            )
            links[idea[ATTR_ID]] = {
                LINK_ENTITY: entity_id,
                LINK_UID: None,
                LINK_SUMMARY: shown,
                LINK_STATUS: NEEDS_ACTION,
                LINK_DUE: idea.get(ATTR_DUE),
            }

        pending = [
            idea_id
            for idea_id, link in links.items()
            if link and link.get(LINK_UID) is None
        ]
        if pending or renamed:
            # Most lists show a new item at once, which gives it its ID now.
            # Bring! gives a renamed item a new ID, found the same way; its
            # old ID stays claimed, so the old name is not taken in as new.
            fresh = await self._async_get_items(entity_id)
            new_items = {u: i for u, i in fresh.items() if u not in items}
            for idea_id in renamed:
                link = links[idea_id]
                if link and link[LINK_UID] not in fresh:
                    link[LINK_UID] = None
                    pending.append(idea_id)
            for idea_id in pending:
                link = links[idea_id]
                match = self._find_unclaimed(new_items, claimed, link[LINK_SUMMARY])
                if match is not None:
                    claimed.add(match)
                    link[LINK_UID] = match

        # What is left on the list is new there and becomes an idea
        for uid, item in items.items():
            if uid in claimed or item.get("status") != NEEDS_ACTION:
                continue
            if not (item.get("summary") or "").strip():
                continue
            if not reserve_name(item["summary"]):
                continue
            parent_id, text = self._new_parent(item["summary"], target)
            idea = await self.store.async_add_idea(
                text=text,
                category=target.category,
                parent_id=parent_id or target.parent_id,
                source=SOURCE_TODO_SYNC,
                verbatim=True,
                shares={SHARE_ALL: SHARE_EDIT} if self.store.privacy_enabled else None,
            )
            links[idea[ATTR_ID]] = self._link(entity_id, item, idea.get(ATTR_DUE))
            specs[idea[ATTR_ID]] = item.get("description")

        fields: dict[str, dict[str, Any]] = {}
        for idea_id, link in links.items():
            if self.store.get_idea(idea_id) is None:
                continue
            fields[idea_id] = {ATTR_TODO_LINK: link}
            if link is None:
                fields[idea_id][ATTR_SPEC] = None
            elif idea_id in specs:
                fields[idea_id][ATTR_SPEC] = (specs[idea_id] or "").strip() or None
        await self.store.async_set_fields(fields)

    @staticmethod
    def _find_unclaimed(
        items: dict[str, dict[str, Any]],
        claimed: set[str],
        text: str,
        status: str | None = None,
    ) -> str | None:
        """Return an item with this text that no idea is linked to yet."""
        for uid, item in items.items():
            if uid in claimed or not _same_text(item.get("summary"), text):
                continue
            if status is None or item.get("status") == status:
                return uid
        return None

    @staticmethod
    def _link(
        entity_id: str, item: dict[str, Any], due: str | None
    ) -> dict[str, Any]:
        """Return a link that records what the list says about an item now."""
        return {
            LINK_ENTITY: entity_id,
            LINK_UID: item["uid"],
            LINK_SUMMARY: item.get("summary") or "",
            LINK_STATUS: item.get("status") or NEEDS_ACTION,
            LINK_DUE: due,
        }

    async def _async_settle(
        self,
        target: SyncTarget,
        idea: dict[str, Any],
        link: dict[str, Any],
        item: dict[str, Any],
    ) -> dict[str, Any]:
        """Bring an idea and its item together, a change on the list winning."""
        entity_id = target.entity_id
        summary = item.get("summary") or ""
        status = item.get("status") or NEEDS_ACTION
        text_on_list = summary != link.get(LINK_SUMMARY)
        status_on_list = status != link.get(LINK_STATUS)

        text = strip_subtask_mark(self._parent_text(idea, target), summary)
        new_text = text if text_on_list and text.strip() else None
        new_status = None
        if status_on_list and status != _idea_status(idea):
            new_status = "completed" if status == COMPLETED else "active"
        if new_text is not None and new_text == idea[ATTR_TEXT]:
            new_text = None
        if new_text is not None or new_status is not None:
            idea = await self.store.async_update_idea(
                idea[ATTR_ID], text=new_text, status=new_status
            ) or idea

        update: dict[str, Any] = {}
        shown = self._list_text(idea, target)
        if shown != summary and not text_on_list:
            update["rename"] = shown
        if _idea_status(idea) != status and not status_on_list:
            update["status"] = _idea_status(idea)
        due = idea.get(ATTR_DUE)
        if due and due != link.get(LINK_DUE):
            update.update(self._due_data(entity_id, due))
        if update:
            await self._async_call(
                entity_id, "update_item", {"item": item["uid"], **update}
            )
        return {
            LINK_ENTITY: entity_id,
            LINK_UID: item["uid"],
            LINK_SUMMARY: update.get("rename", summary),
            LINK_STATUS: update.get("status", status),
            LINK_DUE: due,
        }

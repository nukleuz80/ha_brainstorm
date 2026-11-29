"""Turn low batteries into Brainstorm tasks that tick themselves off."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.const import (
    ATTR_DEVICE_CLASS,
    EVENT_HOMEASSISTANT_STARTED,
    EVENT_STATE_CHANGED,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import (
    CALLBACK_TYPE,
    CoreState,
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util

from .const import (
    ATTR_BATTERY,
    ATTR_BATTERY_DONE,
    ATTR_BATTERY_JUMPS,
    ATTR_DESCRIPTION,
    ATTR_ID,
    ATTR_STATUS,
    CONF_BATTERY_CATEGORY,
    CONF_BATTERY_ENABLED,
    CONF_BATTERY_EXCLUDE,
    CONF_BATTERY_NOTES,
    CONF_BATTERY_NOTES_REPLACED,
    CONF_BATTERY_PHONES,
    CONF_BATTERY_THRESHOLD,
    DEFAULT_BATTERY_THRESHOLD,
    EVENT_IDEA_COMPLETED,
    SHARE_ALL,
    SHARE_EDIT,
    SOURCE_BATTERY,
)
from .battery_notes import async_mark_replaced, battery_type
from .languages import get_pack

if TYPE_CHECKING:
    from .store import BrainstormStore

_LOGGER = logging.getLogger(__name__)

BATTERY_DOMAINS = ("sensor", "binary_sensor")
# A level must rise this far above the threshold to count as a new battery
RECOVER_MARGIN = 10
# A battery must stay low this long before it gets a task: some sensors send a
# single wrong level now and then, and the next report an hour later is fine
CONFIRM_DELAY = timedelta(hours=3)
# How often a battery with a task may look good and then low again before the
# task says that the sensor jumps, like an Aqara contact at 19 % and 42 %
JUMPS_FOR_HINT = 2
# A good level must also last that long before a task counts as done, unless it is
# clearly a fresh battery: an Aqara door contact took turns at 19 % and 42 % and
# had its task ticked off 25 minutes after it was made (v1.30.3)
NEW_BATTERY_LEVEL = 90
_NAME_SUFFIXES = (" battery level", " battery", " batterie", " akku", " batteriestand")


def is_battery_state(state: State | None) -> bool:
    """Return whether a state belongs to a battery sensor."""
    return (
        state is not None
        and state.domain in BATTERY_DOMAINS
        and state.attributes.get(ATTR_DEVICE_CLASS) == "battery"
    )


def battery_level(state: State) -> float | None:
    """Return the level of a percentage battery sensor, if it reports one."""
    if state.domain != "sensor":
        return None
    try:
        return float(state.state)
    except (TypeError, ValueError):
        return None


def battery_status(state: State, threshold: int) -> bool | None:
    """Return True for a low, False for a good battery, None while unclear.

    A level between the threshold and the margin above it keeps the last
    status, so a battery around the threshold does not toggle a task.
    """
    if state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
        return None
    if state.domain == "binary_sensor":
        return state.state == STATE_ON
    level = battery_level(state)
    if level is None:
        return None
    if level <= threshold:
        return True
    if level >= threshold + RECOVER_MARGIN:
        return False
    return None


class BatteryWatcher:
    """Create a task for every low battery and tick it off once it is replaced."""

    def __init__(
        self, hass: HomeAssistant, store: BrainstormStore, options: dict[str, Any]
    ) -> None:
        """Remember the settings."""
        self.hass = hass
        self.store = store
        self.enabled = bool(options.get(CONF_BATTERY_ENABLED, False))
        self.threshold = int(
            options.get(CONF_BATTERY_THRESHOLD, DEFAULT_BATTERY_THRESHOLD)
        )
        self.category = (options.get(CONF_BATTERY_CATEGORY) or "").strip()
        self.exclude = set(options.get(CONF_BATTERY_EXCLUDE) or [])
        self.phones = bool(options.get(CONF_BATTERY_PHONES, False))
        # Battery Notes: name the type and report a battery ticked off as new
        self.notes = bool(options.get(CONF_BATTERY_NOTES, True))
        self.notes_replaced = self.notes and bool(
            options.get(CONF_BATTERY_NOTES_REPLACED, True)
        )
        self._unsubs: list[CALLBACK_TYPE] = []
        # One check per battery at a time: sensors of one device often report
        # together, and each would otherwise add a task before the first is saved
        self._locks: dict[str, asyncio.Lock] = {}
        # Since when a battery without a task has been low, and its re-check
        self._low_since: dict[str, datetime] = {}
        self._timers: dict[str, CALLBACK_TYPE] = {}
        # Since when a battery with a task has looked good again, and its re-check
        self._good_since: dict[str, datetime] = {}
        self._good_timers: dict[str, CALLBACK_TYPE] = {}
        # Per battery with a task: how often it jumped back and its lowest and
        # highest level meanwhile
        self._jumps: dict[str, int] = {}
        self._range: dict[str, tuple[float, float]] = {}
        self._unsub_started: CALLBACK_TYPE | None = None

    async def async_start(self) -> None:
        """Watch battery sensors, starting with a full check once HA runs."""
        if not self.enabled:
            return
        self._unsubs.append(
            self.hass.bus.async_listen(
                EVENT_STATE_CHANGED,
                self._handle_state_change,
                event_filter=self._is_watched_event,
            )
        )
        if self.notes_replaced:
            self._unsubs.append(
                self.hass.bus.async_listen(EVENT_IDEA_COMPLETED, self._handle_completed)
            )
        if self.hass.state is CoreState.running:
            await self.async_check_all()
        else:
            # Sensors only report their level once their integrations are up
            self._unsub_started = self.hass.bus.async_listen_once(
                EVENT_HOMEASSISTANT_STARTED, self._handle_started
            )

    @callback
    def async_stop(self) -> None:
        """Stop watching."""
        while self._unsubs:
            self._unsubs.pop()()
        while self._timers:
            self._timers.popitem()[1]()
        while self._good_timers:
            self._good_timers.popitem()[1]()
        self._low_since.clear()
        self._good_since.clear()
        if self._unsub_started is not None:
            self._unsub_started()
            self._unsub_started = None

    async def _handle_started(self, _event: Event) -> None:
        """Check all batteries once Home Assistant has started."""
        # The listener is gone once it fired, so it must not be removed on stop
        self._unsub_started = None
        await self.async_check_all()

    async def _handle_completed(self, event: Event) -> None:
        """Tell Battery Notes about a battery task ticked off by hand."""
        key = event.data.get(ATTR_BATTERY)
        if not key or event.data.get(ATTR_BATTERY_DONE):
            # Closed by the sensor itself: Battery Notes sees the new level too
            return
        if await async_mark_replaced(self.hass, str(key), event.context):
            _LOGGER.info("Battery Notes told about the new battery of %s", key)

    @callback
    def _is_watched_event(self, data: EventStateChangedData) -> bool:
        """Only let battery sensors through, as this runs for every change."""
        return is_battery_state(data["new_state"])

    async def _handle_state_change(self, event: Event[EventStateChangedData]) -> None:
        """React to a battery sensor that changed."""
        groups = self._groups()
        key = self._key(event.data["entity_id"])
        if key in groups:
            await self._async_check(key, groups[key])

    def _key(self, entity_id: str) -> str:
        """Return the device a battery sensor belongs to, or the sensor itself.

        Integrations like Battery Notes add more sensors for the same battery,
        and one device must not get a task per sensor.
        """
        entry = er.async_get(self.hass).async_get(entity_id)
        if entry is not None and entry.device_id:
            return f"device:{entry.device_id}"
        return entity_id

    def _groups(self) -> dict[str, list[State]]:
        """Return the battery sensors per device, without the devices left out."""
        registry = er.async_get(self.hass)
        groups: dict[str, list[State]] = {}
        skipped: set[str] = set()
        for state in self.hass.states.async_all(BATTERY_DOMAINS):
            if not is_battery_state(state):
                continue
            key = self._key(state.entity_id)
            groups.setdefault(key, []).append(state)
            entry = registry.async_get(state.entity_id)
            # Leaving out one sensor leaves out its whole device
            if state.entity_id in self.exclude or (
                # Phones and tablets are charged every day, not replaced
                not self.phones and entry is not None and entry.platform == "mobile_app"
            ):
                skipped.add(key)
        return {key: states for key, states in groups.items() if key not in skipped}

    async def async_check_all(self) -> None:
        """Check every battery, for example after a restart."""
        groups = self._groups()
        await self._async_close_duplicates()
        for key, states in groups.items():
            await self._async_check(key, states)
        # A task for a battery left out or removed has no one to close it
        for idea in self._open_tasks():
            if idea[ATTR_BATTERY] not in groups:
                await self.store.async_set_fields({idea[ATTR_ID]: {ATTR_BATTERY_DONE: True}})

    def _open_tasks(self) -> list[dict[str, Any]]:
        """Return the battery tasks whose battery was not replaced yet."""
        return [
            idea
            for idea in self.store.ideas
            if idea.get(ATTR_BATTERY) and not idea.get(ATTR_BATTERY_DONE)
        ]

    async def _async_close_duplicates(self) -> None:
        """Close extra open tasks for the same battery, keeping the oldest.

        Before v1.13.24, sensors reporting together could add one task each.
        """
        seen: set[str] = set()
        for idea in sorted(
            self._open_tasks(), key=lambda item: str(item.get("created_at") or "")
        ):
            key = idea[ATTR_BATTERY]
            if key not in seen:
                seen.add(key)
                continue
            # Closed first, so ticking it off is not reported to Battery Notes
            await self.store.async_set_fields({idea[ATTR_ID]: {ATTR_BATTERY_DONE: True}})
            if idea.get(ATTR_STATUS) == "active":
                await self.store.async_update_idea(idea[ATTR_ID], status="completed")
            _LOGGER.info("Duplicate battery task %s for %s closed", idea[ATTR_ID], key)

    async def _async_check(self, key: str, states: list[State]) -> None:
        """Create or close the task for one battery, one check at a time."""
        lock = self._locks.setdefault(key, asyncio.Lock())
        async with lock:
            await self._async_check_locked(key, states)

    async def _async_check_locked(self, key: str, states: list[State]) -> None:
        """Create or close the task for one battery.

        A device is low while any of its sensors says so, and only counts as
        having a new battery when none does and at least one says it is good.
        A device with a level only trusts a level for that: some weak flags
        report "off" on an empty battery, and after a radio gap they come back
        before the level does.
        """
        statuses = [battery_status(state, self.threshold) for state in states]
        low_states = [state for state, low in zip(states, statuses) if low]
        levels = [
            (state, low)
            for state, low in zip(states, statuses)
            if state.domain == "sensor"
        ] or list(zip(states, statuses))
        if not low_states and any(
            state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN)
            for state, _low in levels
        ):
            # A good level again before the low one was confirmed: just a blip
            self._forget_low(key)
        if low_states:
            low = True
        elif any(low is False for _state, low in levels):
            low = False
        else:
            # Back in the gap above the threshold or gone: the good level did not last
            self._forget_good(key)
            return
        task = next(
            (idea for idea in self._open_tasks() if idea[ATTR_BATTERY] == key), None
        )
        if task is None:
            self._jumps.pop(key, None)
            self._range.pop(key, None)
        else:
            self._remember_range(key, [state for state, _low in levels])
            if low and key in self._good_since:
                # Good for a while and low again before it counted: a jump
                await self._async_note_jump(key, task)
        if low or task is None:
            self._forget_good(key)
        if low and task is None:
            if not self._low_confirmed(key, low_states):
                return
            # A level says more than a weak flag
            state = min(
                low_states,
                key=lambda item: (battery_level(item) is None, battery_level(item) or 0),
            )
            await self._async_create(key, state)
        elif not low and task is not None:
            if not self._good_confirmed(
                key, [state for state, is_low in levels if is_low is False]
            ):
                return
            # A new battery: tick the task off, or just close the case if done.
            # Closed first, so ticking it off is not reported as done by hand.
            await self.store.async_set_fields(
                {task[ATTR_ID]: {ATTR_BATTERY_DONE: True}}
            )
            if task.get(ATTR_STATUS) == "active":
                await self.store.async_update_idea(task[ATTR_ID], status="completed")

    def _remember_range(self, key: str, states: list[State]) -> None:
        """Keep the lowest and highest level of a battery with a task."""
        values = [level for state in states if (level := battery_level(state)) is not None]
        if not values:
            return
        lowest, highest = self._range.get(key, (min(values), max(values)))
        self._range[key] = (min(lowest, *values), max(highest, *values))

    async def _async_note_jump(self, key: str, task: dict[str, Any]) -> None:
        """Count a jump and, once it keeps happening, say so in the task."""
        jumps = self._jumps[key] = self._jumps.get(key, 0) + 1
        if jumps < JUMPS_FOR_HINT or task.get(ATTR_BATTERY_JUMPS):
            return
        pack = get_pack(self.hass.config.language)
        lowest, highest = self._range.get(key, (None, None))
        if lowest is not None and highest is not None and highest > lowest:
            hint = pack.msg(
                "battery_jumps_range", low=round(lowest), high=round(highest)
            )
        else:
            hint = pack.msg("battery_jumps")
        old = (task.get(ATTR_DESCRIPTION) or "").strip()
        await self.store.async_set_fields({task[ATTR_ID]: {ATTR_BATTERY_JUMPS: True}})
        await self.store.async_update_idea(
            task[ATTR_ID],
            description=f"{old}\n\n{hint}" if old else hint,
            update_description=True,
        )
        _LOGGER.info("Battery of %s keeps jumping, hint added to its task", key)

    def _low_confirmed(self, key: str, low_states: list[State]) -> bool:
        """Return whether a battery has been low long enough for a task.

        Until then, a re-check is planned for when it would be.
        """
        since = self._low_since.setdefault(
            key, min(state.last_changed for state in low_states)
        )
        waited = dt_util.utcnow() - since
        if waited >= CONFIRM_DELAY:
            self._forget_low(key)
            return True
        if key not in self._timers:
            self._timers[key] = async_call_later(
                self.hass, CONFIRM_DELAY - waited, self._recheck_factory(key)
            )
        return False

    def _good_confirmed(self, key: str, good_states: list[State]) -> bool:
        """Return whether a battery has looked good long enough to be a new one.

        A fresh battery counts at once. Until then, a re-check is planned.
        """
        if any(
            (battery_level(state) or 0) >= NEW_BATTERY_LEVEL for state in good_states
        ):
            self._forget_good(key)
            return True
        # From when this check first saw it good: a level that read 60 % for days
        # beside a weak flag that just went off says nothing about the new battery
        since = self._good_since.setdefault(key, dt_util.utcnow())
        waited = dt_util.utcnow() - since
        if waited >= CONFIRM_DELAY:
            self._forget_good(key)
            return True
        if key not in self._good_timers:
            self._good_timers[key] = async_call_later(
                self.hass,
                CONFIRM_DELAY - waited,
                self._recheck_factory(key, self._good_timers),
            )
        return False

    def _forget_good(self, key: str) -> None:
        """Drop the wait for a battery that is low again or has no task."""
        self._good_since.pop(key, None)
        if (cancel := self._good_timers.pop(key, None)) is not None:
            cancel()

    def _recheck_factory(
        self, key: str, timers: dict[str, CALLBACK_TYPE] | None = None
    ) -> Any:
        """Return the re-check of one battery once its wait is over."""
        pending = self._timers if timers is None else timers

        async def _recheck(_now: datetime) -> None:
            pending.pop(key, None)
            groups = self._groups()
            if key in groups:
                await self._async_check(key, groups[key])
            else:
                # Left out or removed meanwhile: an old wait must not count later
                self._forget_low(key)
                self._forget_good(key)

        return _recheck

    def _forget_low(self, key: str) -> None:
        """Drop the wait for a battery that is no longer low."""
        self._low_since.pop(key, None)
        if (cancel := self._timers.pop(key, None)) is not None:
            cancel()

    async def _async_create(self, key: str, state: State) -> None:
        """Add the task for a low battery."""
        pack = get_pack(self.hass.config.language)
        name = self.device_name(state)
        level = battery_level(state)
        kind = battery_type(self.hass, key) if self.notes else None
        if kind is not None and level is not None:
            text = pack.msg(
                "battery_task_level_type",
                name=name,
                level=round(level),
                battery=kind.label,
            )
        elif kind is not None:
            text = pack.msg("battery_task_type", name=name, battery=kind.label)
        elif level is not None:
            text = pack.msg("battery_task_level", name=name, level=round(level))
        else:
            text = pack.msg("battery_task", name=name)
        idea = await self.store.async_add_idea(
            text=text,
            category=self.category or None,
            source=SOURCE_BATTERY,
            verbatim=True,
            shares={SHARE_ALL: SHARE_EDIT} if self.store.privacy_enabled else None,
        )
        await self.store.async_set_fields({idea[ATTR_ID]: {ATTR_BATTERY: key}})
        _LOGGER.info("Battery task added for %s", state.entity_id)

    def device_name(self, state: State) -> str:
        """Return the name of the device the battery is in."""
        entry = er.async_get(self.hass).async_get(state.entity_id)
        if entry is not None and entry.device_id:
            device = dr.async_get(self.hass).async_get(entry.device_id)
            if device is not None and (device.name_by_user or device.name):
                return str(device.name_by_user or device.name)
        name = str(state.name)
        lowered = name.casefold()
        for suffix in _NAME_SUFFIXES:
            if lowered.endswith(suffix) and len(name) > len(suffix):
                return name[: -len(suffix)].strip()
        return name

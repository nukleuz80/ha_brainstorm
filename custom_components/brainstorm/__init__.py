"""Brainstorm Hub custom component for Home Assistant."""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse, callback
from homeassistant.exceptions import (
    ConfigEntryNotReady,
    HomeAssistantError,
    ServiceValidationError,
)
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration
from homeassistant.util import dt as dt_util

from .ai import AIUnavailableError
from .assist import async_register_intents, async_remove_intents
from .alexa_skill import AlexaSkill
from .attachments import AttachmentCleaner, async_register_views
from .battery import BatteryWatcher
from .calendar_sync import CalendarSync
from .choreops import ChoreOpsBridge
from .bring import (
    async_batteries_to_bring,
    BRING_MESSAGES,
    BringSendError,
    async_send_to_bring,
    bring_message_target,
)
from .const import (
    SENTENCE_TEST_AUTO,
    SENTENCE_TEST_MODES,
    SERVICE_DAILY_OVERVIEW,
    SERVICE_DONE_BY_TEXT,
    SERVICE_TEST_SENTENCE,
    ATTR_CALENDAR,
    ATTR_CATEGORY,
    CONF_CHOREOPS_ENABLED,
    CONF_CHOREOPS_POINTS,
    CONF_CHOREOPS_STREAK_BONUS,
    DEFAULT_CHOREOPS_POINTS,
    DEFAULT_CHOREOPS_STREAK_BONUS,
    ATTR_COLOR,
    ATTR_ASSIGNEE,
    ATTR_LANGUAGE,
    ATTR_DEVICE,
    ATTR_DUE,
    ATTR_ECHOS,
    ATTR_ICON,
    ATTR_ID,
    ATTR_ORDER,
    ATTR_PARENT_ID,
    ATTR_PARSE_DUE,
    ATTR_VERBATIM,
    ATTR_PRIORITY,
    ATTR_RESULT,
    ATTR_DESCRIPTION,
    ATTR_IN_PROGRESS,
    ATTR_MARKERS,
    ATTR_PROGRESS,
    ATTR_LINKS,
    ATTR_FRAME,
    ATTR_NUMBERING,
    ATTR_REPEAT,
    ATTR_CALLOUT,
    CALLOUT_MAX_LENGTH,
    FRAME_MAX_LENGTH,
    NUMBERING_STYLES,
    REPEAT_RULES,
    ATTR_ROTATION,
    ATTR_MY_DAY,
    ATTR_SNOOZED,
    ATTR_HABIT,
    MY_DAY_PARTS,
    ROTATION_MAX_PEOPLE,
    ROTATION_MODES,
    SORT_KEYS,
    REACTIONS,
    VOTING_MAX_VOTES,
    LINK_LABEL_MAX_LENGTH,
    LINKS_MAX_COUNT,
    ATTR_SHAPE,
    ATTR_REMINDED_AT,
    ATTR_RESET,
    ATTR_SOURCE,
    ATTR_STATUS,
    ATTR_TAGS,
    ATTR_TEXT,
    ATTR_TRIGGER,
    ATTR_PLACE,
    ATTR_ZONE,
    DOMAIN,
    PLATFORMS,
    RESULT_MAX_LENGTH,
    DESCRIPTION_MAX_LENGTH,
    MARKERS,
    NODE_SHAPES,
    PROGRESS_STEPS,
    SERVICE_REORDER_IDEAS,
    SERVICE_SORT_CHILDREN,
    SERVICE_TRACK_TIME,
    SERVICE_REACT,
    SERVICE_VOTE,
    SERVICE_START_VOTING,
    SERVICE_END_VOTING,
    SERVICE_ADD_COMMENT,
    SERVICE_DELETE_COMMENT,
    SERVICE_GROUP_IDEAS,
    SERVICE_MOVE_BRANCH,
    SERVICE_SEND_REWARD_TO_CHOREOPS,
    SERVICE_START_ROUND,
    SERVICE_END_ROUND,
    ROUND_MAX_MINUTES,
    COMMENT_MAX_LENGTH,
    SERVICE_IMPORT_OUTLINE,
    SERVICE_IMPORT_RECIPE,
    SERVICE_IMPORT_MEALPLAN,
    CONF_MEALIE_CATEGORY,
    CONF_MEALIE_DAYS,
    SERVICE_CREATE_FROM_TEMPLATE,
    SERVICE_DELETE_DONE,
    SERVICE_DELETE_TEMPLATE,
    SERVICE_SAVE_TEMPLATE,
    TEMPLATE_NAME_MAX,
    SERVICE_SET_CATEGORY_STYLE,
    SHARE_EDIT,
    SHARE_VIEW,
    VOICE_MODE_NATIVE,
)
from .map_sources import SourceError
from .outline import OUTLINE_FORMATS, OutlineError, parse_outline
from .recipe import ERR_NO_RECIPE, async_recipe_from_url, recipe_nodes
from .mealie import DEFAULT_MEALIE_DAYS, MEALIE_DAYS_MAX, async_import_mealplan
from .echo_locks import EchoLockManager
from .frontend import async_register_frontend
from .llm_api import async_register_llm_api
from .reminders import ReminderManager, build_reminder_request, find_mentions
from .repairs import async_check_issues, async_delete_issues
from .sensor_rules import SensorRuleWatcher
from .waste import WasteWatcher
from .mail import MailWatcher
from .telegram import TelegramWatcher
from .whatsapp import WhatsAppWatcher
from . import voice_dialog, voice_done
from .daily_overview import daily_overview
from .languages import get_pack
from .store import BrainstormConfigEntry, BrainstormStore, get_loaded_store
from .todo_sync import TodoSyncManager
from .websocket import async_register_commands

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

SERVICE_MAKE_PLAN = "make_plan"
SERVICE_ADD_IDEA = "add_idea"
SERVICE_ADD_FROM_SPEECH = "add_from_speech"
SERVICE_SEND_TO_CHOREOPS = "send_to_choreops"
SERVICE_UPDATE_IDEA = "update_idea"
SERVICE_DELETE_IDEA = "delete_idea"
SERVICE_RESTORE_IDEA = "restore_idea"
SERVICE_GET_IDEAS = "get_ideas"
SERVICE_SHARE = "share"
SERVICE_ADD_CATEGORY = "add_category"
SERVICE_REMOVE_CATEGORY = "remove_category"
SERVICE_RENAME_CATEGORY = "rename_category"
SERVICE_EXPORT_MARKDOWN = "export_markdown"
SERVICE_GET_ANNOUNCEMENT = "get_announcement"
SERVICE_EXPORT_JSON = "export_json"
SERVICE_IMPORT_JSON = "import_json"
SERVICE_BRING_MESSAGE = "bring_message"
SERVICE_SEND_TO_BRING = "send_to_bring"
SERVICE_BATTERIES_TO_BRING = "batteries_to_bring"

SERVICE_BRING_MESSAGE_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_ID): cv.string,
        vol.Required("message"): vol.In(BRING_MESSAGES),
    }
)

SERVICE_BATTERIES_TO_BRING_SCHEMA = vol.Schema({vol.Optional("list"): cv.entity_id})

SERVICE_SEND_TO_BRING_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_ID): cv.string,
        vol.Optional("list"): cv.entity_id,
        vol.Optional("items"): vol.All(cv.ensure_list, [cv.string]),
    }
)

SERVICE_EXPORT_JSON_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_CATEGORY): cv.string,
        vol.Optional("path"): cv.string,
    }
)

SERVICE_IMPORT_JSON_SCHEMA = vol.Schema(
    {
        vol.Optional("data"): dict,
        vol.Optional("path"): cv.string,
    }
)

SERVICE_GET_ANNOUNCEMENT_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_CATEGORY): vol.Any(None, cv.string),
        vol.Optional(ATTR_DEVICE): vol.Any(None, cv.string),
    }
)

IDEA_TEXT = vol.All(cv.string, str.strip, vol.Length(min=1))
IDEA_REPEAT = vol.Any(None, "", vol.In(REPEAT_RULES))

SERVICE_MAKE_PLAN_SCHEMA = vol.Schema(
    {
        vol.Required("idea_id"): cv.string,
        vol.Optional("start"): cv.date,
        vol.Exclusive("end", "duration"): cv.date,
        vol.Exclusive("weeks", "duration"): vol.All(cv.positive_int, vol.Range(1, 52)),
        vol.Optional(ATTR_LANGUAGE): cv.string,
    }
)

SERVICE_ADD_IDEA_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_TEXT): IDEA_TEXT,
        vol.Optional(ATTR_REPEAT): IDEA_REPEAT,
        vol.Optional(ATTR_CATEGORY): vol.Any(None, cv.string),
        vol.Optional(ATTR_PRIORITY): vol.Any(None, cv.string),
        vol.Optional(ATTR_SOURCE): cv.string,
        vol.Optional(ATTR_DEVICE): vol.Any(None, cv.string),
        vol.Optional(ATTR_TAGS): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional(ATTR_PARENT_ID): vol.Any(None, cv.string),
        vol.Optional(ATTR_DUE): vol.Any(None, cv.datetime),
        vol.Optional(ATTR_PARSE_DUE): cv.boolean,
        vol.Optional(ATTR_VERBATIM): cv.boolean,
        vol.Optional(ATTR_ASSIGNEE): vol.Any(None, cv.entity_id),
        vol.Optional(ATTR_PLACE): vol.Any(None, "", cv.entity_domain("zone")),
        vol.Optional(ATTR_ZONE): vol.Any(None, cv.entity_id),
        vol.Optional(ATTR_TRIGGER): {
            vol.Required("zone"): cv.entity_id,
            vol.Required("person"): vol.Any(None, cv.entity_id),
        },
        vol.Optional(ATTR_LANGUAGE): vol.Any(None, cv.string),
        vol.Optional(ATTR_DESCRIPTION): vol.Any(
            None, vol.All(cv.string, vol.Length(max=DESCRIPTION_MAX_LENGTH))
        ),
        vol.Optional(ATTR_SNOOZED): vol.Any(None, "", cv.date),
    },
    extra=vol.ALLOW_EXTRA,
)

SERVICE_ADD_FROM_SPEECH_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_TEXT): vol.All(cv.string, vol.Length(min=1, max=4000)),
        vol.Optional(ATTR_CATEGORY): vol.Any(None, cv.string),
        vol.Optional(ATTR_DEVICE): vol.Any(None, cv.string),
        vol.Optional(ATTR_LANGUAGE): vol.Any(None, cv.string),
    }
)

SERVICE_SEND_TO_CHOREOPS_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_ID): cv.string,
        vol.Optional("points"): vol.All(vol.Coerce(int), vol.Range(min=0, max=10000)),
        vol.Optional("user"): vol.Any(None, cv.string),
    }
)

SERVICE_SEND_REWARD_TO_CHOREOPS_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_ID): cv.string,
        vol.Required("cost"): vol.All(vol.Coerce(int), vol.Range(min=0, max=100000)),
        vol.Optional("users"): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional("name"): vol.All(cv.string, vol.Length(max=80)),
    }
)

SERVICE_UPDATE_IDEA_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_ID): cv.string,
        vol.Optional(ATTR_TEXT): IDEA_TEXT,
        vol.Optional(ATTR_CATEGORY): cv.string,
        vol.Optional(ATTR_PRIORITY): vol.Any(None, cv.string),
        vol.Optional(ATTR_STATUS): vol.In(["active", "completed", "archived"]),
        vol.Optional(ATTR_DEVICE): vol.Any(None, cv.string),
        vol.Optional(ATTR_PARENT_ID): vol.Any(None, cv.string),
        vol.Optional(ATTR_ORDER): vol.Coerce(int),
        vol.Optional(ATTR_DUE): vol.Any(None, cv.datetime),
        vol.Optional(ATTR_ASSIGNEE): vol.Any(None, cv.entity_id),
        vol.Optional(ATTR_PLACE): vol.Any(None, "", cv.entity_domain("zone")),
        vol.Optional(ATTR_ZONE): vol.Any(None, cv.entity_id),
        vol.Optional(ATTR_ECHOS): vol.Any(None, cv.entity_ids),
        vol.Optional(ATTR_RESULT): vol.Any(
            None, vol.All(cv.string, vol.Length(max=RESULT_MAX_LENGTH))
        ),
        vol.Optional(ATTR_DESCRIPTION): vol.Any(
            None, vol.All(cv.string, vol.Length(max=DESCRIPTION_MAX_LENGTH))
        ),
        vol.Optional(ATTR_IN_PROGRESS): cv.boolean,
        vol.Optional(ATTR_CALENDAR): vol.Any(None, cv.boolean),
        vol.Optional(ATTR_SHAPE): vol.Any(None, "", vol.In(NODE_SHAPES)),
        vol.Optional(ATTR_MARKERS): vol.Any(
            None, vol.All(cv.ensure_list, [vol.In(MARKERS)])
        ),
        vol.Optional(ATTR_PROGRESS): vol.Any(
            None, vol.All(vol.Coerce(int), vol.In(PROGRESS_STEPS))
        ),
        vol.Optional(ATTR_LINKS): vol.Any(
            None,
            vol.All(
                cv.ensure_list,
                [
                    vol.Schema(
                        {
                            vol.Required("to"): cv.string,
                            vol.Optional("label"): vol.Any(
                                None,
                                vol.All(cv.string, vol.Length(max=LINK_LABEL_MAX_LENGTH)),
                            ),
                            vol.Optional("blocks"): cv.boolean,
                        }
                    )
                ],
                vol.Length(max=LINKS_MAX_COUNT),
            ),
        ),
        vol.Optional(ATTR_FRAME): vol.Any(
            None, vol.All(cv.string, vol.Length(max=FRAME_MAX_LENGTH))
        ),
        vol.Optional(ATTR_CALLOUT): vol.Any(
            None, vol.All(cv.string, vol.Length(max=CALLOUT_MAX_LENGTH))
        ),
        vol.Optional(ATTR_NUMBERING): vol.Any(None, "", vol.In(NUMBERING_STYLES)),
        vol.Optional(ATTR_REPEAT): IDEA_REPEAT,
        vol.Optional(ATTR_MY_DAY): vol.Any(None, "", vol.In(MY_DAY_PARTS)),
        vol.Optional(ATTR_SNOOZED): vol.Any(None, "", cv.date),
        vol.Optional(ATTR_HABIT): cv.boolean,
        vol.Optional("habit_done"): cv.boolean,
        vol.Optional("habit_date"): cv.date,
        vol.Optional(ATTR_ROTATION): vol.Any(
            None,
            vol.Schema(
                {
                    vol.Required("mode"): vol.In(ROTATION_MODES),
                    vol.Required("people"): vol.All(
                        cv.entity_ids,
                        [cv.entity_domain("person")],
                        vol.Length(min=2, max=ROTATION_MAX_PEOPLE),
                    ),
                }
            ),
        ),
    },
    extra=vol.ALLOW_EXTRA,
)

SERVICE_SHARE_SCHEMA = vol.Schema(
    {
        vol.Optional("ids"): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional(ATTR_CATEGORY): cv.string,
        vol.Required("shares"): {cv.string: vol.In([None, SHARE_VIEW, SHARE_EDIT])},
    }
)

SERVICE_REORDER_IDEAS_SCHEMA = vol.Schema(
    {
        vol.Required("idea_ids"): vol.All(cv.ensure_list, [cv.string]),
    }
)

SERVICE_SORT_CHILDREN_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_PARENT_ID): cv.string,
        vol.Optional(ATTR_CATEGORY): cv.string,
        vol.Optional("by"): vol.In(SORT_KEYS),
        vol.Optional("ids"): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional("reverse", default=False): cv.boolean,
    }
)

SERVICE_TRACK_TIME_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_ID): cv.string,
        vol.Optional("action", default="toggle"): vol.In(("start", "stop", "toggle")),
    }
)

SERVICE_REACT_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_ID): cv.string,
        vol.Required("reaction"): vol.In(REACTIONS),
        vol.Optional("active"): cv.boolean,
    }
)

SERVICE_VOTE_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_ID): cv.string,
        vol.Optional("delta", default=1): vol.All(
            vol.Coerce(int), vol.Range(-VOTING_MAX_VOTES, VOTING_MAX_VOTES)
        ),
    }
)

SERVICE_START_VOTING_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_CATEGORY): cv.string,
        vol.Optional("votes", default=5): vol.All(
            vol.Coerce(int), vol.Range(1, VOTING_MAX_VOTES)
        ),
        vol.Optional("hidden", default=False): cv.boolean,
        vol.Optional("clear", default=False): cv.boolean,
    }
)

SERVICE_END_VOTING_SCHEMA = vol.Schema({vol.Required(ATTR_CATEGORY): cv.string})

SERVICE_ADD_COMMENT_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_ID): cv.string,
        vol.Required("text"): vol.All(cv.string, vol.Length(max=COMMENT_MAX_LENGTH)),
        vol.Optional("notify", default=True): cv.boolean,
    }
)

SERVICE_DELETE_COMMENT_SCHEMA = vol.Schema(
    {vol.Required(ATTR_ID): cv.string, vol.Required("comment_id"): cv.string}
)

SERVICE_START_ROUND_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_CATEGORY): cv.string,
        vol.Optional("minutes", default=0): vol.All(
            vol.Coerce(int), vol.Range(0, ROUND_MAX_MINUTES)
        ),
    }
)

SERVICE_END_ROUND_SCHEMA = vol.Schema({vol.Required(ATTR_CATEGORY): cv.string})

SERVICE_GROUP_IDEAS_SCHEMA = vol.Schema(
    {
        vol.Required("title"): vol.All(cv.string, vol.Length(max=200)),
        vol.Required("ids"): vol.All(cv.ensure_list, [cv.string], vol.Length(min=1)),
    }
)

SERVICE_MOVE_BRANCH_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_ID): cv.string,
        vol.Required(ATTR_CATEGORY): vol.All(cv.string, vol.Length(min=1, max=100)),
        vol.Optional(ATTR_PARENT_ID): vol.Any(None, cv.string),
    }
)

SERVICE_IMPORT_OUTLINE_SCHEMA = vol.Schema(
    {
        vol.Required("text"): cv.string,
        vol.Optional("format", default="auto"): vol.In(OUTLINE_FORMATS),
        vol.Optional(ATTR_CATEGORY): cv.string,
        vol.Optional(ATTR_PARENT_ID): cv.string,
    }
)

SERVICE_IMPORT_RECIPE_SCHEMA = vol.Schema(
    {
        vol.Required("url"): vol.All(cv.string, vol.Match(r"(?i)^\s*https?://\S+\s*$")),
        vol.Optional(ATTR_CATEGORY): cv.string,
    }
)

SERVICE_IMPORT_MEALPLAN_SCHEMA = vol.Schema(
    {
        vol.Optional("days"): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=MEALIE_DAYS_MAX)
        ),
        vol.Optional(ATTR_CATEGORY): cv.string,
        vol.Optional("config_entry_id"): cv.string,
    }
)

SERVICE_DELETE_IDEA_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_ID): cv.string,
    }
)

SERVICE_SAVE_TEMPLATE_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_ID): cv.string,
        vol.Optional("name"): vol.All(cv.string, vol.Length(min=1, max=TEMPLATE_NAME_MAX)),
    }
)

SERVICE_CREATE_FROM_TEMPLATE_SCHEMA = vol.Schema(
    {
        vol.Required("template"): cv.string,
        vol.Optional(ATTR_CATEGORY): cv.string,
        vol.Optional(ATTR_DUE): vol.Any(None, cv.datetime),
    }
)

SERVICE_DELETE_TEMPLATE_SCHEMA = vol.Schema({vol.Required("template"): cv.string})

SERVICE_DELETE_DONE_SCHEMA = vol.Schema(
    {
        vol.Optional("older_than_days", default=0): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=3650)
        ),
    }
)

SERVICE_DAILY_OVERVIEW_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_CATEGORY): cv.string,
        vol.Optional("date", default="today"): vol.In(("today", "tomorrow")),
    }
)

SERVICE_TEST_SENTENCE_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_TEXT): vol.All(cv.string, vol.Length(min=1)),
        vol.Optional("mode", default=SENTENCE_TEST_AUTO): vol.In(SENTENCE_TEST_MODES),
        vol.Optional(ATTR_LANGUAGE): cv.string,
    }
)

SERVICE_DONE_BY_TEXT_SCHEMA = vol.Schema(
    {
        # A spoken sentence, not a document: the answer repeats it
        vol.Required(ATTR_TEXT): vol.All(cv.string, vol.Length(min=1, max=500)),
        vol.Optional(ATTR_LANGUAGE): cv.string,
    }
)

SERVICE_GET_IDEAS_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_CATEGORY): cv.string,
        vol.Optional(ATTR_PRIORITY): cv.string,
        vol.Optional(ATTR_STATUS, default="active"): vol.In(
            ["active", "completed", "all", ""]
        ),
    }
)

SERVICE_ADD_CATEGORY_SCHEMA = vol.Schema(
    {
        vol.Required("name"): cv.string,
        vol.Optional(ATTR_ICON): vol.Any(None, cv.string),
        vol.Optional(ATTR_COLOR): vol.Any(None, cv.string),
    }
)

SERVICE_SET_CATEGORY_STYLE_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_CATEGORY): cv.string,
        vol.Optional(ATTR_ICON): vol.Any(None, cv.string),
        vol.Optional(ATTR_COLOR): vol.Any(None, cv.string),
        vol.Optional(ATTR_RESET, default=False): cv.boolean,
    }
)

SERVICE_REMOVE_CATEGORY_SCHEMA = vol.Schema(
    {
        vol.Required("name"): cv.string,
    }
)

SERVICE_RENAME_CATEGORY_SCHEMA = vol.Schema(
    {
        vol.Required("category"): cv.string,
        vol.Required("name"): vol.All(cv.string, vol.Length(min=1, max=100)),
    }
)

SERVICE_EXPORT_MARKDOWN_SCHEMA = vol.Schema(
    {
        vol.Optional("path"): cv.string,
    }
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the Brainstorm component and register its services."""
    _register_services(hass)
    async_register_commands(hass)
    async_register_views(hass)
    await async_register_frontend(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: BrainstormConfigEntry) -> bool:
    """Set up Brainstorm Hub from a config entry."""
    store = BrainstormStore(hass, {**entry.data, **entry.options})
    integration = await async_get_integration(hass, DOMAIN)
    store.integration_version = str(integration.version)
    skill = AlexaSkill(hass, store)
    try:
        await store.async_load()
        await skill.async_load()
    except HomeAssistantError as err:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="store_not_readable",
            translation_placeholders={"error": str(err)},
        ) from err
    store.alexa_skill = skill

    entry.runtime_data = store

    # Ticking off by voice with Assist; the sentences come from the user
    async_register_intents(hass, store)
    entry.async_on_unload(lambda: async_remove_intents(hass))

    # Register platforms (todo, sensor)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Habits and My day start fresh at midnight, and put off notes come back
    entry.async_on_unload(
        async_track_time_change(hass, store.async_new_day, hour=0, minute=0, second=5)
    )
    # A snooze day that passed while Home Assistant was off
    await store.async_wake_snoozed()

    # Register LLM API for Assist & Conversation Agents
    entry.async_on_unload(async_register_llm_api(hass))

    # The skill only gets an open door in the modes that use it
    if store.voice_mode != VOICE_MODE_NATIVE:
        skill.async_start()
    entry.async_on_unload(skill.async_stop)

    reminders = ReminderManager(hass, store, {**entry.data, **entry.options})
    store.reminders = reminders
    await reminders.async_start()
    entry.async_on_unload(reminders.async_stop)

    todo_sync = TodoSyncManager(hass, store, {**entry.data, **entry.options})
    store.todo_sync = todo_sync
    await todo_sync.async_start()
    entry.async_on_unload(todo_sync.async_stop)

    options = {**entry.data, **entry.options}
    if options.get(CONF_CHOREOPS_ENABLED, True):
        choreops = ChoreOpsBridge(
            hass,
            store,
            int(options.get(CONF_CHOREOPS_POINTS, DEFAULT_CHOREOPS_POINTS)),
            int(options.get(CONF_CHOREOPS_STREAK_BONUS, DEFAULT_CHOREOPS_STREAK_BONUS)),
        )
        store.choreops = choreops
        await choreops.async_start()
        entry.async_on_unload(choreops.async_stop)

    battery = BatteryWatcher(hass, store, {**entry.data, **entry.options})
    await battery.async_start()
    entry.async_on_unload(battery.async_stop)

    sensor_rules = SensorRuleWatcher(hass, store, {**entry.data, **entry.options})
    await sensor_rules.async_start()
    entry.async_on_unload(sensor_rules.async_stop)

    calendar_sync = CalendarSync(hass, store, {**entry.data, **entry.options})
    store.calendar_sync = calendar_sync
    await calendar_sync.async_start()
    entry.async_on_unload(calendar_sync.async_stop)
    waste = WasteWatcher(hass, store, {**entry.data, **entry.options})
    await waste.async_start()
    entry.async_on_unload(waste.async_stop)

    whatsapp = WhatsAppWatcher(hass, store, {**entry.data, **entry.options})
    await whatsapp.async_start()
    entry.async_on_unload(whatsapp.async_stop)

    telegram = TelegramWatcher(hass, store, {**entry.data, **entry.options})
    await telegram.async_start()
    entry.async_on_unload(telegram.async_stop)

    mail = MailWatcher(hass, store, {**entry.data, **entry.options})
    await mail.async_start()
    entry.async_on_unload(mail.async_stop)

    attachment_cleaner = AttachmentCleaner(hass, store)
    attachment_cleaner.async_start()
    entry.async_on_unload(attachment_cleaner.async_stop)

    echo_locks = EchoLockManager(hass, {**entry.data, **entry.options})
    await echo_locks.async_start()
    entry.async_on_unload(echo_locks.async_stop)

    # Settings are checked on every setup, and changing them reloads the entry
    async_check_issues(hass, {**entry.data, **entry.options})

    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: BrainstormConfigEntry) -> bool:
    """Unload a config entry."""
    entry.runtime_data.async_cancel_ai_tasks()
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded and entry.runtime_data.calendar_sync is not None:
        await entry.runtime_data.calendar_sync.async_shutdown()
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: BrainstormConfigEntry) -> None:
    """Clean up the repair issues when the integration is removed."""
    async_delete_issues(hass)


async def async_reload_entry(hass: HomeAssistant, entry: BrainstormConfigEntry) -> None:
    """Reload config entry."""
    await hass.config_entries.async_reload(entry.entry_id)


def _require_store(hass: HomeAssistant) -> BrainstormStore:
    """Return the store, or explain that the action cannot run without it."""
    store = get_loaded_store(hass)
    if store is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="not_loaded"
        )
    return store


def _check_idea_edit(store: BrainstormStore, idea_id: str, call: ServiceCall) -> None:
    """Refuse changes without the right to edit an idea."""
    idea = store.get_idea(idea_id)
    if idea is not None and not store.can_edit(idea, call.context.user_id):
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="no_access_idea", translation_placeholders={"id": idea_id}
        )


def _check_idea_owner(store: BrainstormStore, idea_id: str, call: ServiceCall) -> None:
    """Refuse what only the owner of an idea may do."""
    idea = store.get_idea(idea_id)
    if idea is not None and not store.is_owner(idea, call.context.user_id):
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="no_access_idea", translation_placeholders={"id": idea_id}
        )


async def _check_shared_setting_access(
    hass: HomeAssistant, store: BrainstormStore, call: ServiceCall
) -> None:
    """Only let admins change what affects the private ideas of others."""
    user_id = call.context.user_id
    if not store.privacy_enabled or user_id is None:
        return
    user = await hass.auth.async_get_user(user_id)
    if user is None or not user.is_admin:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="admin_only"
        )


async def _check_admin(hass: HomeAssistant, call: ServiceCall) -> None:
    """Only let admins, automations and scripts touch files."""
    user_id = call.context.user_id
    if user_id is None:
        return
    user = await hass.auth.async_get_user(user_id)
    if user is None or not user.is_admin:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="admin_only"
        )


@callback
def _register_services(hass: HomeAssistant) -> None:
    """Register brainstorm services."""

    async def handle_make_plan(call: ServiceCall) -> dict[str, Any]:
        """Return a preview for an editable idea without creating subtasks."""
        store = _require_store(hass)
        idea_id = call.data["idea_id"]
        idea = store.get_idea(idea_id)
        if idea is None or not store.can_access(idea, call.context.user_id):
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="idea_not_found",
                translation_placeholders={"id": idea_id},
            )
        _check_idea_edit(store, idea_id, call)
        if not store.ai_subtasks_available:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="ai_not_configured"
            )
        tomorrow = dt_util.now().date() + timedelta(days=1)
        start = max(tomorrow, call.data.get("start", tomorrow))
        end = call.data.get("end")
        if end is None:
            try:
                end = start + timedelta(weeks=call.data.get("weeks", 4), days=-1)
            except OverflowError:
                end = None
        if end is None or (end - start).days < 2:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="invalid_plan_window"
            )
        try:
            suggestions = await store.async_make_plan(
                idea, start, end, call.data.get(ATTR_LANGUAGE)
            )
        except AIUnavailableError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="ai_unavailable"
            ) from err
        if not suggestions:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="ai_failed"
            )
        return {"suggestions": suggestions, "start": start.isoformat()}

    async def handle_add_idea(call: ServiceCall) -> dict[str, Any]:
        """Handle adding a new idea."""
        store = _require_store(hass)

        text = call.data[ATTR_TEXT]
        category = call.data.get(ATTR_CATEGORY)
        priority = call.data.get(ATTR_PRIORITY)
        # Without a source, someone typed the text into the action directly
        # (developer tools, a script, an AI agent), so its wording is kept
        source = call.data.get(ATTR_SOURCE)
        spoken = None if source else False
        if source is None:
            source = "manual"
        device = call.data.get(ATTR_DEVICE)
        tags = call.data.get(ATTR_TAGS)
        parent_id = call.data.get(ATTR_PARENT_ID)
        due = call.data.get(ATTR_DUE)
        if due is not None:
            due = dt_util.as_local(due)
        assignee = call.data.get(ATTR_ASSIGNEE)
        place = call.data.get(ATTR_PLACE) or None
        zone = call.data.get(ATTR_ZONE)
        language = call.data.get(ATTR_LANGUAGE)
        trigger = (
            {"zone": zone, "person": assignee} if zone else call.data.get(ATTR_TRIGGER)
        )
        snoozed = call.data.get(ATTR_SNOOZED) or None
        repeat = call.data.get(ATTR_REPEAT) or None
        if due is None and call.data.get(ATTR_PARSE_DUE):
            request = build_reminder_request(
                hass, store.options, text, dt_util.now(), language
            )
            if request.text and (request.due or request.trigger or request.place):
                place = place or request.place
                due, trigger, text = request.due, request.trigger, request.text
                assignee = request.assignee or assignee
                repeat = request.repeat or repeat
                snoozed = snoozed or request.snoozed

        idea = await store.async_add_idea(
            text=text,
            category=category,
            priority=priority,
            source=source,
            device=device,
            tags=tags,
            parent_id=parent_id,
            context=call.context,
            due=due,
            assignee=assignee,
            trigger=trigger,
            place=place,
            owner=call.context.user_id or store.voice_user_for(device),
            language=language,
            spoken=spoken,
            verbatim=bool(call.data.get(ATTR_VERBATIM)),
            description=call.data.get(ATTR_DESCRIPTION),
            snoozed=snoozed,
            repeat=repeat,
        )
        return {"success": True, "idea": idea}

    async def handle_send_to_choreops(call: ServiceCall) -> dict[str, Any]:
        """Hand a task to ChoreOps as a chore with points."""
        store = _require_store(hass)
        idea_id = call.data[ATTR_ID]
        idea = store.get_idea(idea_id)
        if idea is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="idea_not_found",
                translation_placeholders={"id": idea_id},
            )
        _check_idea_edit(store, idea_id, call)
        if store.choreops is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="choreops_off"
            )
        info = await store.choreops.async_hand_over(
            idea, call.data.get("user"), call.data.get("points"), context=call.context
        )
        return {"chore_id": info["chore_id"], "user": info["user"]}

    async def handle_send_reward_to_choreops(call: ServiceCall) -> dict[str, Any]:
        """Make a wish a ChoreOps reward that costs points."""
        store = _require_store(hass)
        idea_id = call.data[ATTR_ID]
        idea = store.get_idea(idea_id)
        if idea is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="idea_not_found",
                translation_placeholders={"id": idea_id},
            )
        _check_idea_edit(store, idea_id, call)
        if store.choreops is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="choreops_off"
            )
        info = await store.choreops.async_make_reward(
            idea,
            call.data["cost"],
            call.data.get("users"),
            call.data.get("name"),
            context=call.context,
        )
        return {"reward_id": info["reward_id"], "cost": info["cost"]}

    async def handle_add_from_speech(call: ServiceCall) -> dict[str, Any]:
        """Split freely spoken text into notes with due date and person."""
        store = _require_store(hass)
        device = call.data.get(ATTR_DEVICE)
        language = call.data.get(ATTR_LANGUAGE)
        split = await store.async_split_speech(call.data[ATTR_TEXT], language)
        ideas = []
        for task in split["tasks"]:
            due = task[ATTR_DUE]
            ideas.append(
                await store.async_add_idea(
                    text=task[ATTR_TEXT],
                    category=call.data.get(ATTR_CATEGORY),
                    source="speech",
                    device=device,
                    context=call.context,
                    due=dt_util.parse_datetime(due) if due else None,
                    assignee=task[ATTR_ASSIGNEE],
                    repeat=task.get(ATTR_REPEAT),
                    snoozed=task.get(ATTR_SNOOZED),
                    trigger=task.get(ATTR_TRIGGER),
                    place=task.get(ATTR_PLACE),
                    owner=call.context.user_id or store.voice_user_for(device),
                    language=language,
                    spoken=False,
                )
            )
        return {"ai": split["ai"], "ideas": ideas}

    async def handle_update_idea(call: ServiceCall) -> dict[str, Any]:
        """Handle updating an existing idea."""
        store = _require_store(hass)

        idea_id = call.data[ATTR_ID]
        _check_idea_edit(store, idea_id, call)
        text = call.data.get(ATTR_TEXT)
        category = call.data.get(ATTR_CATEGORY)
        priority = call.data.get(ATTR_PRIORITY)
        status = call.data.get(ATTR_STATUS)
        device = call.data.get(ATTR_DEVICE)
        update_parent = ATTR_PARENT_ID in call.data
        parent_id = call.data.get(ATTR_PARENT_ID)
        order = call.data.get(ATTR_ORDER)

        updated = await store.async_update_idea(
            idea_id=idea_id,
            text=text,
            category=category,
            priority=priority,
            status=status,
            device=device,
            parent_id=parent_id,
            update_parent=update_parent,
            order=order,
            context=call.context,
            due=dt_util.as_local(call.data[ATTR_DUE]) if call.data.get(ATTR_DUE) else None,
            update_due=ATTR_DUE in call.data,
            assignee=call.data.get(ATTR_ASSIGNEE),
            update_assignee=ATTR_ASSIGNEE in call.data,
            place=call.data.get(ATTR_PLACE) or None,
            update_place=ATTR_PLACE in call.data,
            result=call.data.get(ATTR_RESULT),
            update_result=ATTR_RESULT in call.data,
            description=call.data.get(ATTR_DESCRIPTION),
            update_description=ATTR_DESCRIPTION in call.data,
            in_progress=call.data.get(ATTR_IN_PROGRESS),
            learn=call.context.user_id is not None,
            shape=call.data.get(ATTR_SHAPE),
            update_shape=ATTR_SHAPE in call.data,
            markers=call.data.get(ATTR_MARKERS),
            update_markers=ATTR_MARKERS in call.data,
            progress=call.data.get(ATTR_PROGRESS),
            update_progress=ATTR_PROGRESS in call.data,
            links=call.data.get(ATTR_LINKS),
            update_links=ATTR_LINKS in call.data,
            frame=call.data.get(ATTR_FRAME),
            update_frame=ATTR_FRAME in call.data,
            callout=call.data.get(ATTR_CALLOUT),
            update_callout=ATTR_CALLOUT in call.data,
            numbering=call.data.get(ATTR_NUMBERING),
            update_numbering=ATTR_NUMBERING in call.data,
            repeat=call.data.get(ATTR_REPEAT),
            update_repeat=ATTR_REPEAT in call.data,
            rotation=call.data.get(ATTR_ROTATION),
            update_rotation=ATTR_ROTATION in call.data,
            my_day=call.data.get(ATTR_MY_DAY),
            update_my_day=ATTR_MY_DAY in call.data,
            snoozed=call.data.get(ATTR_SNOOZED) or None,
            update_snoozed=ATTR_SNOOZED in call.data,
            habit=call.data.get(ATTR_HABIT),
            habit_done=call.data.get("habit_done"),
            habit_date=call.data.get("habit_date"),
        )
        if updated is not None and (
            ATTR_ZONE in call.data or ATTR_ECHOS in call.data
        ):
            fields: dict[str, Any] = {}
            if ATTR_ECHOS in call.data:
                fields[ATTR_ECHOS] = call.data[ATTR_ECHOS] or None
            if ATTR_ZONE in call.data:
                person = updated.get(ATTR_ASSIGNEE)
                zone = call.data[ATTR_ZONE]
                fields[ATTR_TRIGGER] = {"zone": zone, "person": person} if zone else None
                fields[ATTR_REMINDED_AT] = None
            await store.async_mark_fields(idea_id, fields)
        if updated is not None and ATTR_CALENDAR in call.data:
            # The 📅 switch: on, off, or None for the rule of the settings
            await store.async_mark_fields(
                idea_id, {ATTR_CALENDAR: call.data[ATTR_CALENDAR]}
            )
            if store.calendar_sync is not None:
                await store.calendar_sync.async_sync(idea_id)
        if updated is None:
            raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="idea_not_found", translation_placeholders={"id": idea_id}
        )
        return {"success": True, "idea": updated}

    async def handle_share(call: ServiceCall) -> dict[str, Any]:
        """Share several ideas or a whole category with people."""
        store = _require_store(hass)
        if not store.privacy_enabled:
            raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="sharing_needs_privacy"
        )
        idea_ids = call.data.get("ids")
        category = call.data.get(ATTR_CATEGORY)
        if bool(idea_ids) == bool(category):
            raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="share_target_missing"
        )
        shares = call.data["shares"]
        if category:
            owner = call.context.user_id or store.voice_user_id
            await store.async_set_category_shares(owner, category, shares)
            return {"success": True, "category": category}
        changed = await store.async_set_idea_shares(
            idea_ids, shares, call.context.user_id
        )
        if not changed:
            raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="no_idea_found"
        )
        return {"success": True, "changed": changed}

    async def handle_reorder_ideas(call: ServiceCall) -> dict[str, Any]:
        """Handle reordering ideas."""
        store = _require_store(hass)

        idea_ids = call.data.get("idea_ids", [])
        for idea_id in idea_ids:
            if store.get_idea(idea_id) is None:
                raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="idea_not_found", translation_placeholders={"id": idea_id}
        )
            _check_idea_edit(store, idea_id, call)
        success = await store.async_reorder_ideas(idea_ids)
        return {"success": success}

    async def handle_track_time(call: ServiceCall) -> dict[str, Any]:
        """Start or stop the timer of the calling user on a note."""
        store = _require_store(hass)
        idea_id = call.data[ATTR_ID]
        _check_idea_edit(store, idea_id, call)
        result = await store.async_track_time(
            idea_id, call.data["action"], call.context.user_id
        )
        return {"success": True, **result}

    async def handle_react(call: ServiceCall) -> dict[str, Any]:
        """Switch a reaction of the calling user on a note."""
        store = _require_store(hass)
        reactions = await store.async_react(
            call.data[ATTR_ID],
            call.data["reaction"],
            call.context.user_id,
            call.data.get("active"),
        )
        return {"success": True, "reactions": reactions}

    async def handle_vote(call: ServiceCall) -> dict[str, Any]:
        """Give a note points in the voting round of its category."""
        store = _require_store(hass)
        result = await store.async_vote(
            call.data[ATTR_ID], call.context.user_id, call.data["delta"]
        )
        return {"success": True, **result}

    async def handle_start_voting(call: ServiceCall) -> dict[str, Any]:
        """Start a voting round in a category."""
        store = _require_store(hass)
        voting = await store.async_start_voting(
            call.data[ATTR_CATEGORY].strip(),
            call.data["votes"],
            call.data["hidden"],
            call.data["clear"],
            call.context.user_id,
        )
        return {"success": True, "voting": voting}

    async def handle_end_voting(call: ServiceCall) -> dict[str, Any]:
        """End the voting round of a category and rank its notes."""
        store = _require_store(hass)
        ranking = await store.async_end_voting(
            call.data[ATTR_CATEGORY].strip(), call.context.user_id
        )
        return {"success": True, "ranking": ranking}

    async def handle_add_comment(call: ServiceCall) -> dict[str, Any]:
        """Add a comment of the calling user and tell people named with @."""
        store = _require_store(hass)
        user_id = call.context.user_id
        text = call.data["text"]
        mentions = find_mentions(hass, text)
        comment = await store.async_add_comment(
            call.data[ATTR_ID], text, user_id, mentions, call.context
        )
        notified: list[str] = []
        if mentions and call.data["notify"] and store.reminders is not None:
            user = await hass.auth.async_get_user(user_id) if user_id else None
            notified = await store.reminders.async_notify_mentions(
                store.get_idea(call.data[ATTR_ID]) or {},
                mentions,
                (user.name if user else None) or "Brainstorm",
                comment[ATTR_TEXT],
                user_id,
            )
        return {"success": True, "comment": comment, "notified": notified}

    async def handle_delete_comment(call: ServiceCall) -> dict[str, Any]:
        """Remove a comment of the calling user, or one on a note they may change."""
        store = _require_store(hass)
        await store.async_delete_comment(
            call.data[ATTR_ID], call.data["comment_id"], call.context.user_id
        )
        return {"success": True}

    async def handle_start_round(call: ServiceCall) -> dict[str, Any]:
        """Start a hidden brainstorm round in a category."""
        store = _require_store(hass)
        round_ = await store.async_start_round(
            call.data[ATTR_CATEGORY].strip(), call.data["minutes"], call.context.user_id
        )
        return {"success": True, "round": round_}

    async def handle_end_round(call: ServiceCall) -> dict[str, Any]:
        """End the hidden round of a category and show all its notes."""
        store = _require_store(hass)
        revealed = await store.async_end_round(call.data[ATTR_CATEGORY].strip())
        return {"success": True, "revealed": revealed}

    async def handle_group_ideas(call: ServiceCall) -> dict[str, Any]:
        """Put notes of one category below a new note, for example a theme."""
        store = _require_store(hass)
        title = " ".join(call.data["title"].split())
        if not title:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="group_title_empty"
            )
        ids = list(dict.fromkeys(call.data["ids"]))
        categories = set()
        for idea_id in ids:
            idea = store.get_idea(idea_id)
            if idea is None or not store.can_access(idea, call.context.user_id):
                raise ServiceValidationError(
                    translation_domain=DOMAIN,
                    translation_key="idea_not_found",
                    translation_placeholders={"id": idea_id},
                )
            _check_idea_edit(store, idea_id, call)
            categories.add(idea.get(ATTR_CATEGORY))
        if len(categories) > 1:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="group_mixed_categories"
            )
        group = await store.async_group_ideas(title, ids, call.context)
        return {"success": True, "id": group[ATTR_ID], "grouped": len(ids)}

    async def handle_move_branch(call: ServiceCall) -> dict[str, Any]:
        """Move a note with all its subtasks to another category, for its own map."""
        store = _require_store(hass)
        idea_id = call.data[ATTR_ID]
        idea = store.get_idea(idea_id)
        if idea is None or not store.can_access(idea, call.context.user_id):
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="idea_not_found",
                translation_placeholders={"id": idea_id},
            )
        _check_idea_edit(store, idea_id, call)
        category = " ".join(call.data[ATTR_CATEGORY].split())
        if not category:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="move_category_empty"
            )
        return await store.async_move_branch(
            idea_id, category, call.data.get(ATTR_PARENT_ID), call.context
        )

    async def handle_sort_children(call: ServiceCall) -> dict[str, Any]:
        """Sort the subtasks of a note, or the main notes of a category."""
        store = _require_store(hass)
        parent_id = call.data.get(ATTR_PARENT_ID)
        category = call.data.get(ATTR_CATEGORY)
        if parent_id:
            if store.get_idea(parent_id) is None:
                raise ServiceValidationError(
                    translation_domain=DOMAIN,
                    translation_key="idea_not_found",
                    translation_placeholders={"id": parent_id},
                )
        elif not category:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="sort_needs_parent"
            )
        if "by" not in call.data and "ids" not in call.data:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="sort_needs_key"
            )
        user_id = call.context.user_id
        children = [
            child
            for child in store.children_of(parent_id, category)
            if store.can_access(child, user_id)
        ]
        for child in children:
            _check_idea_edit(store, child[ATTR_ID], call)
        count = await store.async_sort_ideas(
            [child[ATTR_ID] for child in children],
            call.data.get("by", "text"),
            call.data["reverse"],
            call.data.get("ids"),
        )
        return {"success": True, "sorted": count}

    async def handle_import_outline(call: ServiceCall) -> dict[str, Any]:
        """Add a tree of notes from Markdown, indented text, OPML or FreeMind."""
        store = _require_store(hass)
        parent_id = call.data.get(ATTR_PARENT_ID)
        if parent_id:
            if store.get_idea(parent_id) is None:
                raise ServiceValidationError(
                    translation_domain=DOMAIN,
                    translation_key="idea_not_found",
                    translation_placeholders={"id": parent_id},
                )
            _check_idea_edit(store, parent_id, call)
        try:
            nodes = parse_outline(call.data["text"], call.data["format"])
        except OutlineError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="outline_unreadable",
                translation_placeholders={"error": str(err)},
            ) from err
        if not nodes:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="outline_empty"
            )
        added = await store.async_import_outline(
            nodes, call.data.get(ATTR_CATEGORY), parent_id, call.context
        )
        return {
            "success": True,
            "added": len(added),
            "ids": [idea[ATTR_ID] for idea in added],
        }

    async def handle_import_recipe(call: ServiceCall) -> dict[str, Any]:
        """Add a recipe from a web page: the steps as text, the ingredients as subtasks."""
        store = _require_store(hass)
        url = call.data["url"].strip()
        try:
            recipe = await async_recipe_from_url(hass, url)
        except SourceError as err:
            if err.code == ERR_NO_RECIPE:
                raise ServiceValidationError(
                    translation_domain=DOMAIN,
                    translation_key="recipe_not_found",
                    translation_placeholders={"url": url},
                ) from err
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="recipe_unreachable",
                translation_placeholders={"error": str(err)},
            ) from err
        language = hass.config.language
        tag = "rezept" if (language or "").lower().startswith("de") else "recipe"
        added = await store.async_import_outline(
            recipe_nodes(recipe, language),
            call.data.get(ATTR_CATEGORY),
            None,
            call.context,
            tags=[tag],
        )
        return {
            "success": True,
            "id": added[0][ATTR_ID],
            "title": recipe.title,
            "ingredients": len(recipe.ingredients),
        }

    async def handle_import_mealplan(call: ServiceCall) -> dict[str, Any]:
        """Add the meal plan of Mealie: a day per subtask, its ingredients below."""
        store = _require_store(hass)
        options = store.options
        days = call.data.get("days") or int(
            options.get(CONF_MEALIE_DAYS, DEFAULT_MEALIE_DAYS)
        )
        category = call.data.get(ATTR_CATEGORY) or options.get(CONF_MEALIE_CATEGORY)
        added = await async_import_mealplan(
            hass, store, days, category, call.data.get("config_entry_id"), call.context
        )
        return {"success": True, **added}

    async def handle_delete_idea(call: ServiceCall) -> dict[str, Any]:
        """Handle deleting an idea."""
        store = _require_store(hass)

        idea_id = call.data[ATTR_ID]
        _check_idea_owner(store, idea_id, call)
        if not await store.async_delete_idea(idea_id, context=call.context):
            raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="idea_not_found", translation_placeholders={"id": idea_id}
        )
        return {"success": True}

    async def handle_delete_done(call: ServiceCall) -> dict[str, Any]:
        """Delete ideas that are done, everything or those done long enough."""
        store = _require_store(hass)
        deleted = await store.async_delete_done(
            call.data["older_than_days"],
            user_id=call.context.user_id,
            context=call.context,
        )
        return {"deleted": deleted}

    async def handle_bring_message(call: ServiceCall) -> dict[str, Any]:
        """Tell the others on a Bring list, for example who goes shopping."""
        store = _require_store(hass)
        idea_id = call.data[ATTR_ID]
        idea = store.get_idea(idea_id)
        if idea is None or store.access_level(idea, call.context.user_id) is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="idea_not_found",
                translation_placeholders={"id": idea_id},
            )
        target = bring_message_target(hass, store, idea)
        if target is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="bring_not_linked"
            )
        entity_id, item = target
        message = call.data["message"]
        data: dict[str, Any] = {"message": message}
        if message == "urgent_message":
            if item is None:
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="bring_urgent_needs_item"
                )
            data["item"] = item
        await hass.services.async_call(
            "bring",
            "send_message",
            data,
            target={"entity_id": entity_id},
            blocking=True,
            context=call.context,
        )
        return {"entity_id": entity_id, "message": message}

    async def handle_send_to_bring(call: ServiceCall) -> dict[str, Any]:
        """Put a note, or some of its subtasks, on a Bring list."""
        store = _require_store(hass)
        idea_id = call.data[ATTR_ID]
        idea = store.get_idea(idea_id)
        if idea is None or store.access_level(idea, call.context.user_id) is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="idea_not_found",
                translation_placeholders={"id": idea_id},
            )
        settings = store.todo_sync.bring if store.todo_sync is not None else None
        if settings is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="bring_off"
            )
        try:
            return await async_send_to_bring(
                hass,
                store,
                settings,
                idea,
                call.data.get("list"),
                call.data.get("items"),
            )
        except BringSendError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key=err.key
            ) from err

    async def handle_batteries_to_bring(call: ServiceCall) -> dict[str, Any]:
        """Put the batteries of the open battery tasks on a Bring list."""
        store = _require_store(hass)
        settings = store.todo_sync.bring if store.todo_sync is not None else None
        return await async_batteries_to_bring(
            hass, store, settings, call.data.get("list"), call.context
        )

    async def handle_restore_idea(call: ServiceCall) -> dict[str, Any]:
        """Handle bringing back a deleted idea."""
        store = _require_store(hass)

        idea_id = call.data[ATTR_ID]
        idea = await store.async_restore_idea(idea_id, call.context.user_id)
        if idea is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="idea_not_restorable",
                translation_placeholders={"id": idea_id},
            )
        return {"success": True, "idea": idea}

    async def handle_daily_overview(call: ServiceCall) -> dict[str, str]:
        """Return the caller's daily overview as speech."""
        store = _require_store(hass)
        speech = daily_overview(
            store,
            call.context.user_id or store.voice_user_for(None),
            get_pack(hass.config.language),
            call.data.get(ATTR_CATEGORY),
            call.data["date"],
        )
        return {"speech": speech}

    async def handle_test_sentence(call: ServiceCall) -> dict[str, Any]:
        """Show what Brainstorm would make of a sentence, storing nothing."""
        store = _require_store(hass)
        return store.preview_idea(
            call.data[ATTR_TEXT], call.data["mode"], call.data.get(ATTR_LANGUAGE)
        )

    async def handle_done_by_text(call: ServiceCall) -> dict[str, Any]:
        """Tick off the entry a sentence names, but only a clear match (2.0).

        Shortcuts, NFC tags and automations have nobody to answer a
        question, so an unclear match ticks off nothing and returns the
        question with its candidates instead.
        """
        store = _require_store(hass)
        pack = get_pack(call.data.get(ATTR_LANGUAGE) or hass.config.language)
        # Without a user (automation, NFC tag) act as the voice owner, so
        # that private entries of others are neither ticked off nor listed
        user_id = call.context.user_id or store.voice_user_for(None)
        decision = voice_dialog.preview(store, call.data[ATTR_TEXT], pack, user_id)

        def _entry(match: voice_done.Match) -> dict[str, Any]:
            return {
                "id": match.idea[ATTR_ID],
                "text": match.text,
                "category": match.category,
                "score": match.score,
            }

        if decision.kind == voice_done.KIND_DONE:
            match = decision.matches[0]
            await store.async_update_idea(
                match.idea[ATTR_ID], status="completed", context=call.context
            )
            spoken = voice_done.spoken_text(match.text)
            return {
                "result": "done",
                "speech": pack.msg("skill_done", text=spoken),
                "idea": _entry(match),
            }
        if decision.kind == voice_done.KIND_NONE:
            said = voice_done.trim_filler(
                decision.spoken, voice_dialog.done_words(pack)
            )
            return {
                "result": "none",
                # A lone "erledigt" names nothing: say how it works
                "speech": pack.msg("done_not_found", text=said)
                if said
                else pack.msg("done_what"),
            }
        return {
            "result": "ask",
            "speech": voice_dialog.question_for(decision, pack),
            "candidates": [_entry(match) for match in decision.matches],
            "lists": decision.lists,
        }

    async def handle_get_ideas(call: ServiceCall) -> dict[str, Any]:
        """Handle fetching ideas."""
        store = _require_store(hass)

        category = call.data.get(ATTR_CATEGORY)
        priority = call.data.get(ATTR_PRIORITY)
        status_filter = call.data.get(ATTR_STATUS, "active")
        if status_filter == "all" or not status_filter:
            status_filter = None

        ideas = store.get_ideas_by_category(
            category=category,
            status=status_filter,
            priority=priority,
            user_id=call.context.user_id,
        )
        return {
            "count": len(ideas),
            "ideas": ideas,
            "categories": store.categories,
        }

    async def handle_add_category(call: ServiceCall) -> dict[str, Any]:
        """Handle adding a category."""
        store = _require_store(hass)

        name = call.data.get("name", "").strip()
        icon = call.data.get(ATTR_ICON)
        color = call.data.get(ATTR_COLOR)
        if not name:
            raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="category_name_empty"
        )
        success = await store.async_add_category(name, icon=icon, color=color)
        if not success:
            raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="category_exists", translation_placeholders={"name": name}
        )
        return {"success": success, "categories": store.categories}

    async def handle_set_category_style(call: ServiceCall) -> dict[str, Any]:
        """Handle setting custom icon and color for a category."""
        store = _require_store(hass)

        category = call.data.get(ATTR_CATEGORY, "").strip()
        icon = call.data.get(ATTR_ICON)
        color = call.data.get(ATTR_COLOR)
        reset = call.data.get(ATTR_RESET, False)

        if not category:
            raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="category_name_required"
        )

        success = await store.async_set_category_style(
            category,
            icon=icon,
            color=color,
            reset=reset,
        )
        return {
            "success": success,
            "category": category,
            "category_icons": store.category_icons,
            "category_colors": store.category_colors,
        }

    async def handle_remove_category(call: ServiceCall) -> dict[str, Any]:
        """Handle removing a category."""
        store = _require_store(hass)
        await _check_shared_setting_access(hass, store, call)

        name = call.data["name"]
        if not await store.async_remove_category(name):
            raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="category_not_removable", translation_placeholders={"name": name}
        )
        return {"success": True, "categories": store.categories}

    async def handle_rename_category(call: ServiceCall) -> dict[str, Any]:
        """Rename a category with its notes, entities and settings (2.0)."""
        store = _require_store(hass)
        await _check_shared_setting_access(hass, store, call)

        old_name = call.data["category"].strip()
        new_name = call.data["name"].strip()
        if not await store.async_rename_category(old_name, new_name):
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="category_not_renamable",
                translation_placeholders={"name": old_name, "new_name": new_name},
            )
        # Imported here: the settings module is large and only needed now
        from .config_flow import rename_in_options

        entries = hass.config_entries.async_loaded_entries(DOMAIN)
        if entries:
            options = dict(entries[0].options)
            rename_in_options(options, old_name, new_name)
            if options != dict(entries[0].options):
                # Reloads the entry; list and counter keep their entity IDs
                hass.config_entries.async_update_entry(entries[0], options=options)
        return {"success": True, "categories": store.categories}

    async def handle_export_markdown(call: ServiceCall) -> dict[str, Any]:
        """Handle exporting ideas to markdown files."""
        store = _require_store(hass)
        await _check_shared_setting_access(hass, store, call)

        path = call.data.get("path")
        if path:
            # Writing files into the config folder is for admins only
            await _check_admin(hass, call)
        try:
            await store.async_export_to_markdown(path)
        except OSError as err:
            raise HomeAssistantError(
            translation_domain=DOMAIN, translation_key="export_failed", translation_placeholders={"error": str(err)}
        ) from err
        return {"success": True}

    async def handle_export_json(call: ServiceCall) -> dict[str, Any]:
        """Return the ideas the caller may see as JSON, optionally into a file."""
        store = _require_store(hass)
        path = call.data.get("path")
        data = store.export_json(call.context.user_id, call.data.get(ATTR_CATEGORY))
        if not path:
            return data
        # Writing files into the config folder is for admins only
        await _check_admin(hass, call)
        try:
            written = await store.async_write_json(path, data)
        except OSError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="json_write_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        return {**data, "path": written}

    async def handle_import_json(call: ServiceCall) -> dict[str, Any]:
        """Add the ideas of a JSON export that are not here yet."""
        store = _require_store(hass)
        data = call.data.get("data")
        path = call.data.get("path")
        if (data is None) == (path is None):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="json_source_missing"
            )
        user_id = call.context.user_id
        user = await hass.auth.async_get_user(user_id) if user_id else None
        is_admin = user_id is None or (user is not None and user.is_admin)
        if path is not None:
            # Reading files from the config folder is for admins only
            await _check_admin(hass, call)
            try:
                data = await store.async_read_json(path)
            except OSError as err:
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key="import_failed",
                    translation_placeholders={"error": str(err)},
                ) from err
        known_users = {u.id for u in await hass.auth.async_get_users()}
        return await store.async_import_json(
            data, user_id, known_users, keep_owners=is_admin
        )

    async def handle_get_announcement(call: ServiceCall) -> dict[str, Any]:
        """Handle generating spoken announcement text."""
        store = _require_store(hass)

        category = call.data.get(ATTR_CATEGORY)
        # Automations have no user, and what they speak can be heard in the room
        user_id = call.context.user_id or store.voice_user_for(call.data.get(ATTR_DEVICE))
        speech_text = store.get_announcement_text(category=category, user_id=user_id)
        active_ideas = [
            i for i in store.visible_ideas(user_id) if i.get(ATTR_STATUS) == "active"
        ]
        if category and str(category).strip().lower() not in ["all", "alle"]:
            active_ideas = [
                i
                for i in active_ideas
                if (i.get(ATTR_CATEGORY) or "").lower() == str(category).strip().lower()
            ]
        return {
            "speech": speech_text,
            "count": len(active_ideas),
            "category": category,
        }

    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_ANNOUNCEMENT,
        handle_get_announcement,
        schema=SERVICE_GET_ANNOUNCEMENT_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_SHARE,
        handle_share,
        schema=SERVICE_SHARE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_MAKE_PLAN,
        handle_make_plan,
        schema=SERVICE_MAKE_PLAN_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_ADD_IDEA,
        handle_add_idea,
        schema=SERVICE_ADD_IDEA_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_SEND_TO_CHOREOPS,
        handle_send_to_choreops,
        schema=SERVICE_SEND_TO_CHOREOPS_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_SEND_REWARD_TO_CHOREOPS,
        handle_send_reward_to_choreops,
        schema=SERVICE_SEND_REWARD_TO_CHOREOPS_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_ADD_FROM_SPEECH,
        handle_add_from_speech,
        schema=SERVICE_ADD_FROM_SPEECH_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_UPDATE_IDEA,
        handle_update_idea,
        schema=SERVICE_UPDATE_IDEA_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_DELETE_IDEA,
        handle_delete_idea,
        schema=SERVICE_DELETE_IDEA_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_DELETE_DONE,
        handle_delete_done,
        schema=SERVICE_DELETE_DONE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_RESTORE_IDEA,
        handle_restore_idea,
        schema=SERVICE_DELETE_IDEA_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_IDEAS,
        handle_get_ideas,
        schema=SERVICE_GET_IDEAS_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_DAILY_OVERVIEW,
        handle_daily_overview,
        schema=SERVICE_DAILY_OVERVIEW_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_DONE_BY_TEXT,
        handle_done_by_text,
        schema=SERVICE_DONE_BY_TEXT_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_TEST_SENTENCE,
        handle_test_sentence,
        schema=SERVICE_TEST_SENTENCE_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_ADD_CATEGORY,
        handle_add_category,
        schema=SERVICE_ADD_CATEGORY_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_CATEGORY_STYLE,
        handle_set_category_style,
        schema=SERVICE_SET_CATEGORY_STYLE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_REMOVE_CATEGORY,
        handle_remove_category,
        schema=SERVICE_REMOVE_CATEGORY_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_RENAME_CATEGORY,
        handle_rename_category,
        schema=SERVICE_RENAME_CATEGORY_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_BRING_MESSAGE,
        handle_bring_message,
        schema=SERVICE_BRING_MESSAGE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_SEND_TO_BRING,
        handle_send_to_bring,
        schema=SERVICE_SEND_TO_BRING_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_BATTERIES_TO_BRING,
        handle_batteries_to_bring,
        schema=SERVICE_BATTERIES_TO_BRING_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_REORDER_IDEAS,
        handle_reorder_ideas,
        schema=SERVICE_REORDER_IDEAS_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_SORT_CHILDREN,
        handle_sort_children,
        schema=SERVICE_SORT_CHILDREN_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    for service, handler, schema in (
        (SERVICE_TRACK_TIME, handle_track_time, SERVICE_TRACK_TIME_SCHEMA),
        (SERVICE_REACT, handle_react, SERVICE_REACT_SCHEMA),
        (SERVICE_VOTE, handle_vote, SERVICE_VOTE_SCHEMA),
        (SERVICE_START_VOTING, handle_start_voting, SERVICE_START_VOTING_SCHEMA),
        (SERVICE_END_VOTING, handle_end_voting, SERVICE_END_VOTING_SCHEMA),
        (SERVICE_ADD_COMMENT, handle_add_comment, SERVICE_ADD_COMMENT_SCHEMA),
        (SERVICE_DELETE_COMMENT, handle_delete_comment, SERVICE_DELETE_COMMENT_SCHEMA),
        (SERVICE_GROUP_IDEAS, handle_group_ideas, SERVICE_GROUP_IDEAS_SCHEMA),
        (SERVICE_MOVE_BRANCH, handle_move_branch, SERVICE_MOVE_BRANCH_SCHEMA),
        (SERVICE_START_ROUND, handle_start_round, SERVICE_START_ROUND_SCHEMA),
        (SERVICE_END_ROUND, handle_end_round, SERVICE_END_ROUND_SCHEMA),
    ):
        hass.services.async_register(
            DOMAIN,
            service,
            handler,
            schema=schema,
            supports_response=SupportsResponse.OPTIONAL,
        )

    hass.services.async_register(
        DOMAIN,
        SERVICE_IMPORT_OUTLINE,
        handle_import_outline,
        schema=SERVICE_IMPORT_OUTLINE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_IMPORT_RECIPE,
        handle_import_recipe,
        schema=SERVICE_IMPORT_RECIPE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_IMPORT_MEALPLAN,
        handle_import_mealplan,
        schema=SERVICE_IMPORT_MEALPLAN_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_EXPORT_JSON,
        handle_export_json,
        schema=SERVICE_EXPORT_JSON_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_IMPORT_JSON,
        handle_import_json,
        schema=SERVICE_IMPORT_JSON_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_EXPORT_MARKDOWN,
        handle_export_markdown,
        schema=SERVICE_EXPORT_MARKDOWN_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    async def handle_save_template(call: ServiceCall) -> dict[str, Any]:
        """Keep a note with its subtasks as a template."""
        store = _require_store(hass)
        template = await store.async_save_template(
            call.data[ATTR_ID], call.data.get("name"), call.context.user_id
        )
        return {"template": template}

    async def handle_create_from_template(call: ServiceCall) -> dict[str, Any]:
        """Create a fresh copy of a template."""
        store = _require_store(hass)
        due = call.data.get(ATTR_DUE)
        idea = await store.async_create_from_template(
            call.data["template"],
            category=call.data.get(ATTR_CATEGORY),
            due=dt_util.as_local(due) if due else None,
            context=call.context,
        )
        return {"idea": idea}

    async def handle_delete_template(call: ServiceCall) -> dict[str, Any]:
        """Remove a template."""
        store = _require_store(hass)
        deleted = await store.async_delete_template(
            call.data["template"], call.context.user_id
        )
        return {"deleted": deleted}

    for service, handler, schema in (
        (SERVICE_SAVE_TEMPLATE, handle_save_template, SERVICE_SAVE_TEMPLATE_SCHEMA),
        (
            SERVICE_CREATE_FROM_TEMPLATE,
            handle_create_from_template,
            SERVICE_CREATE_FROM_TEMPLATE_SCHEMA,
        ),
        (SERVICE_DELETE_TEMPLATE, handle_delete_template, SERVICE_DELETE_TEMPLATE_SCHEMA),
    ):
        hass.services.async_register(
            DOMAIN,
            service,
            handler,
            schema=schema,
            supports_response=SupportsResponse.OPTIONAL,
        )


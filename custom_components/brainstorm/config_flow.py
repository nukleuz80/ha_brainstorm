"""Config flow for Brainstorm Hub integration."""
from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any
import uuid

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import AbortFlow, FlowResult
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er, selector
from homeassistant.helpers.entity import entity_sources
from homeassistant.helpers.network import NoURLAvailableError
from homeassistant.util import dt as dt_util

from .const import (
    CONF_MAIL_CATEGORY,
    CONF_MAIL_ENABLED,
    CONF_MAIL_MARK_SEEN,
    CONF_MAIL_MATCH,
    MAIL_MATCH_SUBJECT_START,
    MAIL_MATCHES,
    CONF_MAIL_PREFIX,
    CONF_MAIL_REPLY_SERVICE,
    CONF_MAIL_SENDERS,
    SOURCE_MAIL,
    CONF_TELEGRAM_CATEGORY,
    CONF_TELEGRAM_ENABLED,
    CONF_TELEGRAM_PREFIX,
    CONF_TELEGRAM_REPLY,
    CONF_TELEGRAM_SENDERS,
    SOURCE_TELEGRAM,
    SOURCE_WHATSAPP,
    CONF_WHATSAPP_CATEGORY,
    CONF_WHATSAPP_ENABLED,
    CONF_WHATSAPP_EVENT,
    CONF_WHATSAPP_PREFIX,
    CONF_WHATSAPP_REPLY,
    CONF_WHATSAPP_REPLY_SERVICE,
    CONF_WHATSAPP_SENDER_FIELD,
    CONF_WHATSAPP_SENDERS,
    CONF_WHATSAPP_TEXT_FIELD,
    DEFAULT_WHATSAPP_EVENT,
    DEFAULT_WHATSAPP_REPLY_SERVICE,
    CONF_CALENDAR_CATEGORIES,
    CONF_BATTERY_NOTES,
    CONF_BATTERY_NOTES_REPLACED,
    CONF_WASTE_CALENDARS,
    CONF_WASTE_CATEGORY,
    CONF_WASTE_CHOREOPS_POINTS,
    CONF_WASTE_CHOREOPS_USERS,
    CONF_WASTE_ENABLED,
    CONF_WASTE_TIME,
    DEFAULT_WASTE_TIME,
    CONF_LOCAL_TODO_NEW,
    RULE_CHOREOPS_POINTS,
    RULE_CHOREOPS_USER,
    DEFAULT_CHOREOPS_STREAK_BONUS,
    CONF_CHOREOPS_STREAK_BONUS,
    CONF_CHOREOPS_DIGEST,
    CONF_UI_LEVEL,
    DEFAULT_UI_LEVEL,
    NEW_UI_LEVEL,
    PRO_MENU_STEPS,
    UI_LEVEL_PRO,
    UI_LEVELS,
    ATTR_DUE,
    ATTR_TEXT,
    CONF_AI_ENABLED,
    CONF_AI_ENTITY,
    CONF_AI_TEXT_CLEANUP,
    CONF_DELETE_DONE_DAYS,
    CONF_ALLOWED_ECHOS,
    CONF_ARRIVAL_ENABLED,
    CONF_AUTO_EXPORT_MARKDOWN,
    CONF_BATTERY_CATEGORY,
    CONF_BATTERY_ENABLED,
    CONF_BATTERY_EXCLUDE,
    CONF_BATTERY_PHONES,
    CONF_BATTERY_THRESHOLD,
    CONF_SENSOR_RULES,
    CONDITION_ABOVE,
    CONDITION_BELOW,
    CONDITION_STATE,
    RULE_AUTO_DONE,
    RULE_CATEGORY,
    RULE_CONDITION,
    RULE_ENTITY,
    RULE_ID,
    RULE_RESET,
    RULE_RESET_ENTITY,
    RESET_DOMAINS,
    RULE_TEXT,
    RULE_VALUE,
    SENSOR_CONDITIONS,
    CONF_BRING_CATEGORY,
    CONF_CHOREOPS_ENABLED,
    CONF_CHOREOPS_POINTS,
    DEFAULT_CHOREOPS_POINTS,
    CONF_ECHO_LOCKS,
    CONF_BRING_DEFAULT_LIST,
    CONF_BRING_DONE_DAYS,
    CONF_BRING_ENABLED,
    CONF_BRING_LISTS,
    CONF_BRING_SHARE_ALL,
    CONF_CALENDAR_ENABLED,
    CONF_CALENDAR_ENTITY,
    CONF_DEFAULT_PERSON,
    CONF_DIGEST_ENABLED,
    CONF_DIGEST_PRESENCE,
    CONF_DIGEST_TIME,
    CONF_LIST_RULES,
    CONF_LIST_RULES_ENABLED,
    CONF_NATIVE_REMINDERS,
    CONF_NOTIFY_ENABLED,
    CONF_PERSON_RULES,
    CONF_PRIVACY_ENABLED,
    CONF_PRIVACY_EXPORT,
    CONF_PRIVACY_OWNER,
    CONF_PERSONS_ENABLED,
    CONF_PLACES_ENABLED,
    CONF_QUIET_ENABLED,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_REMINDER_ALEXA,
    CONF_REMINDER_DELAY,
    CONF_REMINDER_ECHOS,
    CONF_REMINDER_NOTIFY,
    CONF_REMINDERS_ENABLED,
    CONF_URGENT_DELAY,
    CONF_URGENT_ENABLED,
    CONF_URGENT_NOTIFY,
    CONF_REVIEW_DAYS,
    CONF_REVIEW_ENABLED,
    CONF_REVIEW_TIME,
    CONF_REVIEW_WEEKDAY,
    CONF_SHARE_USERS,
    CONF_VOICE_OWNERS,
    CONF_HIDE_EMPTY_CATEGORIES,
    CONF_MARKDOWN_PATH,
    CONF_SMART_FORMATTING,
    CONF_TODO_SYNC,
    CONF_SPLIT_ITEMS,
    CONF_LEARN_CATEGORIES,
    CONF_MERGE_DUPLICATES,
    CONF_MEALIE_CATEGORY,
    CONF_MEALIE_DAYS,
    CONF_VOICE_DUE,
    CONF_GLOSSARY,
    CONF_VOICE_MODE,
    DEFAULT_BATTERY_THRESHOLD,
    DEFAULT_BRING_DONE_DAYS,
    DEFAULT_HIDE_EMPTY_CATEGORIES,
    DEFAULT_MARKDOWN_PATH,
    DEFAULT_REVIEW_DAYS,
    DEFAULT_URGENT_DELAY,
    DOMAIN,
    REMINDER_ALEXA_MODES,
    REMINDER_ALEXA_OFF,
    RULE_CHANNEL,
    RULE_CHANNEL_DEFAULT,
    RULE_CHANNELS,
    RULE_NOTIFY,
    RULE_SCHEDULE_ENABLED,
    RULE_SCHEDULE_TIME,
    RULE_SCHEDULE_WEEKDAYS,
    RULE_ZONE,
    RULE_ZONE_ENABLED,
    SENTENCE_TEST_AUTO,
    SENTENCE_TEST_MAX_LENGTH,
    SERVICE_DAILY_OVERVIEW,
    SENTENCE_TEST_DONE,
    SENTENCE_TEST_MODES,
    SHARE_ALL,
    SHARE_EDIT,
    VOICE_MODE_NATIVE,
    VOICE_MODES,
)

from .bring import async_batteries_to_bring, bring_lists
from .brand import brand_strip
from .choreops import choreops_available
from .echo_locks import LOCK_DND, LOCK_ECHOS, LOCK_END, LOCK_SLOTS, LOCK_START
from . import voice_dialog, voice_done
from .daily_overview import daily_overview
from .languages import get_pack
from .local_todo import CHOICE_NEW, CHOICE_NONE, LocalList, async_create_list, local_lists
from .waste import waste_available, waste_calendars
from .messages import last_unknown_sender, resolve_person
from .mail import (
    format_senders as mail_format_senders,
    imap_available,
    parse_senders as mail_parse_senders,
)
from .telegram import (
    format_senders as telegram_format_senders,
    parse_senders as telegram_parse_senders,
    telegram_available,
)
from .whatsapp import (
    format_senders as whatsapp_format_senders,
    parse_senders as whatsapp_parse_senders,
)
from .battery_notes import battery_notes_available
from .mealie import (
    DEFAULT_MEALIE_DAYS,
    MEALIE_DAYS_MAX,
    async_import_mealplan,
    mealie_available,
)
from .reminders import format_due, phone_service_for
from .sensor_rules import to_number
from .store import BrainstormStore, get_loaded_store
from .todo_sync import is_alexa_list, list_available, sync_targets

BACK_FIELD = "go_back"
# A one-off action on the Battery Notes page, not stored
CONF_BATTERY_NOTES_BRING = "battery_notes_bring"
# One category and its own calendar, set on saving the calendar page
CALENDAR_CATEGORY_FIELD = "calendar_category"
CALENDAR_CATEGORY_ENTITY_FIELD = "calendar_category_entity"
SENSOR_RULE_PICK = "sensor_rule"
SENSOR_RULE_DELETE = "sensor_delete"
NEW_SENSOR_RULE = "new"
STORE_WAIT_ATTEMPTS = 50
STORE_WAIT_SECONDS = 0.1


def _with_back(schema: dict[Any, Any]) -> dict[Any, Any]:
    """Add the choice to go back, as forms of Home Assistant have no back button."""
    return {**schema, vol.Optional(BACK_FIELD, default=False): selector.BooleanSelector()}


def _suggested(options: dict[str, Any], key: str) -> dict[str, Any]:
    """Show a stored value in an optional field, which may be cleared."""
    return {"suggested_value": options.get(key)}


def _echo_field(multiple: bool) -> selector.EntitySelector:
    """Return a field to pick Echos."""
    return selector.EntitySelector(
        selector.EntitySelectorConfig(
            domain="media_player", integration="alexa_media", multiple=multiple
        )
    )


def _weekday_field(multiple: bool) -> selector.SelectSelector:
    """Return a field to pick days of the week."""
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=[str(day) for day in range(7)],
            multiple=multiple,
            mode=selector.SelectSelectorMode.DROPDOWN,
            translation_key=CONF_REVIEW_WEEKDAY,
        )
    )



# Settings that name one category, or a list of them
RENAME_ONE = (
    "default_category",
    CONF_MEALIE_CATEGORY,
    CONF_BRING_CATEGORY,
    CONF_BATTERY_CATEGORY,
    CONF_WASTE_CATEGORY,
    CONF_WHATSAPP_CATEGORY,
    CONF_TELEGRAM_CATEGORY,
    CONF_MAIL_CATEGORY,
)


def renamed_categories(old: list[str], new: list[str]) -> list[tuple[str, str]]:
    """Return the renamed names of the comma list, as (old, new).

    A name changed in place is a rename; so is a single name gone and a
    single one new, even when the list was reordered at the same time.
    """
    in_place = [
        (before, after)
        for before, after in zip(old, new, strict=False)
        if before != after
        and before not in new
        and after not in old
        and "Inbox" not in (before, after)
    ]
    gone = [name for name in old if name not in new]
    added = [name for name in new if name not in old]
    if not in_place and len(gone) == len(added) == 1 and "Inbox" not in gone:
        return [(gone[0], added[0])]
    return in_place


def rename_in_options(options: dict[str, Any], old: str, new: str) -> None:
    """Make every setting that names a category follow its new name."""
    for key in RENAME_ONE:
        if options.get(key) == old:
            options[key] = new
    if old in (options.get(CONF_CALENDAR_CATEGORIES) or []):
        options[CONF_CALENDAR_CATEGORIES] = [
            new if name == old else name for name in options[CONF_CALENDAR_CATEGORIES]
        ]
    links = options.get(CONF_TODO_SYNC)
    if isinstance(links, dict) and old in links:
        options[CONF_TODO_SYNC] = {
            new if name == old else name: target for name, target in links.items()
        }
    rules = options.get(CONF_SENSOR_RULES)
    if isinstance(rules, list) and any(
        isinstance(rule, dict) and rule.get(RULE_CATEGORY) == old for rule in rules
    ):
        options[CONF_SENSOR_RULES] = [
            {**rule, RULE_CATEGORY: new}
            if isinstance(rule, dict) and rule.get(RULE_CATEGORY) == old
            else rule
            for rule in rules
        ]

class BrainstormConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Brainstorm Hub."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        if user_input is not None:
            return self.async_create_entry(
                title="Brainstorm Hub",
                data={},
                options={CONF_UI_LEVEL: NEW_UI_LEVEL, **user_input},
            )

        data_schema = vol.Schema(
            {
                vol.Optional(
                    CONF_HIDE_EMPTY_CATEGORIES, default=DEFAULT_HIDE_EMPTY_CATEGORIES
                ): selector.BooleanSelector(),
                vol.Optional(
                    CONF_AUTO_EXPORT_MARKDOWN, default=False
                ): selector.BooleanSelector(),
                vol.Optional(
                    CONF_MARKDOWN_PATH, default=DEFAULT_MARKDOWN_PATH
                ): selector.TextSelector(),
            }
        )

        return self.async_show_form(step_id="user", data_schema=data_schema)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle reconfiguring the existing entry."""
        config_entry = self._get_reconfigure_entry()
        current_data = {**config_entry.data, **config_entry.options}

        if user_input is not None:
            # The update listener reloads the entry if something changed
            self.hass.config_entries.async_update_entry(
                config_entry, options={**config_entry.options, **user_input}
            )
            return self.async_abort(reason="reconfigure_successful")

        data_schema = vol.Schema(
            {
                vol.Optional(
                    CONF_HIDE_EMPTY_CATEGORIES,
                    default=current_data.get(
                        CONF_HIDE_EMPTY_CATEGORIES, DEFAULT_HIDE_EMPTY_CATEGORIES
                    ),
                ): selector.BooleanSelector(),
                vol.Optional(
                    CONF_SMART_FORMATTING,
                    default=current_data.get(CONF_SMART_FORMATTING, True),
                ): selector.BooleanSelector(),
                vol.Optional(
                    CONF_AUTO_EXPORT_MARKDOWN,
                    default=current_data.get(CONF_AUTO_EXPORT_MARKDOWN, False),
                ): selector.BooleanSelector(),
                vol.Optional(
                    CONF_MARKDOWN_PATH,
                    default=current_data.get(CONF_MARKDOWN_PATH, DEFAULT_MARKDOWN_PATH),
                ): selector.TextSelector(),
            }
        )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=data_schema,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        """Get the options flow for this handler."""
        return BrainstormOptionsFlowHandler()


class BrainstormOptionsFlowHandler(config_entries.OptionsFlow):
    """Handle options flow for Brainstorm Hub."""

    def __init__(self) -> None:
        """Initialize options flow."""
        self._selected_style_cat: str = "Inbox"
        self._shown_categories: str = ""
        self._voice_mode: str = VOICE_MODE_NATIVE
        self._rule_enabled: bool = False
        self._rule_category: str = ""
        self._rule_person: str = ""
        self._sensor_rule_id: str = ""
        self._notice: str = ""
        self._test_results: str = ""
        self._sentence: str = ""
        self._sentence_mode: str = SENTENCE_TEST_AUTO
        self._sentence_result: str = ""

    def _get_localized_menu(self, step_id: str) -> dict[str, str]:
        """Return explicit localized menu options mapping to bypass frontend cache staleness."""
        is_de = getattr(self.hass.config, "language", "en").startswith("de")
        menus_de = {
            "init": {
                "category_menu": "🏷️ Kategorien",
                "general": "Allgemeine Einstellungen & Export",
                "alexa_skill": "Alexa-Spracheingabe & Skill",
                "sentence_test": "Satz-Tester",
                "reminders": "Erinnerungen & Benachrichtigungen",
                "ai": "KI",
                "cleanup": "Erledigte Einträge löschen",
                "todo_sync": "To-do-Listen koppeln",
                "integrations": "🔗 Verbundene Integrationen",
                "battery": "Batterien",
                "sensor_rules": "Sensor-Aufgaben",
                "privacy": "Privatsphäre & Benutzer",
                "privacy_voice": "Echos & Apps Personen zuordnen",
                "close": "Fertig",
            },
            "reminders": {
                "reminder_general": "Ein/Aus & Kanäle",
                "reminder_schedule": "Ruhezeit, Briefing & Wochenrückblick",
                "reminder_lists": "Regeln pro Liste",
                "reminder_places": "Orte & Heimkommen",
                "reminder_persons": "Personen",
                "reminder_extras": "Kalender & Alexa-Erinnerungen",
                "reminder_locks": "Sperrzeiten pro Echo",
                "reminder_test": "Kanäle jetzt testen",
                "init": "Zurück",
                "close": "Fertig",
            },
            "integrations": {
                "bring": "🛒 Bring!",
                "choreops": "🏅 ChoreOps",
                "local_todo": "📋 Lokale To-do",
                "waste_collection_schedule": "🗑️ Abfallkalender",
                "battery_notes": "🔋 Battery Notes",
                "mealie": "🍲 Mealie",
                "whatsapp": "💬 WhatsApp",
                "telegram_bot": "✈️ Telegram",
                "imap": "📧 Mail",
                "init": "⬅️ Zurück",
                "close": "✅ Fertig",
            },
            "category_menu": {
                "categories": "Kategorien verwalten",
                "category_style": "Design (Farbe & Icon)",
                "init": "⬅️ Zurück",
                "close": "✅ Fertig",
            },
            "category_style_done": {
                "category_style": "Weitere Kategorie anpassen",
                "category_menu": "Zurück zu den Kategorien",
                "close": "Fertig & Schließen",
            },
        }
        menus_en = {
            "init": {
                "category_menu": "🏷️ Categories",
                "general": "General Settings & Export",
                "alexa_skill": "Alexa Voice Input & Skill",
                "sentence_test": "Sentence tester",
                "reminders": "Reminders & Notifications",
                "ai": "AI",
                "cleanup": "Delete done entries",
                "todo_sync": "Link To-do Lists",
                "integrations": "🔗 Connected integrations",
                "battery": "Batteries",
                "sensor_rules": "Sensor tasks",
                "privacy": "Privacy & Users",
                "privacy_voice": "Assign Echos & Apps to People",
                "close": "Done",
            },
            "reminders": {
                "reminder_general": "On/Off & Channels",
                "reminder_schedule": "Quiet Hours, Briefing & Weekly Review",
                "reminder_lists": "Rules per List",
                "reminder_places": "Places & Coming Home",
                "reminder_persons": "People",
                "reminder_extras": "Calendar & Alexa Reminders",
                "reminder_locks": "Lock times per Echo",
                "reminder_test": "Test channels now",
                "init": "Back",
                "close": "Done",
            },
            "integrations": {
                "bring": "🛒 Bring!",
                "choreops": "🏅 ChoreOps",
                "local_todo": "📋 Local To-do",
                "waste_collection_schedule": "🗑️ Waste calendar",
                "battery_notes": "🔋 Battery Notes",
                "mealie": "🍲 Mealie",
                "whatsapp": "💬 WhatsApp",
                "telegram_bot": "✈️ Telegram",
                "imap": "📧 Mail",
                "init": "⬅️ Back",
                "close": "✅ Done",
            },
            "category_menu": {
                "categories": "Manage categories",
                "category_style": "Design (color & icon)",
                "init": "⬅️ Back",
                "close": "✅ Done",
            },
            "category_style_done": {
                "category_style": "Customize another category",
                "category_menu": "Back to categories",
                "close": "Done & Close",
            },
        }
        return (menus_de if is_de else menus_en).get(step_id, {})

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Show options menu."""
        menu = self._level_menu(self._get_localized_menu("init"))
        if not set(self._integrations_menu()) & {
            "bring",
            "choreops",
            "local_todo",
            "waste_collection_schedule",
            "battery_notes",
            "mealie",
            "whatsapp",
            "telegram_bot",
            "imap",
        }:
            # Only offered where a connected integration is installed
            menu = {key: label for key, label in menu.items() if key != "integrations"}
        connected = self._connected_integrations()
        return self.async_show_menu(
            step_id="init",
            menu_options=menu,
            description_placeholders={
                "notice": self._take_notice(),
                # Green for switched on, white (grey) for installed but off
                "integrations_status": " · ".join(
                    f"{'🟢' if active else '⚪'} {name}"
                    for _domain, name, active, _state in connected
                ),
            },
        )

    def _connected_integrations(self) -> list[tuple[str, str, bool, str]]:
        """Return the installed connected integrations and whether they are on."""
        options = self.config_entry.options or self.config_entry.data
        active = {
            "bring": bool(options.get(CONF_BRING_ENABLED)),
            "choreops": bool(options.get(CONF_CHOREOPS_ENABLED, True)),
            "local_todo": bool(self._local_links(options)),
            "waste_collection_schedule": bool(options.get(CONF_WASTE_ENABLED)),
            "battery_notes": bool(options.get(CONF_BATTERY_ENABLED))
            and bool(options.get(CONF_BATTERY_NOTES, True)),
            "whatsapp": bool(options.get(CONF_WHATSAPP_ENABLED)),
            "telegram_bot": bool(options.get(CONF_TELEGRAM_ENABLED)),
            "imap": bool(options.get(CONF_MAIL_ENABLED)),
            # Nothing to switch on, the meal plan is taken over on request
            "mealie": True,
        }
        names = {
            "bring": "Bring!",
            "choreops": "ChoreOps",
            "local_todo": self._text("Lokale To-do", "Local To-do"),
            "waste_collection_schedule": self._text("Abfallkalender", "Waste calendar"),
            "battery_notes": "Battery Notes",
            "mealie": "Mealie",
            "whatsapp": "WhatsApp",
            "telegram_bot": "Telegram",
            "imap": "Mail",
        }
        on, off = self._text("an", "on"), self._text("aus", "off")
        return [
            (domain, names[domain], active[domain], on if active[domain] else off)
            for domain in self._integrations_menu()
            # WhatsApp is offered to everyone, so it is only named while on
            if domain in names and (domain != "whatsapp" or active[domain])
        ]

    def _integrations_menu(self) -> dict[str, str]:
        """Return the connected integrations that are installed."""
        installed = {
            "bring": bool(bring_lists(self.hass)),
            "choreops": choreops_available(self.hass),
            "waste_collection_schedule": waste_available(self.hass),
            "battery_notes": battery_notes_available(self.hass),
            "mealie": mealie_available(self.hass),
            "telegram_bot": telegram_available(self.hass),
            "imap": imap_available(self.hass),
        }
        return {
            key: label
            for key, label in self._get_localized_menu("integrations").items()
            if installed.get(key, True)
        }

    async def async_step_integrations(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Show the integrations Brainstorm works together with."""
        options = self.config_entry.options or self.config_entry.data
        on, off = self._text("an", "on"), self._text("aus", "off")
        bring = off
        if options.get(CONF_BRING_ENABLED):
            bring = f"{on} · {options.get(CONF_BRING_CATEGORY, '')}"
        choreops = off
        if options.get(CONF_CHOREOPS_ENABLED, True):
            points = int(options.get(CONF_CHOREOPS_POINTS, DEFAULT_CHOREOPS_POINTS))
            choreops = f"{on} · {points} " + self._text("Punkte", "points")
        links = self._local_links(options)
        local = off
        if links:
            local = f"{on} · " + ", ".join(
                f"{item.name} ↔ {category}"
                for item in local_lists(self.hass)
                if (category := links.get(item.entity_id))
            )
        waste = off
        if options.get(CONF_WASTE_ENABLED):
            time_of_day = str(options.get(CONF_WASTE_TIME) or DEFAULT_WASTE_TIME)
            waste = f"{on} · {time_of_day[:5]}"
        notes = off
        if options.get(CONF_BATTERY_ENABLED) and options.get(CONF_BATTERY_NOTES, True):
            notes = on
        elif options.get(CONF_BATTERY_NOTES, True):
            notes = self._text("aus · Batterien ist aus", "off · Batteries is off")
        whatsapp = off
        if options.get(CONF_WHATSAPP_ENABLED):
            count = len(options.get(CONF_WHATSAPP_SENDERS) or {})
            whatsapp = f"{on} · {count} " + self._text("Nummern", "numbers")
        telegram = off
        if options.get(CONF_TELEGRAM_ENABLED):
            count = len(options.get(CONF_TELEGRAM_SENDERS) or {})
            telegram = f"{on} · {count} " + self._text("Absender", "senders")
        mail = off
        if options.get(CONF_MAIL_ENABLED):
            count = len(options.get(CONF_MAIL_SENDERS) or {})
            mail = f"{on} · {count} " + self._text("Adressen", "addresses")
        return self.async_show_menu(
            step_id="integrations",
            menu_options=self._integrations_menu(),
            description_placeholders={
                "notice": self._take_notice(),
                "logos": brand_strip(self._connected_integrations(), 48),
                "status_bring": bring,
                "status_choreops": choreops,
                "status_local_todo": local,
                "status_waste": waste,
                "status_battery_notes": notes,
                "status_mealie": self._text(
                    f"{int(options.get(CONF_MEALIE_DAYS, DEFAULT_MEALIE_DAYS))} Tage",
                    f"{int(options.get(CONF_MEALIE_DAYS, DEFAULT_MEALIE_DAYS))} days",
                ),
                "status_whatsapp": whatsapp,
                "status_telegram": telegram,
                "status_mail": mail,
            },
        )

    def _local_links(self, options: Any) -> dict[str, str]:
        """Return the category each linked list of Local To-do belongs to."""
        local = {item.entity_id for item in local_lists(self.hass)}
        return {
            entity: category
            for category, entity in (options.get(CONF_TODO_SYNC) or {}).items()
            if entity in local
        }

    @staticmethod
    def _local_list_fields(lists: list[LocalList]) -> dict[str, str]:
        """Return a field name for every list, its name unless two share one."""
        names = [item.name.casefold() for item in lists]
        fields: dict[str, str] = {}
        for item in lists:
            unique = names.count(item.name.casefold()) == 1
            fields[item.name if unique else f"{item.name} ({item.entity_id})"] = item.entity_id
        return fields

    async def async_step_local_todo(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Link lists of Local To-do to categories, or create one for a category."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_integrations()
        store = await self._async_store()
        categories = list(store.categories)
        options = dict(self.config_entry.options or self.config_entry.data)
        lists = local_lists(self.hass)
        fields = self._local_list_fields(lists)
        names = {item.entity_id: item.name for item in lists}
        targets = dict(options.get(CONF_TODO_SYNC) or {})
        # Categories linked to a list of another integration stay as they are
        others = {c: e for c, e in targets.items() if e not in names}
        linked = self._local_links(options)
        errors: dict[str, str] = {}
        if user_input is not None:
            chosen: dict[str, str] = {}
            for field, entity in fields.items():
                choice = str(user_input.get(field) or CHOICE_NONE)
                if choice == CHOICE_NEW:
                    name = names[entity]
                    chosen[entity] = next(
                        (c for c in categories if c.casefold() == name.casefold()), name
                    )
                elif choice in categories:
                    chosen[entity] = choice
            new_for = str(user_input.get(CONF_LOCAL_TODO_NEW) or "").strip()
            wanted = [*chosen.values(), *([new_for] if new_for else [])]
            if len({c.casefold() for c in wanted}) < len(wanted) or any(
                c in others for c in wanted
            ):
                errors["base"] = "local_todo_duplicate"
            else:
                for category in wanted:
                    if category not in store.categories:
                        await store.async_add_category(category)
                if new_for:
                    try:
                        chosen[await async_create_list(self.hass, new_for)] = new_for
                    except HomeAssistantError:
                        errors["base"] = "local_todo_failed"
            if not errors:
                options[CONF_TODO_SYNC] = {
                    **others,
                    **{category: entity for entity, category in chosen.items()},
                }
                return await self._async_saved(options, "integrations")

        free = [c for c in categories if c not in others]
        choices = [
            selector.SelectOptionDict(
                value=CHOICE_NONE, label=self._text("— nicht verbunden —", "— not linked —")
            ),
            selector.SelectOptionDict(
                value=CHOICE_NEW,
                label=self._text("➕ Als neue Kategorie übernehmen", "➕ Take over as a new category"),
            ),
            *(selector.SelectOptionDict(value=c, label=c) for c in free),
        ]
        current = user_input or {}
        schema: dict[Any, Any] = {
            vol.Required(
                field,
                default=current.get(field, linked.get(entity, CHOICE_NONE)),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=choices, mode=selector.SelectSelectorMode.DROPDOWN
                )
            )
            for field, entity in fields.items()
        }
        unlinked = [c for c in free if c not in linked.values()]
        if unlinked:
            schema[vol.Optional(CONF_LOCAL_TODO_NEW)] = selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=unlinked, mode=selector.SelectSelectorMode.DROPDOWN
                )
            )
        return self.async_show_form(
            step_id="local_todo",
            data_schema=vol.Schema(_with_back(schema)),
            errors=errors,
        )

    async def async_step_waste_collection_schedule(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Create a task on the eve of every pickup of a waste calendar."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_integrations()
        store = await self._async_store()
        options = dict(self.config_entry.options or self.config_entry.data)
        users = list(store.choreops.users) if store.choreops is not None else []
        if user_input is not None:
            options[CONF_WASTE_ENABLED] = bool(user_input.get(CONF_WASTE_ENABLED))
            options[CONF_WASTE_CALENDARS] = list(
                user_input.get(CONF_WASTE_CALENDARS) or []
            )
            options[CONF_WASTE_CATEGORY] = str(
                user_input.get(CONF_WASTE_CATEGORY) or ""
            )
            options[CONF_WASTE_TIME] = str(
                user_input.get(CONF_WASTE_TIME) or DEFAULT_WASTE_TIME
            )
            if users:
                options[CONF_WASTE_CHOREOPS_USERS] = list(
                    user_input.get(CONF_WASTE_CHOREOPS_USERS) or []
                )
                points = user_input.get(CONF_WASTE_CHOREOPS_POINTS)
                options[CONF_WASTE_CHOREOPS_POINTS] = (
                    int(points) if points not in (None, "") else None
                )
            return await self._async_saved(options, "integrations")
        categories = list(store.categories)
        category = str(options.get(CONF_WASTE_CATEGORY) or "")
        if category not in categories:
            category = categories[0] if categories else ""
        schema: dict[Any, Any] = {
            vol.Required(
                CONF_WASTE_ENABLED, default=bool(options.get(CONF_WASTE_ENABLED))
            ): selector.BooleanSelector(),
            vol.Optional(
                CONF_WASTE_CALENDARS,
                default=list(
                    options.get(CONF_WASTE_CALENDARS) or waste_calendars(self.hass)
                ),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="calendar", multiple=True)
            ),
            vol.Required(
                CONF_WASTE_CATEGORY, default=category
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=categories, mode=selector.SelectSelectorMode.DROPDOWN
                )
            ),
            vol.Required(
                CONF_WASTE_TIME,
                default=str(options.get(CONF_WASTE_TIME) or DEFAULT_WASTE_TIME),
            ): selector.TimeSelector(),
        }
        if users:
            chosen = [u for u in options.get(CONF_WASTE_CHOREOPS_USERS) or [] if u]
            schema[vol.Optional(CONF_WASTE_CHOREOPS_USERS, default=chosen)] = (
                selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=sorted({*users, *chosen}, key=str.casefold),
                        multiple=True,
                        mode=selector.SelectSelectorMode.LIST,
                    )
                )
            )
            schema[
                vol.Optional(
                    CONF_WASTE_CHOREOPS_POINTS,
                    description=_suggested(options, CONF_WASTE_CHOREOPS_POINTS),
                )
            ] = selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=10000, step=1, mode=selector.NumberSelectorMode.BOX
                )
            )
        return self.async_show_form(
            step_id="waste_collection_schedule",
            data_schema=vol.Schema(_with_back(schema)),
        )

    async def async_step_battery_notes(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Use the battery types and replacement dates of Battery Notes."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_integrations()
        store = await self._async_store()
        options = dict(self.config_entry.options or self.config_entry.data)
        bring = store.todo_sync.bring if store.todo_sync is not None else None
        errors: dict[str, str] = {}
        sent = ""
        if user_input is not None:
            options[CONF_BATTERY_NOTES] = bool(user_input.get(CONF_BATTERY_NOTES))
            options[CONF_BATTERY_NOTES_REPLACED] = bool(
                user_input.get(CONF_BATTERY_NOTES_REPLACED)
            )
            if user_input.get(CONF_BATTERY_NOTES_BRING):
                try:
                    result = await async_batteries_to_bring(self.hass, store, bring)
                except ServiceValidationError as err:
                    errors["base"] = err.translation_key or "battery_bring_nothing"
                else:
                    added = ", ".join(result["added"]) or "—"
                    sent = self._text(f"🛒 Auf Bring!: {added}", f"🛒 On Bring!: {added}")
            if not errors:
                self.hass.config_entries.async_update_entry(
                    self.config_entry, options=options
                )
                self._notice = sent or self._text(
                    "✅ Gespeichert und aktiv.", "✅ Saved and active."
                )
                return await self.async_step_integrations()
        schema: dict[Any, Any] = {
            vol.Required(
                CONF_BATTERY_NOTES, default=bool(options.get(CONF_BATTERY_NOTES, True))
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_BATTERY_NOTES_REPLACED,
                default=bool(options.get(CONF_BATTERY_NOTES_REPLACED, True)),
            ): selector.BooleanSelector(),
        }
        if bring is not None:
            schema[vol.Optional(CONF_BATTERY_NOTES_BRING, default=False)] = (
                selector.BooleanSelector()
            )
        return self.async_show_form(
            step_id="battery_notes",
            data_schema=vol.Schema(_with_back(schema)),
            errors=errors,
        )

    async def async_step_mealie(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Take over the meal plan of Mealie, with the ingredients of each recipe."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_integrations()
        store = await self._async_store()
        options = dict(self.config_entry.options or self.config_entry.data)
        errors: dict[str, str] = {}
        if user_input is not None:
            options[CONF_MEALIE_DAYS] = int(
                user_input.get(CONF_MEALIE_DAYS, DEFAULT_MEALIE_DAYS)
            )
            category = user_input.get(CONF_MEALIE_CATEGORY) or ""
            if category:
                options[CONF_MEALIE_CATEGORY] = category
            else:
                options.pop(CONF_MEALIE_CATEGORY, None)
            done = ""
            if user_input.get("mealie_import"):
                try:
                    added = await async_import_mealplan(
                        self.hass, store, options[CONF_MEALIE_DAYS], category or None
                    )
                except ServiceValidationError as err:
                    errors["base"] = err.translation_key or "mealie_missing"
                else:
                    done = self._text(
                        f"🍲 {added['title']}: {added['meals']} Gerichte übernommen.",
                        f"🍲 {added['title']}: {added['meals']} meals taken over.",
                    )
            if not errors:
                self.hass.config_entries.async_update_entry(
                    self.config_entry, options=options
                )
                self._notice = done or self._text(
                    "✅ Gespeichert und aktiv.", "✅ Saved and active."
                )
                return await self.async_step_integrations()
        categories = [c for c in store.categories if c]
        bring = store.todo_sync.bring if store.todo_sync is not None else None
        if bring is not None:
            # Ingredients in the Bring category could not go to Bring any more
            categories = [c for c in categories if c != bring.category]
        schema: dict[Any, Any] = {
            vol.Required(
                CONF_MEALIE_DAYS,
                default=int(options.get(CONF_MEALIE_DAYS, DEFAULT_MEALIE_DAYS)),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1, max=MEALIE_DAYS_MAX, step=1,
                    mode=selector.NumberSelectorMode.SLIDER,
                )
            ),
            vol.Optional(
                CONF_MEALIE_CATEGORY,
                description=_suggested(options, CONF_MEALIE_CATEGORY),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=categories, mode=selector.SelectSelectorMode.DROPDOWN
                )
            ),
            vol.Optional("mealie_import", default=False): selector.BooleanSelector(),
        }
        return self.async_show_form(
            step_id="mealie",
            data_schema=vol.Schema(_with_back(schema)),
            errors=errors,
        )

    def _messenger_senders(
        self,
        user_input: dict[str, Any],
        field: str,
        enabled: str,
        parse: Callable[[str], tuple[dict[str, str], list[str]]],
        hint: dict[str, str],
    ) -> tuple[dict[str, str] | None, str]:
        """Read the allowed senders of a messenger page.

        Return the senders with their person entity, or None with "invalid" or
        "missing" as the reason the form is shown again.
        """
        senders, bad = parse(str(user_input.get(field) or ""))
        unknown = [
            person
            for person in senders.values()
            if resolve_person(self.hass, person) is None
        ]
        if bad or unknown:
            hint["hint"] = self._text("⚠️ Nicht erkannt: ", "⚠️ Not recognised: ") + (
                ", ".join([*bad, *unknown])
            )
            return None, "invalid"
        if user_input.get(enabled) and not senders:
            return None, "missing"
        return {
            sender: resolve_person(self.hass, person) or person
            for sender, person in senders.items()
        }, ""

    def _messenger_schema(
        self,
        values: dict[str, Any],
        categories: list[str],
        keys: tuple[str, str, str, str, str],
        senders_text: str,
    ) -> dict[Any, Any]:
        """Return the fields every messenger page shares."""
        enabled, senders, category, prefix, reply = keys
        return {
            vol.Required(
                enabled, default=bool(values.get(enabled))
            ): selector.BooleanSelector(),
            vol.Optional(
                senders, description={"suggested_value": senders_text}
            ): selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
            vol.Optional(
                category, description=_suggested(values, category)
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=categories,
                    custom_value=True,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(
                prefix, description=_suggested(values, prefix)
            ): selector.TextSelector(),
            vol.Required(
                reply, default=bool(values.get(reply, True))
            ): selector.BooleanSelector(),
        }

    def _unknown_hint(self, source: str) -> str:
        """Name who last wrote without being allowed, to copy the id from."""
        if not (sender := last_unknown_sender(self.hass, source)):
            return ""
        return self._text(
            f"ℹ️ Zuletzt geschrieben, aber nicht erlaubt: `{sender}`",
            f"ℹ️ Last wrote without being allowed: `{sender}`",
        )

    async def async_step_whatsapp(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Add the WhatsApp messages of known numbers as notes."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_integrations()
        store = await self._async_store()
        options = dict(self.config_entry.options or self.config_entry.data)
        errors: dict[str, str] = {}
        placeholders = {"hint": self._unknown_hint(SOURCE_WHATSAPP)}
        if user_input is not None:
            senders, reason = self._messenger_senders(
                user_input,
                CONF_WHATSAPP_SENDERS,
                CONF_WHATSAPP_ENABLED,
                whatsapp_parse_senders,
                placeholders,
            )
            if reason == "invalid":
                errors[CONF_WHATSAPP_SENDERS] = "whatsapp_senders_invalid"
            elif reason == "missing":
                errors[CONF_WHATSAPP_SENDERS] = "whatsapp_senders_missing"
            else:
                options[CONF_WHATSAPP_ENABLED] = bool(
                    user_input.get(CONF_WHATSAPP_ENABLED)
                )
                options[CONF_WHATSAPP_SENDERS] = senders
                for key in (
                    CONF_WHATSAPP_CATEGORY,
                    CONF_WHATSAPP_PREFIX,
                    CONF_WHATSAPP_EVENT,
                    CONF_WHATSAPP_TEXT_FIELD,
                    CONF_WHATSAPP_SENDER_FIELD,
                    CONF_WHATSAPP_REPLY_SERVICE,
                ):
                    options[key] = str(user_input.get(key) or "").strip()
                options[CONF_WHATSAPP_REPLY] = bool(user_input.get(CONF_WHATSAPP_REPLY))
                return await self._async_saved(options, "integrations")
        values = {**options, **(user_input or {})}
        senders_text = values.get(CONF_WHATSAPP_SENDERS) or ""
        if isinstance(senders_text, dict):
            senders_text = whatsapp_format_senders(senders_text)
        schema = self._messenger_schema(
            values,
            list(store.categories),
            (
                CONF_WHATSAPP_ENABLED,
                CONF_WHATSAPP_SENDERS,
                CONF_WHATSAPP_CATEGORY,
                CONF_WHATSAPP_PREFIX,
                CONF_WHATSAPP_REPLY,
            ),
            senders_text,
        )
        schema.update(
            {
                vol.Optional(
                    CONF_WHATSAPP_EVENT,
                    description={
                        "suggested_value": values.get(CONF_WHATSAPP_EVENT)
                        or DEFAULT_WHATSAPP_EVENT
                    },
                ): selector.TextSelector(),
                vol.Optional(
                    CONF_WHATSAPP_TEXT_FIELD,
                    description=_suggested(values, CONF_WHATSAPP_TEXT_FIELD),
                ): selector.TextSelector(),
                vol.Optional(
                    CONF_WHATSAPP_SENDER_FIELD,
                    description=_suggested(values, CONF_WHATSAPP_SENDER_FIELD),
                ): selector.TextSelector(),
                vol.Optional(
                    CONF_WHATSAPP_REPLY_SERVICE,
                    description={
                        "suggested_value": values.get(CONF_WHATSAPP_REPLY_SERVICE)
                        or DEFAULT_WHATSAPP_REPLY_SERVICE
                    },
                ): selector.TextSelector(),
            }
        )
        return self.async_show_form(
            step_id="whatsapp",
            data_schema=vol.Schema(_with_back(schema)),
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_telegram_bot(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Add the Telegram messages of known users as notes."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_integrations()
        store = await self._async_store()
        options = dict(self.config_entry.options or self.config_entry.data)
        errors: dict[str, str] = {}
        placeholders = {"hint": self._unknown_hint(SOURCE_TELEGRAM)}
        if user_input is not None:
            senders, reason = self._messenger_senders(
                user_input,
                CONF_TELEGRAM_SENDERS,
                CONF_TELEGRAM_ENABLED,
                telegram_parse_senders,
                placeholders,
            )
            if reason == "invalid":
                errors[CONF_TELEGRAM_SENDERS] = "telegram_senders_invalid"
            elif reason == "missing":
                errors[CONF_TELEGRAM_SENDERS] = "telegram_senders_missing"
            else:
                options[CONF_TELEGRAM_ENABLED] = bool(
                    user_input.get(CONF_TELEGRAM_ENABLED)
                )
                options[CONF_TELEGRAM_SENDERS] = senders
                for key in (CONF_TELEGRAM_CATEGORY, CONF_TELEGRAM_PREFIX):
                    options[key] = str(user_input.get(key) or "").strip()
                options[CONF_TELEGRAM_REPLY] = bool(user_input.get(CONF_TELEGRAM_REPLY))
                return await self._async_saved(options, "integrations")
        values = {**options, **(user_input or {})}
        senders_text = values.get(CONF_TELEGRAM_SENDERS) or ""
        if isinstance(senders_text, dict):
            senders_text = telegram_format_senders(senders_text)
        schema = self._messenger_schema(
            values,
            list(store.categories),
            (
                CONF_TELEGRAM_ENABLED,
                CONF_TELEGRAM_SENDERS,
                CONF_TELEGRAM_CATEGORY,
                CONF_TELEGRAM_PREFIX,
                CONF_TELEGRAM_REPLY,
            ),
            senders_text,
        )
        return self.async_show_form(
            step_id="telegram_bot",
            data_schema=vol.Schema(_with_back(schema)),
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_imap(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Add the mails of known addresses as notes."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_integrations()
        store = await self._async_store()
        options = dict(self.config_entry.options or self.config_entry.data)
        errors: dict[str, str] = {}
        placeholders = {"hint": self._unknown_hint(SOURCE_MAIL)}
        if user_input is not None:
            senders, reason = self._messenger_senders(
                user_input,
                CONF_MAIL_SENDERS,
                CONF_MAIL_ENABLED,
                mail_parse_senders,
                placeholders,
            )
            if reason == "invalid":
                errors[CONF_MAIL_SENDERS] = "mail_senders_invalid"
            elif reason == "missing":
                errors[CONF_MAIL_SENDERS] = "mail_senders_missing"
            else:
                options[CONF_MAIL_ENABLED] = bool(user_input.get(CONF_MAIL_ENABLED))
                options[CONF_MAIL_SENDERS] = senders
                for key in (CONF_MAIL_CATEGORY, CONF_MAIL_PREFIX, CONF_MAIL_REPLY_SERVICE):
                    options[key] = str(user_input.get(key) or "").strip()
                options[CONF_MAIL_MARK_SEEN] = bool(user_input.get(CONF_MAIL_MARK_SEEN))
                options[CONF_MAIL_MATCH] = str(
                    user_input.get(CONF_MAIL_MATCH) or MAIL_MATCH_SUBJECT_START
                )
                return await self._async_saved(options, "integrations")
        values = {**options, **(user_input or {})}
        senders_text = values.get(CONF_MAIL_SENDERS) or ""
        if isinstance(senders_text, dict):
            senders_text = mail_format_senders(senders_text)
        schema = self._messenger_schema(
            values,
            list(store.categories),
            (
                CONF_MAIL_ENABLED,
                CONF_MAIL_SENDERS,
                CONF_MAIL_CATEGORY,
                CONF_MAIL_PREFIX,
                CONF_MAIL_MARK_SEEN,
            ),
            senders_text,
        )
        # Right before the keyword, which it decides about
        fields = list(schema.items())
        match_field = (
            vol.Required(
                CONF_MAIL_MATCH,
                default=str(values.get(CONF_MAIL_MATCH) or MAIL_MATCH_SUBJECT_START),
            ),
            selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=list(MAIL_MATCHES),
                    translation_key=CONF_MAIL_MATCH,
                    mode=selector.SelectSelectorMode.LIST,
                )
            ),
        )
        fields.insert(3, match_field)
        schema = dict(fields)
        notify = sorted(
            f"notify.{service}"
            for service in self.hass.services.async_services_for_domain("notify")
        )
        schema[
            vol.Optional(
                CONF_MAIL_REPLY_SERVICE,
                description=_suggested(values, CONF_MAIL_REPLY_SERVICE),
            )
        ] = selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=notify,
                custom_value=True,
                mode=selector.SelectSelectorMode.DROPDOWN,
            )
        )
        return self.async_show_form(
            step_id="imap",
            data_schema=vol.Schema(_with_back(schema)),
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_choreops(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Hand notes to ChoreOps as chores with points."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_integrations()
        options = dict(self.config_entry.options or self.config_entry.data)
        if user_input is not None:
            options[CONF_CHOREOPS_ENABLED] = bool(user_input.get(CONF_CHOREOPS_ENABLED))
            options[CONF_CHOREOPS_POINTS] = int(
                user_input.get(CONF_CHOREOPS_POINTS, DEFAULT_CHOREOPS_POINTS)
            )
            options[CONF_CHOREOPS_DIGEST] = bool(user_input.get(CONF_CHOREOPS_DIGEST, True))
            options[CONF_CHOREOPS_STREAK_BONUS] = int(
                user_input.get(CONF_CHOREOPS_STREAK_BONUS, DEFAULT_CHOREOPS_STREAK_BONUS)
            )
            return await self._async_saved(options, "integrations")
        schema = {
            vol.Required(
                CONF_CHOREOPS_ENABLED,
                default=bool(options.get(CONF_CHOREOPS_ENABLED, True)),
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_CHOREOPS_POINTS,
                default=int(options.get(CONF_CHOREOPS_POINTS, DEFAULT_CHOREOPS_POINTS)),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=10000, step=1, mode=selector.NumberSelectorMode.BOX
                )
            ),
            vol.Required(
                CONF_CHOREOPS_DIGEST,
                default=bool(options.get(CONF_CHOREOPS_DIGEST, True)),
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_CHOREOPS_STREAK_BONUS,
                default=int(
                    options.get(CONF_CHOREOPS_STREAK_BONUS, DEFAULT_CHOREOPS_STREAK_BONUS)
                ),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=1000, step=1, mode=selector.NumberSelectorMode.BOX
                )
            ),
        }
        return self.async_show_form(
            step_id="choreops", data_schema=vol.Schema(_with_back(schema))
        )

    async def async_step_category_menu(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Show the category settings: the list itself and its design."""
        store = await self._async_store()
        styled = len({*store.category_icons, *store.category_colors})
        return self.async_show_menu(
            step_id="category_menu",
            menu_options=self._get_localized_menu("category_menu"),
            description_placeholders={
                "notice": self._take_notice(),
                "categories": ", ".join(store.categories),
                "count": str(len(store.categories)),
                "styled": str(styled),
            },
        )

    async def async_step_category_style(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Select a category to customize its icon and color."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_category_menu()
        store = await self._async_store()
        current_cats = (
            store.categories
            if store and store.categories
            else list(get_pack(self.hass.config.language).default_categories)
        )

        if user_input is not None:
            self._selected_style_cat = user_input.get("category", current_cats[0])
            return await self.async_step_category_style_edit()

        current_icons = store.category_icons if store else {}
        current_colors = store.category_colors if store else {}

        cat_options = []
        for c in current_cats:
            details = []
            if current_icons.get(c):
                details.append(f"Icon: {current_icons[c]}")
            if current_colors.get(c):
                details.append(f"Farbe: {current_colors[c]}")
            label = f"{c} ({', '.join(details)})" if details else f"{c} (Standard)"
            cat_options.append({"value": c, "label": label})

        data_schema = vol.Schema(
            {
                vol.Required("category", default=current_cats[0]): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=cat_options,
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                )
            }
        )
        return self.async_show_form(
            step_id="category_style",
            data_schema=vol.Schema(_with_back(data_schema.schema)),
            last_step=False,
        )

    async def async_step_category_style_edit(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Edit icon and color for the selected category."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_category_style()
        store = await self._async_store()
        cat = getattr(self, "_selected_style_cat", "Inbox")

        current_icon = (store.category_icons.get(cat) if store else None) or ""
        current_color_hex = (store.category_colors.get(cat) if store else None) or ""

        current_rgb = None
        if current_color_hex and current_color_hex.startswith("#") and len(current_color_hex) == 7:
            try:
                current_rgb = [
                    int(current_color_hex[1:3], 16),
                    int(current_color_hex[3:5], 16),
                    int(current_color_hex[5:7], 16),
                ]
            except ValueError:
                current_rgb = None

        if user_input is not None:
            if store:
                reset = user_input.get("reset_style", False)
                if reset:
                    await store.async_set_category_style(cat, reset=True)
                else:
                    icon_val = user_input.get("icon")
                    color_val = user_input.get("color")
                    hex_color = None
                    if color_val:
                        hex_color = f"#{int(color_val[0]):02x}{int(color_val[1]):02x}{int(color_val[2]):02x}"

                    await store.async_set_category_style(
                        cat,
                        icon=icon_val,
                        color=hex_color,
                    )
            return await self.async_step_category_style_done()

        schema_dict: dict[Any, Any] = {}
        icon_config = selector.IconSelectorConfig()
        if current_icon:
            schema_dict[vol.Optional("icon", default=current_icon)] = selector.IconSelector(icon_config)
        else:
            schema_dict[vol.Optional("icon")] = selector.IconSelector(icon_config)

        color_config = selector.ColorRGBSelectorConfig()
        if current_rgb:
            schema_dict[vol.Optional("color", default=current_rgb)] = selector.ColorRGBSelector(color_config)
        else:
            schema_dict[vol.Optional("color")] = selector.ColorRGBSelector(color_config)

        schema_dict[vol.Optional("reset_style", default=False)] = selector.BooleanSelector()

        return self.async_show_form(
            step_id="category_style_edit",
            data_schema=vol.Schema(_with_back(schema_dict)),
            description_placeholders={"category": cat},
            last_step=True,
        )

    async def async_step_category_style_done(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Show completion options."""
        return self.async_show_menu(
            step_id="category_style_done",
            menu_options=self._get_localized_menu("category_style_done"),
            description_placeholders={"category": getattr(self, "_selected_style_cat", "")},
        )

    async def async_step_close(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Finish and close the options flow."""
        options = dict(self.config_entry.options or self.config_entry.data)
        return self.async_create_entry(title="", data=options)

    async def async_step_categories(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage categories."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_category_menu()
        options = dict(self.config_entry.options or self.config_entry.data)
        store = await self._async_store()
        current_cats = (
            store.categories
            if store and store.categories
            else list(get_pack(self.hass.config.language).default_categories)
        )

        if user_input is not None:
            if store:
                # 1. Process manual comma list edit. The field is pre-filled, so only
                # apply it if the user changed it, and first, so it cannot revert 2/3.
                edited_list = user_input.get("edit_categories")
                if edited_list and edited_list.strip() != self._shown_categories:
                    parsed = [c.strip() for c in edited_list.split(",") if c.strip()]
                    if parsed:
                        # A name changed in place is a rename: its notes and
                        # settings go with it instead of falling to the Inbox
                        for before, after in renamed_categories(current_cats, parsed):
                            if await store.async_rename_category(before, after):
                                rename_in_options(options, before, after)
                        await store.async_set_categories(parsed)

                # 2. Process delete
                cat_to_del = user_input.get("delete_category")
                if cat_to_del and cat_to_del != "none":
                    await store.async_remove_category(cat_to_del)

                # 3. Process add
                cat_to_add = user_input.get("add_category")
                if cat_to_add and cat_to_add.strip():
                    await store.async_add_category(cat_to_add.strip())

            if CONF_HIDE_EMPTY_CATEGORIES in user_input:
                options[CONF_HIDE_EMPTY_CATEGORIES] = user_input[CONF_HIDE_EMPTY_CATEGORIES]

            return await self._async_saved(options, "category_menu")

        delete_options = [{"value": "none", "label": "Keine löschen"}]
        for c in current_cats:
            if c != "Inbox":
                delete_options.append({"value": c, "label": f"{c} löschen"})

        self._shown_categories = ", ".join(current_cats)

        data_schema = vol.Schema(
            {
                vol.Optional("add_category"): selector.TextSelector(
                    selector.TextSelectorConfig(
                        type=selector.TextSelectorType.TEXT,
                        autocomplete="off",
                    )
                ),
                vol.Optional("delete_category", default="none"): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=delete_options,
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Optional(
                    "edit_categories",
                    default=self._shown_categories,
                ): selector.TextSelector(
                    selector.TextSelectorConfig(
                        type=selector.TextSelectorType.TEXT,
                    )
                ),
                vol.Optional(
                    CONF_HIDE_EMPTY_CATEGORIES,
                    default=options.get(
                        CONF_HIDE_EMPTY_CATEGORIES, DEFAULT_HIDE_EMPTY_CATEGORIES
                    ),
                ): selector.BooleanSelector(),
            }
        )

        return self.async_show_form(
            step_id="categories",
            data_schema=vol.Schema(_with_back(data_schema.schema)),
            description_placeholders={"current_cats": self._shown_categories},
        )

    async def async_step_general(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage general settings and export."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_init()
        options = dict(self.config_entry.options or self.config_entry.data)
        store = await self._async_store()
        current_cats = (
            store.categories
            if store and store.categories
            else list(get_pack(self.hass.config.language).default_categories)
        )

        if user_input is not None:
            options.update(user_input)
            # The frontend omits a cleared selector, which has to reset the list
            options[CONF_ALLOWED_ECHOS] = user_input.get(CONF_ALLOWED_ECHOS, [])
            options[CONF_GLOSSARY] = user_input.get(CONF_GLOSSARY, "")
            return await self._async_saved(options, "init")

        cat_options = [{"value": c, "label": c} for c in current_cats]

        data_schema = vol.Schema(
            {
                vol.Optional(
                    CONF_UI_LEVEL,
                    default=options.get(CONF_UI_LEVEL, DEFAULT_UI_LEVEL),
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=UI_LEVELS,
                        mode=selector.SelectSelectorMode.LIST,
                        translation_key=CONF_UI_LEVEL,
                    )
                ),
                vol.Optional(
                    "default_category",
                    default=options.get("default_category", "Inbox"),
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=cat_options,
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Optional(
                    CONF_SMART_FORMATTING,
                    default=options.get(CONF_SMART_FORMATTING, True),
                ): selector.BooleanSelector(),
                vol.Optional(
                    CONF_VOICE_DUE,
                    default=options.get(CONF_VOICE_DUE, True),
                ): selector.BooleanSelector(),
                vol.Optional(
                    CONF_SPLIT_ITEMS,
                    default=options.get(CONF_SPLIT_ITEMS, True),
                ): selector.BooleanSelector(),
                vol.Optional(
                    CONF_LEARN_CATEGORIES,
                    default=options.get(CONF_LEARN_CATEGORIES, True),
                ): selector.BooleanSelector(),
                vol.Optional(
                    CONF_MERGE_DUPLICATES,
                    default=options.get(CONF_MERGE_DUPLICATES, True),
                ): selector.BooleanSelector(),
                vol.Optional(
                    CONF_GLOSSARY, description=_suggested(options, CONF_GLOSSARY)
                ): selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
                vol.Optional(
                    CONF_AUTO_EXPORT_MARKDOWN,
                    default=options.get(CONF_AUTO_EXPORT_MARKDOWN, False),
                ): selector.BooleanSelector(),
                vol.Optional(
                    CONF_MARKDOWN_PATH,
                    default=options.get(CONF_MARKDOWN_PATH, DEFAULT_MARKDOWN_PATH),
                ): selector.TextSelector(
                    selector.TextSelectorConfig(
                        type=selector.TextSelectorType.TEXT,
                    )
                ),
                vol.Optional(
                    CONF_ALLOWED_ECHOS,
                    description={
                        "suggested_value": options.get(CONF_ALLOWED_ECHOS, [])
                    },
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain="media_player",
                        integration="alexa_media",
                        multiple=True,
                    )
                ),
            }
        )

        return self.async_show_form(
            step_id="general",
            data_schema=vol.Schema(_with_back(data_schema.schema)),
        )

    async def async_step_alexa_skill(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Choose how Alexa voice input reaches Brainstorm."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_init()
        options = dict(self.config_entry.options or self.config_entry.data)

        if user_input is not None:
            self._voice_mode = user_input[CONF_VOICE_MODE]
            if self._voice_mode == VOICE_MODE_NATIVE:
                options[CONF_VOICE_MODE] = self._voice_mode
                return await self._async_saved(options, "init")
            return await self.async_step_alexa_skill_setup()

        return self.async_show_form(
            step_id="alexa_skill",
            data_schema=vol.Schema(
                _with_back(
                {
                    vol.Required(
                        CONF_VOICE_MODE,
                        default=options.get(CONF_VOICE_MODE, VOICE_MODE_NATIVE),
                    ): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=VOICE_MODES,
                            mode=selector.SelectSelectorMode.LIST,
                            translation_key=CONF_VOICE_MODE,
                        )
                    ),
                })
            ),
            last_step=False,
        )

    async def async_step_alexa_skill_setup(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Show what the user needs to build their own skill."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_alexa_skill()
        options = dict(self.config_entry.options or self.config_entry.data)
        skill = (await self._async_store()).alexa_skill

        if user_input is not None:
            if user_input.get("reset_skill"):
                await skill.async_reset()
            elif device_name := (user_input.get("device_name") or "").strip():
                await skill.async_name_last_unknown_device(device_name)
            options[CONF_VOICE_MODE] = self._voice_mode
            return await self._async_saved(options, "init")

        schema: dict[Any, Any] = {}
        errors: dict[str, str] = {}
        try:
            skill_code = skill.get_skill_code()
        except NoURLAvailableError:
            errors["base"] = "no_public_url"
        else:
            copy_field = selector.TextSelector(
                selector.TextSelectorConfig(multiline=True)
            )
            schema[
                vol.Optional("skill_code", description={"suggested_value": skill_code})
            ] = copy_field
            schema[
                vol.Optional(
                    "interaction_model",
                    description={"suggested_value": skill.get_interaction_model()},
                )
            ] = copy_field
        unknown = skill.last_unknown_device
        if unknown is not None:
            schema[vol.Optional("device_name")] = selector.TextSelector()
        schema[vol.Optional("reset_skill", default=False)] = selector.BooleanSelector()

        last = skill.last_request
        return self.async_show_form(
            step_id="alexa_skill_setup",
            data_schema=vol.Schema(_with_back(schema)),
            errors=errors,
            description_placeholders={
                "linked": "✅" if skill.is_linked else "❌",
                "unknown_device": unknown["time"] if unknown else "–",
                "last_request": (
                    f"{last['time']} ({last['device']}): {last['text']}" if last else "–"
                ),
            },
            last_step=True,
        )

    async def async_step_privacy(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Switch private ideas on and choose the main user."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_init()
        options = dict(self.config_entry.options or self.config_entry.data)
        errors: dict[str, str] = {}
        if user_input is not None:
            if user_input[CONF_PRIVACY_ENABLED] and not user_input.get(CONF_PRIVACY_OWNER):
                errors[CONF_PRIVACY_OWNER] = "owner_required"
            else:
                options.pop(CONF_SHARE_USERS, None)
                options.update(user_input)
                return await self._async_saved(options, "init")

        users = [
            selector.SelectOptionDict(value=user.id, label=user.name or user.id)
            for user in await self.hass.auth.async_get_users()
            if user.is_active and not user.system_generated
        ]
        return self.async_show_form(
            step_id="privacy",
            errors=errors,
            data_schema=vol.Schema(
                _with_back(
                    {
                        vol.Required(
                            CONF_PRIVACY_ENABLED,
                            default=options.get(CONF_PRIVACY_ENABLED, False),
                        ): selector.BooleanSelector(),
                        vol.Optional(
                            CONF_PRIVACY_OWNER,
                            description=_suggested(options, CONF_PRIVACY_OWNER),
                        ): selector.SelectSelector(
                            selector.SelectSelectorConfig(
                                options=users,
                                mode=selector.SelectSelectorMode.DROPDOWN,
                            )
                        ),
                        vol.Optional(
                            CONF_SHARE_USERS,
                            description=_suggested(options, CONF_SHARE_USERS),
                        ): selector.SelectSelector(
                            selector.SelectSelectorConfig(
                                options=users,
                                multiple=True,
                                mode=selector.SelectSelectorMode.DROPDOWN,
                            )
                        ),
                        vol.Required(
                            CONF_PRIVACY_EXPORT,
                            default=options.get(CONF_PRIVACY_EXPORT, False),
                        ): selector.BooleanSelector(),
                    }
                )
            ),
        )

    async def async_step_privacy_voice(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Assign one Echo or Alexa app to a person."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_init()
        options = dict(self.config_entry.options or self.config_entry.data)
        owners = dict(options.get(CONF_VOICE_OWNERS) or {})
        if user_input is not None:
            device = user_input["device"]
            if user_input.get("voice_user"):
                owners[device] = user_input["voice_user"]
            else:
                owners.pop(device, None)
            options[CONF_VOICE_OWNERS] = owners
            return await self._async_saved(options, "privacy_voice")

        names = {
            user.id: user.name or user.id
            for user in await self.hass.auth.async_get_users()
            if user.is_active and not user.system_generated
        }
        store = await self._async_store()
        devices = store.alexa_skill.known_device_names() | set(owners)
        sources = entity_sources(self.hass)
        for state in self.hass.states.async_all("media_player"):
            source = sources.get(state.entity_id)
            if source is not None and source["domain"] == "alexa_media":
                devices.add(state.attributes.get("friendly_name") or state.entity_id)
        assignments = "\n\n".join(
            f"• {device}: {names.get(user_id, user_id)}"
            for device, user_id in sorted(owners.items())
        ) or self._text("Noch keine Zuordnung", "Nothing assigned yet")
        return self.async_show_form(
            step_id="privacy_voice",
            description_placeholders={
                "assignments": assignments,
                "notice": self._take_notice(),
            },
            data_schema=vol.Schema(
                _with_back(
                    {
                        vol.Required("device"): selector.SelectSelector(
                            selector.SelectSelectorConfig(
                                options=sorted(devices),
                                custom_value=True,
                                mode=selector.SelectSelectorMode.DROPDOWN,
                            )
                        ),
                        vol.Optional("voice_user"): selector.SelectSelector(
                            selector.SelectSelectorConfig(
                                options=[
                                    selector.SelectOptionDict(value=uid, label=name)
                                    for uid, name in names.items()
                                ],
                                mode=selector.SelectSelectorMode.DROPDOWN,
                            )
                        ),
                    }
                )
            ),
        )

    def _notify_service_options(self) -> list[str]:
        """Return every notify target this installation has set up."""
        services = {
            f"notify.{name}"
            for name in self.hass.services.async_services().get("notify", {})
            if name != "send_message" and not name.startswith("alexa_media")
        }
        # A phone's entity is the same target as its service, which can show buttons
        for entity_id in self.hass.states.async_entity_ids("notify"):
            if phone_service_for(self.hass, entity_id) == entity_id:
                services.add(entity_id)
        return sorted(services)

    def _notify_field(self) -> selector.SelectSelector:
        """Return a field to pick notification services."""
        return selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=self._notify_service_options(),
                multiple=True,
                custom_value=True,
                mode=selector.SelectSelectorMode.DROPDOWN,
            )
        )

    @staticmethod
    def _minutes_field(maximum: int) -> selector.NumberSelector:
        """Return a field for a number of minutes."""
        return selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=0,
                max=maximum,
                step=5,
                unit_of_measurement="min",
                mode=selector.NumberSelectorMode.BOX,
            )
        )

    async def _async_save_reminder_options(
        self, clearable: tuple[str, ...], user_input: dict[str, Any]
    ) -> FlowResult:
        """Save a form, where the frontend omits fields that were cleared."""
        options = dict(self.config_entry.options or self.config_entry.data)
        for key in clearable:
            options.pop(key, None)
        options.update(user_input)
        return await self._async_saved(options, "reminders")

    async def _async_saved(self, options: dict[str, Any], back_to: str) -> FlowResult:
        """Apply settings at once and go back to the menu instead of closing."""
        self.hass.config_entries.async_update_entry(self.config_entry, options=options)
        self._notice = self._text("✅ Gespeichert und aktiv.", "✅ Saved and active.")
        step = getattr(self, f"async_step_{back_to}")
        return await step()

    def _level_menu(self, menu: dict[str, str]) -> dict[str, str]:
        """Leave out the menu entries that only pros see."""
        options = self.config_entry.options or self.config_entry.data
        if options.get(CONF_UI_LEVEL, DEFAULT_UI_LEVEL) == UI_LEVEL_PRO:
            return menu
        return {key: label for key, label in menu.items() if key not in PRO_MENU_STEPS}

    def _take_notice(self) -> str:
        """Return the message about the last action, shown only once."""
        notice, self._notice = self._notice, ""
        return notice

    def _text(self, german: str, english: str) -> str:
        """Return a text in the language of Home Assistant."""
        is_german = getattr(self.hass.config, "language", "en").startswith("de")
        return german if is_german else english

    async def _async_store(self) -> BrainstormStore:
        """Return the store, which is briefly gone while new settings are applied."""
        for _ in range(STORE_WAIT_ATTEMPTS):
            store = get_loaded_store(self.hass)
            if store is not None:
                return store
            await asyncio.sleep(STORE_WAIT_SECONDS)
        raise AbortFlow("store_not_ready")

    def _reminder_status(self) -> dict[str, str]:
        """Describe what is switched on, shown below the entry of each section."""
        options = dict(self.config_entry.options or self.config_entry.data)

        def item(active: bool, german: str, english: str, detail: str = "") -> str:
            text = self._text(german, english)
            return f"{'🟢' if active else '⚪'} {text}{f': {detail}' if detail else ''}"

        def switch(active: bool, detail: str = "") -> str:
            return item(active, "An" if active else "Aus", "On" if active else "Off", detail)

        mode = options.get(CONF_REMINDER_ALEXA, REMINDER_ALEXA_OFF)
        services = options.get(CONF_REMINDER_NOTIFY) or []
        quiet = (
            f"{str(options[CONF_QUIET_START])[:5]}–{str(options[CONF_QUIET_END])[:5]}"
            if options.get(CONF_QUIET_START) and options.get(CONF_QUIET_END)
            else ""
        )
        rules = len(options.get(CONF_LIST_RULES) or {})
        locks = options.get(CONF_ECHO_LOCKS) or []
        sections = {
            "status_locks": [
                item(
                    bool(locks),
                    "Sperrzeiten",
                    "Lock times",
                    ", ".join(
                        f"{str(lock[LOCK_START])[:5]}–{str(lock[LOCK_END])[:5]}"
                        + (" 🔕" if lock.get(LOCK_DND) else "")
                        for lock in locks
                    ),
                )
            ],
            "status_general": [
                item(
                    options.get(CONF_REMINDERS_ENABLED, True),
                    "Erinnerungen",
                    "Reminders",
                ),
                item(mode != REMINDER_ALEXA_OFF, "Alexa-Ansage", "Alexa announcement"),
                item(
                    bool(services) and options.get(CONF_NOTIFY_ENABLED, True),
                    "Benachrichtigungen",
                    "Notifications",
                    ", ".join(
                        service.partition(".")[2].removeprefix("mobile_app_")
                        for service in services
                    ),
                ),
            ],
            "status_schedule": [
                item(
                    bool(quiet) and options.get(CONF_QUIET_ENABLED, True),
                    "Ruhezeit",
                    "Quiet hours",
                    quiet,
                ),
                item(
                    bool(options.get(CONF_DIGEST_ENABLED)),
                    "Briefing",
                    "Briefing",
                    str(options.get(CONF_DIGEST_TIME) or "")[:5],
                ),
                item(
                    bool(options.get(CONF_REVIEW_ENABLED)),
                    "Wochenrückblick",
                    "Weekly review",
                    str(options.get(CONF_REVIEW_TIME) or "")[:5],
                ),
            ],
            "status_lists": [
                switch(
                    bool(options.get(CONF_LIST_RULES_ENABLED)),
                    self._text(
                        f"{rules} Regel{'n' if rules != 1 else ''}",
                        f"{rules} rule{'s' if rules != 1 else ''}",
                    )
                    if rules
                    else "",
                )
            ],
            "status_places": [
                item(bool(options.get(CONF_PLACES_ENABLED)), "Orte", "Places"),
                item(bool(options.get(CONF_ARRIVAL_ENABLED)), "Heimkommen", "Coming home"),
            ],
            "status_persons": [switch(bool(options.get(CONF_PERSONS_ENABLED)))],
            "status_extras": [
                item(bool(options.get(CONF_CALENDAR_ENABLED)), "Kalender", "Calendar"),
                item(
                    bool(options.get(CONF_NATIVE_REMINDERS)),
                    "Alexa-Erinnerungen",
                    "Alexa reminders",
                ),
            ],
        }
        return {key: " · ".join(items) for key, items in sections.items()}

    def _next_reminder(self) -> str:
        """Name the next reminder, or nothing when none is planned."""
        store = get_loaded_store(self.hass)
        upcoming = store.next_due_idea() if store is not None else None
        due = dt_util.parse_datetime(upcoming[ATTR_DUE]) if upcoming else None
        if due is None:
            return ""
        when = format_due(due, dt_util.now(), self.hass.config.language)
        return self._text(
            f"⏰ Nächste Erinnerung {when}: {upcoming.get(ATTR_TEXT)}",
            f"⏰ Next reminder {when}: {upcoming.get(ATTR_TEXT)}",
        )

    async def async_step_reminder_test(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Ask before speaking and sending a test message over the channels."""
        store = await self._async_store()
        if user_input is not None:
            if user_input.pop(BACK_FIELD, False):
                return await self.async_step_reminders()
            results = await store.reminders.async_send_test()
            self._test_results = "\n\n".join(
                f"{'✅' if worked else '❌'} {name}" for name, worked in results
            ) or self._text(
                "⚪ Es ist noch kein Kanal eingestellt.",
                "⚪ No channel has been set up yet.",
            )
            return await self.async_step_reminder_test_result()
        targets = store.reminders.test_targets()
        return self.async_show_form(
            step_id="reminder_test",
            data_schema=vol.Schema(_with_back({})),
            description_placeholders={
                "targets": "\n\n".join(f"• {name}" for name in targets)
                or self._text("Kein Kanal eingestellt", "No channel set up")
            },
            last_step=False,
        )

    async def async_step_reminder_test_result(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Show how the test went."""
        if user_input is not None:
            return await self.async_step_reminders()
        return self.async_show_form(
            step_id="reminder_test_result",
            data_schema=vol.Schema({}),
            description_placeholders={"results": self._test_results},
        )

    async def async_step_reminders(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Show the reminder sections."""
        return self.async_show_menu(
            step_id="reminders",
            menu_options=self._level_menu(self._get_localized_menu("reminders")),
            description_placeholders={
                "notice": self._take_notice(),
                "next_reminder": self._next_reminder(),
                **self._reminder_status(),
            },
        )

    async def async_step_reminder_general(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Choose whether and over which channels Brainstorm reminds."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_reminders()
        if user_input is not None:
            return await self._async_save_reminder_options(
                (CONF_REMINDER_ECHOS, CONF_REMINDER_NOTIFY, CONF_URGENT_NOTIFY),
                user_input,
            )
        options = dict(self.config_entry.options or self.config_entry.data)
        return self.async_show_form(
            step_id="reminder_general",
            data_schema=vol.Schema(
                _with_back(
                {
                    vol.Required(
                        CONF_REMINDERS_ENABLED,
                        default=options.get(CONF_REMINDERS_ENABLED, True),
                    ): selector.BooleanSelector(),
                    vol.Required(
                        CONF_REMINDER_ALEXA,
                        default=options.get(CONF_REMINDER_ALEXA, REMINDER_ALEXA_OFF),
                    ): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=REMINDER_ALEXA_MODES,
                            mode=selector.SelectSelectorMode.DROPDOWN,
                            translation_key=CONF_REMINDER_ALEXA,
                        )
                    ),
                    vol.Optional(
                        CONF_REMINDER_ECHOS,
                        description=_suggested(options, CONF_REMINDER_ECHOS),
                    ): _echo_field(multiple=True),
                    vol.Required(
                        CONF_NOTIFY_ENABLED,
                        default=options.get(CONF_NOTIFY_ENABLED, True),
                    ): selector.BooleanSelector(),
                    vol.Optional(
                        CONF_REMINDER_NOTIFY,
                        description=_suggested(options, CONF_REMINDER_NOTIFY),
                    ): self._notify_field(),
                    vol.Required(
                        CONF_REMINDER_DELAY,
                        default=options.get(CONF_REMINDER_DELAY, 0),
                    ): self._minutes_field(240),
                    vol.Required(
                        CONF_URGENT_ENABLED,
                        default=options.get(CONF_URGENT_ENABLED, False),
                    ): selector.BooleanSelector(),
                    vol.Optional(
                        CONF_URGENT_NOTIFY,
                        description=_suggested(options, CONF_URGENT_NOTIFY),
                    ): self._notify_field(),
                    vol.Required(
                        CONF_URGENT_DELAY,
                        default=options.get(CONF_URGENT_DELAY, DEFAULT_URGENT_DELAY),
                    ): self._minutes_field(1440),
                })
            ),
        )

    async def async_step_reminder_schedule(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Choose quiet hours, briefing and weekly review."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_reminders()
        if user_input is not None:
            return await self._async_save_reminder_options(
                (
                    CONF_QUIET_START,
                    CONF_QUIET_END,
                    CONF_DIGEST_TIME,
                    CONF_DIGEST_PRESENCE,
                    CONF_REVIEW_TIME,
                ),
                user_input,
            )
        options = dict(self.config_entry.options or self.config_entry.data)
        time_field = selector.TimeSelector()
        return self.async_show_form(
            step_id="reminder_schedule",
            data_schema=vol.Schema(
                _with_back(
                {
                    vol.Required(
                        CONF_QUIET_ENABLED,
                        default=options.get(CONF_QUIET_ENABLED, True),
                    ): selector.BooleanSelector(),
                    vol.Optional(
                        CONF_QUIET_START,
                        description=_suggested(options, CONF_QUIET_START),
                    ): time_field,
                    vol.Optional(
                        CONF_QUIET_END,
                        description=_suggested(options, CONF_QUIET_END),
                    ): time_field,
                    vol.Required(
                        CONF_DIGEST_ENABLED,
                        default=options.get(CONF_DIGEST_ENABLED, False),
                    ): selector.BooleanSelector(),
                    vol.Optional(
                        CONF_DIGEST_TIME,
                        description=_suggested(options, CONF_DIGEST_TIME),
                    ): time_field,
                    vol.Optional(
                        CONF_DIGEST_PRESENCE,
                        description=_suggested(options, CONF_DIGEST_PRESENCE),
                    ): selector.EntitySelector(
                        selector.EntitySelectorConfig(
                            domain=["binary_sensor", "person"], multiple=True
                        )
                    ),
                    vol.Required(
                        CONF_REVIEW_ENABLED,
                        default=options.get(CONF_REVIEW_ENABLED, False),
                    ): selector.BooleanSelector(),
                    vol.Required(
                        CONF_REVIEW_WEEKDAY,
                        default=options.get(CONF_REVIEW_WEEKDAY, "6"),
                    ): _weekday_field(multiple=False),
                    vol.Optional(
                        CONF_REVIEW_TIME,
                        description=_suggested(options, CONF_REVIEW_TIME),
                    ): time_field,
                    vol.Required(
                        CONF_REVIEW_DAYS,
                        default=options.get(CONF_REVIEW_DAYS, DEFAULT_REVIEW_DAYS),
                    ): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=1,
                            max=365,
                            step=1,
                            unit_of_measurement="d",
                            mode=selector.NumberSelectorMode.BOX,
                        )
                    ),
                })
            ),
        )

    async def async_step_reminder_lists(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Switch list rules on and choose the list to edit."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_reminders()
        options = dict(self.config_entry.options or self.config_entry.data)
        if user_input is not None:
            enabled = user_input[CONF_LIST_RULES_ENABLED]
            if enabled and user_input.get("category"):
                self._rule_enabled = enabled
                self._rule_category = user_input["category"]
                return await self.async_step_reminder_list_edit()
            options[CONF_LIST_RULES_ENABLED] = enabled
            return await self._async_saved(options, "reminders")

        store = await self._async_store()
        return self.async_show_form(
            step_id="reminder_lists",
            data_schema=vol.Schema(
                _with_back(
                {
                    vol.Required(
                        CONF_LIST_RULES_ENABLED,
                        default=options.get(CONF_LIST_RULES_ENABLED, False),
                    ): selector.BooleanSelector(),
                    vol.Optional("category"): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=list(store.categories),
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    ),
                })
            ),
        )

    async def async_step_reminder_list_edit(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Edit the rule of one list."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_reminder_lists()
        options = dict(self.config_entry.options or self.config_entry.data)
        rules = dict(options.get(CONF_LIST_RULES) or {})
        rule = rules.get(self._rule_category, {})
        if user_input is not None:
            rules[self._rule_category] = user_input
            options[CONF_LIST_RULES] = rules
            options[CONF_LIST_RULES_ENABLED] = self._rule_enabled
            return await self._async_saved(options, "reminders")

        return self.async_show_form(
            step_id="reminder_list_edit",
            description_placeholders={"category": self._rule_category},
            data_schema=vol.Schema(
                _with_back(
                {
                    vol.Required(
                        RULE_CHANNEL,
                        default=rule.get(RULE_CHANNEL, RULE_CHANNEL_DEFAULT),
                    ): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=RULE_CHANNELS,
                            mode=selector.SelectSelectorMode.DROPDOWN,
                            translation_key=RULE_CHANNEL,
                        )
                    ),
                    vol.Optional(
                        RULE_NOTIFY, description=_suggested(rule, RULE_NOTIFY)
                    ): self._notify_field(),
                    vol.Required(
                        RULE_SCHEDULE_ENABLED,
                        default=rule.get(RULE_SCHEDULE_ENABLED, False),
                    ): selector.BooleanSelector(),
                    vol.Optional(
                        RULE_SCHEDULE_WEEKDAYS,
                        description=_suggested(rule, RULE_SCHEDULE_WEEKDAYS),
                    ): _weekday_field(multiple=True),
                    vol.Optional(
                        RULE_SCHEDULE_TIME,
                        description=_suggested(rule, RULE_SCHEDULE_TIME),
                    ): selector.TimeSelector(),
                    vol.Required(
                        RULE_ZONE_ENABLED, default=rule.get(RULE_ZONE_ENABLED, False)
                    ): selector.BooleanSelector(),
                    vol.Optional(
                        RULE_ZONE, description=_suggested(rule, RULE_ZONE)
                    ): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain="zone")
                    ),
                })
            ),
        )

    async def async_step_reminder_places(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Switch reminders at places and when arriving home on or off."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_reminders()
        if user_input is not None:
            return await self._async_save_reminder_options((CONF_DEFAULT_PERSON,), user_input)
        options = dict(self.config_entry.options or self.config_entry.data)
        return self.async_show_form(
            step_id="reminder_places",
            data_schema=vol.Schema(
                _with_back(
                {
                    vol.Required(
                        CONF_ARRIVAL_ENABLED,
                        default=options.get(CONF_ARRIVAL_ENABLED, False),
                    ): selector.BooleanSelector(),
                    vol.Required(
                        CONF_PLACES_ENABLED,
                        default=options.get(CONF_PLACES_ENABLED, False),
                    ): selector.BooleanSelector(),
                    vol.Optional(
                        CONF_DEFAULT_PERSON,
                        description=_suggested(options, CONF_DEFAULT_PERSON),
                    ): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain="person")
                    ),
                })
            ),
        )

    async def async_step_reminder_persons(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Switch reminders for people on and choose the person to edit."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_reminders()
        options = dict(self.config_entry.options or self.config_entry.data)
        if user_input is not None:
            enabled = user_input[CONF_PERSONS_ENABLED]
            if enabled and user_input.get("person"):
                self._rule_enabled = enabled
                self._rule_person = user_input["person"]
                return await self.async_step_reminder_person_edit()
            options[CONF_PERSONS_ENABLED] = enabled
            return await self._async_saved(options, "reminders")

        return self.async_show_form(
            step_id="reminder_persons",
            data_schema=vol.Schema(
                _with_back(
                {
                    vol.Required(
                        CONF_PERSONS_ENABLED,
                        default=options.get(CONF_PERSONS_ENABLED, False),
                    ): selector.BooleanSelector(),
                    vol.Optional("person"): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain="person")
                    ),
                })
            ),
        )

    async def async_step_reminder_person_edit(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Choose where one person gets their reminders."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_reminder_persons()
        options = dict(self.config_entry.options or self.config_entry.data)
        rules = dict(options.get(CONF_PERSON_RULES) or {})
        rule = rules.get(self._rule_person, {})
        if user_input is not None:
            rules[self._rule_person] = user_input
            options[CONF_PERSON_RULES] = rules
            options[CONF_PERSONS_ENABLED] = self._rule_enabled
            return await self._async_saved(options, "reminders")

        return self.async_show_form(
            step_id="reminder_person_edit",
            description_placeholders={"person": self._rule_person},
            data_schema=vol.Schema(
                _with_back(
                {
                    vol.Optional(
                        "notify", description=_suggested(rule, "notify")
                    ): self._notify_field(),
                    vol.Optional(
                        "echos", description=_suggested(rule, "echos")
                    ): _echo_field(multiple=True),
                })
            ),
        )

    async def async_step_ai(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Choose the AI task entity and what Brainstorm may use it for."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_init()
        options = dict(self.config_entry.options or self.config_entry.data)
        if user_input is not None:
            # The frontend leaves out a cleared entity, so drop the old one first
            options.pop(CONF_AI_ENTITY, None)
            options.update(user_input)
            return await self._async_saved(options, "init")
        schema: dict[Any, Any] = {
            vol.Optional(
                CONF_AI_ENTITY, description=_suggested(options, CONF_AI_ENTITY)
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain="ai_task")),
        }
        # Polishing spoken text is a fine point only pros see; the value stays
        if options.get(CONF_UI_LEVEL, DEFAULT_UI_LEVEL) == UI_LEVEL_PRO:
            schema[
                vol.Required(
                    CONF_AI_TEXT_CLEANUP,
                    default=options.get(CONF_AI_TEXT_CLEANUP, False),
                )
            ] = selector.BooleanSelector()
        schema[
            vol.Required(CONF_AI_ENABLED, default=options.get(CONF_AI_ENABLED, False))
        ] = selector.BooleanSelector()
        return self.async_show_form(
            step_id="ai", data_schema=vol.Schema(_with_back(schema))
        )

    async def async_step_sentence_test(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Show what Brainstorm would make of a sentence, without saving anything."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            self._sentence_result = ""
            return await self.async_step_init()
        if user_input is not None:
            self._sentence = str(user_input.get("sentence") or "").strip()[
                :SENTENCE_TEST_MAX_LENGTH
            ]
            self._sentence_mode = user_input.get("mode") or SENTENCE_TEST_AUTO
            if self._sentence_mode == SERVICE_DAILY_OVERVIEW:
                # The options flow has no verified speaker identity.
                self._sentence_result = daily_overview(
                    await self._async_store(), None, get_pack(self.hass.config.language)
                )
            elif self._sentence and self._sentence_mode == SENTENCE_TEST_DONE:
                store = await self._async_store()
                self._sentence_result = self._format_done_preview(store)
            elif self._sentence:
                store = await self._async_store()
                preview = store.preview_idea(
                    self._sentence,
                    self._sentence_mode,
                    getattr(self.hass.config, "language", None),
                )
                self._sentence_result = self._format_preview(preview)
            else:
                self._sentence_result = ""
        return self.async_show_form(
            step_id="sentence_test",
            data_schema=vol.Schema(
                _with_back({
                    vol.Optional(
                        "sentence", description={"suggested_value": self._sentence}
                    ): selector.TextSelector(),
                    vol.Required(
                        "mode", default=self._sentence_mode
                    ): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=[
                                *SENTENCE_TEST_MODES,
                                SENTENCE_TEST_DONE,
                                SERVICE_DAILY_OVERVIEW,
                            ],
                            translation_key="sentence_test_mode",
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    ),
                })
            ),
            description_placeholders={"result": self._sentence_result},
        )

    def _format_done_preview(self, store: BrainstormStore) -> str:
        """Show what "… erledigt" would tick off, ask or not find."""
        pack = get_pack(getattr(self.hass.config, "language", None))
        decision = voice_dialog.preview(store, self._sentence, pack)
        text = self._text
        lines: list[str] = []
        if decision.category:
            lines.append(text("Liste: ", "List: ") + decision.category)
        if decision.kind == voice_done.KIND_DONE:
            match = decision.matches[0]
            lines.append(
                text("✅ Würde sofort abhaken: ", "✅ Would tick off at once: ")
                + f"**{match.text}** ({match.category}, {round(match.score * 100)} %)"
            )
            lines.append(text("„Rückgängig“ holt es zurück.", '"Undo" brings it back.'))
        elif decision.kind == voice_done.KIND_NONE:
            not_found = pack.msg(
                "done_not_found_in" if decision.category else "done_not_found",
                category=decision.category,
                text=decision.spoken or "?",
            )
            lines.append(text("❌ Würde nichts finden: ", "❌ Would find nothing: ") + not_found)
        else:
            question = voice_dialog.question_for(decision, pack)
            lines.append(text("❓ Würde nachfragen: ", "❓ Would ask: ") + f"„{question}“")
            lines.extend(
                f"- {match.text} ({match.category}, {round(match.score * 100)} %)"
                for match in decision.matches
            )
        lines.append(text("Nichts wurde abgehakt.", "Nothing was ticked off."))
        return "\n".join(lines)

    def _format_preview(self, preview: dict[str, Any]) -> str:
        """Turn the result of the sentence tester into lines a person can read."""
        text = self._text
        modes = {
            "voice": text("gesprochene Notiz", "spoken note"),
            "reminder": text("Erinnerung", "reminder"),
            "typed": text("getippt", "typed"),
        }
        priorities = {
            "low": text("niedrig", "low"),
            "medium": text("normal", "normal"),
            "high": text("hoch", "high"),
            "urgent": text("dringend", "urgent"),
        }
        reason, detail = preview.get("category_reason") or ("fallback", None)
        reasons = {
            "explicit": text("ausdrücklich gewählt", "chosen explicitly"),
            "prefix": text(
                f"Satz beginnt mit „{detail}“", f"sentence starts with “{detail}”"
            ),
            "topic": text(f"Thema „{detail}“", f"topic “{detail}”"),
            "phrase": text(f"Redewendung „{detail}“", f"phrase “{detail}”"),
            "hashtag": text(f"Hashtag #{detail}", f"hashtag #{detail}"),
            "list": text(f"Liste „{detail}“ genannt", f"list “{detail}” named"),
            "words": text(
                f"Stichwörter: {', '.join(detail or [])}",
                f"keywords: {', '.join(detail or [])}",
            ),
            "learned": text(
                f"gelernte Wörter: {', '.join(detail or [])}",
                f"learned words: {', '.join(detail or [])}",
            ),
            "fallback": text(
                "nichts erkannt, Standardkategorie", "nothing found, default category"
            ),
        }
        due = "–"
        if preview.get("due"):
            when = dt_util.parse_datetime(preview["due"])
            if when is not None:
                due = format_due(
                    when, dt_util.now(), getattr(self.hass.config, "language", "en")
                )

        priority = preview.get("priority") or "–"
        priority = priorities.get(priority, priority)

        def name_of(entity_id: str | None) -> str:
            if not entity_id:
                return "–"
            state = self.hass.states.get(entity_id)
            return state.name if state is not None else entity_id

        lines = [
            text("**Ergebnis**", "**Result**")
            + f" ({modes.get(preview.get('mode', ''), preview.get('mode', ''))})",
            f"- {text('Titel', 'Title')}: {preview.get('text') or '–'}",
            (
                f"- {text('Kategorie', 'Category')}: "
                f"{preview.get('category') or '–'} ({reasons.get(reason, reason)})"
            ),
            f"- {text('Termin', 'Due')}: {due}",
            f"- {text('Priorität', 'Priority')}: {priority}",
        ]
        items = preview.get("items") or []
        if len(items) > 1:
            lines.insert(
                2,
                f"- {text('Einträge', 'Entries')}: " + " · ".join(items),
            )
        if preview.get("tags"):
            lines.append(
                f"- Tags: {', '.join('#' + tag for tag in preview['tags'])}"
            )
        if preview.get("assignee"):
            lines.append(
                f"- {text('Person', 'Person')}: {name_of(preview['assignee'])}"
            )
        if preview.get("zone"):
            lines.append(f"- {text('Ort', 'Place')}: {name_of(preview['zone'])}")
        if snoozed := preview.get("snoozed_until"):
            year, month, day = snoozed.split("-")
            lines.append(
                f"- {text('Zurückgestellt bis', 'Put off until')}: "
                + text(f"{day}.{month}.{year}", snoozed)
            )
        if preview.get("ai_cleanup"):
            lines.append(
                text(
                    "_Die KI glättet die Formulierung danach noch._",
                    "_The AI polishes the wording afterwards._",
                )
            )
        if preview.get("device_command"):
            lines.insert(
                1,
                text(
                    "⚠️ **Gerätebefehl:** Der Alexa-Skill speichert diesen Satz "
                    "nicht, sondern bittet, ihn ohne Brainstorm zu sagen. Mit "
                    "„notiere“ davor wird er gespeichert.",
                    "⚠️ **Device command:** the Alexa skill does not store this "
                    "sentence but asks to say it without Brainstorm. With “note” "
                    "in front it is stored.",
                ),
            )
        lines.append(text("_Nichts wurde gespeichert._", "_Nothing was saved._"))
        return "\n".join(lines)

    async def async_step_cleanup(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Delete done entries after some days by themselves, or right now."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_init()
        current = dict(self.config_entry.options or self.config_entry.data)
        store = await self._async_store()
        if user_input is not None:
            days = int(user_input.get(CONF_DELETE_DONE_DAYS) or 0)
            delete_now = bool(user_input.get("delete_now"))
            deleted = 0
            # Delete first, new settings reload Brainstorm
            if store is not None and (delete_now or days > 0):
                deleted = await store.async_delete_done(0 if delete_now else days)
            options = {**current, CONF_DELETE_DONE_DAYS: days}
            if options != current:
                self.hass.config_entries.async_update_entry(
                    self.config_entry, options=options
                )
            self._notice = self._text("✅ Gespeichert und aktiv.", "✅ Saved and active.")
            if deleted:
                self._notice += self._text(
                    f" 🗑️ {deleted} erledigte Einträge gelöscht.",
                    f" 🗑️ Deleted {deleted} done entries.",
                )
            return await self.async_step_init()
        return self.async_show_form(
            step_id="cleanup",
            data_schema=vol.Schema(
                _with_back(
                {
                    vol.Required(
                        CONF_DELETE_DONE_DAYS,
                        default=int(current.get(CONF_DELETE_DONE_DAYS) or 0),
                    ): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=0,
                            max=3650,
                            step=1,
                            mode=selector.NumberSelectorMode.BOX,
                            unit_of_measurement="d",
                        )
                    ),
                    vol.Required("delete_now", default=False): selector.BooleanSelector(),
                })
            ),
            description_placeholders={
                "done": str(len(store.done_ideas()) if store else 0),
            },
        )

    async def async_step_todo_sync(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Link categories to to-do lists of other integrations."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_init()
        store = await self._async_store()
        categories = list(store.categories)
        options = dict(self.config_entry.options or self.config_entry.data)
        errors: dict[str, str] = {}
        # Lists of Local To-do are linked on their own page and kept here
        local = {item.entity_id for item in local_lists(self.hass)}
        kept = {
            category: entity
            for category, entity in (options.get(CONF_TODO_SYNC) or {}).items()
            if entity in local
        }
        categories = [c for c in categories if c not in kept]
        if user_input is not None:
            targets = {
                category: entity
                for category, entity in user_input.items()
                if category in categories and entity
            }
            if len(set(targets.values())) < len(targets):
                errors["base"] = "todo_sync_duplicate"
            else:
                options[CONF_TODO_SYNC] = {**kept, **targets}
                return await self._async_saved(options, "init")
        current = user_input if user_input is not None else options.get(CONF_TODO_SYNC) or {}
        # Its own lists would mirror Brainstorm into itself
        own_lists = [
            entity_id
            for entity_id, source in entity_sources(self.hass).items()
            if source.get("domain") == DOMAIN and entity_id.startswith("todo.")
        ]
        if options.get(CONF_BRING_ENABLED):
            # Bring lists are synced by their own setting
            own_lists.extend(bring.entity_id for bring in bring_lists(self.hass))
        own_lists.extend(sorted(local))
        alexa = []
        missing = {
            entity_id
            for entity_id in sync_targets(options).values()
            if entity_id not in local and not list_available(self.hass, entity_id)
        }
        for entry in er.async_get(self.hass).entities.values():
            if not is_alexa_list(entry):
                continue
            if entry.disabled_by is not None or not list_available(
                self.hass, entry.entity_id
            ):
                missing.add(entry.entity_id)
            else:
                alexa.append(entry.entity_id)
        field = selector.EntitySelector(
            selector.EntitySelectorConfig(domain="todo", exclude_entities=own_lists)
        )
        return self.async_show_form(
            step_id="todo_sync",
            description_placeholders={
                "alexa_lists": ", ".join(sorted(alexa)) or "—",
                "missing_lists": ", ".join(sorted(missing)) or "—",
            },
            data_schema=vol.Schema(
                _with_back(
                    {
                        vol.Optional(
                            category, description=_suggested(current, category)
                        ): field
                        for category in categories
                    }
                )
            ),
            errors=errors,
        )

    async def async_step_bring(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Sync all Bring! lists into one category, each list a main note."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_integrations()
        store = await self._async_store()
        lists = bring_lists(self.hass)
        options = dict(self.config_entry.options or self.config_entry.data)
        errors: dict[str, str] = {}
        if user_input is not None:
            enabled = bool(user_input.get(CONF_BRING_ENABLED))
            category = (user_input.get(CONF_BRING_CATEGORY) or "").strip()
            chosen = list(user_input.get(CONF_BRING_LISTS) or [])
            default = user_input.get(CONF_BRING_DEFAULT_LIST)
            if chosen and default not in chosen:
                # A default outside the chosen lists would never sync
                default = chosen[0]
            if enabled and not category:
                errors[CONF_BRING_CATEGORY] = "bring_category_missing"
            else:
                if enabled:
                    category = await self._async_bring_category(
                        store,
                        options,
                        category,
                        bool(user_input.get(CONF_BRING_SHARE_ALL)),
                    )
                    bring_ids = {bring.entity_id for bring in lists}
                    options[CONF_TODO_SYNC] = {
                        name: entity
                        for name, entity in (options.get(CONF_TODO_SYNC) or {}).items()
                        if entity not in bring_ids and name != category
                    }
                options.update(
                    {
                        CONF_BRING_ENABLED: enabled,
                        CONF_BRING_CATEGORY: category,
                        CONF_BRING_LISTS: chosen,
                        CONF_BRING_DEFAULT_LIST: default,
                        CONF_BRING_DONE_DAYS: int(
                            user_input.get(CONF_BRING_DONE_DAYS, DEFAULT_BRING_DONE_DAYS)
                        ),
                    }
                )
                return await self._async_saved(options, "integrations")

        current = {**options, **(user_input or {})}
        list_options = [
            selector.SelectOptionDict(value=bring.entity_id, label=bring.name)
            for bring in lists
        ]
        categories = list(store.categories)
        default_category = current.get(CONF_BRING_CATEGORY) or next(
            (c for c in categories if c.casefold() in ("einkauf", "shopping")),
            self._text("Einkauf", "Shopping"),
        )
        schema: dict[Any, Any] = {
            vol.Required(
                CONF_BRING_ENABLED,
                default=bool(current.get(CONF_BRING_ENABLED, True)),
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_BRING_CATEGORY, default=default_category
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=categories,
                    custom_value=True,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(
                CONF_BRING_LISTS, description=_suggested(current, CONF_BRING_LISTS)
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=list_options,
                    multiple=True,
                    mode=selector.SelectSelectorMode.LIST,
                )
            ),
            vol.Required(
                CONF_BRING_DEFAULT_LIST,
                default=current.get(CONF_BRING_DEFAULT_LIST)
                or (lists[0].entity_id if lists else ""),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=list_options, mode=selector.SelectSelectorMode.DROPDOWN
                )
            ),
            vol.Required(
                CONF_BRING_DONE_DAYS,
                default=int(current.get(CONF_BRING_DONE_DAYS, DEFAULT_BRING_DONE_DAYS)),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0,
                    max=90,
                    step=1,
                    mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="d",
                )
            ),
        }
        if store.privacy_enabled:
            schema[
                vol.Required(
                    CONF_BRING_SHARE_ALL,
                    default=bool(current.get(CONF_BRING_SHARE_ALL, True)),
                )
            ] = selector.BooleanSelector()
        return self.async_show_form(
            step_id="bring",
            data_schema=vol.Schema(_with_back(schema)),
            errors=errors,
            description_placeholders={
                "lists": ", ".join(bring.name for bring in lists),
            },
        )

    async def async_step_battery(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Turn low batteries into tasks that tick themselves off."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_init()
        store = await self._async_store()
        options = dict(self.config_entry.options or self.config_entry.data)
        errors: dict[str, str] = {}
        if user_input is not None:
            enabled = bool(user_input.get(CONF_BATTERY_ENABLED))
            category = (user_input.get(CONF_BATTERY_CATEGORY) or "").strip()
            if enabled and not category:
                errors[CONF_BATTERY_CATEGORY] = "battery_category_missing"
            else:
                if enabled and not any(
                    c.casefold() == category.casefold() for c in store.categories
                ):
                    await store.async_add_category(category)
                options.update(
                    {
                        CONF_BATTERY_ENABLED: enabled,
                        CONF_BATTERY_CATEGORY: category,
                        CONF_BATTERY_THRESHOLD: int(
                            user_input.get(
                                CONF_BATTERY_THRESHOLD, DEFAULT_BATTERY_THRESHOLD
                            )
                        ),
                        CONF_BATTERY_EXCLUDE: list(
                            user_input.get(CONF_BATTERY_EXCLUDE) or []
                        ),
                        CONF_BATTERY_PHONES: bool(user_input.get(CONF_BATTERY_PHONES)),
                    }
                )
                return await self._async_saved(options, "init")

        current = {**options, **(user_input or {})}
        categories = list(store.categories)
        default_category = current.get(CONF_BATTERY_CATEGORY) or next(
            (c for c in categories if c.casefold() == "smarthome"),
            categories[0] if categories else "Inbox",
        )
        schema: dict[Any, Any] = {
            vol.Required(
                CONF_BATTERY_ENABLED,
                default=bool(current.get(CONF_BATTERY_ENABLED, False)),
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_BATTERY_THRESHOLD,
                default=int(
                    current.get(CONF_BATTERY_THRESHOLD, DEFAULT_BATTERY_THRESHOLD)
                ),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1,
                    max=90,
                    step=1,
                    mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="%",
                )
            ),
            vol.Required(
                CONF_BATTERY_CATEGORY, default=default_category
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=categories,
                    custom_value=True,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(
                CONF_BATTERY_EXCLUDE,
                description=_suggested(current, CONF_BATTERY_EXCLUDE),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=["sensor", "binary_sensor"],
                    device_class="battery",
                    multiple=True,
                )
            ),
            vol.Required(
                CONF_BATTERY_PHONES,
                default=bool(current.get(CONF_BATTERY_PHONES, False)),
            ): selector.BooleanSelector(),
        }
        return self.async_show_form(
            step_id="battery",
            data_schema=vol.Schema(_with_back(schema)),
            errors=errors,
        )

    async def async_step_sensor_rules(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """List the sensor rules and choose one to edit, or a new one."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_init()
        options = dict(self.config_entry.options or self.config_entry.data)
        rules = list(options.get(CONF_SENSOR_RULES) or [])
        if user_input is not None:
            self._sensor_rule_id = str(user_input.get(SENSOR_RULE_PICK) or "")
            return await self.async_step_sensor_rule_edit()

        choices = [
            selector.SelectOptionDict(value=NEW_SENSOR_RULE, label=self._text(
                "➕ Neue Regel", "➕ New rule"
            ))
        ] + [
            selector.SelectOptionDict(value=rule[RULE_ID], label=self._rule_label(rule))
            for rule in rules
        ]
        overview = "\n".join(f"• {self._rule_label(rule)}" for rule in rules) or self._text(
            "Noch keine Regel.", "No rule yet."
        )
        return self.async_show_form(
            step_id="sensor_rules",
            data_schema=vol.Schema(
                _with_back(
                    {
                        vol.Required(
                            SENSOR_RULE_PICK, default=NEW_SENSOR_RULE
                        ): selector.SelectSelector(
                            selector.SelectSelectorConfig(
                                options=choices,
                                mode=selector.SelectSelectorMode.LIST,
                            )
                        ),
                    }
                )
            ),
            description_placeholders={
                "rules": overview,
                "notice": self._take_notice(),
            },
        )

    def _rule_label(self, rule: dict[str, Any]) -> str:
        """Return a rule as one line, such as its text and its condition."""
        state = self.hass.states.get(str(rule.get(RULE_ENTITY)))
        name = state.name if state is not None else rule.get(RULE_ENTITY)
        sign = {CONDITION_ABOVE: "≥", CONDITION_BELOW: "≤", CONDITION_STATE: "="}.get(
            str(rule.get(RULE_CONDITION)), "?"
        )
        return f"{rule.get(RULE_TEXT)} ({name} {sign} {rule.get(RULE_VALUE)})"

    async def async_step_sensor_rule_edit(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Add, change or delete one sensor rule."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_sensor_rules()
        store = await self._async_store()
        options = dict(self.config_entry.options or self.config_entry.data)
        rules = [dict(rule) for rule in options.get(CONF_SENSOR_RULES) or []]
        index = next(
            (i for i, rule in enumerate(rules) if rule.get(RULE_ID) == self._sensor_rule_id),
            None,
        )
        rule = rules[index] if index is not None else {}
        errors: dict[str, str] = {}
        if user_input is not None:
            if index is not None and user_input.get(SENSOR_RULE_DELETE):
                rules.pop(index)
                options[CONF_SENSOR_RULES] = rules
                return await self._async_saved(options, "sensor_rules")
            new_rule = self._sensor_rule_from(user_input, errors)
            if not errors:
                category = new_rule[RULE_CATEGORY]
                if not any(c.casefold() == category.casefold() for c in store.categories):
                    await store.async_add_category(category)
                new_rule[RULE_ID] = rule.get(RULE_ID) or uuid.uuid4().hex[:8]
                if index is None:
                    rules.append(new_rule)
                else:
                    rules[index] = new_rule
                options[CONF_SENSOR_RULES] = rules
                return await self._async_saved(options, "sensor_rules")

        current = {**rule, **(user_input or {})}
        categories = list(store.categories)
        default_category = current.get(RULE_CATEGORY) or next(
            (c for c in categories if c.casefold() == "smarthome"),
            categories[0] if categories else "Inbox",
        )
        schema: dict[Any, Any] = {
            vol.Required(
                RULE_ENTITY, description=_suggested(current, RULE_ENTITY)
            ): selector.EntitySelector(selector.EntitySelectorConfig()),
            vol.Required(
                RULE_CONDITION,
                default=current.get(RULE_CONDITION, CONDITION_ABOVE),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=SENSOR_CONDITIONS,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                    translation_key=RULE_CONDITION,
                )
            ),
            vol.Required(
                RULE_VALUE, description=_suggested(current, RULE_VALUE)
            ): selector.TextSelector(),
            vol.Required(
                RULE_TEXT, description=_suggested(current, RULE_TEXT)
            ): selector.TextSelector(),
            vol.Required(RULE_CATEGORY, default=default_category): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=categories,
                    custom_value=True,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(
                RULE_AUTO_DONE, default=bool(current.get(RULE_AUTO_DONE, True))
            ): selector.BooleanSelector(),
            vol.Optional(
                RULE_RESET, description=_suggested(current, RULE_RESET)
            ): selector.TextSelector(),
            vol.Optional(
                RULE_RESET_ENTITY, description=_suggested(current, RULE_RESET_ENTITY)
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain=RESET_DOMAINS)),
        }
        if store.choreops is not None:
            users = list(store.choreops.users)
            if (wanted := current.get(RULE_CHOREOPS_USER)) and wanted not in users:
                users.append(wanted)
            schema[
                vol.Optional(
                    RULE_CHOREOPS_USER, description=_suggested(current, RULE_CHOREOPS_USER)
                )
            ] = selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=users,
                    custom_value=True,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            )
            schema[
                vol.Optional(
                    RULE_CHOREOPS_POINTS,
                    description=_suggested(current, RULE_CHOREOPS_POINTS),
                )
            ] = selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=10000, step=1, mode=selector.NumberSelectorMode.BOX
                )
            )
        if index is not None:
            schema[vol.Required(SENSOR_RULE_DELETE, default=False)] = (
                selector.BooleanSelector()
            )
        return self.async_show_form(
            step_id="sensor_rule_edit",
            data_schema=vol.Schema(_with_back(schema)),
            errors=errors,
        )

    @staticmethod
    def _sensor_rule_from(
        user_input: dict[str, Any], errors: dict[str, str]
    ) -> dict[str, Any]:
        """Return a rule from the form, noting what is wrong in errors."""
        condition = user_input.get(RULE_CONDITION, CONDITION_ABOVE)
        value = str(user_input.get(RULE_VALUE) or "").strip()
        reset = str(user_input.get(RULE_RESET) or "").strip()
        text = str(user_input.get(RULE_TEXT) or "").strip()
        category = str(user_input.get(RULE_CATEGORY) or "").strip()
        if not text:
            errors[RULE_TEXT] = "sensor_text_missing"
        if not category:
            errors[RULE_CATEGORY] = "sensor_category_missing"
        if condition == CONDITION_STATE:
            if not value:
                errors[RULE_VALUE] = "sensor_value_missing"
            reset = ""
        else:
            limit = to_number(value)
            if limit is None:
                errors[RULE_VALUE] = "sensor_value_number"
            elif reset:
                level = to_number(reset)
                # The reset value lies on the normal side of the limit
                if level is None or (
                    level >= limit if condition == CONDITION_ABOVE else level <= limit
                ):
                    errors[RULE_RESET] = "sensor_reset_invalid"
        return {
            RULE_ENTITY: user_input.get(RULE_ENTITY),
            RULE_CONDITION: condition,
            RULE_VALUE: value,
            RULE_TEXT: text,
            RULE_CATEGORY: category,
            RULE_AUTO_DONE: bool(user_input.get(RULE_AUTO_DONE, True)),
            RULE_RESET: reset,
            RULE_RESET_ENTITY: user_input.get(RULE_RESET_ENTITY) or None,
            RULE_CHOREOPS_USER: str(user_input.get(RULE_CHOREOPS_USER) or "").strip()
            or None,
            RULE_CHOREOPS_POINTS: int(points)
            if (points := user_input.get(RULE_CHOREOPS_POINTS)) not in (None, "")
            else None,
        }

    async def _async_bring_category(
        self,
        store: BrainstormStore,
        options: dict[str, Any],
        category: str,
        share_all: bool,
    ) -> str:
        """Create the Bring category if needed and share it with everyone."""
        existing = next(
            (c for c in store.categories if c.casefold() == category.casefold()), None
        )
        if existing is None:
            await store.async_add_category(category)
        else:
            category = existing
        owner = options.get(CONF_PRIVACY_OWNER)
        if store.privacy_enabled and share_all and owner:
            # Only ideas everyone may see reach a list everyone can open
            await store.async_set_category_shares(
                owner, category, {SHARE_ALL: SHARE_EDIT}
            )
        return category

    async def async_step_reminder_locks(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Keep single Echos silent at set times, like nights for the children."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_reminders()
        errors: dict[str, str] = {}
        options = dict(self.config_entry.options or self.config_entry.data)
        if user_input is not None:
            locks: list[dict[str, Any]] = []
            for slot in range(1, LOCK_SLOTS + 1):
                echos = list(user_input.get(f"lock_{slot}_echos") or [])
                start = user_input.get(f"lock_{slot}_start")
                end = user_input.get(f"lock_{slot}_end")
                if not echos:
                    continue
                if not start or not end or start == end:
                    errors[f"lock_{slot}_echos"] = "lock_time_missing"
                    continue
                locks.append(
                    {
                        LOCK_ECHOS: echos,
                        LOCK_START: start,
                        LOCK_END: end,
                        LOCK_DND: bool(user_input.get(f"lock_{slot}_dnd")),
                    }
                )
            if not errors:
                options[CONF_ECHO_LOCKS] = locks
                return await self._async_saved(options, "reminders")
            current: dict[str, Any] = dict(user_input)
        else:
            current = {}
            for slot, lock in enumerate(options.get(CONF_ECHO_LOCKS) or [], start=1):
                current[f"lock_{slot}_echos"] = lock.get(LOCK_ECHOS)
                current[f"lock_{slot}_start"] = lock.get(LOCK_START)
                current[f"lock_{slot}_end"] = lock.get(LOCK_END)
                current[f"lock_{slot}_dnd"] = lock.get(LOCK_DND, False)
        schema: dict[Any, Any] = {}
        for slot in range(1, LOCK_SLOTS + 1):
            schema[
                vol.Optional(
                    f"lock_{slot}_echos",
                    description=_suggested(current, f"lock_{slot}_echos"),
                )
            ] = _echo_field(multiple=True)
            schema[
                vol.Optional(
                    f"lock_{slot}_start",
                    description=_suggested(current, f"lock_{slot}_start"),
                )
            ] = selector.TimeSelector()
            schema[
                vol.Optional(
                    f"lock_{slot}_end",
                    description=_suggested(current, f"lock_{slot}_end"),
                )
            ] = selector.TimeSelector()
            schema[
                vol.Required(
                    f"lock_{slot}_dnd",
                    default=bool(current.get(f"lock_{slot}_dnd", False)),
                )
            ] = selector.BooleanSelector()
        return self.async_show_form(
            step_id="reminder_locks",
            data_schema=vol.Schema(_with_back(schema)),
            errors=errors,
        )

    async def async_step_reminder_extras(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Switch the calendar and real Alexa reminders on or off."""
        if user_input is not None and user_input.pop(BACK_FIELD, False):
            return await self.async_step_reminders()
        options = dict(self.config_entry.options or self.config_entry.data)
        chosen = dict(options.get(CONF_CALENDAR_CATEGORIES) or {})
        if user_input is not None:
            category = str(user_input.pop(CALENDAR_CATEGORY_FIELD, "") or "")
            calendar = user_input.pop(CALENDAR_CATEGORY_ENTITY_FIELD, None)
            if category:
                # An empty calendar takes the category back to the default one
                if calendar:
                    chosen[category] = calendar
                else:
                    chosen.pop(category, None)
            user_input[CONF_CALENDAR_CATEGORIES] = chosen
            return await self._async_save_reminder_options(
                (CONF_CALENDAR_ENTITY,), user_input
            )
        categories = list((await self._async_store()).categories)
        return self.async_show_form(
            step_id="reminder_extras",
            description_placeholders={
                "calendar_categories": ", ".join(
                    f"{cat} → {entity}" for cat, entity in sorted(chosen.items())
                )
                or "–"
            },
            data_schema=vol.Schema(
                _with_back(
                {
                    vol.Required(
                        CONF_CALENDAR_ENABLED,
                        default=options.get(CONF_CALENDAR_ENABLED, False),
                    ): selector.BooleanSelector(),
                    vol.Optional(
                        CONF_CALENDAR_ENTITY,
                        description=_suggested(options, CONF_CALENDAR_ENTITY),
                    ): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain="calendar")
                    ),
                    vol.Optional(CALENDAR_CATEGORY_FIELD): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=categories,
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    ),
                    vol.Optional(
                        CALENDAR_CATEGORY_ENTITY_FIELD
                    ): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain="calendar")
                    ),
                    vol.Required(
                        CONF_NATIVE_REMINDERS,
                        default=options.get(CONF_NATIVE_REMINDERS, False),
                    ): selector.BooleanSelector(),
                })
            ),
        )

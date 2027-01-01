"""Connection between a user's own Alexa skill and Brainstorm Hub."""
from __future__ import annotations

import asyncio
import copy
import json
import logging
import re
import secrets
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import timedelta
from typing import TYPE_CHECKING, Any

from aiohttp import hdrs, web
from homeassistant.components import persistent_notification, webhook
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.network import get_url
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from . import voice_dialog, voice_done
from .daily_overview import daily_overview
from .alexa_display import build_directive
from .const import (
    ATTR_ALEXA_NATIVE,
    ATTR_CATEGORY,
    ATTR_DUE,
    ATTR_ID,
    ATTR_OWNER,
    ATTR_REPEAT,
    ATTR_STATUS,
    ATTR_TEXT,
    CONF_NATIVE_REMINDERS,
    CONF_REMINDERS_ENABLED,
    DOMAIN,
    REPEAT_RULES,
    SKILL_STORAGE_KEY,
    SKILL_STORAGE_VERSION,
)
from .languages import PACKS, get_pack
from .languages.common import LanguagePack
from .reminders import (
    ZONE_HOME,
    ReminderRequest,
    build_reminder_request,
    find_echo_entity,
    format_due,
)

if TYPE_CHECKING:
    from .store import BrainstormStore

_LOGGER = logging.getLogger(__name__)

MAX_TEXT_LENGTH = 500
MAX_SPEECH_LENGTH = 7900
# Request ids remembered, so a sentence the skill sends again is stored once
HANDLED_REQUESTS_MAX = 200
MIN_IDEA_LENGTH = 3

# The skill code gives up after 6 seconds, so an unknown Echo must not take longer
DEVICE_WAIT_SECONDS = 3.5
ALEXA_EVENT_MAX_AGE_SECONDS = 30
# Alexa writes a sentence to its history only after the skill answered, so a
# sentence Alexa could not place is stored when that entry arrives, up to this long
FALLBACK_LATE_SECONDS = 60
FALLBACK_NOTIFICATION_ID = "brainstorm_skill_lost_sentence"
EVENT_LAST_CALLED = "alexa_media_last_called_event"

ACTION_CAPTURE = "capture"
ACTION_READ = "read"
ACTION_READ_ALL = "read_all"
ACTION_DAILY_OVERVIEW = "daily_overview"
ACTION_SHOW = "show"
ACTION_DISPLAY_DONE = "display_done"
ACTION_LAUNCH = "launch"
ACTION_REMIND = "remind"
ACTION_DONE = "done"
ACTION_SNOOZE = "snooze"
ACTION_NATIVE_CONFIRM = "native_confirm"
ACTION_FALLBACK = "fallback"
ACTION_YES = "yes"
ACTION_NO = "no"
ACTION_ANSWER = "answer"
ACTION_UNDO = "undo"
# Any other intent, so that new ones need no new skill code
ACTION_INTENT = "intent"
ACTIONS = (
    ACTION_NATIVE_CONFIRM,
    ACTION_CAPTURE,
    ACTION_READ,
    ACTION_READ_ALL,
    ACTION_DAILY_OVERVIEW,
    ACTION_SHOW,
    ACTION_DISPLAY_DONE,
    ACTION_LAUNCH,
    ACTION_REMIND,
    ACTION_DONE,
    ACTION_SNOOZE,
    ACTION_FALLBACK,
    ACTION_YES,
    ACTION_NO,
    ACTION_ANSWER,
    ACTION_UNDO,
    ACTION_INTENT,
)
ANSWER_SLOT_TYPE = "BRAINSTORM_ANSWER"
SNOOZE_TIME = timedelta(hours=1)
# What the skill has to be able to say without Home Assistant
SKILL_CODE_TEXTS = (
    "skill_unreachable",
    "skill_buffered",
    "skill_inactive",
    "skill_no_text",
    "skill_help",
)

# Kept small on purpose, so that improvements reach users through the integration
_SKILL_CODE = '''"""Brainstorm Hub Alexa skill. Keep this code private, it contains your secret address."""
import json
import os
import time
import urllib.error
import urllib.request

WEBHOOK_URL = "__WEBHOOK_URL__"
TIMEOUT_SECONDS = 6
# While Home Assistant is down, these are kept in the bucket of an Alexa-hosted skill
BUFFERED_ACTIONS = ("capture", "remind")
QUEUE_PREFIX = "brainstorm-queue/"
FLUSH_SECONDS = 2.5
QUEUE_CHECK_SECONDS = 300
_next_queue_check = 0.0
REMINDER_API_TIMEOUT_SECONDS = 2
TEXTS = __TEXTS__


def _text(event, key):
    """Return a text in the language of the request, as Home Assistant may be down."""
    language = str(event["request"].get("locale") or "").split("-")[0]
    return TEXTS.get(language, TEXTS["en"])[key]


def _response(text, end_session=True):
    return {
        "version": "1.0",
        "response": {
            "outputSpeech": {"type": "PlainText", "text": text},
            "shouldEndSession": end_session,
        },
    }


def _has_screen(event):
    device = event["context"]["System"].get("device", {})
    return "Alexa.Presentation.APL" in device.get("supportedInterfaces", {})


def _post(payload, timeout):
    request = urllib.request.Request(
        WEBHOOK_URL,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as reply:
        body = reply.read().decode()
        return json.loads(body) if body else {}


def _bucket():
    """Return the S3 client and bucket that Alexa hosting provides, if any."""
    name = os.environ.get("S3_PERSISTENCE_BUCKET")
    if not name:
        return None, None
    try:
        import boto3
    except ImportError:
        return None, None
    return boto3.client("s3"), name


def _buffer(payload):
    """Keep a sentence for later, as Home Assistant cannot be reached."""
    global _next_queue_check
    s3, bucket = _bucket()
    if s3 is None:
        return False
    try:
        s3.put_object(
            Bucket=bucket,
            Key=QUEUE_PREFIX + str(time.time_ns()) + ".json",
            Body=json.dumps(payload).encode(),
        )
    except Exception as err:  # noqa: BLE001 - S3 errors come from botocore
        print("Could not keep the sentence:", repr(err))
        return False
    _next_queue_check = 0.0
    return True


def _flush():
    """Hand kept sentences to Home Assistant, now that it answers again."""
    global _next_queue_check
    if time.monotonic() < _next_queue_check:
        return
    s3, bucket = _bucket()
    if s3 is None:
        return
    deadline = time.monotonic() + FLUSH_SECONDS
    try:
        listing = s3.list_objects_v2(Bucket=bucket, Prefix=QUEUE_PREFIX, MaxKeys=20)
        keys = sorted(item["Key"] for item in listing.get("Contents") or [])
        if not keys:
            _next_queue_check = time.monotonic() + QUEUE_CHECK_SECONDS
        for key in keys:
            remaining = deadline - time.monotonic()
            if remaining < 0.3:
                return
            payload = json.loads(s3.get_object(Bucket=bucket, Key=key)["Body"].read())
            payload["buffered"] = True
            try:
                _post(payload, min(2.0, remaining))
            except urllib.error.HTTPError as err:
                if err.code >= 500:
                    return
                print("Home Assistant refused a kept sentence:", err.code)
            s3.delete_object(Bucket=bucket, Key=key)
    except (urllib.error.URLError, TimeoutError, ValueError):
        return
    except Exception as err:  # noqa: BLE001 - S3 errors come from botocore
        print("Could not hand over kept sentences:", repr(err))


def _call_home_assistant(event, action, text=""):
    system = event["context"]["System"]
    payload = {
        "application_id": system["application"]["applicationId"],
        "device_id": system.get("device", {}).get("deviceId"),
        "action": action,
        "text": text,
        "display": _has_screen(event),
        "locale": event["request"].get("locale"),
        "request_id": event["request"].get("requestId"),
    }
    try:
        data = _post(payload, TIMEOUT_SECONDS)
    except ValueError:
        return _response(_text(event, "skill_unreachable"))
    except (urllib.error.URLError, TimeoutError) as err:
        # Nabu Casa answers 502 or 503 while Home Assistant is down
        if isinstance(err, urllib.error.HTTPError) and err.code < 500:
            return _response(_text(event, "skill_unreachable"))
        if action in BUFFERED_ACTIONS and text and _buffer(payload):
            return _response(_text(event, "skill_buffered"))
        return _response(_text(event, "skill_unreachable"))
    _flush()
    if data.get("silent"):
        return {"version": "1.0", "response": {"shouldEndSession": True}}
    if not data.get("speech"):
        return _response(_text(event, "skill_inactive"))
    answer = _response(data["speech"], data.get("end_session", True))
    if data.get("directives"):
        answer["response"]["directives"] = data["directives"]
        # Not set, the screen stays and can be touched without an open microphone
        if data.get("end_session", True):
            del answer["response"]["shouldEndSession"]
    if data.get("alexa_reminder"):
        _add_alexa_reminder(event, data["alexa_reminder"], answer)
    return answer


def _add_alexa_reminder(event, reminder, answer):
    """Also create a real Alexa reminder, keeping the Home Assistant one on any problem."""
    system = event["context"]["System"]
    body = {
        "requestTime": event["request"]["timestamp"],
        "trigger": {
            "type": "SCHEDULED_ABSOLUTE",
            "scheduledTime": reminder["time"],
            "timeZoneId": reminder["time_zone"],
        },
        "alertInfo": {
            "spokenInfo": {"content": [{"locale": event["request"]["locale"], "text": reminder["text"]}]}
        },
        "pushNotification": {"status": "ENABLED"},
    }
    request = urllib.request.Request(
        system["apiEndpoint"] + "/v1/alerts/reminders",
        data=json.dumps(body).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + system.get("apiAccessToken", ""),
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=REMINDER_API_TIMEOUT_SECONDS):
            pass
    except urllib.error.HTTPError as err:
        if err.code in (401, 403):
            answer["response"]["card"] = {
                "type": "AskForPermissionsConsent",
                "permissions": ["alexa::alerts:reminders:skill:readwrite"],
            }
        return
    except (urllib.error.URLError, TimeoutError):
        return
    _call_home_assistant(event, "native_confirm", reminder["id"])


def lambda_handler(event, context):
    request = event["request"]
    if request["type"] == "LaunchRequest":
        return _call_home_assistant(event, "launch")
    if request["type"] == "Alexa.Presentation.APL.UserEvent":
        arguments = request.get("arguments") or []
        if len(arguments) == 2 and arguments[0] == "done":
            return _call_home_assistant(event, "display_done", str(arguments[1]))
        return {"version": "1.0", "response": {}}
    if request["type"] != "IntentRequest":
        if request.get("errors"):
            print(json.dumps(request["errors"]))
        return {"version": "1.0", "response": {}}

    intent = request.get("intent", {})
    slots = intent.get("slots", {})
    if intent.get("name") == "CaptureIdeaIntent":
        text = slots.get("text", {}).get("value")
        if text:
            return _call_home_assistant(event, "capture", text)
        return _response(_text(event, "skill_no_text"))
    if intent.get("name") == "ReminderIntent":
        return _call_home_assistant(event, "remind", slots.get("text", {}).get("value") or "")
    if intent.get("name") == "DoneIntent":
        return _call_home_assistant(event, "done", slots.get("text", {}).get("value") or "")
    if intent.get("name") == "UndoIntent":
        return _call_home_assistant(event, "undo")
    if intent.get("name") == "AnswerIntent":
        return _call_home_assistant(event, "answer", slots.get("answer", {}).get("value") or "")
    if intent.get("name") == "AMAZON.YesIntent":
        return _call_home_assistant(event, "yes")
    if intent.get("name") == "AMAZON.NoIntent":
        return _call_home_assistant(event, "no")
    if intent.get("name") == "SnoozeIntent":
        return _call_home_assistant(event, "snooze")
    if intent.get("name") == "ReadIdeasIntent":
        return _call_home_assistant(event, "read", slots.get("category", {}).get("value") or "")
    if intent.get("name") == "ShowIdeasIntent":
        return _call_home_assistant(event, "show", slots.get("category", {}).get("value") or "")
    if intent.get("name") == "ShowMapIntent":
        category = slots.get("category", {}).get("value") or ""
        return _call_home_assistant(event, "show", ("mindmap " + category).strip())
    if intent.get("name") == "DailyOverviewIntent":
        return _call_home_assistant(event, "daily_overview")
    if intent.get("name") == "ReadAllIdeasIntent":
        return _call_home_assistant(event, "read_all")
    if intent.get("name") == "AMAZON.FallbackIntent":
        # Home Assistant takes the sentence from the Alexa history of the Echo
        return _call_home_assistant(event, "fallback")
    if intent.get("name") == "AMAZON.HelpIntent":
        return _response(_text(event, "skill_help"), False)
    if intent.get("name", "").startswith("AMAZON."):
        return _response("Okay.")
    values = [slot.get("value") or "" for slot in slots.values()]
    return _call_home_assistant(event, "intent", " ".join([intent.get("name", "")] + values).strip())
'''
SKILL_CODE_TEMPLATE = _SKILL_CODE.replace(
    "__TEXTS__",
    repr(
        {
            code: {key: pack.messages[key] for key in SKILL_CODE_TEXTS}
            for code, pack in PACKS.items()
        }
    ),
)


def wants_mindmap(text: str, pack: LanguagePack) -> bool:
    """Tell whether "show" asked for the mind map, as in "show the mind map garden"."""
    spoken = text.casefold()
    return any(
        word and word in spoken for word in pack.msg("skill_map_words").split("|")
    )


def is_show_command(sentence: str, pack: LanguagePack) -> bool:
    """Tell whether a sentence asked to show a list or map, not to note it."""
    words = sentence.casefold().strip(" .!?").split()
    if not words or words[0] not in pack.msg("skill_show_words").split("|"):
        return False
    rest = " ".join(words[1:])
    lists = pack.msg("skill_list_words").split("|")
    return not rest or wants_mindmap(rest, pack) or any(w in lists for w in words[1:])


_QUESTION_SEPARATORS = r"[\s.!?,;:\u2013\u2014]"
_NEVER_MIND = re.compile(
    rf"\bnever{_QUESTION_SEPARATORS}+(?:-{_QUESTION_SEPARATORS}+)?mind\b",
    re.IGNORECASE,
)


def _question_words(text: str, fillers: set[str]) -> str:
    """Lower a sentence or list name to its words, without fillers and apostrophes."""
    text = text.casefold().replace("’", "").replace("'", "").replace("&", " & ")
    words = re.split(rf"{_QUESTION_SEPARATORS}+", text)
    return " ".join(w for w in words if w and w != "-" and w not in fillers)


def breaks_off(sentence: str, pack: LanguagePack) -> bool:
    """Tell whether a sentence ends with a spoken abort like "nein stopp".

    Alexa only stops on "Stopp" said alone; said after a sentence, it reaches
    Home Assistant as part of the note.
    """
    spoken = _question_words(sentence, set())
    # "… nein stopp bitte": a polite word after the abort still breaks off
    polite = [p for p in pack.msg("skill_abort_polite").split("|") if p]
    trimmed = True
    while trimmed:
        trimmed = False
        for word in polite:
            if spoken.endswith(" " + word):
                spoken = spoken[: -len(word) - 1]
                trimmed = True
    for phrase in pack.msg("skill_abort_endings").split("|"):
        if not phrase:
            continue
        if spoken == phrase:
            return True
        if spoken.endswith(" " + phrase):
            if phrase != "never mind":
                return True
            # A title can end in "Never Mind, please". For the bare phrase,
            # look for a break before "never mind", even after trimming "please".
            transcript = sentence.replace("’", "").replace("'", "")
            matches = list(_NEVER_MIND.finditer(transcript))
            if matches and transcript[: matches[-1].start()].rstrip().endswith(
                (",", ".", "!", "?", ";", ":", "–", "—")
            ):
                return True
    return False


def read_question(
    sentence: str, categories: list[str], pack: LanguagePack
) -> tuple[bool, str | None]:
    """Tell whether a sentence asks what is on a list, and which list.

    "Was steht auf meiner Liste Alltag" gives (True, "Alltag"), "was steht auf
    meiner Liste" (True, None) for the overview. Only a question about an
    existing list or about the lists in general counts; any other sentence
    stays a note, so that nothing said gets lost (v1.30.22).
    """
    spoken = _question_words(sentence, set())
    starts = sorted(pack.msg("skill_read_question_starts").split("|"), key=len)
    start = next(
        (s for s in reversed(starts) if s and spoken.startswith(s + " ")), None
    )
    if start is None:
        return False, None
    fillers = set(pack.msg("skill_read_question_fillers").split("|"))
    rest = _question_words(spoken[len(start) :], fillers)
    if not rest:
        # Only "auf meiner Liste": the overview of all lists, if a list was named
        lists = set(pack.msg("skill_list_words").split("|"))
        return bool(lists & set(spoken[len(start) :].split())), None
    for category in categories:
        names = {
            _question_words(category, fillers),
            _question_words(pack.spoken_category(category), fillers),
        }
        if rest in names:
            return True, category
    return False, None


DEVICE_DOMAINS = (
    "light", "switch", "fan", "cover", "media_player", "climate", "lock",
    "input_boolean", "scene", "script", "vacuum",
)


def is_device_command(
    sentence: str, pack: LanguagePack, device_names: set[str]
) -> bool:
    """Tell whether a short sentence switches a device, like "Küche Schrank an".

    Said while the skill still listens, Alexa hands it to the skill instead of
    the device. It counts as a command when it starts with "schalte" or names a
    device of Home Assistant exactly; "rufe Oma an" or "Flurlicht geht nicht an"
    stay ideas.
    """
    words = sentence.casefold().strip(" .!?").split()
    if not 2 <= len(words) <= 6 or words[-1] not in pack.msg("skill_device_ends").split("|"):
        return False
    if any(word in pack.msg("skill_device_keep").split("|") for word in words):
        return False
    if words[0] in pack.msg("skill_device_starts").split("|"):
        return True
    return _normalize(" ".join(words[:-1])) in device_names


def device_names(hass: HomeAssistant) -> set[str]:
    """Return the names of the devices Alexa can switch, letters only."""
    return {
        _normalize(state.name)
        for state in hass.states.async_all(DEVICE_DOMAINS)
        if state.name
    }


def _command_with_punctuation(text: str, prefix: str) -> re.Match[str] | None:
    """Match a command word followed by a comma or colon instead of a space."""
    word = prefix.rstrip()
    if not word:
        return None
    return re.match(rf"{re.escape(word)}\s*[,:;]\s*", text, re.IGNORECASE)


def clean_voice_text(text: str, pack: LanguagePack) -> str:
    """Remove command words and list names, like the native voice capture."""
    cleaned = text.strip()
    for prefix in pack.voice_prefixes:
        if cleaned.lower().startswith(prefix):
            cleaned = cleaned[len(prefix) :]
        elif match := _command_with_punctuation(cleaned, prefix):
            # "Merke dir, dass ..." or "Notiere: ..." as typed by Siri or Assist
            cleaned = cleaned[match.end() :]
    # "Merke dir , dass ..." keeps the comma after the command word
    cleaned = cleaned.strip().lstrip(",:;").strip()
    for suffix in pack.voice_suffixes:
        if cleaned.lower().endswith(suffix):
            cleaned = cleaned[: -len(suffix)]
    return cleaned.strip()


def names_shopping_list(text: str, cleaned: str, pack: LanguagePack) -> bool:
    """Tell whether the voice capture cut the name of the shopping list off."""
    name = pack.shopping_list
    return bool(name) and name in text.lower() and name not in cleaned.lower()


def _normalize(text: str) -> str:
    """Reduce a sentence to its letters and digits for comparing."""
    return re.sub(r"[\W_]+", "", text.lower())


_INVOCATION = re.compile(
    r"^.*?\bbrainstorm\b[\s,.:;!?-]*(?:(?:dass|that)\b\s*)?",
    re.IGNORECASE | re.DOTALL,
)


def sentence_after_invocation(summary: str) -> str:
    """Return what was said after the skill's name, such as 'sage Brainstorm'."""
    return _INVOCATION.sub("", summary, count=1).strip()


def _is_same_sentence(text: str, summary: str) -> bool:
    """Return whether the Alexa history entry belongs to the skill's text."""
    normalized = _normalize(summary)
    words = _normalize(text)
    return bool(words) and "brainstorm" in normalized and words in normalized


@dataclass
class EchoDevice:
    """An Echo known to Home Assistant."""

    name: str
    entity_id: str | None = None


@dataclass(eq=False)
class _PendingRequest:
    """A skill request that is waiting for its Alexa history entry."""

    device_id: str
    text: str
    future: asyncio.Future[EchoDevice]
    created: float = field(default_factory=time.monotonic)
    idea_id: str | None = None
    used_device: EchoDevice | None = None
    aborted: bool = False
    unknown: dict[str, str | None] | None = None
    expiry: asyncio.TimerHandle | None = field(default=None, init=False)


@dataclass
class _FallbackRequest:
    """A sentence Alexa could not place, waiting for its Alexa history entry."""

    echo_name: str | None
    answer: str
    future: asyncio.Future[tuple[str, str]]
    created: float = field(default_factory=time.monotonic)


def _slot_value(name: str, pack: LanguagePack) -> str:
    """Return a list name the way Alexa accepts it as a slot value."""
    spoken = name.replace("&", f" {pack.messages['and']} ")
    return " ".join(re.findall(r"[^\W_]+", spoken))


class AlexaSkill:
    """Accept ideas from the Alexa skill the user built for this installation."""

    def __init__(self, hass: HomeAssistant, store: BrainstormStore) -> None:
        """Initialize the skill connection."""
        self.hass = hass
        self._ideas = store
        self._store: Store[dict[str, Any]] = Store(
            hass, SKILL_STORAGE_VERSION, SKILL_STORAGE_KEY
        )
        self._webhook_id = ""
        self._application_id: str | None = None
        self._devices: dict[str, dict[str, Any]] = {}
        self._handled_requests: deque[str] = deque(maxlen=HANDLED_REQUESTS_MAX)
        self.last_unknown_device: dict[str, str | None] | None = None
        self._active = False
        self._unsub_events: Any = None
        self._recent_events: deque[tuple[float, str, str]] = deque(maxlen=20)
        self._pending: list[_PendingRequest] = []
        self._fallbacks: list[_FallbackRequest] = []
        self._fallback_tasks: set[asyncio.Task[None]] = set()
        self.last_request: dict[str, str] | None = None
        self._dialog = voice_dialog.DoneDialog(store)

    @property
    def is_linked(self) -> bool:
        """Return whether a skill has been linked to this installation."""
        return self._application_id is not None

    async def async_load(self) -> None:
        """Load the stored secret, skill link and known Echos."""
        data = await self._store.async_load() or {}
        self._webhook_id = data.get("webhook_id", "")
        self._application_id = data.get("application_id")
        self._devices = data.get("devices", {})
        self.last_unknown_device = data.get("last_unknown_device")
        if not self._webhook_id:
            await self._async_new_webhook_id()

    async def _async_save(self) -> None:
        """Persist the secret, skill link and known Echos."""
        await self._store.async_save(
            {
                "webhook_id": self._webhook_id,
                "application_id": self._application_id,
                "devices": self._devices,
                "last_unknown_device": self.last_unknown_device,
            }
        )

    async def _async_new_webhook_id(self) -> None:
        """Create a new secret, which invalidates the old skill code."""
        self._webhook_id = f"brainstorm_{secrets.token_hex(24)}"
        self._application_id = None
        self._devices = {}
        self.last_unknown_device = None
        await self._async_save()

    @callback
    def async_start(self) -> None:
        """Start accepting requests from the skill."""
        webhook.async_register(
            self.hass,
            DOMAIN,
            "Brainstorm Alexa Skill",
            self._webhook_id,
            self._async_handle_webhook,
            local_only=False,
            allowed_methods=[hdrs.METH_POST],
        )
        self._unsub_events = self.hass.bus.async_listen(
            EVENT_LAST_CALLED, self._async_handle_last_called
        )
        self._active = True

    @callback
    def async_stop(self) -> None:
        """Stop accepting requests from the skill."""
        if self._active:
            webhook.async_unregister(self.hass, self._webhook_id)
            self._unsub_events()
            self._active = False
        for pending in tuple(self._pending):
            self._cancel_pending(pending)
        for fallback in self._fallbacks:
            fallback.future.cancel()
        self._fallbacks.clear()
        for task in self._fallback_tasks:
            task.cancel()
        self._fallback_tasks.clear()

    async def async_reset(self) -> None:
        """Replace the secret and remove the skill link."""
        was_active = self._active
        self.async_stop()
        await self._async_new_webhook_id()
        self.last_request = None
        if was_active:
            self.async_start()

    def get_skill_code(self) -> str:
        """Return the skill code with this installation's public address.

        Raises NoURLAvailableError if Home Assistant has no public HTTPS address.
        """
        # webhook.async_generate_url() excludes Home Assistant Cloud addresses
        base_url = get_url(
            self.hass, allow_internal=False, allow_ip=False, require_ssl=True
        )
        url = f"{base_url}{webhook.async_generate_path(self._webhook_id)}"
        return SKILL_CODE_TEMPLATE.replace("__WEBHOOK_URL__", url)

    def get_interaction_model(self, language: str | None = None) -> str:
        """Return the voice model for the Alexa developer console."""
        pack = get_pack(language or self.hass.config.language)
        model = copy.deepcopy(pack.skill_model)
        types = model["interactionModel"]["languageModel"].get("types", [])
        for slot_type in types:
            if slot_type.get("name") != ANSWER_SLOT_TYPE:
                continue
            known = {value["name"]["value"] for value in slot_type["values"]}
            for category in self._ideas.categories:
                value = _slot_value(category, pack)
                if value and value not in known:
                    known.add(value)
                    slot_type["values"].append({"name": {"value": value}})
        return json.dumps(model, indent=2, ensure_ascii=False)

    def known_device_names(self) -> set[str]:
        """Return the names of all devices the skill has seen."""
        return {str(device["name"]) for device in self._devices.values()}

    async def async_name_last_unknown_device(self, name: str) -> None:
        """Name the sender Home Assistant could not identify, like the Alexa app."""
        unknown = self.last_unknown_device
        if unknown is None or not unknown.get("device_id"):
            return
        self._devices[str(unknown["device_id"])] = {
            "name": name,
            "entity_id": None,
            "custom": True,
        }
        idea_id = unknown.get("idea_id")
        self.last_unknown_device = None
        await self._async_save()
        if idea_id:
            await self._ideas.async_update_idea(str(idea_id), device=name)

    def _echo_from_name(self, name: str) -> EchoDevice:
        """Find the media player of an Echo by its Alexa name."""
        return EchoDevice(name, find_echo_entity(self.hass, name))

    @callback
    def _async_learn_device(self, device_id: str, echo: EchoDevice) -> None:
        """Remember which Echo the skill's device id stands for."""
        known = {"name": echo.name, "entity_id": echo.entity_id}
        current = self._devices.get(device_id)
        # A name chosen by the user wins over what Alexa reports
        if current is not None and current.get("custom"):
            return
        if current != known:
            self._devices[device_id] = known
            self.hass.async_create_task(self._async_save())

    @callback
    def _async_handle_last_called(self, event: Event) -> None:
        """Match an Alexa history entry to a skill request."""
        name = event.data.get("name")
        summary = str(event.data.get("summary") or "")
        response = str(event.data.get("response") or "")
        if not name:
            return
        normalized = _normalize(summary)
        mentions_skill = "brainstorm" in normalized

        # A fallback reply identifies its own entry even if another request's
        # shorter slot text also appears in the transcript.
        if response and self._async_answer_fallback(
            name, summary, response, mentions_skill
        ):
            return

        now = time.monotonic()
        pending = max(
            (
                p
                for p in self._pending
                if now - p.created < ALEXA_EVENT_MAX_AGE_SECONDS
                and (
                    _is_same_sentence(p.text, summary)
                    or (
                        p.aborted
                        and not mentions_skill
                        and _normalize(p.text) == normalized
                        and (p.used_device is None or p.used_device.name == name)
                    )
                )
            ),
            key=lambda p: (
                p.used_device is not None and p.used_device.name == name,
                len(p.text),
            ),
            default=None,
        )
        if pending is None:
            answered = not response and self._async_answer_fallback(
                name, summary, response, mentions_skill
            )
            if mentions_skill and not answered:
                self._recent_events.append((now, name, summary))
            return

        self._remove_pending(pending)
        echo = self._echo_from_name(name)
        known = self._devices.get(pending.device_id)
        if known is not None and known.get("custom"):
            echo = EchoDevice(str(known["name"]))
        self._async_learn_device(pending.device_id, echo)
        unknown = self.last_unknown_device
        if unknown is not None and unknown.get("device_id") == pending.device_id:
            self.last_unknown_device = None
        pending.future.set_result(echo)
        self._update_pending_idea_echo(pending, echo)

    def _remove_pending(self, pending: _PendingRequest) -> None:
        """Stop matching this request and release its expiry timer."""
        self._pending.remove(pending)
        if pending.expiry is not None:
            pending.expiry.cancel()
            pending.expiry = None

    @callback
    def _cancel_pending(self, pending: _PendingRequest) -> None:
        """Discard an expired or rejected request."""
        self._remove_pending(pending)
        pending.future.cancel()

    def _update_pending_idea_echo(
        self, pending: _PendingRequest, echo: EchoDevice
    ) -> None:
        """Backfill the device once both the stored idea and the Echo are known."""
        if pending.idea_id and (
            pending.used_device is None or pending.used_device.name != echo.name
        ):
            self.hass.async_create_task(
                self._ideas.async_update_idea(pending.idea_id, device=echo.name)
            )
            if self._ideas.privacy_enabled:
                self.hass.async_create_task(
                    self._ideas.async_mark_fields(
                        pending.idea_id,
                        {ATTR_OWNER: self._ideas.voice_user_for(echo.name)},
                    )
                )

    @callback
    def _async_answer_fallback(
        self, name: str, summary: str, response: str, mentions_skill: bool
    ) -> bool:
        """Hand a history entry to a sentence Alexa could not place."""
        now = time.monotonic()
        self._fallbacks = [
            fallback
            for fallback in self._fallbacks
            if not fallback.future.done()
            and now - fallback.created < FALLBACK_LATE_SECONDS
        ]
        for fallback in self._fallbacks:
            if response:
                # The entry carries Alexa's answer, so it must be the answer
                # given to this sentence, from the same Echo if that is known
                matches = _normalize(response) == _normalize(fallback.answer) and (
                    fallback.echo_name in (None, name)
                )
            else:
                # Older Alexa Media leaves the answer out. Within an open session
                # the sentence does not name the skill again, so only an entry
                # from the same Echo can belong to it
                matches = fallback.echo_name == name or (
                    fallback.echo_name is None and mentions_skill
                )
            if matches:
                self._fallbacks.remove(fallback)
                fallback.future.set_result((name, summary))
                return True
        return False

    async def _async_fallback(
        self, device_id: str | None, echo: EchoDevice | None, pack: LanguagePack
    ) -> web.Response:
        """Store a sentence Alexa could not place, using the Alexa history."""
        known = self._devices.get(device_id or "")
        # The Alexa app and other named senders leave no history to read
        if known is not None and known.get("custom"):
            return self._speech(pack.msg("skill_fallback"), end_session=False)

        # Waiting would only keep the person waiting: Alexa adds the sentence to
        # its history together with this answer
        answer = pack.msg("skill_fallback_later")
        request = _FallbackRequest(
            echo.name if echo else None, answer, self.hass.loop.create_future()
        )
        self._fallbacks.append(request)
        task = self.hass.async_create_background_task(
            self._async_store_fallback(request, pack),
            "brainstorm_skill_late_sentence",
        )
        self._fallback_tasks.add(task)
        task.add_done_callback(self._fallback_tasks.discard)
        return self._speech(answer)

    def _device_names(self) -> set[str]:
        """Return the names of the devices Alexa can switch, letters only."""
        return device_names(self.hass)

    async def _async_store_fallback(
        self, request: _FallbackRequest, pack: LanguagePack
    ) -> None:
        """Store a sentence once its Alexa history entry arrives."""
        try:
            name, summary = await asyncio.wait_for(
                request.future, FALLBACK_LATE_SECONDS
            )
        except TimeoutError:
            _LOGGER.warning(
                "Alexa reported no sentence for a skill request it could not place, "
                "so nothing was stored"
            )
            persistent_notification.async_create(
                self.hass,
                pack.msg("skill_fallback_lost"),
                title="Brainstorm Hub",
                notification_id=FALLBACK_NOTIFICATION_ID,
            )
            return
        sentence = sentence_after_invocation(summary)
        if breaks_off(sentence, pack):
            # Alexa already said "noted", so the dropped sentence is shown
            _LOGGER.info("Not storing %r, the sentence was broken off", sentence)
            persistent_notification.async_create(
                self.hass,
                pack.msg("skill_fallback_aborted", text=sentence[:MAX_TEXT_LENGTH]),
                title="Brainstorm Hub",
                notification_id=FALLBACK_NOTIFICATION_ID,
            )
            return
        if is_show_command(sentence, pack):
            # Alexa did not place "show me the mind map", which is no idea
            _LOGGER.info("Not storing the show command %r as an idea", sentence)
            return
        if is_device_command(sentence, pack, self._device_names()):
            # A device command said while the skill still listened
            _LOGGER.info("Not storing the device command %r as an idea", sentence)
            echo = self._echo_from_name(name)
            await self._ideas.async_record_intercepted(
                sentence, echo.name if echo else None
            )
            return
        await self._async_capture(sentence, self._echo_from_name(name), None, pack)

    def _track_echo(
        self, device_id: str | None, text: str, *, aborted: bool = False
    ) -> tuple[EchoDevice | None, _PendingRequest | None]:
        """Use a recent history entry or track the request for a later one."""
        if not device_id:
            return None, None

        echo = self._known_echo(device_id)
        # A manual name needs no confirmation and an empty slot cannot identify
        # a particular sentence in the Alexa history.
        known = self._devices.get(device_id)
        if not _normalize(text) or (known is not None and known.get("custom")):
            return echo, None

        now = time.monotonic()
        entry = max(
            (
                entry
                for entry in self._recent_events
                if now - entry[0] < ALEXA_EVENT_MAX_AGE_SECONDS
                and _is_same_sentence(text, entry[2])
            ),
            key=lambda entry: echo is not None and entry[1] == echo.name,
            default=None,
        )
        if entry is not None:
            self._recent_events.remove(entry)
            echo = self._echo_from_name(entry[1])
            self._async_learn_device(device_id, echo)
            return echo, None

        pending = _PendingRequest(
            device_id,
            text,
            self.hass.loop.create_future(),
            used_device=echo,
            aborted=aborted,
        )
        self._pending.append(pending)
        pending.expiry = self.hass.loop.call_later(
            ALEXA_EVENT_MAX_AGE_SECONDS, self._cancel_pending, pending
        )
        return echo, pending

    async def _async_resolve_echo(
        self, device_id: str | None, text: str
    ) -> tuple[EchoDevice | None, _PendingRequest | None]:
        """Return the Echo of a request, waiting for it only if it is still unknown."""
        echo, pending = self._track_echo(device_id, text)
        if echo is not None or pending is None:
            return echo, pending

        try:
            echo = await asyncio.wait_for(
                asyncio.shield(pending.future), DEVICE_WAIT_SECONDS
            )
        except TimeoutError:
            if pending.future.done():
                return pending.future.result(), None
            # A second request may have learned this Echo while we were waiting.
            if known := self._known_echo(pending.device_id):
                pending.used_device = known
                return known, pending
            pending.unknown = self.last_unknown_device = {
                "device_id": pending.device_id,
                "time": dt_util.now().strftime("%d.%m.%Y %H:%M:%S"),
                "idea_id": None,
            }
            await self._async_save()
            if pending.future.done() and not pending.future.cancelled():
                return pending.future.result(), None
            return None, pending
        return echo, None

    def _known_echo(self, device_id: str | None) -> EchoDevice | None:
        """Return an Echo already known, as touching one leaves no Alexa history."""
        known = self._devices.get(device_id or "")
        if known is None:
            return None
        if known.get("custom"):
            return EchoDevice(str(known["name"]))
        return self._echo_from_name(str(known["name"]))

    def _speech(
        self,
        text: str,
        end_session: bool = True,
        directives: list[dict[str, Any]] | None = None,
    ) -> web.Response:
        """Return text for Alexa to speak, and what a screen should show with it."""
        data: dict[str, Any] = {"speech": text, "end_session": end_session}
        if directives:
            data["directives"] = directives
        return web.json_response(data)

    def _display(
        self,
        wanted: bool,
        user_id: str | None,
        pack: LanguagePack,
        category: str | None = None,
        mindmap: bool = False,
    ) -> list[dict[str, Any]] | None:
        """Return the lists, or the mind maps, for an Echo with a screen."""
        if not wanted:
            return None
        return [
            build_directive(
                self._ideas.get_ideas_by_category(user_id=user_id),
                self._ideas.categories,
                self._ideas.category_colors,
                category,
                pack,
                mindmap,
            )
        ]

    def _category_from_speech(self, spoken: str) -> str | None:
        """Find the category a spoken request is about, None meaning all."""
        spoken = spoken.casefold()
        for category in sorted(self._ideas.categories, key=len, reverse=True):
            if re.search(rf"(?<!\w){re.escape(category.casefold())}(?!\w)", spoken):
                return category
        for category in self._ideas.categories:
            for word in re.split(r"\W+", category.casefold()):
                if len(word) >= 4 and re.search(rf"\b{re.escape(word)}\b", spoken):
                    return category
        return None

    async def _async_capture(
        self,
        text: str,
        echo: EchoDevice | None,
        pending: _PendingRequest | None,
        pack: LanguagePack,
        request: ReminderRequest | None = None,
        no_time_found: bool = False,
        reminders_off: bool = False,
        shopping: bool = False,
    ) -> web.Response:
        """Store an idea and report where it went."""
        cleaned = clean_voice_text(text, pack)[:MAX_TEXT_LENGTH]
        shopping = shopping or names_shopping_list(text, cleaned, pack)
        if len(cleaned) < MIN_IDEA_LENGTH:
            return self._speech(pack.msg("skill_no_text"))
        if (
            request is None
            and not no_time_found
            and cleaned == text.strip()
            and is_device_command(cleaned, pack, self._device_names())
        ):
            # Without "notiere" in front, "Küche Schrank an" was meant for Alexa
            _LOGGER.info("Not storing the device command %r as an idea", cleaned)
            await self._ideas.async_record_intercepted(
                cleaned, echo.name if echo else None
            )
            return self._speech(pack.msg("skill_device_command"))
        try:
            idea = await self._ideas.async_add_idea(
                text=cleaned,
                category=(
                    self._ideas.category_for_alias(pack.shopping_list, pack.code)
                    if shopping
                    else None
                ),
                source="alexa_skill",
                device=echo.name if echo else None,
                due=request.due if request else None,
                assignee=request.assignee if request else None,
                trigger=request.trigger if request else None,
                place=request.place if request else None,
                repeat=request.repeat if request else None,
                snoozed=request.snoozed if request else None,
                owner=self._ideas.voice_user_for(echo.name if echo else None),
                language=pack.code,
                list_named=shopping,
            )
        except HomeAssistantError as err:
            _LOGGER.warning("Could not store idea from Alexa skill: %s", err)
            return self._speech(pack.msg("skill_save_failed"))

        if pending is not None:
            pending.idea_id = idea.get("id")
            if pending.future.done() and not pending.future.cancelled():
                echo = pending.future.result()
                self._update_pending_idea_echo(pending, echo)
            if (
                echo is None
                and self.last_unknown_device is not None
                and self.last_unknown_device is pending.unknown
            ):
                self.last_unknown_device["idea_id"] = idea.get("id")
                await self._async_save()
        self.last_request = {
            "time": dt_util.now().strftime("%d.%m.%Y %H:%M:%S"),
            "text": idea.get("text", ""),
            "device": echo.name if echo else "?",
        }
        if reminders_off:
            return self._speech(pack.msg("skill_reminders_off"))
        if request is not None:
            return self._reminder_answer(request, idea, pack)
        if no_time_found:
            return self._speech(pack.msg("skill_saved_no_time"))
        if idea.get("duplicate"):
            return self._speech(
                pack.msg(
                    "skill_already_there",
                    text=idea.get(ATTR_TEXT, ""),
                    category=pack.spoken_category(idea.get(ATTR_CATEGORY) or ""),
                )
            )
        # A date found in the sentence leads to a reminder, so it has to be said
        due = dt_util.parse_datetime(idea.get(ATTR_DUE) or "")
        when = (
            pack.msg(
                "skill_due",
                when=format_due(due, dt_util.now(), pack.code)
                + self._repeat_words(idea.get(ATTR_REPEAT), pack),
            )
            if due
            else ""
        )
        category = idea.get(ATTR_CATEGORY)
        if category and category != "Inbox":
            return self._speech(
                pack.msg(
                    "skill_saved_in",
                    category=pack.spoken_category(category),
                    when=when,
                )
            )
        return self._speech(pack.msg("skill_saved", when=when))

    @staticmethod
    def _repeat_words(rule: object, pack: LanguagePack) -> str:
        """Return " und dann jede Woche" for a repeating idea, else nothing."""
        return pack.msg(f"skill_repeat_{rule}") if rule in REPEAT_RULES else ""

    def _reminder_answer(
        self, request: ReminderRequest, idea: dict[str, Any], pack: LanguagePack
    ) -> web.Response:
        """Confirm a reminder, and pass on what a real Alexa reminder would need."""
        now = dt_util.now()
        when = (
            format_due(request.due, now, pack.code)
            if request.due
            else self._place_name(request, pack)
        )
        if request.due:
            when += self._repeat_words(idea.get(ATTR_REPEAT), pack)
        who = self._person_name(request.assignee) or pack.msg("skill_you")
        text = idea.get(ATTR_TEXT)
        speech = pack.msg("skill_remind", who=who, when=when, text=text)
        data: dict[str, Any] = {"speech": speech, "end_session": True}
        # Only the person speaking can get a real reminder, and only for a set time
        if (
            self._ideas.options.get(CONF_NATIVE_REMINDERS)
            and request.due
            and not request.assignee
            # said again: the reminder of the first time is already set (v1.30.21)
            and not idea.get("duplicate")
        ):
            local_due = dt_util.as_local(request.due)
            data["alexa_reminder"] = {
                "id": idea[ATTR_ID],
                "text": text,
                "time": local_due.strftime("%Y-%m-%dT%H:%M:%S"),
                "time_zone": self.hass.config.time_zone,
            }
        return web.json_response(data)

    def _person_name(self, entity_id: str | None) -> str | None:
        """Return the name of a person."""
        state = self.hass.states.get(entity_id) if entity_id else None
        return state.name if state else None

    def _place_name(self, request: ReminderRequest, pack: LanguagePack) -> str:
        """Say where a reminder is meant for."""
        zone = request.place or (request.trigger or {}).get("zone")
        if zone == ZONE_HOME:
            return pack.msg("skill_at_home")
        state = self.hass.states.get(zone) if zone else None
        return pack.msg("skill_at", name=state.name) if state else pack.msg("skill_here")

    async def _async_remind(
        self,
        text: str,
        echo: EchoDevice | None,
        pending: _PendingRequest | None,
        pack: LanguagePack,
    ) -> web.Response:
        """Store an idea with the spoken time or place as its reminder."""
        options = self._ideas.options
        if not options.get(CONF_REMINDERS_ENABLED, True):
            return await self._async_capture(
                text, echo, pending, pack, reminders_off=True
            )
        now = dt_util.now()
        request = build_reminder_request(
            self.hass, options, clean_voice_text(text, pack), now, pack.code
        )
        if request.due is None and request.trigger is None and not request.place:
            return await self._async_capture(
                text, echo, pending, pack, no_time_found=True
            )
        if request.due is not None and request.due <= now:
            return self._speech(pack.msg("skill_in_past"))
        return await self._async_capture(
            request.text,
            echo,
            pending,
            pack,
            request=request,
            shopping=names_shopping_list(text, clean_voice_text(text, pack), pack),
        )

    async def _async_done(
        self, text: str, user_id: str | None, pack: LanguagePack, key: str
    ) -> web.Response:
        """Complete the entry a person named, or ask which one is meant."""
        return self._reply(await self._dialog.async_done(text, user_id, pack, key))

    async def _async_undo(
        self, user_id: str | None, pack: LanguagePack, key: str
    ) -> web.Response:
        """Bring back the entry last ticked off by voice on this Echo."""
        return self._reply(await self._dialog.async_undo(user_id, pack, key))

    async def _async_answer(
        self,
        action: str,
        text: str,
        user_id: str | None,
        pack: LanguagePack,
        key: str,
    ) -> web.Response | None:
        """Take the answer to a question about which entry is done.

        Returns None for a spoken answer without a question, which the caller
        handles like any other sentence; a lone yes or no gets "Okay."
        """
        answer = {
            ACTION_YES: voice_dialog.ANSWER_YES,
            ACTION_NO: voice_dialog.ANSWER_NO,
        }.get(action, voice_dialog.ANSWER_TEXT)
        reply = await self._dialog.async_answer(answer, text, user_id, pack, key)
        if reply is None:
            return None if action == ACTION_ANSWER else self._speech(pack.msg("done_okay"))
        return self._reply(reply)

    def _reply(self, reply: voice_dialog.Reply) -> web.Response:
        """Speak a reply of the dialog, keeping the session open for a question."""
        return self._speech(reply.text, end_session=not reply.asks)

    async def _async_display_done(
        self, idea_id: str, user_id: str | None, pack: LanguagePack
    ) -> web.Response:
        """Complete the idea touched on the screen and show the lists again."""
        idea = self._ideas.get_idea(idea_id)
        if idea is None or not self._ideas.can_edit(idea, user_id):
            return self._speech(
                pack.msg("skill_not_found"),
                directives=self._display(True, user_id, pack),
            )
        # A second touch can arrive before the screen has changed
        if idea.get(ATTR_STATUS) == "active":
            await self._ideas.async_update_idea(idea_id, status="completed")
        return self._speech(
            pack.msg("skill_done", text=idea.get(ATTR_TEXT)),
            directives=self._display(True, user_id, pack, idea.get(ATTR_CATEGORY)),
        )

    def _read(
        self,
        category: str | None,
        wants_display: bool,
        user_id: str | None,
        pack: LanguagePack,
    ) -> web.Response:
        """Read a category aloud, or offer the categories as reading all is too long."""
        if category is None:
            return self._speech(
                self._ideas.get_overview_text(user_id, pack.code),
                end_session=False,
                directives=self._display(wants_display, user_id, pack),
            )
        speech = self._ideas.get_announcement_text(category, user_id, pack.code)
        return self._speech(
            speech[:MAX_SPEECH_LENGTH],
            directives=self._display(wants_display, user_id, pack, category),
        )

    def _show(
        self,
        category: str | None,
        wants_display: bool,
        user_id: str | None,
        pack: LanguagePack,
        mindmap: bool = False,
    ) -> web.Response:
        """Show the lists, and read them aloud if there is no screen or nothing to show."""
        if not wants_display or not self._ideas.get_ideas_by_category(
            category, user_id=user_id
        ):
            return self._read(category, wants_display, user_id, pack)
        if category:
            key = "skill_here_is_map" if mindmap else "skill_here_is"
            speech = pack.msg(key, category=pack.spoken_category(category))
        else:
            speech = pack.msg("skill_here_are_maps" if mindmap else "skill_here_are")
        return self._speech(
            speech,
            directives=self._display(True, user_id, pack, category, mindmap),
        )

    async def _async_snooze(
        self, user_id: str | None, pack: LanguagePack
    ) -> web.Response:
        """Move the last reminder one hour ahead."""
        idea = self._ideas.last_reminded_idea(user_id)
        if idea is None:
            return self._speech(pack.msg("skill_no_reminder"))
        due = dt_util.now() + SNOOZE_TIME
        await self._ideas.async_set_due(idea[ATTR_ID], due)
        when = format_due(due, dt_util.now(), pack.code)
        return self._speech(pack.msg("skill_snoozed", when=when))

    async def _async_handle_webhook(
        self, hass: HomeAssistant, webhook_id: str, request: web.Request
    ) -> web.Response:
        """Handle a request from the skill."""
        try:
            payload = await request.json()
        except ValueError:
            return web.Response(status=400)
        if not isinstance(payload, dict):
            return web.Response(status=400)

        application_id = payload.get("application_id")
        action = payload.get("action", ACTION_CAPTURE)
        text = payload.get("text", None if action == ACTION_CAPTURE else "")
        device_id = payload.get("device_id")
        # Older skill code does not send this and keeps answering by voice only
        wants_display = payload.get("display") is True
        # Older skill code does not send this and keeps the language of Home Assistant
        locale = payload.get("locale")
        pack = get_pack(
            locale if isinstance(locale, str) and locale else self.hass.config.language
        )
        if (
            not isinstance(application_id, str)
            or not application_id
            or action not in ACTIONS
            or not isinstance(text, str)
            or not isinstance(device_id, str | None)
        ):
            return web.Response(status=400)

        # The first skill to call the secret address becomes the linked one
        if self._application_id is None:
            self._application_id = application_id
            await self._async_save()
        elif application_id != self._application_id:
            _LOGGER.warning("Rejected a request from an unknown Alexa skill")
            return web.Response(status=403)

        if action == ACTION_NATIVE_CONFIRM:
            await self._ideas.async_mark_fields(text, {ATTR_ALEXA_NATIVE: True})
            return web.json_response({"ok": True})

        request_id = payload.get("request_id")
        if not isinstance(request_id, str) or action not in (ACTION_CAPTURE, ACTION_REMIND):
            request_id = None
        elif request_id in self._handled_requests:
            # Sent again by the skill after a timeout, it is already stored
            return web.json_response({"silent": True})
        response = await self._async_handle_action(
            action, text, device_id, wants_display, pack, buffered=payload.get("buffered") is True
        )
        if request_id is not None and response.status == 200:
            self._handled_requests.append(request_id)
        return response

    async def _async_handle_action(
        self,
        action: str,
        text: str,
        device_id: str | None,
        wants_display: bool,
        pack: LanguagePack,
        buffered: bool = False,
    ) -> web.Response:
        """Answer one validated request of the linked skill."""
        aborted = action in (ACTION_REMIND, ACTION_DONE, ACTION_CAPTURE) and breaks_off(
            text, pack
        )
        # Older Lambda code forwards new slotless intents by name.
        if action == ACTION_INTENT and text == "DailyOverviewIntent":
            action, text = ACTION_DAILY_OVERVIEW, ""
        if buffered or action in (ACTION_DISPLAY_DONE, ACTION_FALLBACK):
            # None of these has a sentence to match against the Alexa history,
            # a sentence kept by the skill is long gone from it
            echo, pending = self._known_echo(device_id), None
        elif aborted:
            # Claim the history entry before a concurrent fallback can use it.
            echo, pending = self._track_echo(device_id, text, aborted=True)
        else:
            echo, pending = await self._async_resolve_echo(device_id, text)

        # An unknown Echo is let through, so that an idea never gets lost
        allowed = self._ideas.allowed_echos
        if allowed and echo and echo.entity_id and echo.entity_id not in allowed:
            if pending is not None and not aborted:
                self._cancel_pending(pending)
            return web.json_response({"silent": True})

        if aborted:
            _LOGGER.info("Ignoring %r, the sentence was broken off", text)
            return self._speech(pack.msg("skill_aborted"))

        voice_user = self._ideas.voice_user_for(echo.name if echo else None)

        if action == ACTION_LAUNCH:
            return self._speech(
                pack.msg("skill_launch"),
                end_session=False,
                directives=self._display(wants_display, voice_user, pack),
            )
        if action == ACTION_SHOW:
            return self._show(
                self._category_from_speech(text),
                wants_display,
                voice_user,
                pack,
                wants_mindmap(text, pack),
            )
        if action == ACTION_DISPLAY_DONE:
            return await self._async_display_done(text, voice_user, pack)
        if action == ACTION_FALLBACK:
            return await self._async_fallback(device_id, echo, pack)
        if action == ACTION_READ_ALL:
            speech = self._ideas.get_announcement_text(
                user_id=voice_user, language=pack.code
            )
            return self._speech(
                speech[:MAX_SPEECH_LENGTH],
                directives=self._display(wants_display, voice_user, pack),
            )
        if action == ACTION_READ:
            return self._read(
                self._category_from_speech(text), wants_display, voice_user, pack
            )
        if action == ACTION_REMIND:
            return await self._async_remind(text, echo, pending, pack)
        key = device_id or ""
        if action == ACTION_DONE:
            return await self._async_done(text, voice_user, pack, key)
        if action == ACTION_UNDO:
            return await self._async_undo(voice_user, pack, key)
        if action in (ACTION_YES, ACTION_NO, ACTION_ANSWER):
            answer = await self._async_answer(action, text, voice_user, pack, key)
            if answer is not None:
                return answer
            # Said without a question: a list name reads that list
            category = voice_done.pick_list(text, self._ideas.categories, voice_dialog.done_words(pack))
            if category is not None:
                return self._read(category, wants_display, voice_user, pack)
            return await self._async_fallback(device_id, echo, pack)
        if action == ACTION_DAILY_OVERVIEW:
            return self._speech(daily_overview(self._ideas, voice_user, pack))
        if action == ACTION_INTENT:
            return self._speech(pack.msg("done_okay"))
        if action == ACTION_SNOOZE:
            return await self._async_snooze(voice_user, pack)
        if self._names_done_entry(text, voice_user, pack):
            # "Zahnarzt anrufen soll erledigt werden" reached Alexa as a note
            if pending is not None and pending in self._pending:
                pending.future.cancel()
                self._pending.remove(pending)
            return await self._async_done(text, voice_user, pack, key)
        if not buffered:
            # "Was steht auf meiner Liste Alltag" reached Home Assistant as a
            # note; a buffered sentence is no longer heard, it stays a note
            asked, category = read_question(text, self._ideas.categories, pack)
            if asked:
                return self._read(category, wants_display, voice_user, pack)
        return await self._async_capture(text, echo, pending, pack)

    def _names_done_entry(
        self, text: str, user_id: str | None, pack: LanguagePack
    ) -> bool:
        """Tell whether a captured sentence ticks off an entry that exists."""
        if not voice_dialog.done_words(pack).is_done_sentence(text):
            return False
        decision = voice_dialog.preview(self._ideas, text, pack, user_id)
        return decision.kind != voice_done.KIND_NONE

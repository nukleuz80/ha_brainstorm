"""Tick off entries by voice with Home Assistant Assist.

Brainstorm brings the intent handlers, so the sentences in
examples/custom_sentences are all that is needed, without intent_script. The
dialog is the same as on an Echo: a clear match is ticked off at once, "undo"
brings it back, an unclear one gets a question. A question ends with a
question mark, which keeps the microphone of a voice satellite open.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import intent

from . import voice_dialog, voice_done
from .daily_overview import daily_overview
from .languages import get_pack

if TYPE_CHECKING:
    from .store import BrainstormStore

INTENT_DONE = "BrainstormDone"
INTENT_UNDO = "BrainstormUndo"
INTENT_ANSWER = "BrainstormAnswer"
INTENT_DAILY_OVERVIEW = "BrainstormDailyOverview"
INTENTS = (INTENT_DONE, INTENT_UNDO, INTENT_ANSWER, INTENT_DAILY_OVERVIEW)

SLOT_TEXT = "text"
SLOT_ANSWER = "answer"
SLOT_CATEGORY = "brainstorm_category"
# Any list name after "Liste …", so lists made later need no new sentences
SLOT_LIST = "brainstorm_list"

# What the sentences hand over for a yes or a no
ANSWER_WORDS = {"yes": voice_dialog.ANSWER_YES, "no": voice_dialog.ANSWER_NO}


def _slot(intent_obj: intent.Intent, name: str) -> str:
    """Return the text of a slot, or an empty text."""
    value = intent_obj.slots.get(name, {}).get("value")
    return str(value).strip() if value is not None else ""


class _BrainstormIntent(intent.IntentHandler):
    """Common ground: the dialog, the language and who is speaking."""

    def __init__(self, store: BrainstormStore, dialog: voice_dialog.DoneDialog) -> None:
        """Keep the store and the dialog shared by all intents."""
        self._store = store
        self._dialog = dialog

    def _key(self, intent_obj: intent.Intent) -> str:
        """Return where someone speaks from, for the question and for undo."""
        return "assist:" + (
            intent_obj.satellite_id
            or intent_obj.device_id
            or intent_obj.context.user_id
            or ""
        )

    def _user(self, intent_obj: intent.Intent) -> str | None:
        """Return whose entries may be ticked off.

        A logged-in person (the app, the dashboard) is known; a voice
        satellite counts as the person it is assigned to under privacy.
        """
        if intent_obj.context.user_id:
            return intent_obj.context.user_id
        device_name: str | None = None
        if intent_obj.device_id:
            device = dr.async_get(intent_obj.hass).async_get(intent_obj.device_id)
            if device is not None:
                device_name = device.name_by_user or device.name
        return self._store.voice_user_for(device_name)

    def _respond(
        self, intent_obj: intent.Intent, reply: voice_dialog.Reply
    ) -> intent.IntentResponse:
        """Say a reply of the dialog."""
        response = intent_obj.create_response()
        response.async_set_speech(reply.text)
        return response


class DailyOverviewIntent(_BrainstormIntent):
    """Read the day for the logged-in user or assigned satellite."""

    intent_type = INTENT_DAILY_OVERVIEW
    description = "Reads today's Brainstorm tasks and reminders"

    async def async_handle(self, intent_obj: intent.Intent) -> intent.IntentResponse:
        """Return a short spoken overview."""
        speech = daily_overview(
            self._store, self._user(intent_obj), get_pack(intent_obj.language)
        )
        return self._respond(intent_obj, voice_dialog.Reply(speech))


class DoneIntent(_BrainstormIntent):
    """'Zahnarzt erledigt', 'Liste Alltag Zahnarzt erledigt'."""

    intent_type = INTENT_DONE
    description = "Ticks off a Brainstorm entry named by voice"

    async def async_handle(self, intent_obj: intent.Intent) -> intent.IntentResponse:
        """Tick off the entry that matches best, or ask."""
        pack = get_pack(intent_obj.language)
        text = _slot(intent_obj, SLOT_TEXT)
        if category := _slot(intent_obj, SLOT_CATEGORY):
            text = f"{category} {text}"
        reply = await self._dialog.async_done(
            text, self._user(intent_obj), pack, self._key(intent_obj)
        )
        return self._respond(intent_obj, reply)


class UndoIntent(_BrainstormIntent):
    """'Brainstorm rückgängig'."""

    intent_type = INTENT_UNDO
    description = "Brings back the Brainstorm entry last ticked off by voice"

    async def async_handle(self, intent_obj: intent.Intent) -> intent.IntentResponse:
        """Bring back the entry last ticked off here."""
        pack = get_pack(intent_obj.language)
        reply = await self._dialog.async_undo(
            self._user(intent_obj), pack, self._key(intent_obj)
        )
        return self._respond(intent_obj, reply)


class AnswerIntent(_BrainstormIntent):
    """'Ja', 'nein', 'die zweite' or a list name, after a question."""

    intent_type = INTENT_ANSWER
    description = "Answers a question of Brainstorm about which entry is done"

    async def async_handle(self, intent_obj: intent.Intent) -> intent.IntentResponse:
        """Take the answer; without a question there is nothing to do."""
        pack = get_pack(intent_obj.language)
        said = _slot(intent_obj, SLOT_ANSWER)
        answer = ANSWER_WORDS.get(said.lower(), voice_dialog.ANSWER_TEXT)
        text = _slot(intent_obj, SLOT_CATEGORY) or _slot(intent_obj, SLOT_LIST) or said
        user_id = self._user(intent_obj)
        reply = await self._dialog.async_answer(
            answer, text, user_id, pack, self._key(intent_obj)
        )
        if reply is None and answer == voice_dialog.ANSWER_TEXT:
            # A list name said without a question reads that list, as on an Echo
            category = voice_done.pick_list(
                text, self._store.categories, voice_dialog.done_words(pack)
            )
            if category is not None:
                speech = self._store.get_announcement_text(category, user_id, pack.code)
                reply = voice_dialog.Reply(speech)
        return self._respond(
            intent_obj, reply or voice_dialog.Reply(pack.msg("done_okay"))
        )


@callback
def async_register_intents(hass: HomeAssistant, store: BrainstormStore) -> None:
    """Register the intents for ticking off by voice."""
    dialog = voice_dialog.DoneDialog(store)
    for handler in (DoneIntent, UndoIntent, AnswerIntent, DailyOverviewIntent):
        intent.async_register(hass, handler(store, dialog))


@callback
def async_remove_intents(hass: HomeAssistant) -> None:
    """Remove the intents again when Brainstorm is unloaded."""
    for intent_type in INTENTS:
        intent.async_remove(hass, intent_type)

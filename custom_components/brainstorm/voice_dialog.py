"""The short dialog for ticking off an entry by voice, for Alexa and Assist.

A clear match is ticked off at once and "undo" brings it back. Otherwise one
question settles which entry or which list is meant. Each place someone speaks
from (an Echo, an Assist satellite) has its own open question and its own
entry to undo, kept by a key.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from homeassistant.core import Context
from homeassistant.util import dt as dt_util

from . import voice_done
from .const import ATTR_DUE, ATTR_ID, ATTR_REPEATED_AS, ATTR_STATUS, ATTR_TEXT
from .languages.common import LanguagePack
from .reminders import format_due

if TYPE_CHECKING:
    from .store import BrainstormStore

# How long a question about which entry is done waits for its answer
DONE_QUESTION_SECONDS = 60
# How long the entry last ticked off by voice can be brought back
UNDO_SECONDS = 300

# What someone answered to a question
ANSWER_YES = "yes"
ANSWER_NO = "no"
ANSWER_TEXT = "answer"


@dataclass(frozen=True)
class Reply:
    """What to say, and whether it is a question that waits for an answer."""

    text: str
    asks: bool = False


@dataclass
class _Question:
    """A question about which entry is done, waiting for its answer."""

    kind: str
    idea_ids: list[str]
    text: str
    lists: list[str] = field(default_factory=list)
    asked: float = field(default_factory=time.monotonic)
    asked_again: bool = False


@dataclass
class _LastDone:
    """The entry last ticked off by voice, for "undo"."""

    idea_id: str
    done: float = field(default_factory=time.monotonic)


_DONE_WORDS: dict[str, voice_done.DoneWords] = {}


def done_words(pack: LanguagePack) -> voice_done.DoneWords:
    """Return the words for ticking off by voice of a language."""
    if pack.code not in _DONE_WORDS:
        _DONE_WORDS[pack.code] = voice_done.DoneWords.from_messages(pack.messages)
    return _DONE_WORDS[pack.code]


def join_or(items: list[str], pack: LanguagePack) -> str:
    """Return choices as spoken: 'a, b or c'."""
    if len(items) < 2:
        return "".join(items)
    return f"{', '.join(items[:-1])} {pack.messages['or']} {items[-1]}"


def question_for(decision: voice_done.Decision, pack: LanguagePack) -> str:
    """Return the question for an unclear decision, as Alexa and Assist ask it."""
    if decision.kind == voice_done.KIND_CONFIRM:
        match = decision.matches[0]
        if decision.other_list:
            return pack.msg(
                "done_confirm_other_list",
                category=decision.category,
                other=match.category,
                text=match.spoken,
            )
        return pack.msg("done_confirm", text=match.spoken)
    if decision.kind == voice_done.KIND_CHOOSE_LIST:
        return pack.msg("done_choose_list", lists=pack.join(decision.lists))
    return pack.msg(
        "done_choose_item",
        choices=join_or([m.spoken for m in decision.matches], pack),
    )


def preview(
    ideas: BrainstormStore,
    text: str,
    pack: LanguagePack,
    user_id: str | None = None,
) -> voice_done.Decision:
    """Return what "… erledigt" would do, without ticking anything off."""
    candidates = [
        idea for idea in ideas.visible_ideas(user_id) if ideas.can_edit(idea, user_id)
    ]
    return voice_done.decide(candidates, text, ideas.categories, done_words(pack))


class DoneDialog:
    """Tick off entries by voice, ask when unsure and undo on request."""

    def __init__(self, ideas: BrainstormStore) -> None:
        """Keep the store; questions and undo are kept per key."""
        self._ideas = ideas
        self._questions: dict[str, _Question] = {}
        self._last_done: dict[str, _LastDone] = {}

    def has_question(self, key: str) -> bool:
        """Return whether a question still waits for an answer at a key."""
        return self._open_question(key) is not None

    async def async_done(
        self, text: str, user_id: str | None, pack: LanguagePack, key: str
    ) -> Reply:
        """Complete the entry a person named, or the last one reminded of."""
        self._questions.pop(key, None)
        cleaned = text.strip()
        if not cleaned:
            idea = self._ideas.last_reminded_idea(user_id)
            if idea is None or not self._ideas.can_edit(idea, user_id):
                # Nothing was reminded of: say how to name the entry
                return Reply(pack.msg("done_what"))
            return await self._async_complete(idea, key, pack, user_id)
        ideas = [
            idea
            for idea in self._ideas.visible_ideas(user_id)
            if self._ideas.can_edit(idea, user_id)
        ]
        decision = voice_done.decide(
            ideas, cleaned, self._ideas.categories, done_words(pack)
        )
        return await self._async_act_on(decision, key, pack, user_id)

    async def async_answer(
        self,
        answer: str,
        text: str,
        user_id: str | None,
        pack: LanguagePack,
        key: str,
    ) -> Reply | None:
        """Take the answer to a question about which entry is done.

        Returns None when no question is open, so the caller can treat the
        words like any other sentence.
        """
        question = self._open_question(key)
        if question is None:
            return None
        words = done_words(pack)
        if answer == ANSWER_NO or (
            answer == ANSWER_TEXT and voice_done.is_no(text, words)
        ):
            del self._questions[key]
            return Reply(pack.msg("done_cancelled"))
        matches = [
            voice_done.Match(idea, 1.0)
            for idea_id in question.idea_ids
            if (idea := self._ideas.get_idea(idea_id)) is not None
            and idea.get(ATTR_STATUS) == "active"
            and self._ideas.can_edit(idea, user_id)
        ]
        if not matches:
            del self._questions[key]
            return Reply(pack.msg("skill_not_found"))
        says_yes = answer == ANSWER_YES or (
            answer == ANSWER_TEXT and voice_done.is_yes(text, words)
        )
        chosen: voice_done.Match | None = None
        if question.kind == voice_done.KIND_CONFIRM:
            chosen = matches[0] if says_yes else None
        elif question.kind == voice_done.KIND_CHOOSE_ITEM:
            chosen = voice_done.pick_item(text, matches, words) if text else None
        elif question.kind == voice_done.KIND_CHOOSE_LIST and text:
            category = voice_done.pick_list(text, question.lists, words)
            if category is not None:
                in_list = [m for m in matches if m.category == category]
                del self._questions[key]
                if len(in_list) == 1:
                    return await self._async_complete(
                        in_list[0].idea, key, pack, user_id
                    )
                return await self._async_act_on(
                    voice_done.Decision(
                        voice_done.KIND_CHOOSE_ITEM,
                        matches=in_list[: voice_done.MAX_CHOICES],
                        category=category,
                    ),
                    key,
                    pack,
                    user_id,
                )
        if chosen is not None:
            del self._questions[key]
            return await self._async_complete(chosen.idea, key, pack, user_id)
        if question.asked_again:
            del self._questions[key]
            return Reply(pack.msg("done_cancelled"))
        question.asked_again = True
        question.asked = time.monotonic()
        return Reply(pack.msg("done_not_understood", question=question.text), asks=True)

    async def async_undo(
        self, user_id: str | None, pack: LanguagePack, key: str
    ) -> Reply:
        """Bring back the entry last ticked off by voice at a key."""
        self._questions.pop(key, None)
        last = self._last_done.pop(key, None)
        idea = self._ideas.get_idea(last.idea_id) if last else None
        if (
            last is None
            or idea is None
            or time.monotonic() - last.done > UNDO_SECONDS
            or not self._ideas.can_edit(idea, user_id)
        ):
            return Reply(pack.msg("done_nothing_to_undo"))
        await self._ideas.async_update_idea(
            idea[ATTR_ID], status="active", context=Context(user_id=user_id)
        )
        return Reply(pack.msg("done_undone", text=idea.get(ATTR_TEXT)))

    async def _async_act_on(
        self,
        decision: voice_done.Decision,
        key: str,
        pack: LanguagePack,
        user_id: str | None = None,
    ) -> Reply:
        """Tick off, ask or report, as the decision says."""
        if decision.kind == voice_done.KIND_DONE:
            return await self._async_complete(
                decision.matches[0].idea, key, pack, user_id
            )
        if decision.kind == voice_done.KIND_NONE:
            spoken = decision.spoken or "?"
            if decision.category:
                return Reply(
                    pack.msg(
                        "done_not_found_in", category=decision.category, text=spoken
                    )
                )
            return Reply(pack.msg("done_not_found", text=spoken))
        question = question_for(decision, pack)
        self._forget_old()
        self._questions[key] = _Question(
            decision.kind,
            voice_done.idea_ids(decision.matches),
            question,
            lists=decision.lists,
        )
        return Reply(question, asks=True)

    async def _async_complete(
        self,
        idea: dict[str, Any],
        key: str,
        pack: LanguagePack,
        user_id: str | None = None,
    ) -> Reply:
        """Tick off an entry and remember it for "undo".

        The person goes along as context, so the logbook shows who it was.
        """
        await self._ideas.async_update_idea(
            idea[ATTR_ID], status="completed", context=Context(user_id=user_id)
        )
        self._forget_old()
        self._last_done[key] = _LastDone(idea[ATTR_ID])
        spoken = voice_done.spoken_text(str(idea.get(ATTR_TEXT, "")))
        speech = pack.msg("skill_done", text=spoken)
        if when := self._next_round(idea[ATTR_ID], pack):
            speech = f"{speech} {pack.msg('done_next', when=when)}"
        return Reply(speech)

    def _next_round(self, idea_id: str, pack: LanguagePack) -> str | None:
        """Return when a repeating entry comes back, as spoken."""
        done = self._ideas.get_idea(idea_id) or {}
        upcoming = self._ideas.get_idea(str(done.get(ATTR_REPEATED_AS) or ""))
        due = dt_util.parse_datetime(str((upcoming or {}).get(ATTR_DUE) or ""))
        if due is None:
            return None
        return format_due(due, dt_util.now(), pack.code)

    def _forget_old(self) -> None:
        """Drop questions and undo entries that ran out, so nothing piles up."""
        now = time.monotonic()
        self._questions = {
            key: question
            for key, question in self._questions.items()
            if now - question.asked <= DONE_QUESTION_SECONDS
        }
        self._last_done = {
            key: last
            for key, last in self._last_done.items()
            if now - last.done <= UNDO_SECONDS
        }

    def _open_question(self, key: str) -> _Question | None:
        """Return the question still waiting for an answer at a key."""
        question = self._questions.get(key)
        if question is None:
            return None
        if time.monotonic() - question.asked > DONE_QUESTION_SECONDS:
            del self._questions[key]
            return None
        return question

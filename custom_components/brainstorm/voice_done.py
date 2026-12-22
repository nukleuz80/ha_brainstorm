"""Find the open entry a person means when they say it is done.

People say "Alltag, Zahnarzt anrufen, erledigt" or only "Zahnarzt erledigt".
The list is optional and the words need not be exact: the entry that matches
best is ticked off at once when it clearly stands out. Only when it does not,
one short question settles it: is it this entry, which of two, or which list.
"""

from __future__ import annotations

import itertools
import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from functools import lru_cache
from typing import Any

from .const import ATTR_CATEGORY, ATTR_ID, ATTR_STATUS, ATTR_TEXT

# A match this good, and this far ahead of the next one, needs no question
SURE_SCORE = 0.8
# A word said as the start or end of a longer word of the entry
PARTIAL_SCORE = 0.9
CLEAR_LEAD = 0.15
# Below this an entry is not offered at all
MIN_SCORE = 0.45
# Two words count as the same from this similarity on, to forgive mishearing
WORD_SIMILAR = 0.8
MIN_PREFIX = 4
# Short words like abbreviations differ by one letter when misheard
SHORT_WORD = 4
SHORT_SIMILAR = 0.6
SHORT_WORD_SCORE = 0.6
_MIN_SIMILAR = min(WORD_SIMILAR, SHORT_SIMILAR)
# A spoken word counts as the word of a list name from this similarity on
LIST_SIMILAR = 0.85
# Questions offer at most this many choices, more cannot be remembered by ear
MAX_CHOICES = 3

KIND_DONE = "done"
KIND_CONFIRM = "confirm"
KIND_CHOOSE_ITEM = "choose_item"
KIND_CHOOSE_LIST = "choose_list"
KIND_NONE = "none"

_WORD = re.compile(r"[^\W_]+")


def spoken_text(text: str) -> str:
    """Return an entry without details that only make sense to read.

    "Batterie wechseln: Bewässerung (5 %) · 2× AA" is read as
    "Batterie wechseln: Bewässerung".
    """
    text = text.split(" · ")[0]
    text = re.sub(r"\s*\([^)]*\)", "", text)
    return re.sub(r"\s+", " ", text).strip() or text


def words_of(text: str) -> list[str]:
    """Return the lowercase words of a text.

    Letters spoken one by one become one word again: Alexa writes "TRV" as
    "t. r. v." and "WLED" as "W. l. e. d.".
    """
    words: list[str] = []
    letters: list[str] = []
    for word in [*_WORD.findall(text.lower()), ""]:
        if len(word) == 1 and word.isalpha():
            letters.append(word)
            continue
        if len(letters) > 1:
            words.append("".join(letters))
        else:
            words.extend(letters)
        letters = []
        if word:
            words.append(word)
    return words


def _word_list(value: str) -> set[str]:
    """Split a '|' separated word list of a language pack."""
    return {word.strip() for word in value.split("|") if word.strip()}


@dataclass(frozen=True)
class DoneWords:
    """The words of one language that matter for ticking off by voice."""

    filler: frozenset[str]
    list_words: frozenset[str]
    yes: frozenset[str]
    no: frozenset[str]
    ordinals: tuple[frozenset[str], ...]
    # 'zwei' for '2': spoken numbers as the digits an entry may hold
    numbers: dict[str, str] = field(default_factory=dict)
    # 'gekauft', 'gemäht': said after what is done, not part of the entry
    participle: re.Pattern[str] | None = None
    # Where an entry keeps its verb: 'Bank anrufen' (last), 'Call mom' (first)
    verb_first: bool = False
    # 'Zahnarzt anrufen soll erledigt werden': a whole sentence that ticks off,
    # even when Alexa or Assist took it for a new note
    sentence: re.Pattern[str] | None = None

    @classmethod
    def from_messages(cls, messages: dict[str, str]) -> DoneWords:
        """Read the words from the texts of a language pack."""
        return cls(
            filler=frozenset(_word_list(messages["done_filler_words"])),
            list_words=frozenset(_word_list(messages["done_list_words"])),
            yes=frozenset(_word_list(messages["done_yes_words"])),
            no=frozenset(_word_list(messages["done_no_words"])),
            ordinals=tuple(
                frozenset(word.strip() for word in group.split(",") if word.strip())
                for group in messages["done_ordinal_words"].split("|")
            ),
            numbers={
                word.strip(): str(value)
                for value, group in enumerate(messages["done_number_words"].split("|"))
                for word in group.split(",")
                if word.strip()
            },
            participle=re.compile(messages["done_participle_pattern"], re.IGNORECASE),
            verb_first=messages.get("done_verb_position") == "first",
            sentence=re.compile(pattern, re.IGNORECASE)
            if (pattern := messages.get("done_sentence_pattern"))
            else None,
        )

    def normalize(self, words: list[str]) -> list[str]:
        """Return the words with spoken numbers as digits."""
        return [self.numbers.get(word, word) for word in words]

    def is_done_sentence(self, text: str) -> bool:
        """Return whether a whole sentence says that something is done."""
        return bool(self.sentence and self.sentence.fullmatch(" ".join(text.split())))

    def is_participle(self, word: str) -> bool:
        """Return whether a word says what was done, like 'gekauft'."""
        return bool(self.participle and self.participle.fullmatch(word))


@dataclass
class Match:
    """An open entry and how well it fits what was said."""

    idea: dict[str, Any]
    score: float

    @property
    def text(self) -> str:
        """Return the text of the entry."""
        return str(self.idea.get(ATTR_TEXT, ""))

    @property
    def spoken(self) -> str:
        """Return the text of the entry as it is read aloud."""
        return spoken_text(self.text)

    @property
    def category(self) -> str:
        """Return the list of the entry."""
        return str(self.idea.get(ATTR_CATEGORY, ""))


@dataclass
class Decision:
    """What to do with a spoken "done": tick off, ask, or report nothing found."""

    kind: str
    matches: list[Match] = field(default_factory=list)
    # The list that was named, or that the entry was looked for in
    category: str | None = None
    # A list was named, but the entry was only found in another one
    other_list: bool = False
    # The lists to choose from, for KIND_CHOOSE_LIST
    lists: list[str] = field(default_factory=list)
    # What was said without the list, to repeat it when nothing was found
    spoken: str = ""


@lru_cache(maxsize=65536)
def _pair_score(word: str, other: str) -> float:
    """Return how well one spoken word fits one word of an entry."""
    if word == other:
        return 1.0
    shorter, longer = sorted((word, other), key=len)
    if len(shorter) >= MIN_PREFIX and (
        longer.startswith(shorter) or longer.endswith(shorter)
    ):
        if shorter == word:
            # Said less: Zahnarzt for Zahnarzttermin. Not as sure as a whole
            # word: 'Milch' is not 'Milchreis'
            return PARTIAL_SCORE
        # Said more: Spielhaus is not Haus
        return 0.9 * len(shorter) / len(longer)
    matcher = SequenceMatcher(None, word, other)
    # Cheap upper bounds first: most words are nowhere near similar
    if (
        matcher.real_quick_ratio() < _MIN_SIMILAR
        or matcher.quick_ratio() < _MIN_SIMILAR
    ):
        return 0.0
    ratio = matcher.ratio()
    if ratio >= WORD_SIMILAR:
        return ratio
    if max(len(word), len(other)) <= SHORT_WORD and ratio >= SHORT_SIMILAR:
        # A misheard abbreviation, like TAV for TRV: worth a question
        return SHORT_WORD_SCORE
    return 0.0


def _word_score(word: str, candidates: list[str]) -> float:
    """Return how well one spoken word appears among the words of an entry."""
    best = 0.0
    for other in candidates:
        value = _pair_score(word, other)
        if value == 1.0:
            return 1.0
        best = max(best, value)
    return best


def score(
    spoken_words: list[str],
    text: str,
    words: DoneWords,
    keep: frozenset[str] = frozenset(),
    floor: float = 0.0,
) -> float:
    """Return how well an entry fits the spoken words, from 0 to 1.

    Mostly it counts how many of the spoken words the entry contains, as
    people say less than the entry holds ("Zahnarzt" for "Zahnarzt anrufen").
    A small share compares the whole wording, so that the shorter of two
    otherwise equal entries wins. A word like "gekauft" that only says what
    was done does not count against the entry ("Milch gekauft"), and two
    words of the entry said as one count as one ("Rasenmähen"). Words in
    keep count even so, as they fit another entry ("angerufen").
    """
    entry_words = words.normalize(
        [word for word in words_of(text) if word not in words.filler] or words_of(text)
    )
    spoken = words.normalize(spoken_words)
    if not spoken or not entry_words:
        return 0.0
    candidates = entry_words + [
        first + second for first, second in itertools.pairwise(entry_words)
    ]
    scores = [_word_score(word, candidates) for word in spoken]
    # 'cleaned' for 'clean', 'angerufen' for 'anrufen': the done form of the
    # entry's own verb counts in full
    scores = [
        1.0 if value >= SHORT_WORD_SCORE and words.is_participle(word) else value
        for word, value in zip(spoken, scores, strict=True)
    ]
    kept = [
        (word, value)
        for word, value in zip(spoken, scores, strict=True)
        if value >= SHORT_WORD_SCORE or word in keep or not words.is_participle(word)
    ]
    if not kept or not any(value for _word, value in kept):
        kept = list(zip(spoken, scores, strict=True))
    coverage = sum(value for _word, value in kept) / len(kept)
    if 0.8 * coverage + 0.2 < floor:
        # Even a perfect wording could not reach the floor: skip the slow part
        return round(0.8 * coverage, 3)
    said = " ".join(word for word, _value in kept)
    whole = SequenceMatcher(None, said, " ".join(entry_words)).ratio()
    return round(0.8 * coverage + 0.2 * whole, 3)


def trim_filler(spoken: str, words: DoneWords) -> str:
    """Return a sentence without words like "erledigt" or "ich habe" at its ends."""
    parts = spoken.split()

    def is_filler(part: str) -> bool:
        found = words_of(part)
        return bool(found) and all(
            word in words.filler or words.is_participle(word) for word in found
        )

    # A done form ('rausgebracht') goes too, but never the last word left
    while len(parts) > 1 and is_filler(parts[-1]):
        parts.pop()
    while len(parts) > 1 and is_filler(parts[0]):
        parts.pop(0)
    if len(parts) == 1 and all(word in words.filler for word in words_of(parts[0])):
        parts = []
    return " ".join(parts)


def content_words(spoken: str, words: DoneWords) -> list[str]:
    """Return the spoken words that can name an entry."""
    return [word for word in words_of(spoken) if word not in words.filler]


def _list_names(category: str, words: DoneWords) -> list[list[str]]:
    """Return the ways a list may be said: its full name, then single long words."""
    name = [w for w in words_of(category) if w not in words.filler]
    if not name:
        return []
    names = [name]
    if len(name) > 1:
        # "Garten" for "Haus & Garten"
        names += [[word] for word in name if len(word) > MIN_PREFIX]
    return names


def _find_name(
    spoken: list[str], start: int, name: list[str], filler: frozenset[str]
) -> int | None:
    """Return where a list name ends, if it starts at this word."""
    position = start
    for index, part in enumerate(name):
        if index:
            # Words like 'und' between the parts may be said or left out
            while position < len(spoken) and spoken[position] in filler:
                position += 1
        if position >= len(spoken) or not _same_word(spoken[position], part):
            return None
        position += 1
    return position


def _same_word(said: str, wanted: str) -> bool:
    """Return whether a spoken word is the word of a list name."""
    if said == wanted:
        return True
    return (
        len(wanted) >= MIN_PREFIX
        and SequenceMatcher(None, said, wanted).ratio() >= LIST_SIMILAR
    )


def find_list(
    spoken: str, categories: list[str], words: DoneWords, keep_rest: bool = True
) -> tuple[str | None, str]:
    """Find a named list in what was said and return it with the rest.

    The list counts when it stands at the start ("Alltag Zahnarzt anrufen")
    or after a list word ("Zahnarzt anrufen in Alltag", "Liste Alltag ...").
    With keep_rest, a list whose removal would leave nothing is part of the
    entry instead ("Garten gießen erledigt").
    """
    spoken_words = words_of(spoken)
    best: tuple[int, int, int, str] | None = None
    for category in categories:
        for name in _list_names(category, words):
            for start in range(len(spoken_words)):
                end = _find_name(spoken_words, start, name, words.filler)
                if end is None:
                    continue
                first = start
                # A list word just before, like 'in' or 'liste', goes with it
                while first > 0 and spoken_words[first - 1] in words.list_words:
                    first -= 1
                at_start = all(w in words.filler for w in spoken_words[:first])
                if not at_start and first == start:
                    continue
                rest = spoken_words[:first] + spoken_words[end:]
                if keep_rest and not [w for w in rest if w not in words.filler]:
                    continue
                if best is None or len(name) > best[2]:
                    best = (first, end, len(name), category)
                break
    if best is None:
        return None, spoken
    first, end, _length, category = best
    return category, " ".join(spoken_words[:first] + spoken_words[end:])


def find_matches(
    ideas: list[dict[str, Any]],
    spoken_words: list[str],
    words: DoneWords,
    category: str | None = None,
) -> list[Match]:
    """Return the open entries that fit, best first."""
    candidates = [
        idea
        for idea in ideas
        if idea.get(ATTR_STATUS) == "active"
        and (category is None or idea.get(ATTR_CATEGORY) == category)
    ]
    # A word like 'angerufen' that fits an entry ('Zahnarzt anrufen') tells
    # it apart from the others, but only if that entry fits the rest as well:
    # 'Toast angerufen' still means the toast
    spoken = words.normalize(spoken_words)

    def tells_apart(word: str) -> bool:
        rest = [other for other in spoken if other != word]
        for idea in candidates:
            text = str(idea.get(ATTR_TEXT, ""))
            if _word_score(word, words_of(text)) >= WORD_SIMILAR and (
                not rest or score(rest, text, words, floor=MIN_SCORE) >= MIN_SCORE
            ):
                return True
        return False

    keep = frozenset(
        word for word in spoken if words.is_participle(word) and tells_apart(word)
    )
    matches = [
        Match(
            idea,
            score(
                spoken_words,
                str(idea.get(ATTR_TEXT, "")),
                words,
                keep,
                floor=MIN_SCORE,
            ),
        )
        for idea in candidates
    ]
    matches = [match for match in matches if match.score >= MIN_SCORE]
    matches.sort(key=lambda match: (-match.score, len(match.text)))
    return matches


def _close(matches: list[Match]) -> list[Match]:
    """Return the matches that are about as good as the best one."""
    if not matches:
        return []
    top = matches[0].score
    return [match for match in matches if match.score > top - CLEAR_LEAD]


def _said_whole(
    matches: list[Match], spoken_words: list[str], words: DoneWords
) -> Match | None:
    """Return the one close match whose whole wording was said, if there is one.

    "Milch" means the entry "Milch", not "Hafermilch", though both fit.
    """
    spoken = words.normalize(spoken_words)
    whole: list[Match] = []
    for match in _close(matches):
        entry = words.normalize(content_words(match.text, words))
        said = [w for w in spoken if w in entry or not words.is_participle(w)]
        if said and said == entry:
            whole.append(match)
    return whole[0] if len(whole) == 1 else None


def decide(
    ideas: list[dict[str, Any]],
    spoken: str,
    categories: list[str],
    words: DoneWords,
) -> Decision:
    """Decide what a spoken "done" means.

    A sentence of nothing but a done form ("angerufen") names no entry
    clearly enough to tick it off at once, so it gets a question at most.
    """
    decision = _decide(ideas, spoken, categories, words)
    if decision.kind != KIND_DONE:
        return decision
    # A word the entry holds as it is ('Bericht') is no done form
    entry = set(words.normalize(words_of(decision.matches[0].text)))
    only_done_forms = all(
        words.is_participle(word) and word not in entry
        for word in words.normalize(content_words(decision.spoken or spoken, words))
    )
    # 'Gericht' looks like a done form but names something: when such a word
    # was left out and the rest only names the entry's verb ('anrufen' of
    # 'Bank anrufen'), it is a guess
    said = words.normalize(content_words(decision.spoken or spoken, words))
    held = [
        word
        for word in words.normalize(words_of(decision.matches[0].text))
        if word not in words.filler
    ]
    foreign = [
        word
        for word in said
        if words.is_participle(word) and _word_score(word, held) < SHORT_WORD_SCORE
    ]
    rest = [word for word in said if word not in foreign]
    covered = [word for word in held if _word_score(word, rest) >= SHORT_WORD_SCORE]
    verb = (held[0] if words.verb_first else held[-1]) if len(held) > 1 else None
    guessed = bool(foreign) and bool(covered) and all(word == verb for word in covered)
    if only_done_forms or guessed:
        return Decision(
            KIND_CONFIRM,
            matches=decision.matches,
            category=decision.category,
            spoken=decision.spoken,
        )
    return decision


def _decide(
    ideas: list[dict[str, Any]],
    spoken: str,
    categories: list[str],
    words: DoneWords,
) -> Decision:
    """Decide what a spoken "done" means, before the check on done forms."""
    category, rest = find_list(spoken, categories, words)
    spoken_words = content_words(rest, words)
    if not spoken_words:
        return Decision(KIND_NONE, category=category, spoken=rest)
    if category is not None:
        matches = find_matches(ideas, spoken_words, words, category)
        if whole := _said_whole(matches, spoken_words, words):
            return Decision(KIND_DONE, matches=[whole], category=category)
        if matches:
            return _decide_among(matches, category)
        # Perhaps the list was misheard or the entry sits somewhere else
        elsewhere = find_matches(ideas, spoken_words, words)
        if elsewhere:
            return Decision(
                KIND_CONFIRM,
                matches=elsewhere[:1],
                category=category,
                other_list=True,
                spoken=rest,
            )
        return Decision(KIND_NONE, category=category, spoken=rest)

    matches = find_matches(ideas, spoken_words, words)
    if not matches:
        return Decision(KIND_NONE, spoken=rest)
    if whole := _said_whole(matches, spoken_words, words):
        return Decision(KIND_DONE, matches=[whole])
    close = _close(matches)
    lists = list(dict.fromkeys(match.category for match in close))
    if len(close) > 1 and len(lists) > 1:
        return Decision(
            KIND_CHOOSE_LIST, matches=close, lists=lists[:MAX_CHOICES], spoken=rest
        )
    return _decide_among(matches, None)


def _decide_among(matches: list[Match], category: str | None) -> Decision:
    """Decide among the matches of one list."""
    close = _close(matches)
    if len(close) > 1:
        return Decision(
            KIND_CHOOSE_ITEM, matches=close[:MAX_CHOICES], category=category
        )
    best = matches[0]
    if best.score >= SURE_SCORE:
        return Decision(KIND_DONE, matches=[best], category=category)
    return Decision(KIND_CONFIRM, matches=[best], category=category)


def pick_list(answer: str, lists: list[str], words: DoneWords) -> str | None:
    """Return the list an answer names, by name or by its place in the question."""
    index = pick_ordinal(answer, words)
    if index is not None and index < len(lists):
        return lists[index]
    category, _rest = find_list(answer, lists, words, keep_rest=False)
    if category is not None:
        return category
    said = content_words(answer, words) or words_of(answer)
    best: tuple[float, str] | None = None
    for name in lists:
        value = score(said, name, words)
        if value >= MIN_SCORE and (best is None or value > best[0]):
            best = (value, name)
    return best[1] if best else None


def pick_item(answer: str, matches: list[Match], words: DoneWords) -> Match | None:
    """Return the entry an answer names, by its place in the question or its words."""
    index = pick_ordinal(answer, words)
    if index is not None and index < len(matches):
        return matches[index]
    said = content_words(answer, words)
    if not said:
        return None
    scored = sorted(
        ((score(said, match.text, words), match) for match in matches),
        key=lambda pair: -pair[0],
    )
    if not scored or scored[0][0] < MIN_SCORE:
        return None
    if len(scored) > 1 and scored[0][0] - scored[1][0] < 0.05:
        return None
    return scored[0][1]


def pick_ordinal(answer: str, words: DoneWords) -> int | None:
    """Return the place an answer names, like 'die zweite', counted from 0."""
    for word in words_of(answer):
        for index, group in enumerate(words.ordinals):
            if word in group:
                return index
    return None


def is_yes(answer: str, words: DoneWords) -> bool:
    """Return whether an answer means yes."""
    said = words_of(answer)
    return bool(said) and said[0] in words.yes and not any(w in words.no for w in said)


def is_no(answer: str, words: DoneWords) -> bool:
    """Return whether an answer means no."""
    return any(word in words.no for word in words_of(answer))


def idea_ids(matches: list[Match]) -> list[str]:
    """Return the IDs of the matched entries."""
    return [str(match.idea.get(ATTR_ID)) for match in matches]

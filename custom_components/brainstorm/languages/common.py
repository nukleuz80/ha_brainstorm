"""What a language has to offer, and the helpers all languages share."""
from __future__ import annotations

import calendar
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from difflib import SequenceMatcher
import re
from typing import Any

# Neutral names of the standard categories, so stored names need no translating
CATEGORY_HOME_GARDEN = "home_garden"
CATEGORY_SMARTHOME = "smarthome"
CATEGORY_PROJECTS = "projects"
CATEGORY_DAILY = "daily"
CATEGORY_BRAINSTORM = "brainstorm"

# The standard categories of a new installation outside of a language with its own
ENGLISH_CATEGORIES: tuple[str, ...] = (
    "Inbox",
    "Smart Home",
    "House & Garden",
    "Projects",
    "Daily Life",
)

NEVER_MATCHES = re.compile(r"(?!)")


@dataclass(frozen=True)
class ReminderWords:
    """Regular expression parts of 'when I get home' and 'when I am at the shop'."""

    me: tuple[str, ...]
    others: tuple[str, ...]
    when: str
    home: str
    place: str
    place_lead: str
    place_end: str
    place_command: str = r"(?!)"
    place_clause: str = r"(?!)"


# First month of a season, for "from spring"
SEASON_MONTHS: dict[str, int] = {"spring": 3, "summer": 6, "autumn": 9, "winter": 12}


def snooze_month(today: date, month: int) -> date:
    """Return the first day of the next month of that name after today."""
    year = today.year if month > today.month else today.year + 1
    return date(year, month, 1)


def snooze_day(today: date, day: int, month: int, year: int | None = None) -> date | None:
    """Return a day for "from the 3rd of March", next year when it has passed."""
    try:
        wanted = date(year or today.year, month, day)
        if year is None and wanted <= today:
            wanted = date(today.year + 1, month, day)
    except ValueError:
        return None
    return wanted if wanted > today else None


def _easter_sunday(year: int) -> date:
    """Return Easter Sunday of a year (Gregorian computus)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7  # noqa: E741
    m = (a + 11 * h + 19 * l) // 433
    month = (h + l - 7 * m + 90) // 25
    return date(year, month, (h + l - 7 * m + 33 * month + 19) % 32)


def _holiday_in_year(key: str, year: int) -> date:
    """Return the day of a named holiday in one year."""
    fixed = {
        "nikolaus": (12, 6),
        "christmas_eve": (12, 24),
        "christmas": (12, 25),
        "christmas_2": (12, 26),
        "new_years_eve": (12, 31),
        "new_year": (1, 1),
        "valentine": (2, 14),
        "halloween": (10, 31),
    }
    if key in fixed:
        return date(year, *fixed[key])
    if key.startswith("advent_"):
        # The fourth Advent is the last Sunday before Christmas Day
        eve = date(year, 12, 24)
        fourth = eve - timedelta(days=(eve.weekday() + 1) % 7)
        return fourth - timedelta(weeks=4 - int(key[-1]))
    offsets = {"good_friday": -2, "easter": 0, "easter_monday": 1, "pentecost": 49,
               "pentecost_monday": 50}
    return _easter_sunday(year) + timedelta(days=offsets[key])


def holiday_date(key: str, today: date) -> date:
    """Return the next day of a named holiday, today included (v1.30.2)."""
    day = _holiday_in_year(key, today.year)
    return day if day >= today else _holiday_in_year(key, today.year + 1)


def weekend_day(today: date, following: bool) -> date:
    """Return the Saturday of the coming weekend, today on a weekend (v1.30.25).

    'nächstes Wochenende' said on a Saturday or Sunday means the one after.
    """
    if today.weekday() >= 5:
        saturday = today - timedelta(days=today.weekday() - 5)
        return saturday + timedelta(days=7) if following else today
    return today + timedelta(days=5 - today.weekday())


def next_day_of_month(today: date, day: int) -> date | None:
    """Return the next date with that day of the month, today included (v1.30.4).

    'am 24.' on the 29th means the 24th of next month; a month without that day,
    like the 31st in November, moves on to the next one that has it.
    """
    if not 1 <= day <= 31:
        return None
    year, month = today.year, today.month
    for _step in range(13):
        try:
            candidate = date(year, month, day)
        except ValueError:
            candidate = None
        if candidate is not None and candidate >= today:
            return candidate
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return None


def move_to_next_day_of_month(due: datetime, day: int) -> datetime:
    """Move a due time that has passed today on to the next month with that day."""
    later = next_day_of_month(due.date() + timedelta(days=1), day)
    if later is None:
        return due
    return due.replace(year=later.year, month=later.month, day=later.day)


class InvalidDue(ValueError):
    """A date or clock was supplied but cannot be scheduled."""


def calendar_date(now: datetime, day: int, month: int, year: str | None) -> date:
    """Honor an explicit year or find the next occurrence of a calendar date."""
    try:
        if year:
            return date(int(year) + (2000 if len(year) == 2 else 0), month, day)
        target = now.year + int((month, day) < (now.month, now.day))
        if (month, day) == (2, 29):
            while not calendar.isleap(target):
                target += 1
        return date(target, month, day)
    except ValueError as err:
        raise InvalidDue from err


def add_elapsed(now: datetime, duration: timedelta) -> datetime:
    """Add elapsed time across clock changes, keeping the original zone."""
    if now.tzinfo is None:
        return now + duration
    return (now.astimezone(UTC) + duration).astimezone(now.tzinfo)


def default_due(day: date, clock: time, now: datetime) -> datetime:
    """Return a day without a spoken time at the usual hour.

    Said on that very day after the hour, as in 'heute' or 'an Heiligabend'
    on Christmas Eve at noon, it means the next full hour of today instead of
    a time already gone. Late in the evening it stays as it was.
    """
    due = datetime.combine(day, clock, now.tzinfo)
    if day != now.date() or due > now:
        return due
    next_hour = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    return next_hour if next_hour.date() == day else due


def snooze_next(today: date, unit: str) -> date:
    """Return the start of the next week, month or year."""
    if unit == "week":
        return today + timedelta(days=7 - today.weekday())
    if unit == "month":
        return date(today.year + (today.month == 12), today.month % 12 + 1, 1)
    return date(today.year + 1, 1, 1)


def no_template_names(_text: str) -> list[str]:
    """Return no template names, for a language without the words for them."""
    return []


def no_snooze(text: str, _now: datetime) -> tuple[date | None, str]:
    """Return no snooze date, for a language without the words for it."""
    return None, text


@dataclass(frozen=True)
class RepeatPattern:
    """A spoken way to say that something comes back, "jeden Montag"."""

    regex: re.Pattern[str]
    rule: str
    # The group that stays in the sentence as a one-time date, "Montag"
    keep: str | None = None


def no_repeat(
    text: str, _now: datetime
) -> tuple[str | None, datetime | None, str]:
    """Return no repetition, for a language without the words for it."""
    return None, None, text


def extract_repeat_by(
    text: str,
    now: datetime,
    patterns: tuple[RepeatPattern, ...],
    parse_due: Callable[[str, datetime, str | None], tuple[datetime | None, str]],
) -> tuple[str | None, datetime | None, str]:
    """Find "jeden Montag" in a sentence: the rule, the first date and the rest.

    The phrase is swapped for the plain date it implies ("Montag") and the
    language reads that like any other date. A day part, "jeden Abend",
    gives a time when the sentence names none. Without any date the first
    round is the next 09:00. Nothing is found if no text would be left.
    """
    for pattern in patterns:
        match = pattern.regex.search(text)
        if match is None:
            continue
        groups = match.groupdict()
        keep = (groups.get(pattern.keep) if pattern.keep else "") or ""
        rest = " ".join(f"{text[: match.start()]} {keep} {text[match.end() :]}".split())
        try:
            due, remaining = parse_due(rest, now, groups.get("part"))
        except InvalidDue:
            return None, None, text
        remaining = remaining.strip(" ,.")
        if not any(char.isalnum() for char in remaining):
            return None, None, text
        if due is None:
            due = now.replace(hour=9, minute=0, second=0, microsecond=0)
            if due <= now:
                due += timedelta(days=1)
        if pattern.rule == "weekdays":
            while due.weekday() >= 5:
                due += timedelta(days=1)
        return pattern.rule, due, remaining
    return None, None, text


@dataclass(frozen=True)
class LanguagePack:
    """The rules and words of one language."""

    code: str
    # Standard categories
    default_categories: tuple[str, ...]
    category_names: dict[str, str]
    category_aliases: dict[str, list[str]]
    category_keywords: dict[str, list[str]]
    and_word: str
    category_stop_words: frozenset[str]
    # Regular expression parts around a category name at the start of a text
    alias_lead: str
    alias_tail: str
    topic_pattern: re.Pattern[str]
    # Priority words in front of a text, first match wins
    priority_prefixes: tuple[tuple[re.Pattern[str], str], ...]
    # Rules for text
    clean_text: Callable[[str, dict[str, str] | None], str]
    format_typed: Callable[[str], str]
    extract_due: Callable[[str, datetime], tuple[datetime | None, str]]
    parse_due: Callable[[str, datetime], tuple[datetime | None, str]]
    strip_reminder_words: Callable[[str], str]
    extract_priority: Callable[[str], tuple[str, str | None]]
    starts_with_verb: Callable[[str], bool]
    build_glossary: Callable[[str | None, list[str]], dict[str, str]]
    validate_ai_rewrite: Callable[[str, str, str], str | None]
    # What Brainstorm says and writes
    messages: dict[str, str]
    format_due: Callable[[datetime, date], str]
    count_entries: Callable[[int], str]
    reminder_words: ReminderWords
    # Alexa: the voice model and the command words that are not part of a note
    skill_model: dict[str, Any]
    voice_prefixes: tuple[str, ...]
    voice_suffixes: tuple[str, ...]
    # Words for the house and garden list, and the word that shows a category is one
    garden_words: tuple[str, ...]
    garden_match: str
    # None means this language has no AI step
    ai_cleanup_prompt: Callable[[str, str], str] | None = field(default=None)
    # Waste collection: a word of the waste type and its sign, first match wins,
    # and the words before the type in a calendar entry, such as "Pickup"
    waste_icons: tuple[tuple[str, str], ...] = field(default=())
    waste_prefixes: tuple[str, ...] = field(default=())
    # The name of the shopping list in a spoken sentence: when the voice capture
    # cuts "on my shopping list" off, the note still goes to the shopping list
    shopping_list: str | None = field(default=None)
    # Words for food and the shopping itself: once a category of its own holds
    # the shopping list, like "Einkauf", they count for it instead of a standard
    # category, as whole words or at the end of a longer word ("Vollmilch")
    grocery_words: tuple[str, ...] = field(default=())
    # Whole words that end like such a food word but are none, "Feier" or
    # "Schleier"; a pack without them matches food words as whole words only
    grocery_false_endings: tuple[str, ...] = field(default=())
    # Words between several items of a shopping list, "Butter und Eier"
    item_separators: tuple[str, ...] = field(default=())
    # Pairs that are one item although they contain such a word
    item_pairs: tuple[str, ...] = field(default=())
    # Frequent words that say nothing about a category, never learned from a move
    common_words: frozenset[str] = field(default=frozenset())
    # "Hecke schneiden ab März": the day a note comes back, and the text without it
    extract_snooze: Callable[[str, datetime], tuple[date | None, str]] = field(
        default=no_snooze
    )
    # "jeden Montag Müll raus": the repeat rule, the first date and the rest
    extract_repeat: Callable[
        [str, datetime], tuple[str | None, datetime | None, str]
    ] = field(default=no_repeat)
    # The template names a spoken sentence may ask for, "Packliste Urlaub anlegen"
    template_names: Callable[[str], list[str]] = field(default=no_template_names)

    def msg(self, key: str, **values: object) -> str:
        """Return a text of this language with its values filled in."""
        return self.messages[key].format(**values)

    def join(self, items: list[str]) -> str:
        """Return items as a spoken list: 'a, b and c'."""
        if len(items) < 2:
            return "".join(items)
        return f"{', '.join(items[:-1])} {self.messages['and']} {items[-1]}"

    def spoken_category(self, category: str) -> str:
        """Return a category name the way it can be read aloud."""
        return category.replace("&", self.and_word)


def capitalize_first(word: str) -> str:
    """Uppercase the first letter and keep spellings like 'WLAN' or 'iPhone'."""
    if any(c.isupper() for c in word):
        return word
    return word[:1].upper() + word[1:]


def merge_glossary(
    builtin: dict[str, str],
    custom_terms: str | None,
    names: list[str],
    sentence_word: re.Pattern[str] = NEVER_MATCHES,
) -> dict[str, str]:
    """Build the spellings to enforce from names and the person's own list.

    A line of the list is a term ('Lenia') or a correction ('fehler = Richtig').
    The person's own entries win over everything else.
    """
    glossary = dict(builtin)
    for name in names:
        clean_name = name.strip()
        if len(clean_name) < 3 or sentence_word.fullmatch(clean_name):
            continue
        glossary.setdefault(clean_name.lower(), clean_name)
        first_name = clean_name.split()[0]
        if len(first_name) >= 3 and not sentence_word.fullmatch(first_name):
            glossary.setdefault(first_name.lower(), first_name)
    for line in re.split(r"[\n;]", custom_terms or ""):
        wrong, separator, right = line.partition("=")
        if not wrong.strip():
            continue
        glossary[wrong.strip().lower()] = right.strip() if separator else wrong.strip()
    return {wrong: right for wrong, right in glossary.items() if right}


def apply_glossary(text: str, glossary: dict[str, str]) -> str:
    """Put each known term into its proper spelling, longest terms first."""
    if not glossary:
        return text
    pattern = "|".join(
        re.escape(term) for term in sorted(glossary, key=len, reverse=True)
    )
    return re.sub(
        rf"(?<![\w-])(?:{pattern})(?![\w-])",
        lambda match: glossary[match.group(0).lower()],
        text,
        flags=re.IGNORECASE,
    )


def _has_similar_word(word: str, others: set[str], threshold: float) -> bool:
    """Return whether a word or a close spelling of it is among other words."""
    return word in others or any(
        SequenceMatcher(None, word, other).ratio() >= threshold for other in others
    )


def validate_rewrite(
    spoken: str,
    rule_text: str,
    candidate: str,
    negation: re.Pattern[str],
    allowed_words: frozenset[str],
    letters: str,
) -> str | None:
    """Return the AI's text if it only shortens what was said, otherwise None.

    It may not be longer than the spoken text, add a word or number, change a
    negation, or lose most of what the rules kept.
    """

    def words_of(text: str) -> list[str]:
        """Return the lowercase words of a text."""
        return re.findall(letters, text.lower())

    text = candidate.strip().strip("\"'„“”‚‘’").rstrip(".!").strip()
    if not text or "\n" in text or len(text) > max(len(spoken), len(rule_text)):
        return None

    source = f"{spoken} {rule_text}"
    source_words = set(words_of(source))
    joined = "".join(words_of(spoken))
    for word in words_of(text):
        if (
            len(word) >= 3
            and word not in allowed_words
            and word not in joined
            and not _has_similar_word(word, source_words, 0.7)
        ):
            return None

    if not set(re.findall(r"\d+", text)) <= set(re.findall(r"\d+", source)):
        return None
    if bool(negation.search(spoken)) != bool(negation.search(text)):
        return None

    kept_words = {word for word in words_of(rule_text) if len(word) >= 4}
    answer_words = set(words_of(text))
    found = sum(_has_similar_word(word, answer_words, 0.7) for word in kept_words)
    if kept_words and found / len(kept_words) < 0.6:
        return None
    return text


# Where freely spoken text without the AI is split into single tasks, in every
# language at once, as a person may mix them
SPEECH_SPLIT = re.compile(
    r"[.;!?\n]+\s*|,?\s*\b(?:und\s+dann|außerdem|dann|and\s+then|then)\b\s*",
    re.IGNORECASE,
)

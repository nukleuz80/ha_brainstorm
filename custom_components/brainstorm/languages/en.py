"""English rules and words of Brainstorm Hub."""
from __future__ import annotations

import re
from collections.abc import Callable
from datetime import date, datetime, time, timedelta

from ..const import PRIORITY_HIGH, PRIORITY_LOW, PRIORITY_MEDIUM, PRIORITY_URGENT
from .common import (
    CATEGORY_BRAINSTORM,
    CATEGORY_DAILY,
    CATEGORY_HOME_GARDEN,
    CATEGORY_PROJECTS,
    CATEGORY_SMARTHOME,
    ENGLISH_CATEGORIES,
    SEASON_MONTHS,
    InvalidDue,
    LanguagePack,
    ReminderWords,
    RepeatPattern,
    add_elapsed,
    apply_glossary,
    calendar_date,
    capitalize_first,
    default_due,
    extract_repeat_by,
    holiday_date,
    merge_glossary,
    move_to_next_day_of_month,
    next_day_of_month,
    snooze_month,
    snooze_next,
    validate_rewrite,
    weekend_day,
)

# Verbs of everyday tasks, needed to recognize their forms for certain
BASE_VERBS: frozenset[str] = frozenset(
    """
    add adjust answer apply arrange ask assemble bake bring book build buy calibrate
    call cancel change charge check clean clear close collect connect cook copy
    cover cut dig dim discuss disconnect dispose do download drain drill drive drop
    dry dust email empty exchange feed fertilize file fill find finish fix flash
    fold get give glue go grease hang heat help hide hire hook inspect install invite
    iron label lay lift load lock look mail make measure meet mend mop mount move
    mow oil open order organize paint pay pick plan plant plug polish pour prepare
    print prune pull pump push put rake read rebuild reboot recycle refill remove
    renew rent repaint repair replace reply reset restart return rinse run sand
    save schedule screw seal sell send service set sew sharpen shovel show shut
    sign solder sort spray store sweep switch take test throw tidy tighten trim
    turn unblock unclog unload unlock unpack update upgrade vacuum wash water wax
    weed wipe wire write
    """.split()
)

# Participles that do not follow the regular pattern
IRREGULAR_PARTICIPLES: dict[str, str] = {
    "bought": "buy",
    "brought": "bring",
    "built": "build",
    "cut": "cut",
    "done": "do",
    "driven": "drive",
    "dug": "dig",
    "fed": "feed",
    "found": "find",
    "given": "give",
    "gone": "go",
    "got": "get",
    "gotten": "get",
    "hung": "hang",
    "hidden": "hide",
    "laid": "lay",
    "made": "make",
    "met": "meet",
    "mown": "mow",
    "paid": "pay",
    "put": "put",
    "read": "read",
    "rebuilt": "rebuild",
    "reset": "reset",
    "run": "run",
    "sent": "send",
    "set": "set",
    "sewn": "sew",
    "shown": "show",
    "shut": "shut",
    "sold": "sell",
    "swept": "sweep",
    "taken": "take",
    "thrown": "throw",
    "written": "write",
}

_PARTICLES = frozenset(
    {"up", "out", "off", "down", "in", "on", "away", "back", "over", "through"}
)
_PREPOSITIONS = frozenset(
    {
        "about", "above", "across", "after", "against", "around", "at", "before",
        "behind", "below", "beside", "between", "by", "down", "for", "from", "in",
        "inside", "into", "near", "of", "off", "on", "onto", "out", "outside", "over",
        "through", "to", "toward", "under", "with", "without",
    }
)
# Short words a task may keep from a sentence without it staying a sentence
_ARTICLES = frozenset({"the", "a", "an"})
# Never capitalized by themselves, 'may', 'march' and 'august' are too often other words
_NAMES = {
    word: word.capitalize()
    for word in (
        "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
        "january", "february", "april", "june", "july", "september", "october",
        "november", "december",
    )
}

_CONVERSATIONAL_PREFIXES: tuple[re.Pattern[str], ...] = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"^(?:in|on|to|for)\s+(?:the\s+)?brainstorm(?:\s+hub)?\s*(?::|,|\s+that\b|\s+please|\s+)\s*",
        r"^(?:um+|uh+m?|er+m?|hm+|mhm|so|okay|ok|well|right|and|oh|by\s+the\s+way)\b[,.]?\s+",
        r"^(?:i\s+(?:think|guess|just\s+thought\s+of\s+this)|it\s+(?:just\s+)?occurred\s+to\s+me(?:\s+that)?|i\s+just\s+remembered(?:\s+that)?|i\s+wanted\s+to\s+say(?:\s+that)?)(?:\s*,)?\s+",
        r"^(?:(?:can|could|would)\s+you\s+(?:please\s+)?(?:note(?:\s+down)?|write\s+down|remember|add)|please\s+(?:note(?:\s+down)?|write\s+down|remember)|note\s+down|note|write\s+down|jot\s+down)\s*(?::|,|\s+that\b|\s+)\s*",
        r"^(?:new\s+)?(?:idea|note)\s*(?::|,)?\s+(?!(?:from|for|about|of|with|in|on|at|to|by)\b)",
        r"^that\s+",
        r"^please\s+",
    )
)
# Openers after which the rest is the actual task
_RE_REMINDER_OPENER = re.compile(
    r"^(?:please\s+)?(?:(?:don'?t|do\s+not)\s+forget(?:\s+to|\s+that)?|"
    r"remember\s+to|remember\s+that|remember|remind\s+me(?:\s+to|\s+that|\s+about)?)"
    r"(?:\s*,)?\s+",
    re.IGNORECASE,
)
_RE_NOT_FORGET_SUFFIX = re.compile(
    r"\s*,?\s+(?:(?:don'?t|do\s+not)\s+forget|remember)[.!]?$", re.IGNORECASE
)

_WORD = r"[a-zA-Z'-]+"
_STATE = (
    r"(?:broken|empty|leaking|clogged|blocked|loose|wet|out|dead|flat|stuck|missing|"
    r"cracked|dirty|full)"
)

_RE_KEEP_SENTENCE = re.compile(
    r"\b(?:not|never|nothing|nobody|none|no|cannot|was|were|had|did|\w+n't|dont|wont|"
    r"cant|didnt|doesnt|isnt|wasnt)\b",
    re.IGNORECASE,
)
_RE_QUESTION_START = re.compile(
    r"^(?:if|when|whenever|because|since|why|how|what|where|who|which|whether|although|"
    r"is|are|do|does|can|could|would|will|shall|should)\b",
    re.IGNORECASE,
)
_RE_SUBJECT_MODAL_START = re.compile(
    r"^(?:i|we)(?:'ve|\s+have)?\s+(?:(?:really|still|also|probably|just|definitely)\s+)*"
    r"(?:need\s+to|have\s+to|got\s+to|gotta|must|should|ought\s+to|want\s+to|"
    r"wanna|would\s+like\s+to|'d\s+like\s+to|'ll\s+have\s+to)\s+"
    r"(?:(?:really|still|also|probably|just|definitely)\s+)*",
    re.IGNORECASE,
)
_RE_PASSIVE_MODAL = re.compile(
    rf"^(?P<object>.+?)\s+(?:(?:still|really|also)\s+)?"
    r"(?:needs?\s+to\s+be|has\s+to\s+be|have\s+to\s+be|must\s+be|should\s+be|"
    r"ought\s+to\s+be|got\s+to\s+be|gotta\s+be)\s+"
    rf"(?P<participle>{_WORD})(?:\s+(?P<rest>.+))?$",
    re.IGNORECASE,
)
_RE_NEEDS_GERUND = re.compile(
    r"^(?P<object>.+?)\s+needs?\s+(?:(?:a|some)\s+)?(?P<gerund>[a-zA-Z-]+ing)"
    r"(?:\s+(?P<rest>.+))?$",
    re.IGNORECASE,
)
_RE_STATE = re.compile(
    rf"^(?P<subject>.+?)\s+(?:is|are)\s+(?:(?:now|currently|still|again|already)\s+)*"
    rf"(?P<state>{_STATE})$",
    re.IGNORECASE,
)
_RE_CLAUSE_WORD = re.compile(
    r"\b(?:because|although|while|since|but|if|when|who|which|that|is|are|will)\b",
    re.IGNORECASE,
)
_RE_FILLERS = re.compile(
    r"\b(?:please|just|really|maybe|perhaps|probably|definitely|kind\s+of|sort\s+of|"
    r"actually|basically|at\s+some\s+point)\b",
    re.IGNORECASE,
)
_RE_SENTENCE_WORD = re.compile(
    r"\b(?:i|you|he|she|we|they|it|that|if|because|is|are|was|were|am|will|would|can|"
    r"could|should|must|need|needs|has|have|had|did|does|want|wants|not|never|no|"
    r"\w+n't)\b",
    re.IGNORECASE,
)

BUILTIN_GLOSSARY: dict[str, str] = {
    "ai": "AI",
    "alexa": "Alexa",
    "e-mail": "email",
    "echo show": "Echo Show",
    "grafana": "Grafana",
    "hdmi": "HDMI",
    "home assistant": "Home Assistant",
    "homeassistant": "Home Assistant",
    "ipad": "iPad",
    "iphone": "iPhone",
    "led": "LED",
    "nas": "NAS",
    "pdf": "PDF",
    "siri": "Siri",
    "tv": "TV",
    "usb": "USB",
    "wifi": "Wi-Fi",
    "wi-fi": "Wi-Fi",
}


def _regular_base(word: str, ending: str) -> str | None:
    """Return the known verb a regular form belongs to."""
    if not word.endswith(ending) or len(word) <= len(ending) + 1:
        return None
    stem = word[: -len(ending)]
    candidates = [stem, f"{stem}e"]
    if stem.endswith("i"):
        candidates.append(f"{stem[:-1]}y")
    if len(stem) > 2 and stem[-1] == stem[-2]:
        candidates.append(stem[:-1])
    return next((verb for verb in candidates if verb in BASE_VERBS), None)


def participle_to_base(word: str) -> str | None:
    """Return the base form of a participle, None unless it is known for certain."""
    lowered = word.lower()
    return IRREGULAR_PARTICIPLES.get(lowered) or _regular_base(lowered, "ed")


def gerund_to_base(word: str) -> str | None:
    """Return the base form of an '-ing' form, None unless it is known for certain."""
    return _regular_base(word.lower(), "ing")


def _build_task(verb: str, task_object: str, rest: str | None) -> str:
    """Put a task together, moving a particle next to its verb ('pick up')."""
    words = (rest or "").split()
    if words and words[0].lower() in _PARTICLES:
        verb = f"{verb} {words.pop(0).lower()}"
    return " ".join(part for part in (verb, task_object, " ".join(words)) if part)


def _rewrite_as_task(text: str) -> str:
    """Reduce a whole sentence to its task, or leave it exactly as it was."""
    if _RE_KEEP_SENTENCE.search(text) or _RE_QUESTION_START.match(text) or "?" in text:
        return text
    s = text.rstrip(" .!")

    if match := _RE_SUBJECT_MODAL_START.match(s):
        task = s[match.end() :]
        return text if not task or _RE_CLAUSE_WORD.search(task) else task

    if match := _RE_PASSIVE_MODAL.match(s):
        base = participle_to_base(match.group("participle"))
        rest = match.group("rest")
        if base is None or _RE_CLAUSE_WORD.search(rest or ""):
            return text
        return _build_task(base, match.group("object"), rest)

    if match := _RE_NEEDS_GERUND.match(s):
        base = gerund_to_base(match.group("gerund"))
        rest = match.group("rest")
        if base is None or _RE_CLAUSE_WORD.search(rest or ""):
            return text
        return _build_task(base, match.group("object"), rest)

    if match := _RE_STATE.match(s):
        return f"{match.group('subject')} {match.group('state')}"
    return s


def _drop_articles(text: str) -> str:
    """Drop articles, keeping those after a preposition ('from the garage')."""
    words = text.split()
    kept: list[str] = []
    for index, word in enumerate(words):
        core = word.lower().strip("\"'([<.,!?:;)]>")
        previous = words[index - 1].lower().strip("\"'([<.,!?:;)]>") if index else ""
        # After 'take out' the word 'out' belongs to the verb, it is no preposition
        if core in _ARTICLES and (
            previous not in _PREPOSITIONS or (index == 2 and previous in _PARTICLES)
        ):
            continue
        kept.append(word)
    return " ".join(kept) or text


def _format_words(text: str) -> str:
    """Apply English capitalization: first word, 'I', days and months."""
    words = text.split()
    for index, word in enumerate(words):
        core = word.strip("\"'([<>)]>.,!?:;")
        if core.lower() in _NAMES:
            words[index] = word.replace(core, _NAMES[core.lower()])
        elif core == "i" or core.startswith("i'"):
            words[index] = word.replace("i", "I", 1)
    if words:
        words[0] = capitalize_first(words[0])
    return " ".join(words)


def format_typed_text(raw_text: str) -> str:
    """Keep what the person wrote, only starting with a capital letter."""
    words = raw_text.strip().split()
    if words:
        words[0] = capitalize_first(words[0])
    return " ".join(words)


def clean_text(raw_text: str, glossary: dict[str, str] | None = None) -> str:
    """Reduce a spoken English sentence to a short task note.

    Turns 'the lawn has to be mowed' into 'Mow lawn'. A sentence that cannot be
    reduced completely keeps its articles and only gets its spelling corrected.
    """
    if not raw_text or not raw_text.strip():
        return ""

    s = raw_text.strip()
    changed = True
    while changed:
        changed = False
        if match := _RE_REMINDER_OPENER.match(s):
            s = s[match.end() :].strip()
            changed = True
        for pattern in _CONVERSATIONAL_PREFIXES:
            new_s = pattern.sub("", s).strip()
            if new_s != s and new_s:
                s = new_s
                changed = True
    s = _RE_NOT_FORGET_SUFFIX.sub("", s).strip()

    s = _rewrite_as_task(s)

    if not (_RE_SENTENCE_WORD.search(s) or _RE_QUESTION_START.match(s) or "?" in s):
        no_fillers = re.sub(r"\s+", " ", _RE_FILLERS.sub(" ", s)).strip(" ,")
        s = _drop_articles(no_fillers or s)

    result = apply_glossary(
        _format_words(s), BUILTIN_GLOSSARY if glossary is None else glossary
    )
    if not result.endswith("?"):
        result = re.sub(r"[\.,;:!\?]+$", "", result).strip()
    return result


_NUMBER_WORDS: dict[str, int] = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "fifteen": 15,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "forty-five": 45,
    "fifty": 50,
}
_NUMBER = r"\d{1,2}|" + "|".join(sorted(_NUMBER_WORDS, key=len, reverse=True))
_WEEKDAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)
_MONTHS = (
    "january",
    "february",
    "march",
    "april",
    "may",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
)
_MONTH = "|".join(_MONTHS)
_ORDINAL = r"(\d{1,2})(?:st|nd|rd|th)?"
_DAY_PARTS: dict[str, tuple[int, bool]] = {
    "morning": (8, False),
    "noon": (12, False),
    "afternoon": (15, True),
    "evening": (19, True),
    "tonight": (19, True),
    "night": (22, True),
}
_DEFAULT_DUE_TIME = time(9, 0)
_DAY_PART = "|".join(sorted(_DAY_PARTS, key=len, reverse=True))

_RE_HALF_AN_HOUR = re.compile(r"\bin\s+(?:half\s+an\s+hour|thirty\s+minutes)\b", re.I)
_RE_RELATIVE = re.compile(
    rf"\bin\s+({_NUMBER}|an?)\s+(minutes?|hours?|days?|weeks?)\b", re.I
)
_RE_DAY = re.compile(
    r"\b(?:the\s+)?(day\s+after\s+tomorrow|tomorrow|today|tonight)\b(?!'s)", re.I
)
_RE_NEXT_WEEK = re.compile(r"\b(?:next|coming)\s+week\b", re.I)
_RE_WEEKDAY = re.compile(
    r"\b(?:(?:on|next|this|coming)\s+)?(" + "|".join(_WEEKDAYS) + r")\b(?!s\b|'s)", re.I
)
# 'on the weekend' is the coming Saturday; 'over the weekend' describes the task
_RE_WEEKEND = re.compile(
    r"\b(?:(?:on|at)\s+the\s+|(?:(?:on|at)\s+)?(?:the\s+)?(this|next|coming)\s+)"
    r"weekend\b(?!'s)",
    re.IGNORECASE,
)
# Month/day as in the US; only after "on" or with a year, so that
# "1/2 kg flour" stays a fraction
_RE_NUMERIC_DATE = re.compile(
    r"\bon\s+(\d{1,2})/(\d{1,2})(?:/(\d{4}|\d{2}))?\b(?!/)"
    r"|\b(\d{1,2})/(\d{1,2})/(\d{4}|\d{2})\b(?!/)",
    re.I,
)
_RE_MONTH_DATE = re.compile(
    r"(?:"
    rf"\b(?:on\s+)?(?:the\s+)?{_ORDINAL}\s+(?:of\s+)?({_MONTH})\b"
    rf"|\b(?:on\s+)?({_MONTH})\s+(?:the\s+)?{_ORDINAL}\b(?!\s*(?:am|pm|o'clock)\b)"
    r")(?:,?\s+(\d{4})\b)?",
    re.I,
)
_AROUND = r"(?:at\s+)?around\s+"
_CLOCK_PREFIX = rf"(?:{_AROUND}|at\s+)"
_RE_PAST_HOUR = re.compile(rf"\b{_CLOCK_PREFIX}?half\s+past\s+({_NUMBER})(?:\s*(am|pm))?\b", re.I)
_RE_QUARTER = re.compile(
    rf"\b{_CLOCK_PREFIX}?quarter\s+(to|past)\s+({_NUMBER})(?:\s*(am|pm))?\b", re.I
)
_RE_CLOCK = re.compile(
    rf"\b{_CLOCK_PREFIX}({_NUMBER})(?:[:.](\d{{2}})|\s+({_NUMBER}))?(?:\s*(am|pm|a\.m\.|p\.m\.)|\s*o'clock)?(?=\s|$|[,.])"
    rf"|\b({_NUMBER})(?:[:.](\d{{2}}))?\s*(am|pm|a\.m\.|p\.m\.|o'clock)(?=\s|$|[,.])",
    re.I,
)
_RE_NOON = re.compile(r"\b(?:at\s+)?(noon|midnight)\b", re.I)
_RE_DAY_PART = re.compile(
    rf"\b(?:(?:in\s+the|this|at)\s+)?({_DAY_PART})\b(?!'s)", re.I
)
_RE_LEADING_WORDS = re.compile(
    r"^(?:to|that|about|at|on|by|me|please|due|of)\b\s*", re.I
)
_RE_TRAILING_WORDS = re.compile(r"\s*\b(?:please|by|on|at)$", re.I)

# Named holidays count as a date only after 'on', 'at', 'by' or 'until': 'buy
# presents for Christmas' keeps the word (v1.30.2)
_HOLIDAYS: tuple[tuple[str, str], ...] = (
    *(
        (rf"(?:the\s+)?(?:{word}|{number}(?:st|nd|rd|th))\s+(?:sunday\s+of\s+)?advent",
         f"advent_{number}")
        for number, word in ((1, "first"), (2, "second"), (3, "third"), (4, "fourth"))
    ),
    (r"st\.?\s+nicholas(?:['’]?s?\s*day)?", "nikolaus"),
    (r"christmas\s+eve", "christmas_eve"),
    (r"boxing\s+day", "christmas_2"),
    (r"christmas(?:\s+day)?", "christmas"),
    (r"new\s+year['’]?s\s+eve", "new_years_eve"),
    (r"new\s+year['’]?s(?:\s+day)?", "new_year"),
    (r"valentine['’]?s(?:\s+day)?", "valentine"),
    (r"halloween", "halloween"),
    (r"good\s+friday", "good_friday"),
    (r"easter\s+monday", "easter_monday"),
    (r"easter(?:\s+sunday)?", "easter"),
    (r"whit\s+monday", "pentecost_monday"),
    (r"pentecost|whitsun(?:day)?", "pentecost"),
)
_RE_HOLIDAY = re.compile(
    r"\b(?:no\s+later\s+than(?:\s+on)?|at\s+the\s+latest(?:\s+(?:by|on))?|on|at|by|until|till)\s+"
    r"(" + "|".join(pattern for pattern, _key in _HOLIDAYS) + r")(?![\w'’])",
    re.I,
)


# 'on the 24th': a day of the month without the month. It only counts before a
# time, 'to', a part of the day, a punctuation mark or the end: 'on the 3rd floor'
# is no date (v1.30.4)
_RE_DAY_OF_MONTH = re.compile(
    r"\b(?:on|by|until|till)\s+the\s+(3[01]|[12]\d|0?[1-9])(?:st|nd|rd|th)\b"
    r"(?=\s+(?:at|around|from|to|in\s+the|morning|afternoon|evening|night)\b"
    r"|\s+(?:shortly|just)\s+(?:before|after)\b"
    r"|\s*[,.!?]|\s*$)",
    re.I,
)


def _holiday_key(name: str) -> str:
    """Return the holiday key of a spoken holiday name."""
    return next(key for pattern, key in _HOLIDAYS if re.fullmatch(pattern, name, re.I))


def _number(value: str) -> int:
    """Convert a spoken or written number."""
    lowered = value.lower()
    if lowered in ("a", "an"):
        return 1
    return int(lowered) if lowered.isdigit() else _NUMBER_WORDS[lowered]


def _resolve_hour(hour: int, meridiem: str | None, has_day: bool) -> int | None:
    """Apply am or pm. Without them, an early hour on a known day means the afternoon."""
    marker = (meridiem or "").lower().replace(".", "")
    if hour > 24:
        return None
    if marker == "pm":
        return hour if hour >= 12 else hour + 12
    if marker == "am":
        return 0 if hour == 12 else hour
    if has_day and 1 <= hour <= 6:
        return hour + 12
    return hour


def _next_time(
    now: datetime, hour: int, minute: int, offset: int, *, ambiguous: bool = False
) -> datetime:
    """Return the next time of day. Without am or pm, it may be either half of the day."""
    day = now.date()
    hours = (hour % 12, hour % 12 + 12) if ambiguous and 1 <= hour <= 12 else (hour,)
    clocks = []
    for candidate in hours:
        h, m = divmod((candidate * 60 + minute + offset) % (24 * 60), 60)
        result = datetime.combine(day, time(h, m), now.tzinfo)
        clocks.append(result if result > now else result + timedelta(days=1))
    return min(clocks)


def _combine(
    now: datetime,
    day: date | None,
    take: Callable[[re.Pattern[str]], re.Match[str] | None],
    evening: bool = False,
    repeat_part: str | None = None,
) -> datetime | None:
    """Add the spoken time of day to a date, which may not be known yet."""
    hour: int | None = None
    minute = 0
    meridiem: str | None = None
    offset = 0
    if match := take(_RE_SHORTLY):
        hour = _number(match.group("hour"))
        minute_text = match.group("minute") or match.group("spoken_minute")
        if minute_text:
            minute = _number(minute_text)
        meridiem = match.group("meridiem")
        offset = -5 if match.group("direction").lower() == "before" else 5
    elif match := take(_RE_PAST_HOUR):
        hour, minute, meridiem = _number(match.group(1)), 30, match.group(2)
    elif match := take(_RE_QUARTER):
        base = _number(match.group(2))
        meridiem = match.group(3)
        hour, minute = (base - 1, 45) if match.group(1).lower() == "to" else (base, 15)
    elif match := take(_RE_NOON):
        hour, meridiem = (12, "pm") if match.group(1).lower() == "noon" else (12, "am")
    elif match := take(_RE_CLOCK):
        hour = _number(match.group(1) or match.group(5))
        minute_text = match.group(2) or match.group(3) or match.group(6)
        if minute_text:
            minute = _number(minute_text)
        meridiem = match.group(4) or match.group(7)
        if meridiem and meridiem.lower() == "o'clock":
            meridiem = None
    if hour == 24 and minute:
        raise InvalidDue
    if hour is not None and (hour > 24 or minute > 59):
        return None

    if evening:
        if hour is None:
            hour, meridiem = 19, "known"
        elif meridiem is None:
            meridiem = "pm"

    part = take(_RE_DAY_PART)
    part_name = part.group(1).lower() if part else repeat_part
    if part_name:
        default_hour, afternoon = _DAY_PARTS[part_name.lower()]
        if hour is None:
            hour = default_hour
            meridiem = "known"
        elif meridiem is None:
            meridiem = "pm" if afternoon else "am"

    if day is None and hour is None:
        return None
    if hour is None:
        return default_due(day, _DEFAULT_DUE_TIME, now)
    if meridiem == "known":
        clock = time(hour, minute)
        if day is None:
            day = now.date()
            if datetime.combine(day, clock, now.tzinfo) <= now:
                day += timedelta(days=1)
        return datetime.combine(day, clock, now.tzinfo)
    if day is None and meridiem is None:
        return _next_time(now, hour, minute, offset, ambiguous=True)
    resolved = _resolve_hour(hour, meridiem, day is not None)
    if resolved is None:
        return None
    if day is None:
        return _next_time(now, resolved, minute, offset)
    if resolved == 24:
        day += timedelta(days=1)
        resolved = 0
    return datetime.combine(day, time(resolved, minute), now.tzinfo) + timedelta(
        minutes=offset
    )


_ROUGH_HOUR = rf"(?:(?:half\s+past|quarter\s+(?:to|past))\s+)?({_NUMBER})(?=\b|(?:am|pm)\b)"
_RE_ROUGH_CLOCK = re.compile(rf"\b{_AROUND}{_ROUGH_HOUR}", re.I)
_RE_BEFORE_ROUGH = re.compile(
    rf"(?:^|[,.]|\b(?:me|us|today|tomorrow|tonight|weekend|{_DAY_PART}|"
    rf"{'|'.join(_WEEKDAYS)}))\s*$",
    re.I,
)
_RE_AFTER_ROUGH = re.compile(
    r"(?:[:.]\d{2}(?!\d)|\s*[,.!?](?!\d)|\s*$|\s*(?:am\b|pm\b|a\.m\.(?!\w)|p\.m\.(?!\w)|o'clock\b)"
    r"|\s+(?:today|tomorrow|tonight|in\s+the)\b)",
    re.I,
)
_RE_RANGE = re.compile(rf"\s*(?:to\s+|[-–]\s*)(?:{_NUMBER})\b", re.I)
_RE_FIRST_WORD = re.compile(r"\s+(?:to\s+)?([a-z]+)\b", re.I)
_RE_SHORTLY = re.compile(
    rf"\b(?:at\s+)?(?:shortly|just)\s+(?P<direction>before|after)\s+(?P<hour>{_NUMBER})"
    rf"(?:[:.](?P<minute>\d{{2}})|\s+(?P<spoken_minute>{_NUMBER})\b)?"
    r"(?:\s*(?P<meridiem>am|pm|a\.m\.|p\.m\.)|\s+(?P<clock>o'clock))?"
    r"(?=\s|$|[,.!?])(?![:.]\d)",
    re.I,
)
# 'just after 2 weeks' or 'shortly after one of the tests' name no time
_RE_COUNTED = re.compile(
    r"\s*(?:minutes?|hours?|days?|weeks?|months?|years?|miles?|times|of)\b", re.I
)
_RE_RECURRING_TIME = re.compile(
    rf"\b(?:daily|weekly|monthly|yearly|(?:every|each)\s+"
    rf"(?:(?:{_NUMBER}|other)\s+)?(?:days?|weeks?|months?|years?|weekends?|"
    rf"(?:{'|'.join(_WEEKDAYS)})s?))\b",
    re.I,
)


def _starts_task(text: str, pos: int) -> bool:
    word = _RE_FIRST_WORD.match(text, pos)
    return bool(word and word.group(1).lower() in BASE_VERBS)


def _is_around_time(match: re.Match[str]) -> bool:
    text = match.string
    end = match.end()
    return (
        _number(match.group(1)) <= 24
        and not _RE_RANGE.match(text, end)
        and bool(
            _RE_AFTER_ROUGH.match(text, end)
            or (_RE_BEFORE_ROUGH.search(text[: match.start()]) and _starts_task(text, end))
        )
    )


def _is_shortly_time(match: re.Match[str]) -> bool:
    return _number(match.group("hour")) <= 24 and not _RE_COUNTED.match(
        match.string, match.end()
    )


def parse_due(text: str, now: datetime) -> tuple[datetime | None, str]:
    """Find a spoken English date and time, returning it and the remaining text.

    Numeric dates like 3/4 are not read, as countries read them differently. Without
    a date, a time means the next time it comes up. Without a time, a day means 09:00.
    """
    try:
        return _parse_due(text, now, None)
    except InvalidDue:
        return None, text.strip()


def _parse_due(
    text: str, now: datetime, repeat_part: str | None
) -> tuple[datetime | None, str]:
    """Parse a single or recurring due date, distinguishing invalid input."""
    if _RE_RECURRING_TIME.search(text):
        # 'every Monday gym' is no date: a one-time reminder would be wrong
        return None, text.strip()
    spans: list[tuple[int, int]] = []

    def take(pattern: re.Pattern[str]) -> re.Match[str] | None:
        """Search outside of what was already found and remember the match."""
        for match in pattern.finditer(text):
            start, end = match.span()
            if any(s < end and start < e for s, e in spans):
                continue
            if pattern is _RE_SHORTLY and not _is_shortly_time(match):
                continue
            if (around := _RE_ROUGH_CLOCK.match(text, start)) and not _is_around_time(around):
                continue
            spans.append((start, end))
            return match
        return None

    due: datetime | None = None
    evening = False
    if take(_RE_HALF_AN_HOUR):
        due = add_elapsed(now, timedelta(minutes=30))
    elif match := take(_RE_RELATIVE):
        amount = _number(match.group(1))
        unit = match.group(2).lower()
        if unit.startswith("minute"):
            due = add_elapsed(now, timedelta(minutes=amount))
        elif unit.startswith("hour"):
            due = add_elapsed(now, timedelta(hours=amount))
        else:
            days = amount * 7 if unit.startswith("week") else amount
            due = _combine(now, now.date() + timedelta(days=days), take)
    else:
        day: date | None = None
        month_day = 0
        weekend = False
        if match := take(_RE_NUMERIC_DATE):
            month_, day_, year_ = (
                match.groups()[:3] if match.group(1) else match.groups()[3:]
            )
            day = calendar_date(now, int(day_), int(month_), year_)
        elif match := take(_RE_MONTH_DATE):
            number = match.group(1) or match.group(4)
            month = (match.group(2) or match.group(3)).lower()
            day = calendar_date(
                now, int(number), _MONTHS.index(month) + 1, match.group(5)
            )
        elif match := take(_RE_HOLIDAY):
            day = holiday_date(_holiday_key(match.group(1)), now.date())
        elif match := take(_RE_DAY):
            word = re.sub(r"\s+", " ", match.group(1).lower())
            evening = word == "tonight"
            offset = {"tomorrow": 1, "day after tomorrow": 2}.get(word, 0)
            day = now.date() + timedelta(days=offset)
        elif take(_RE_NEXT_WEEK):
            day = now.date() + timedelta(days=7 - now.weekday())
        elif match := take(_RE_WEEKDAY):
            ahead = (_WEEKDAYS.index(match.group(1).lower()) - now.weekday()) % 7
            day = now.date() + timedelta(days=ahead or 7)
        elif match := take(_RE_WEEKEND):
            word = (match.group(1) or "").lower()
            day = weekend_day(now.date(), word in ("next", "coming"))
            weekend = True
        elif match := take(_RE_DAY_OF_MONTH):
            # last: 'tomorrow' or 'on Monday' said in the same sentence wins
            month_day = int(match.group(1))
            day = next_day_of_month(now.date(), month_day)
        due = _combine(now, day, take, evening, repeat_part)
        if weekend and due is not None and due <= now:
            # 'on the weekend at 3 pm' on Sunday evening: that weekend is over
            due += timedelta(days=1 if now.weekday() == 5 else 6)
        if month_day and due is not None and due < now:
            # 'on the 29th at 5:30' at 6:00 on the 29th: the next month with a 29th
            due = move_to_next_day_of_month(due, month_day)

    if due is None:
        return None, text.strip()

    remaining = text
    for start, end in sorted(spans, reverse=True):
        remaining = f"{remaining[:start]} {remaining[end:]}"
    return due, strip_reminder_words(remaining)


def strip_reminder_words(text: str) -> str:
    """Remove the words that only connect a reminder to its content."""
    remaining = re.sub(r"\s+", " ", text).strip(" ,.")
    previous = None
    while previous != remaining:
        previous = remaining
        remaining = _RE_LEADING_WORDS.sub("", remaining)
        remaining = _RE_TRAILING_WORDS.sub("", remaining).strip(" ,.")
    return remaining


# A spoken date only counts when it clearly means a day; a past or recurring day is
# not a due date, and neither is 'in the morning' by itself
_RE_SPOKEN_DATE = re.compile(
    r"\b(?:day\s+after\s+tomorrow|tomorrow|today|tonight)\b(?!'s)"
    rf"|{_RE_RELATIVE.pattern}"
    rf"|{_RE_HALF_AN_HOUR.pattern}"
    rf"|{_RE_NEXT_WEEK.pattern}"
    rf"|{_RE_WEEKEND.pattern}"
    rf"|\b(?:{'|'.join(_WEEKDAYS)})\b(?!s\b|'s)"
    rf"|{_RE_MONTH_DATE.pattern}"
    rf"|{_RE_HOLIDAY.pattern}"
    rf"|{_RE_DAY_OF_MONTH.pattern}",
    re.IGNORECASE,
)
_RE_NO_DUE_DATE = re.compile(
    r"\b(?:since|last|previous|every|each|yesterday|ago|was|were|did|had)\b|\?",
    re.IGNORECASE,
)
_RE_DATE_CONNECTOR = re.compile(
    r"\b(?:by|until|till|no\s+later\s+than|at\s+the\s+latest\s+by|for|from|due)\s+"
    rf"(?=(?:the\s+day|tomorrow|today|tonight|next|coming|this|the\s+\d|\d|{'|'.join(_WEEKDAYS)}|{_MONTH})\b)",
    re.IGNORECASE,
)

_SPOKEN_PRIORITIES: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(
            r"\b(?:(?:very|really)\s+)?urgent(?:ly)?\b|\basap\b|\bas\s+soon\s+as\s+possible\b|"
            r"\bright\s+away\b|\bimmediately\b",
            re.IGNORECASE,
        ),
        PRIORITY_URGENT,
    ),
    (
        re.compile(
            r"\b(?:(?:very|really|super|extremely)\s+)?important\b|\bhigh\s+priority\b|"
            r"\bdefinitely\b",
            re.IGNORECASE,
        ),
        PRIORITY_HIGH,
    ),
    (
        re.compile(
            r"\bsome\s?day\b|\beventually\b|\bwhen(?:ever)?\s+(?:there'?s|there\s+is|i\s+have|"
            r"we\s+have)\s+time\b|\bno\s+rush\b|\blow\s+priority\b",
            re.IGNORECASE,
        ),
        PRIORITY_LOW,
    ),
)
_RE_NO_SPOKEN_PRIORITY = re.compile(
    r"\b(?:not|isn'?t|aren'?t|wasn'?t|no|never)\s+(?:so\s+|that\s+|very\s+|really\s+)?"
    r"(?:urgent|important)\b"
    r"|\b(?:is|are|was|were)\s+(?:\w+\s+)?(?:urgent|important)\b|\?",
    re.IGNORECASE,
)
_RE_VERB_AFTER_SUBJECT = re.compile(
    r"^(?:needs?|must|should|has|have|had|is|are|was|were|will|would|can|could|shall|"
    r"works?|broke|runs?|keeps?|goes|went|looks?|seems?)\b",
    re.IGNORECASE,
)


def starts_with_verb(text: str) -> bool:
    """Return whether a text begins with a verb, so what stood before it was the subject."""
    return bool(_RE_VERB_AFTER_SUBJECT.match(text))


def extract_spoken_due(text: str, now: datetime) -> tuple[datetime | None, str]:
    """Find a date in a spoken note, returning it and the text without it.

    The text stays as it is if nothing is left of it or the time has passed, which
    keeps 'today' in the text in the evening instead of reminding at once.
    """
    if _RE_NO_DUE_DATE.search(text) or not _RE_SPOKEN_DATE.search(text):
        return None, text
    due, remaining = parse_due(_RE_DATE_CONNECTOR.sub("", text), now)
    if due is None or due <= now or not remaining:
        return None, text
    return due, remaining


def extract_spoken_priority(text: str) -> tuple[str, str | None]:
    """Find a priority anywhere in a spoken note, returning the text without it."""
    if _RE_NO_SPOKEN_PRIORITY.search(text):
        return text, None
    for pattern, priority in _SPOKEN_PRIORITIES:
        remaining = re.sub(r"\s+", " ", pattern.sub(" ", text, count=1)).strip(" ,.")
        if remaining != text.strip(" ,.") and remaining:
            return remaining, priority
    return text, None


def build_glossary(custom_terms: str | None, names: list[str]) -> dict[str, str]:
    """Build the spellings to enforce from names and the person's own list."""
    return merge_glossary(BUILTIN_GLOSSARY, custom_terms, names, _RE_SENTENCE_WORD)


_RE_NEGATION = re.compile(
    r"\b(?:not|never|no|none|nothing|nobody|cannot|\w+n't)\b", re.IGNORECASE
)
_AI_ALLOWED_WORDS: frozenset[str] = frozenset(
    {
        "the", "and", "for", "from", "with", "into", "onto", "off", "out", "away",
        "back", "down", "over",
    }
)


def validate_ai_rewrite(spoken: str, rule_text: str, candidate: str) -> str | None:
    """Return the AI's text if it only shortens what was said, otherwise None."""
    return validate_rewrite(
        spoken, rule_text, candidate, _RE_NEGATION, _AI_ALLOWED_WORDS, r"[a-z]+"
    )


def ai_cleanup_prompt(spoken_text: str, rule_text: str) -> str:
    """Return the instructions for an AI to improve a spoken note."""
    return (
        "Turn this spoken note into a short English bullet point for a task list, "
        "with correct spelling and capitalization. Reply with the bullet point only. "
        "Do not invent content, names or numbers and never change a negation. Leave "
        "out filler words and words like 'important' or 'urgent'. A task starts with "
        "the verb in its base form.\n"
        f"Spoken: {spoken_text}\n"
        f"Current bullet point: {rule_text}"
    )


CATEGORY_ALIASES: dict[str, list[str]] = {
    CATEGORY_HOME_GARDEN: [
        "house & garden", "house and garden", "home & garden", "home and garden",
        "garden", "yard", "backyard", "house", "gardening",
    ],
    CATEGORY_SMARTHOME: [
        "smart home", "smarthome", "home automation", "home assistant",
        "homeassistant", "iot",
    ],
    CATEGORY_PROJECTS: ["projects", "project", "diy", "workshop", "crafts"],
    CATEGORY_DAILY: [
        "daily life", "daily", "household", "errands", "chores", "everyday",
    ],
    CATEGORY_BRAINSTORM: ["brainstorm", "brainstorming", "brainstorm hub"],
}

CATEGORY_KEYWORDS: dict[str, list[str]] = {
    CATEGORY_BRAINSTORM: [
        "brainstorm", "brainstorming", "mindmap", "synapse", "idea hub", "alexa skill",
    ],
    CATEGORY_HOME_GARDEN: [
        "garden", "lawn", "lawnmower", "mower", "mow", "hedge", "hedges", "tree",
        "trees", "shrub", "flowers", "roses", "tomatoes", "plants", "soil", "compost",
        "fertilizer", "fertilize", "water", "sprinkler", "irrigation", "patio",
        "terrace", "fence", "shed", "greenhouse", "pool", "gutter", "roof", "window",
        "windows", "door", "basement", "attic", "garage", "paint", "wall", "plumber",
        "leak", "faucet", "radiator", "boiler", "furnace", "weeds", "leaves",
    ],
    CATEGORY_SMARTHOME: [
        "esphome", "esp32", "esp8266", "zigbee", "z-wave", "zwave", "matter", "thread",
        "mqtt", "automation", "automations", "sensor", "sensors", "motion sensor",
        "thermostat", "smart plug", "smart lock", "dashboard", "lovelace", "node-red",
        "tasmota", "shelly", "hue", "light", "lights", "lamp", "bulb", "dimmer",
        "router", "wifi", "server", "backup", "firmware", "update", "script", "nas",
    ],
    CATEGORY_PROJECTS: [
        "project", "projects", "prototype", "3d print", "3d printer", "solder",
        "arduino", "raspberry", "workshop", "build", "woodworking", "drill", "saw",
        "shelf", "workbench", "diy", "crafts",
    ],
    CATEGORY_DAILY: [
        "shopping", "shopping list", "groceries", "milk", "bread", "eggs", "supermarket",
        "pharmacy", "doctor", "dentist", "appointment", "call", "laundry", "ironing",
        "vacuum", "dishes", "dishwasher", "trash", "garbage", "recycling", "bin",
        "bins", "bill", "bills", "invoice", "bank", "tax", "taxes", "insurance",
        "school", "kids", "birthday", "gift", "cook", "dinner", "lunch", "clean",
    ],
}

# Words Alexa may leave in front of a note, tried in this order
VOICE_PREFIXES: tuple[str, ...] = (
    "add to my shopping list ",
    "add to my to do list ",
    "add to my list ",
    "add to the list ",
    "put on my list ",
    "put on the list ",
    "add ",
    "put ",
    "write down ",
    "write ",
    "jot down ",
    "note down ",
    "remind me to ",
    "remind me about ",
    "remind me of ",
    "remind me that ",
    "remind me ",
    "remind ",
    "new idea for the ",
    "new idea for ",
    "new idea ",
    "idea for the ",
    "idea for ",
    "idea ",
    "new note for the ",
    "new note for ",
    "new note ",
    "note for the ",
    "note for ",
    "note ",
    "remember that ",
    "remember to ",
    "remember ",
    "brainstorm ",
    # Alexa has already removed the command word from the skill's text
    "for the ",
    "for ",
)
VOICE_SUFFIXES: tuple[str, ...] = (
    " on my shopping list",
    " on the shopping list",
    " to my shopping list",
    " on my to do list",
    " on the to do list",
    " to my to do list",
    " on my list",
    " on the list",
    " to my list",
    " to the list",
)

INTERACTION_MODEL: dict = {
    "interactionModel": {
        "languageModel": {
            "invocationName": "brainstorm",
            "intents": [
                {
                    "name": "CaptureIdeaIntent",
                    "slots": [{"name": "text", "type": "AMAZON.SearchQuery"}],
                    "samples": [
                        "note {text}",
                        "note down {text}",
                        "new note {text}",
                        "idea {text}",
                        "new idea {text}",
                        "entry {text}",
                        "new entry {text}",
                        "remember {text}",
                        "remember that {text}",
                        "add {text}",
                        "put {text}",
                        "write {text}",
                        "write down {text}",
                        "jot down {text}",
                    ],
                },
                {
                    "name": "ReminderIntent",
                    "slots": [{"name": "text", "type": "AMAZON.SearchQuery"}],
                    "samples": [
                        "remind me to {text}",
                        "remind me about {text}",
                        "remind me {text}",
                        "remind {text}",
                        "reminder {text}",
                    ],
                },
                {
                    "name": "DailyOverviewIntent",
                    "samples": [
                        "what's on today",
                        "what is on today",
                    ],
                },
                {
                    "name": "DoneIntent",
                    "slots": [{"name": "text", "type": "AMAZON.SearchQuery"}],
                    "samples": [
                        "done",
                        "it is done",
                        "finished",
                        "done with {text}",
                        "check off {text}",
                        "finished with {text}",
                        "{text} done",
                        "{text} is done",
                        "{text} is finished",
                        "check {text} off",
                        "tick off {text}",
                        "tick {text} off",
                        "complete {text}",
                        "cross off {text}",
                        "list {text} done",
                        "i have done {text}",
                        "i finished {text}",
                        "{text} bought",
                        "i bought {text}",
                        "{text} paid",
                        "i paid {text}",
                        "i called {text}",
                        "{text} cleaned",
                        "{text} fixed",
                        "called {text}",
                        "i cleaned {text}",
                        "i fixed {text}",
                        "{text} washed",
                        "i washed {text}",
                        "{text} mowed",
                        "i mowed {text}",
                        "i took out {text}",
                        "i picked up {text}",
                        "i ordered {text}",
                    ],
                },
                {
                    "name": "UndoIntent",
                    "samples": [
                        "undo",
                        "undo that",
                        "that was wrong",
                        "not done",
                        "reopen it",
                        "take that back",
                    ],
                },
                {
                    "name": "AnswerIntent",
                    "slots": [{"name": "answer", "type": "BRAINSTORM_ANSWER"}],
                    "samples": [
                        "{answer}",
                        "in {answer}",
                        "on {answer}",
                        "from {answer}",
                        "list {answer}",
                        "the list {answer}",
                        "the {answer}",
                        "the {answer} one",
                    ],
                },
                {"name": "AMAZON.YesIntent", "samples": ["exactly", "correct", "right"]},
                {"name": "AMAZON.NoIntent", "samples": ["wrong", "neither"]},
                {
                    "name": "SnoozeIntent",
                    "samples": ["later", "remind me later", "snooze"],
                },
                {
                    "name": "ShowIdeasIntent",
                    "slots": [{"name": "category", "type": "AMAZON.SearchQuery"}],
                    "samples": [
                        "show",
                        "show list",
                        "show lists",
                        "show my lists",
                        "show {category}",
                        "display {category}",
                    ],
                },
                {
                    "name": "ShowMapIntent",
                    "slots": [{"name": "category", "type": "AMAZON.SearchQuery"}],
                    "samples": [
                        "mind map",
                        "show mind map",
                        "show the mind map",
                        "show me the mind map",
                        "open the mind map",
                        "mind map {category}",
                        "show the mind map {category}",
                        "show me the mind map {category}",
                        "show the mind map of {category}",
                    ],
                },
                {
                    "name": "ReadAllIdeasIntent",
                    "samples": [
                        "all entries",
                        "all notes",
                        "read everything",
                        "read all notes",
                    ],
                },
                {
                    "name": "ReadIdeasIntent",
                    "slots": [{"name": "category", "type": "AMAZON.SearchQuery"}],
                    "samples": [
                        "announcement",
                        "read",
                        "read aloud",
                        "what is on my list",
                        "announcement for {category}",
                        "read {category}",
                        "read out {category}",
                        "category {category}",
                        "what's on {category}",
                        "what's on my list {category}",
                        "what is on {category}",
                    ],
                },
                {"name": "AMAZON.CancelIntent", "samples": []},
                {"name": "AMAZON.HelpIntent", "samples": []},
                {"name": "AMAZON.StopIntent", "samples": []},
                {"name": "AMAZON.NavigateHomeIntent", "samples": []},
                {"name": "AMAZON.FallbackIntent", "samples": []},
            ],
            # The lists of the installation are added when the model is shown
            "types": [
                {
                    "name": "BRAINSTORM_ANSWER",
                    "values": [
                        {"name": {"value": "first", "synonyms": ["first one"]}},
                        {"name": {"value": "second", "synonyms": ["second one"]}},
                        {"name": {"value": "third", "synonyms": ["third one"]}},
                    ],
                }
            ],
        }
    }
}

MESSAGES: dict[str, str] = {
    "and": "and",
    "reminder_spoken": "Reminder: {text}.",
    "battery_jumps": "⚠️ The sensor keeps jumping between low and good. The battery is probably close to empty, so the task stays open.",
    "battery_jumps_range": "⚠️ The sensor keeps jumping between {low} % and {high} %. The battery is probably close to empty, so the task stays open.",
    "battery_task": "Replace the battery: {name}",
    "message_saved": "✅ Noted in {category}: {text}",
    "battery_task_level": "Replace the battery: {name} ({level} %)",
    "battery_task_type": "Replace the battery: {name} · {battery}",
    "battery_task_level_type": "Replace the battery: {name} ({level} %) · {battery}",
    "battery_bring_item": "Batteries {type}",
    "sensor_task_description": "Triggered by {name}: {value}",
    "waste_task": "{icon} Put out: {name}",
    "waste_task_description": "According to {calendar}: {summary}",
    "reminder_title": "Brainstorm: Reminder",
    "comment_title": "Brainstorm: {author} commented",
    "comment_message": "\"{text}\": {comment}",
    "action_done": "Done",
    "action_snooze": "1 hour later",
    "action_tomorrow": "Tomorrow",
    "digest_title": "Brainstorm: Today",
    "review_title": "Brainstorm: Weekly review",
    "digest_one": "Due today: {item}.",
    "digest_many": "{count} things are due today: {items}.",
    "digest_my_day": "Planned for today: {parts}.",
    "digest_habits": "Habits for today: {items}.",
    "digest_woke": "Back today: {items}.",
    "review_upcoming": "Coming back in the next {days} days: {items}.",
    "digest_points": "Points: {items}.",
    "points_entry": "{name} {points}",
    "streak_bonus_reason": "{days}-day streak: {text}",
    "my_day_morning": "in the morning {items}",
    "my_day_day": "during the day {items}",
    "my_day_evening": "in the evening {items}",
    "review": (
        "Weekly review: {count} entries have been open for more than {days} days. "
        "The oldest are: {items}. Can any of them go?"
    ),
    "plan_prompt": (
        "Plan 3 to {count} short, concrete subtasks in English. Consider effort "
        "and dependencies. Choose increasing due dates between {start} and {end}, "
        "at most one task per day. Do not repeat existing tasks. Reply only with "
        "one line per step in the format Task | YYYY-MM-DD.\nTask: {text}\n"
        "Category: {category}\nExisting subtasks: {existing}"
    ),
    "subtasks_prompt": (
        "Break this task from a to-do list down into three to six short, concrete "
        "subtasks in a sensible order. Answer only with the subtasks, one per "
        "line, without numbers and without an introduction. Write them as brief "
        "English to-do items that start with a verb. Do not repeat an existing "
        "subtask and do not make up names, numbers or dates.\n"
        "Task: {text}\n"
        "Category: {category}\n"
        "Existing subtasks: {existing}"
    ),
    "speech_tasks_prompt": (
        "Split this freely spoken text into single tasks for a to-do list. Answer "
        "only with one line per task in the format Task | Due | Person, without "
        "numbers and without an introduction. The task is a brief English to-do "
        "item without the date and without the person. The due date is "
        "YYYY-MM-DD or YYYY-MM-DD HH:MM, otherwise a -. Work out words such as "
        "tomorrow or Friday from today. The person is the name of someone from "
        "the list who should take the task, otherwise a -. Do not make up tasks, "
        "dates or names.\n"
        "Today: {today}\n"
        "People: {people}\n"
        "Text: {text}"
    ),
    "branch_summary_prompt": (
        "Summarize this branch of a mind map in two to four short English "
        "sentences: what it is about, what is done (✓) and what is still open. "
        "Answer only with the summary, without a heading and without a list. "
        "Do not make up names, numbers or dates.\n"
        "Note: {text}\n"
        "Subtasks:\n{outline}"
    ),
    "map_prompt": (
        "Turn the following input into a mind map as an indented Markdown list. "
        "If the input is a short topic, gather four to seven main branches with "
        "two to four points each. If it is a longer text, structure its content "
        "and do not add anything. The first line is the topic as a short title "
        "without indentation, below it the branches with two spaces of indentation "
        "per level, at most three levels below the title and at most {limit} "
        "lines. Each line is a brief English bullet point. Answer only with the "
        "list, without an introduction, without numbers and without a code block.\n"
        "Input:\n{text}"
    ),
    "parents_prompt": (
        "The list \"{category}\" has loose notes that belong nowhere yet (L). "
        "Put each loose note below the note (K) it fits best by content. Leave a "
        "loose note out when nothing fits well. Answer only with lines such as "
        "\"L1 -> K3\", one per line, without an explanation.\n"
        "Possible parents:\n{candidates}\n"
        "Loose notes:\n{loose}"
    ),
    "chore_points_prompt": (
        "Suggest points for these household tasks. They go to ChoreOps, a "
        "points system for the family: whoever does a task gets the points. A "
        "short task of about five minutes is worth {base} points, longer or "
        "unpopular tasks accordingly more. Answer only with lines like "
        "\"L1: {base}\", one task per line, whole numbers, no explanation.\n"
        "Tasks:\n{items}"
    ),
    "reward_cost_prompt": (
        "Suggest a price in points for these wishes. They become rewards in "
        "ChoreOps, a points system for the family: a short task earns about "
        "{base} points. A small reward should cost several tasks, a big wish "
        "clearly more; votes show how much a wish is wanted. Answer only with "
        "lines like \"L1: {base}0\", one wish per line, whole numbers, no "
        "explanation.\n"
        "Wishes:\n{items}"
    ),
    "points_subtasks": " (subtasks: {count})",
    "points_votes": " (votes: {count})",
    "cluster_prompt": (
        "The list \"{category}\" has loose notes (L). Group them into three to "
        "seven themes and give each theme a short English title that works as a "
        "parent note. Each note belongs to one theme at most, a theme has at least "
        "two notes, and leave out what fits nowhere. Answer only with lines such as "
        "\"Garden: L1, L4, L7\", one theme per line, without an explanation.\n"
        "Loose notes:\n{loose}"
    ),
    "summarize_prompt": (
        "Summarize this reminder as a short, natural English sentence to read aloud. "
        "Do not add anything and do not leave out any entry: {message}"
    ),
    "list_line": "{category}: {items}.",
    "overview_empty": "You have no open notes in Brainstorm right now.",
    "overview": "You have {total} entries: {parts}. Which category?",
    "overview_part": "{count} in {category}",
    "category_empty": "There are no open entries in the category {category} right now.",
    "category_items": "{category} has {count}: {items}.",
    "prio_urgent": "🔥 Urgent",
    "prio_high": "🔴 High",
    "prio_low": "🟢 Low",
    "todo_priority": "Priority: {label}",
    "todo_source": "Source: {value}",
    "todo_device": "Device: {value}",
    "sensor_category_count": "{category} open",
    "log_private": "Private entry",
    "log_unknown": "Unknown note",
    "log_added": "Idea captured",
    "log_completed": "Idea completed",
    "log_updated": "Idea changed",
    "log_deleted": "Idea deleted",
    "log_unblocked": "Ready to go: \"{by}\" is done",
    "unblocked_title": "Brainstorm: Ready to go",
    "unblocked_message": "\"{text}\" no longer waits, \"{by}\" is done.",
    "log_restored": "Idea restored",
    "log_imported": "{count} ideas imported from JSON",
    "export_active": "## Active ideas",
    "export_none": "_No active ideas_",
    "export_done": "## Completed / Archived",
    "llm_added": "Idea captured in '{category}' (priority: {priority}).",
    "llm_completed": "'{text}' was marked as done.",
    "llm_deleted": "Idea '{text}' was deleted.",
    "llm_delete_failed": "Deleting failed.",
    "skill_unreachable": "Home Assistant cannot be reached. Nothing was saved.",
    "skill_buffered": "Home Assistant cannot be reached right now. I kept it and will add it the next time you use Brainstorm.",
    "skill_inactive": "Skill mode is not active in Brainstorm. Nothing was saved.",
    "skill_aborted": "Okay, cancelled.",
    "skill_fallback_aborted": (
        "I did not note “{text}”, the sentence ended with a cancel like "
        "“no stop”."
    ),
    # Endings that break a sentence off; "stop" alone stays a word of the note,
    # "forget it" alone too ("don't forget it")
    "skill_abort_endings": (
        "no stop|stop stop|no cancel|never mind|no never mind|no forget it|stop forget it|"
        "no please stop"
    ),
    "skill_abort_polite": (
        "please|thanks|thank you|thank you very much|thanks a lot|thank you alexa"
    ),
    "skill_no_text": "I did not understand any text.",
    "skill_help": (
        "For example, say: note dim the basement light, remind me tomorrow at 8 to take "
        "out the bins, or read daily life."
    ),
    "skill_fallback": (
        "I did not get that. Start with note, for example: note buy shower gel. Or say: "
        "remind me tomorrow at 8 to take out the bins."
    ),
    "skill_fallback_later": "Okay, noted.",
    "skill_fallback_lost": (
        "Alexa did not report a sentence for Brainstorm in its history, so it was not "
        "saved. Please say it again, best with note in front."
    ),
    "skill_launch": "Brainstorm is ready. Say note and your idea, or say read.",
    "skill_save_failed": "I could not save that.",
    "skill_saved_no_time": "Saved, but without a reminder. I did not understand a time.",
    "skill_saved": "Saved{when}.",
    "skill_already_there": "{text} is already under {category}, I moved it to the top.",
    "mealplan_title": "Meal plan {start} – {end}",
    "mealplan_date": "{month:02d}/{day:02d}",
    "skill_saved_in": "Saved under {category}{when}.",
    "skill_due": ", due {when}",
    "skill_repeat_daily": " and then every day",
    "skill_repeat_weekdays": " and then on weekdays",
    "skill_repeat_weekly": " and then every week",
    "skill_repeat_biweekly": " and then every other week",
    "skill_repeat_monthly": " and then every month",
    "skill_repeat_yearly": " and then every year",
    "skill_you": "you",
    "skill_remind": "Okay, I will remind {who} {when} about {text}.",
    "skill_at_home": "when arriving home",
    "skill_at": "at {name}",
    "skill_here": "at this place",
    "skill_reminders_off": "Saved, but reminders are switched off.",
    "skill_in_past": "That time is in the past.",
    "skill_not_found": "I could not find that idea.",
    "skill_done": "Done: {text}.",
    "or": "or",
    "done_filler_words": "the|a|an|my|for|to|please|just|now|i|have|has|is|are|and|list|done|finished|finish|complete|completed|check|checked|off|tick|ticked|with|in|on|from|at|under|category|should|be|been|was",
    "done_list_words": "in|on|from|at|under|list|category|the|my",
    "done_yes_words": "yes|yeah|yep|yup|correct|right|exactly|sure|okay|ok|please",
    "done_no_words": "no|nope|not|wrong|cancel|stop|none|neither",
    "done_number_words": "zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve",
    "done_verb_position": "first",
    # "the dentist call should be done"; "must be done" is a new task
    "done_sentence_pattern": r"(?!.*\b(?:must|needs?|has\s+to|have\s+to|not|still)\b).+\s(?:is\s+|are\s+|was\s+|should\s+be\s+|can\s+be\s+)?(?:done|ticked\s+off|checked\s+off)[.!]?",
    "done_participle_pattern": r"\w{3,}ed|bought|paid|sent|done|made|taken|brought|cleaned|fixed|took|gave|wrote|got|put|threw|swept",
    "done_ordinal_words": "first,one,1|second,two,2|third,three,3",
    "done_confirm": "Do you mean {text}?",
    "done_confirm_other_list": "Not in {category}, but in {other}: {text}. Do you mean that?",
    "done_choose_item": "Do you mean {choices}?",
    "done_choose_list": "That is in {lists}. Which list?",
    "done_not_found": "I could not find anything for {text}.",
    "done_next": "Next time {when}.",
    "done_what": "What is done? Say for example: milk done.",
    "done_not_found_in": "I could not find anything for {text} in {category}.",
    "done_cancelled": "Okay, it stays open.",
    "done_not_understood": "I did not get that. {question}",
    "done_undone": "Okay, {text} is open again.",
    "done_nothing_to_undo": "There is nothing to undo right now.",
    "daily_due": "{when} {title}.",
    "daily_overdue": "Still overdue: {items}.",
    "daily_more": "Additional entries: {count}.",
    "daily_waste_today": "Today’s collection: {items}.",
    "daily_waste_tomorrow": "Tomorrow’s collection: {items}.",
    "daily_empty_today": "Nothing on today. Enjoy your day!",
    "daily_empty_tomorrow": "Nothing on tomorrow. Enjoy your day!",
    "done_okay": "Okay.",
    "skill_here_is": "Here is {category}.",
    "skill_here_are": "Here are your lists.",
    "skill_no_reminder": "There is no reminder to move.",
    "skill_snoozed": "Okay, again {when}.",
    "display_mark_done": "Mark as done",
    "display_no_open": "No open ideas.",
    "display_open": "open",
    "display_urgent": "urgent",
    "display_today": "Today",
    "display_tomorrow": "Tomorrow",
    "display_more": "+ {count} more",
    "display_subtasks": "{count} subtasks",
    "display_subtask": "1 subtask",
    "display_show_subtask": "Open or close the subtask",
    "display_show_subtasks": "Open or close {count} subtasks",
    "display_prio_urgent": "Urgent",
    "display_prio_high": "High",
    "display_prio_low": "Low",
    "display_show_map": "Mind map",
    "display_show_list": "List",
    "skill_here_is_map": "Here is the mind map {category}.",
    "skill_here_are_maps": "Here are your mind maps.",
    "skill_map_words": "mind map|mindmap|mind-map",
    "skill_device_ends": "on|off",
    "skill_device_starts": "turn|switch",
    "skill_device_keep": "not|no|won't|doesn't|didn't|fix|check|replace|buy",
    "skill_device_command": "That sounds like a device command, so I did not note it. Please say it without Brainstorm.",
    "skill_show_words": "show|display|open",
    "skill_list_words": "list|lists|entries|notes|tasks",
    # "What's on my list garden": a question about a list, no note
    "skill_read_question_starts": (
        "whats on|what is on|whats in|what is in|what do i have on|"
        "what do we have on"
    ),
    "skill_read_question_fillers": "my|our|the|list|category|still|on|in",
}


def format_due(due: datetime, today: date) -> str:
    """Return a local due time the way a person says it."""
    hour = due.hour % 12 or 12
    suffix = "am" if due.hour < 12 else "pm"
    clock = f"{hour} {suffix}" if due.minute == 0 else f"{hour}:{due.minute:02d} {suffix}"
    day = due.date()
    if day == today:
        return f"today at {clock}"
    if day == today + timedelta(days=1):
        return f"tomorrow at {clock}"
    if day == today + timedelta(days=2):
        return f"the day after tomorrow at {clock}"
    weekday = _WEEKDAYS[day.weekday()].capitalize()
    month = _MONTHS[day.month - 1].capitalize()
    return f"on {weekday}, {month} {day.day}, at {clock}"


def count_entries(count: int) -> str:
    """Return a number of entries the way a person says it."""
    if count == 1:
        return "one entry"
    words = {value: word for word, value in _NUMBER_WORDS.items() if value <= 10}
    return f"{words.get(count, str(count))} entries"


# Waste types in calendar entries and their sign, more specific words first
WASTE_ICONS: tuple[tuple[str, str], ...] = (
    ("yellow", "🟡"),
    ("recycl", "🟡"),
    ("packag", "🟡"),
    # Labels of Waste Collection Schedule 3.0
    ("carton", "🟡"),
    ("plastic", "🟡"),
    ("organic", "🟤"),
    ("bio", "🟤"),
    ("food", "🟤"),
    ("compost", "🟤"),
    ("paper", "🔵"),
    ("cardboard", "🔵"),
    ("glass", "🟢"),
    ("garden", "🌿"),
    ("green", "🌿"),
    ("tree", "🎄"),
    ("bulky", "🛋️"),
    ("hazardous", "☣️"),
    ("electronic", "🔌"),
    ("e-waste", "🔌"),
    ("textile", "👕"),
    ("clothes", "👕"),
    ("metal", "🔩"),
    ("residual", "⚫"),
    ("general", "⚫"),
    ("rubbish", "⚫"),
    ("refuse", "⚫"),
    ("trash", "⚫"),
)
WASTE_PREFIXES: tuple[str, ...] = ("pickup", "collection", "collect")


_SEASONS = {"spring": "spring", "summer": "summer", "autumn": "autumn", "fall": "autumn", "winter": "winter"}
# "from March", "not before spring", "starting next week"
_RE_SNOOZE = re.compile(
    r"[,;]?\s*\b(?:from|not\s+before|starting|after)\s+(?:the\s+|early\s+)?"
    r"(?:(?P<month>" + _MONTH + r")|(?P<season>" + "|".join(_SEASONS) + r")"
    r"|next\s+(?P<unit>week|month|year))(?!\w)\.?",
    re.IGNORECASE,
)


_RE_TEMPLATE = (
    re.compile(r"^(?:the |my |our )?template (?P<name>.+?)$"),
    re.compile(r"^(?:the |my |our )?(?P<name>.+?) from (?:the |my |our )?template$"),
    re.compile(r"^(?:create|start|set up|use) (?:the |my |our |a |an |new )?(?P<name>.+?)$"),
)


def template_names(text: str) -> list[str]:
    """Return the template names a sentence may ask for, the surest first."""
    spoken = " ".join(text.casefold().strip(" .!?").split())
    return [match["name"] for pattern in _RE_TEMPLATE if (match := pattern.match(spoken))]


_WEEKDAY_RULE = "|".join(_WEEKDAYS)
_REPEAT_PATTERNS = (
    RepeatPattern(
        re.compile(
            r"\b(?:every\s+(?:other|second|2|two)\s+weeks?|biweekly|fortnightly)\b",
            re.IGNORECASE,
        ),
        "biweekly",
    ),
    RepeatPattern(
        re.compile(
            r"\b(?:every\s+weekday|(?:on\s+)?weekdays|(?:monday|mondays)\s+"
            r"(?:to|through|till)\s+fridays?)\b",
            re.IGNORECASE,
        ),
        "weekdays",
    ),
    RepeatPattern(
        re.compile(
            rf"\b(?:every|each)\s+(?P<day>{_WEEKDAY_RULE})"
            r"(?:\s+(?P<part>morning|afternoon|evening|night))?\b",
            re.IGNORECASE,
        ),
        "weekly",
        "day",
    ),
    RepeatPattern(
        re.compile(rf"\b(?P<day>{_WEEKDAY_RULE})s\b", re.IGNORECASE), "weekly", "day"
    ),
    RepeatPattern(
        re.compile(
            r"\b(?:daily|(?:every|each)\s+day|(?:every|each)\s+"
            r"(?P<part>morning|afternoon|evening|night))\b",
            re.IGNORECASE,
        ),
        "daily",
    ),
    RepeatPattern(
        re.compile(r"\b(?:weekly|(?:every|each)\s+week)\b", re.IGNORECASE), "weekly"
    ),
    RepeatPattern(
        re.compile(r"\b(?:monthly|(?:every|each)\s+month)\b", re.IGNORECASE), "monthly"
    ),
    RepeatPattern(
        re.compile(
            r"\b(?:yearly|annually|(?:every|each)\s+year)\b", re.IGNORECASE
        ),
        "yearly",
    ),
)


def extract_repeat(
    text: str, now: datetime
) -> tuple[str | None, datetime | None, str]:
    """Find "every Monday gym": the rule, the first date and the rest."""
    return extract_repeat_by(text, now, _REPEAT_PATTERNS, _parse_due)


def extract_snooze(text: str, now: datetime) -> tuple[date | None, str]:
    """Find "from March" in a note: the day it comes back, and the rest of the note."""
    match = _RE_SNOOZE.search(text)
    if match is None:
        return None, text
    today = now.date()
    if month := match.group("month"):
        wanted = snooze_month(today, _MONTHS.index(month.lower()) + 1)
    elif season := match.group("season"):
        wanted = snooze_month(today, SEASON_MONTHS[_SEASONS[season.lower()]])
    else:
        wanted = snooze_next(today, match.group("unit").lower())
    rest = " ".join((text[: match.start()] + " " + text[match.end() :]).split())
    return (wanted, rest) if rest.strip(" ,.;") else (None, text)


PACK = LanguagePack(
    code="en",
    default_categories=ENGLISH_CATEGORIES,
    category_names={
        CATEGORY_HOME_GARDEN: "House & Garden",
        CATEGORY_SMARTHOME: "Smart Home",
        CATEGORY_PROJECTS: "Projects",
        CATEGORY_DAILY: "Daily Life",
        CATEGORY_BRAINSTORM: "Brainstorm",
    },
    category_aliases=CATEGORY_ALIASES,
    category_keywords=CATEGORY_KEYWORDS,
    extract_snooze=extract_snooze,
    extract_repeat=extract_repeat,
    template_names=template_names,
    and_word="and",
    category_stop_words=frozenset({"and", "the", "for", "of"}),
    alias_lead=(
        r"^(?:(?:for|in|on|at|to|under)\s+(?:the\s+|my\s+|our\s+)?)?"
    ),
    alias_tail=r"(:|\s+that\s+|\s+i\s+|\s+we\s+|\s*,\s*|\s+)(.+)$",
    topic_pattern=re.compile(
        r"^(?:in\s+|for\s+|on\s+|under\s+)?(?:project|topic|area)\s+"
        r"([a-zA-Z0-9\-_&]{2,30})(?::|\s+that\s+|\s+i\s+|\s+we\s+|\s*,\s*|\s+)(.+)$",
        re.IGNORECASE,
    ),
    priority_prefixes=(
        (
            re.compile(
                r"^(?:this\s+is\s+urgent|urgent|asap|immediately|right\s+away|emergency|"
                r"highest\s+priority|top\s+priority|priority\s+urgent)(?::|\s+|,)\s*(.+)$",
                re.IGNORECASE,
            ),
            PRIORITY_URGENT,
        ),
        (
            re.compile(
                r"^(?:this\s+is\s+important|important|high\s+priority|priority\s+high|"
                r"priority\s+1|priority\s+one)(?::|\s+|,)\s*(.+)$",
                re.IGNORECASE,
            ),
            PRIORITY_HIGH,
        ),
        (
            re.compile(
                r"^(?:low\s+priority|priority\s+low|priority\s+3|priority\s+three|"
                r"when\s+there'?s\s+time|someday|some\s+day|eventually|optional|no\s+rush)"
                r"(?::|\s+|,)\s*(.+)$",
                re.IGNORECASE,
            ),
            PRIORITY_LOW,
        ),
        (
            re.compile(
                r"^(?:normal\s+priority|medium\s+priority|priority\s+normal|priority\s+medium|"
                r"priority\s+2|priority\s+two)(?::|\s+|,)\s*(.+)$",
                re.IGNORECASE,
            ),
            PRIORITY_MEDIUM,
        ),
    ),
    clean_text=clean_text,
    format_typed=format_typed_text,
    extract_due=extract_spoken_due,
    parse_due=parse_due,
    strip_reminder_words=strip_reminder_words,
    extract_priority=extract_spoken_priority,
    starts_with_verb=starts_with_verb,
    build_glossary=build_glossary,
    validate_ai_rewrite=validate_ai_rewrite,
    messages=MESSAGES,
    format_due=format_due,
    count_entries=count_entries,
    reminder_words=ReminderWords(
        place_command=r"\b(?:please\s+)?remind\s+me\b",
        place_clause=(
            r"\b(?:when|once)\s+i(?:\s+am|['’]m|\s+arrive|\s+get)\s+"
            r"(?:at|in|to)(?:\s+the)?\s+(?P<name>[^,!?]+?)"
            r"(?=\s+(?:remind\s+me|to|about)\b|[,!?]|$)"
        ),
        me=("i",),
        others=("she", "he", "they"),
        when=r"(?:when|once|as\s+soon\s+as)",
        home=(
            r"(?:(?:get|gets|come|comes|arrive|arrives)\s+(?:back\s+)?home"
            r"|(?:am|is|are|'m)\s+(?:back\s+)?home)"
        ),
        place=(
            r"(?:(?:get|gets|arrive|arrives)\s+(?:to|at|in)(?:\s+the)?"
            r"|(?:am|is|are)\s+(?:at|in)(?:\s+the)?|reach|reaches)"
        ),
        place_lead=r"(?:at|in)(?:\s+the)?",
        place_end=r"",
    ),
    skill_model=INTERACTION_MODEL,
    voice_prefixes=VOICE_PREFIXES,
    voice_suffixes=VOICE_SUFFIXES,
    shopping_list="shopping list",
    grocery_words=(
        "buy", "shopping", "groceries", "milk", "bread", "eggs", "supermarket",
    ),
    common_words=frozenset({
        "about", "again", "also", "always", "could", "does", "from", "have",
        "into", "just", "maybe", "more", "must", "need", "needs", "please",
        "should", "some", "something", "that", "their", "them", "then", "there",
        "these", "they", "this", "today", "tomorrow", "very", "what", "when",
        "will", "with", "would", "your",
    }),
    item_separators=("and",),
    item_pairs=(
        "salt and pepper",
        "pepper and salt",
        "oil and vinegar",
        "fish and chips",
        "mac and cheese",
        "macaroni and cheese",
        "bread and butter",
        "peanut butter and jelly",
        "sweet and sour",
        "fruit and vegetables",
        "fruit and veg",
    ),
    garden_words=("garden", "house"),
    garden_match="garden",
    ai_cleanup_prompt=ai_cleanup_prompt,
    waste_icons=WASTE_ICONS,
    waste_prefixes=WASTE_PREFIXES,
)

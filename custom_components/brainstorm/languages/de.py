"""German rules and words of Brainstorm Hub."""
from __future__ import annotations

import calendar
import re
from collections.abc import Callable
from datetime import date, datetime, time, timedelta

from ..const import (
    DEFAULT_CATEGORIES,
    PRIORITY_HIGH,
    PRIORITY_LOW,
    PRIORITY_MEDIUM,
    PRIORITY_URGENT,
)
from .common import (
    CATEGORY_BRAINSTORM,
    CATEGORY_DAILY,
    CATEGORY_HOME_GARDEN,
    CATEGORY_PROJECTS,
    CATEGORY_SMARTHOME,
    SEASON_MONTHS,
    InvalidDue,
    LanguagePack,
    ReminderWords,
    RepeatPattern,
    add_elapsed,
    apply_glossary,
    calendar_date,
    capitalize_first,
    extract_repeat_by,
    default_due,
    holiday_date,
    merge_glossary,
    move_to_next_day_of_month,
    next_day_of_month,
    snooze_day,
    snooze_month,
    snooze_next,
    validate_rewrite,
    weekend_day,
)
from .german_nouns import AMBIGUOUS_PLURALS, GERMAN_NOUNS

# Mapping of common German Partizip II forms to clean Infinitives
PARTIZIP_TO_INFINITIVE: dict[str, str] = {
    "abgeholt": "abholen",
    "geholt": "holen",
    "gebracht": "bringen",
    "mitgebracht": "mitbringen",
    "mitgenommen": "mitnehmen",
    "gekauft": "kaufen",
    "eingekauft": "einkaufen",
    "bestellt": "bestellen",
    "repariert": "reparieren",
    "gemäht": "mähen",
    "geschnitten": "schneiden",
    "gegossen": "gießen",
    "gewässert": "wässern",
    "geputzt": "putzen",
    "gewaschen": "waschen",
    "gesaugt": "saugen",
    "aufgeräumt": "aufräumen",
    "erledigt": "erledigen",
    "gemacht": "machen",
    "vorbereitet": "vorbereiten",
    "bezahlt": "bezahlen",
    "überwiesen": "überweisen",
    "angerufen": "anrufen",
    "zurückgerufen": "zurückrufen",
    "geprüft": "prüfen",
    "überprüft": "überprüfen",
    "kontrolliert": "kontrollieren",
    "installiert": "installieren",
    "montiert": "montieren",
    "gekocht": "kochen",
    "gebacken": "backen",
    "ausgetauscht": "austauschen",
    "getauscht": "tauschen",
    "erneuert": "erneuern",
    "abgegeben": "abgeben",
    "verschickt": "verschicken",
    "abgeschickt": "abschicken",
    "ausgedruckt": "ausdrucken",
    "unterschrieben": "unterschreiben",
    "vereinbart": "vereinbaren",
    "abgesagt": "absagen",
    "zugesagt": "zusagen",
    "gesucht": "suchen",
    "gefunden": "finden",
    "geschrieben": "schreiben",
    "gelesen": "lesen",
    "gelöscht": "löschen",
    "gepackt": "packen",
    "eingepackt": "einpacken",
    "ausgepackt": "auspacken",
    "organisiert": "organisieren",
    "geplant": "planen",
    "gebucht": "buchen",
    "storniert": "stornieren",
    "gefahren": "fahren",
    "gelaufen": "laufen",
    "gegangen": "gehen",
    "gefeiert": "feiern",
    "geschlossen": "schließen",
    "gehangen": "hängen",
    "gestrichen": "streichen",
    "geworfen": "werfen",
    "getragen": "tragen",
    "gezogen": "ziehen",
    "genommen": "nehmen",
    "gegeben": "geben",
    "gesehen": "sehen",
    "gesprochen": "sprechen",
    "geladen": "laden",
    "gelegen": "liegen",
    "geholfen": "helfen",
    "gestanden": "stehen",
    "geschoben": "schieben",
    "gegraben": "graben",
    "gesungen": "singen",
    "gestochen": "stechen",
    "gemessen": "messen",
    "gegessen": "essen",
    "getrunken": "trinken",
    "gebunden": "binden",
    "gerissen": "reißen",
    "beschnitten": "beschneiden",
    "beschrieben": "beschreiben",
    "besprochen": "besprechen",
    "bestiegen": "besteigen",
    "bezogen": "beziehen",
    "verschoben": "verschieben",
    "verbunden": "verbinden",
    "vergraben": "vergraben",
    "übertragen": "übertragen",
}

# Frequent speech-to-text and typing misspellings in German
SPELL_CORRECTIONS: dict[str, str] = {
    "terasse": "Terrasse",
    "seperat": "separat",
    "standart": "Standard",
    "packet": "Paket",
    "farad": "Fahrrad",
    "fahrrad": "Fahrrad",
    "mashine": "Maschine",
    "reparatur": "Reparatur",
    "repartur": "Reparatur",
    "garantie": "Garantie",
    "quittung": "Quittung",
    "rhytmus": "Rhythmus",
    "vorraus": "Voraus",
    "wiederspiegeln": "widerspiegeln",
    "adresse": "Adresse",
    "interessant": "interessant",
    "maschine": "Maschine",
    "kompost": "Kompost",
    "flughafen": "Flughafen",
    "kinder": "Kinder",
    "rasenmäher": "Rasenmäher",
    "glühbirne": "Glühbirne",
    "staubsauger": "Staubsauger",
    "ladekabel": "Ladekabel",
}

# Common German nouns to ensure proper capitalization
KNOWN_NOUNS: set[str] = {
    "kinder", "kind", "wort", "satz", "flughafen", "bahnhof", "schule", "kita",
    "kindergarten",
    "arzt", "zahnarzt", "termin", "krankenhaus", "apotheke", "tierarzt",
    "garten", "rasen", "rasenmäher", "hecke", "heckenschere", "blume", "blumen",
    "baum", "bäume", "rose", "rosen", "pflanze", "beet", "hochbeet",
    "unkraut", "laub", "kompost", "dünger", "gewächshaus", "pool",
    "terrasse", "balkon", "keller", "dachboden", "garage", "haus", "wohnung",
    "küche", "bad", "badezimmer", "wohnzimmer", "schlafzimmer", "flur", "fenster", "tür",
    "auto", "reifen", "tüv", "ölwechsel", "inspektion", "werkstatt", "fahrrad",
    "rechnung", "versicherung", "steuer", "miete", "überweisung", "bank",
    "oma", "opa", "mama", "papa", "eltern", "nachbar", "hund", "katze",
    "milch", "brot", "brötchen", "eier", "butter", "käse", "fleisch", "wurst",
    "obst", "gemüse", "einkauf", "einkaufsliste", "supermarkt",
    "wäsche", "müll", "biotonne", "restmüll", "altpapier", "gelber sack", "müllabfuhr",
    "paket", "brief", "post", "medikamente", "rezept",
    "geschenk", "geburtstag", "urlaub", "koffer", "flug", "hotel", "ticket",
    "licht", "lampe", "schalter", "sensor", "kamera", "router", "wlan",
    "heizung", "thermostat", "batterie", "akku", "kabel", "ladekabel", "fernseher",
    "mittagessen", "abendessen", "frühstück", "kuchen", "torte",
}

# Prefixes that denote conversational voice introductions
CONVERSATIONAL_PREFIXES: list[str] = [
    r"^(?:in|im|für|auf|zu)\s+(?:dem\s+)?brainstorm(?:\s+hub)?\s*(?::|,|\s+dass(?:\s+(?:ich|wir)\b)?|\s+bitte|\s+)\s*",
    r"^(?:äh+m?|öh+m?|hm+|mhm|also|ja|naja|na\s+ja|okay|ok|so|gut|und|ach\s+ja|übrigens)\b[,.]?\s+",
    r"^(?:ich\s+(?:glaube|denke)|mir\s+(?:ist\s+)?(?:gerade\s+)?eingefallen|mir\s+fällt\s+(?:gerade\s+)?ein|(?:ich\s+)?wollte\s+(?:noch\s+)?sagen)(?:\s*,)?\s+",
    r"^(?:(?:kannst|könntest)\s+du\s+(?:dir\s+)?(?:bitte\s+)?(?:notieren|aufschreiben|merken|eintragen)|notiere\s*(?:bitte)?|schreib\s*(?:bitte)?(?:\s*auf)?|merke?\s*(?:dir)?|trage\s+ein)\s*(?::|,|\s+dass(?:\s+(?:ich|wir)\b)?|\s+)\s*",
    r"^(?:bitte\s+notieren|bitte\s+aufschreiben|bitte\s+merken)\s*(?::|,|\s+dass(?:\s+(?:ich|wir)\b)?|\s+)\s*",
    r"^(?:neue\s+)?(?:idee|notiz)\s*(?::|,)?\s+(?!(?:von|vom|für|zu|zur|zum|an|am|über|mit|aus|im|in)\b)",
    # A leftover 'bitte' when the voice command already took 'notiere'
    r"^bitte\b[,.]?\s+",
    r"^(?:dass\s+ich\s+(?:noch\s+)?|dass\s+wir\s+(?:noch\s+)?|dass\s+)",
    # 'dass' misheard as 'das' in front of an article: 'das das auto …'
    r"^das\s+(?=(?:das|der|die|den|dem)\s)",
    r"^(?:noch\s+)",
]

# Openers after which an infinitive with 'zu' is the actual task
REMINDER_OPENER = re.compile(
    r"^(?:bitte\s+)?(?:vergiss\s+nicht|nicht\s+vergessen|denke?\s+(?:dran|daran)|"
    r"erinnere\s+mich(?:\s+daran)?)(?:\s*,)?\s+",
    re.IGNORECASE,
)

# Prepositions that strongly suggest the following word is a noun
PREPOSITION_TRIGGERS: set[str] = {
    "vom", "von", "im", "in", "am", "an", "zum", "zu", "zur", "beim", "bei",
    "auf", "unter", "über", "nach", "mit", "für", "ohne", "durch", "aus",
}

# Suffixes that identify German nouns
NOUN_SUFFIXES: tuple[str, ...] = (
    "ung", "heit", "keit", "schaft", "ion", "ment", "tät", "tum",
    "nis", "zeug", "gerät", "plan", "tag", "kabel", "pumpe", "liste",
)

ARTICLES_AND_PRONOUNS: set[str] = {
    "der", "die", "das", "dem", "den", "des",
    "ein", "eine", "einem", "einer", "einen", "eines",
    "sich", "mich", "uns", "dich", "ihm", "ihr", "ihnen",
    "mein", "meine", "dein", "deine", "sein", "seine", "unser", "unsere",
    "mir", "dir", "euch", "ihn", "sie", "alle", "allem", "allen", "alles",
    "dies", "diese", "diesem", "diesen", "dieser", "dieses",
    "jede", "jedem", "jeden", "jeder", "jedes",
}

# Time words that stay lowercase after a preposition ('für morgen')
TIME_ADVERBS: set[str] = {
    "heute", "morgen", "übermorgen", "gestern", "vorgestern",
    "jetzt", "später", "bald", "nachher", "vorher", "immer",
}

# Prepositions with a built-in article, always followed by a noun ('am Morgen')
CONTRACTED_PREPOSITIONS: set[str] = {"am", "im", "vom", "zum", "zur", "beim"}


# Prefixes of separable verbs ('raus-ge-stellt' -> 'rausstellen'), longest first
SEPARABLE_PREFIXES: tuple[str, ...] = (
    "zurück", "weiter", "heraus", "herein", "hinaus", "hinein", "runter", "rüber",
    "durch", "fest", "raus", "rein", "weg", "vor", "nach", "mit", "auf", "aus",
    "ein", "her", "hin", "los", "ab", "an", "um", "zu",
)

# Prefixes of verbs whose participle has no 'ge' ('bezahlt' -> 'bezahlen')
INSEPARABLE_PREFIXES: tuple[str, ...] = (
    "be", "ent", "er", "ver", "zer", "über", "unter", "miss", "wider", "hinter",
)

SUBJECT_PRONOUNS: set[str] = {
    "ich", "du", "er", "sie", "es", "wir", "ihr", "man", "das", "dies", "der", "die",
}

# Word endings that make a compound noun, long enough not to hit other words
_COMPOUND_PARTS: tuple[str, ...] = tuple(
    sorted(
        (
            word
            for word in GERMAN_NOUNS
            if len(word) >= 5 and not word.endswith(("en", "e"))
        ),
        key=len,
        reverse=True,
    )
) + ("haus", "liste", "lampe", "tonne", "karte", "kiste", "tasche", "farbe", "zeit", "wand", "raum")

# Words of a task that may only be reduced when they are the main verb
_MODAL_NEED = (
    r"(?:muss|musst|müssen|müsste|müssten|soll|sollen|sollte|sollten)"
)
_MODAL_FINAL = (
    r"(?:muss|müssen|müsste|müssten|soll|sollen|sollte|sollten|kann|können|"
    r"könnte|könnten)"
)
_WORD = r"[a-zA-ZäöüÄÖÜß-]+"
_STATE_WORD = r"(?:kaputt|defekt|leer|alle|undicht|verstopft|locker|lose|nass)"

# A negation, a fact about the past or a real question must keep its meaning
_RE_KEEP_SENTENCE = re.compile(
    r"\b(?:nicht|nie|niemals|nichts|kein|keine|keinen|keinem|keiner|keines|darf|"
    r"dürfen|wurde|wurden|worden|war|waren|hat|haben|hatte|hatten)\b",
    re.IGNORECASE,
)
_RE_QUESTION_START = re.compile(
    r"^(?:ob|wenn|falls|weil|warum|wieso|weshalb|wie|wann|wo|wer|was|welche[rs]?|"
    r"obwohl)\b",
    re.IGNORECASE,
)
_RE_SUBJECT_MODAL_START = re.compile(
    r"^(?:ich|wir|man)\s+(?:noch\s+)?(?:muss|müssen|müsste|müssten|soll|sollen|sollte|"
    r"sollten|will|wollen|wollte|wollten|möchte|möchten|brauche|brauchen|"
    r"würde\s+gerne?|würden\s+gerne?)\s+(?:noch\s+)?",
    re.IGNORECASE,
)
_RE_INVERTED_MODAL = re.compile(
    rf"^(.+?)\s+{_MODAL_NEED}\s+(?:wir|ich|man)\s+(.+)$", re.IGNORECASE
)
_RE_PASSIVE_MODAL = re.compile(
    rf"^(.+?)\s+{_MODAL_NEED}\s+(.*?)\b({_WORD})\s+werden$", re.IGNORECASE
)
_RE_FINAL_PASSIVE = re.compile(
    rf"^(.*?\b)?({_WORD})\s+werden(?:\s+{_MODAL_FINAL})?$",
    re.IGNORECASE,
)
_RE_FINAL_MODAL = re.compile(rf"^(.*?\b)?({_WORD})\s+{_MODAL_FINAL}$", re.IGNORECASE)
# A clause left over from 'notiere, dass wir …': the subject goes, the verb
# that stood last stays as the task ('wir die garage streichen wollen')
_RE_SUBORDINATE_MODAL = re.compile(
    rf"^(?:ich|wir|man)\s+(.*?{_WORD})\s+(?:{_MODAL_FINAL}|will|wollen|wollte|"
    r"wollten|möchte|möchten)$",
    re.IGNORECASE,
)
_RE_DEFINITE = re.compile(r"^(?:der|die|das|den|dem|des)\b", re.IGNORECASE)
# '… dass wir ein regelwerk brauchen' keeps what is needed, as 'wir brauchen
# milch' does
_RE_SUBORDINATE_NEED = re.compile(
    r"^(?:(?:ich|wir|man)\s+)?(.+?)\s+(?:brauche|brauchen|benötige|benötigen)$",
    re.IGNORECASE,
)
_RE_LEADING_MODAL = re.compile(rf"^{_MODAL_FINAL}\b", re.IGNORECASE)
_RE_ACTIVE_MODAL = re.compile(rf"^(.+?)\s+({_MODAL_NEED})\s+(.+)$", re.IGNORECASE)
_RE_CLAUSE_WORD = re.compile(
    r"\b(?:werden|wird|sein|ist|sind|und|oder|aber|dass|weil|wenn)\b", re.IGNORECASE
)
_RE_STATE = re.compile(
    rf"^(?P<subject>.+?)\s+(?:ist|sind)\s+(?:(?:gerade|jetzt|schon|wieder|leider)\s+)*"
    rf"(?P<state>{_STATE_WORD})$",
    re.IGNORECASE,
)
_RE_FINAL_STATE = re.compile(
    rf"^(?P<subject>.+?)\s+(?P<state>{_STATE_WORD})\s+(?:ist|sind)$", re.IGNORECASE
)
_RE_ZU_COMPOUND = re.compile(
    r"\b(zurück|weiter|raus|rein|weg|vor|nach|mit|auf|aus|ein|ab|an|um)zu"
    r"([a-zäöüß]+en)$",
    re.IGNORECASE,
)
_RE_ZU_INFINITIVE = re.compile(rf"\bzu\s+({_WORD}e?n)$", re.IGNORECASE)
_RE_NOT_FORGET_SUFFIX = re.compile(r"\s*,?\s+nicht\s+vergessen[.!]?$", re.IGNORECASE)
_RE_NOCH_MAL = re.compile(r"\bnoch\s+mal\b", re.IGNORECASE)
_RE_FILLERS = re.compile(
    r"\b(?:mal\s+wieder|auf\s+jeden\s+fall|auf\s+alle\s+fälle|mal|halt|eben|"
    r"eigentlich|irgendwie|bitte|ja|doch|wohl|noch(?!\s+(?:einmal|ein|eine|einen|mehr)\b))\b",
    re.IGNORECASE,
)
# '„ja, mehr details“' must not leave '„ , mehr details“': a comma right after
# an opening mark at the start of a word, not after a closing one (v1.30.7)
_RE_COMMA_AFTER_OPENING = re.compile(r"(^|\s)([„‚(\[\"'])\s*,\s*")
# A sentence with one of these words is still a sentence, not a short task
_RE_SENTENCE_WORD = re.compile(
    rf"\b(?:ich|du|er|es|wir|ihr|man|dass|ob|wenn|weil|ist|sind|wird|werden|braucht|"
    rf"brauchen|brauche|will|wollen|möchte|möchten|kann|können|{_MODAL_NEED}|"
    r"nicht|nie|kein|keine|keinen|wurde|wurden|war|waren|hat|haben)\b",
    re.IGNORECASE,
)


# Spellings a sentence from speech recognition never has by itself
BUILTIN_GLOSSARY: dict[str, str] = {
    "alexa": "Alexa",
    "e-mail": "E-Mail",
    "echo show": "Echo Show",
    "email": "E-Mail",
    "grafana": "Grafana",
    "hdmi": "HDMI",
    "home assistant": "Home Assistant",
    "homeassistant": "Home Assistant",
    "ipad": "iPad",
    "iphone": "iPhone",
    "ki": "KI",
    "led": "LED",
    "nas": "NAS",
    "pdf": "PDF",
    "siri": "Siri",
    "tv": "TV",
    "usb": "USB",
    "wlan": "WLAN",
}


# Adjectives that end like a compound of "Tisch" or "Fisch"; a list instead of
# an ending rule, since 'Glastisch' or 'Haifisch' end the same way
ADJECTIVES_LIKE_COMPOUNDS: frozenset[str] = frozenset(
    ["analytisch", "aromatisch", "authentisch", "automatisch", "bürokratisch", "chaotisch", "demokratisch", "diplomatisch", "didaktisch", "dramatisch", "drastisch", "egoistisch", "elastisch", "energetisch", "enthusiastisch", "exotisch", "fantastisch", "genetisch", "gigantisch", "hektisch", "hypothetisch", "identisch", "idiotisch", "journalistisch", "klimatisch", "kosmetisch", "kritisch", "logistisch", "magnetisch", "mathematisch", "optimistisch", "optisch", "pazifisch", "pessimistisch", "plastisch", "politisch", "pragmatisch", "praktisch", "problematisch", "realistisch", "romantisch", "sarkastisch", "schematisch", "semantisch", "skeptisch", "spezifisch", "statistisch", "stilistisch", "synthetisch", "systematisch", "taktisch", "thematisch", "theoretisch", "touristisch", "ästhetisch"]
)


def _is_noun(word: str) -> bool:
    """Return whether a lowercase word is a known noun or a compound ending in one."""
    if word in KNOWN_NOUNS or word in GERMAN_NOUNS:
        return True
    if word in ADJECTIVES_LIKE_COMPOUNDS:
        return False
    if len(word) > 4 and word.endswith(NOUN_SUFFIXES):
        return True
    if (
        word.endswith("n")
        and word not in AMBIGUOUS_PLURALS
        and word[:-1].endswith("e")
        and word[:-1] in GERMAN_NOUNS
    ):
        return True
    if word.endswith("s") and word[:-1] in GERMAN_NOUNS:
        return True
    # 'sportverein' ends in 'verein'; an '-en' ending could also be a verb ('greifen')
    return not word.endswith("en") and any(
        word.endswith(word_part)
        for word_part in _COMPOUND_PARTS
        if len(word) >= len(word_part) + 3
    )


_UMLAUTS = str.maketrans("äöü", "aou")


def _is_dative_plural_noun(word: str, *, more_follows: bool) -> bool:
    """Return whether a word is the dative plural of a known noun (v1.30.7).

    'fenstern', 'kindern', 'möbeln' add an 'n' to a plural in -er or -el.
    'wörtern', 'sätzen', 'freunden' or 'tagen' come from the singular, often
    with an umlaut; as 'spielen' or 'arbeiten' are formed alike, such a word
    only counts with more text after it, where the verb of the task stands.
    """
    if not word.endswith("n") or len(word) < 5:
        return False
    stem = word[:-1]
    if stem.endswith(("er", "el")) and _is_noun(stem):
        return True
    if not more_follows:
        return False
    for ending in ("ern", "en"):
        stem = word.removesuffix(ending)
        if stem != word and len(stem) >= 3 and (
            _is_noun(stem) or _is_noun(stem.translate(_UMLAUTS))
        ):
            return True
    return False


def _is_sure_adjective(word: str) -> bool:
    """Return whether a word is an inflected adjective, 'alten' or 'günstigen'."""
    for ending in ("en", "em", "er", "es", "e"):
        stem = word.removesuffix(ending)
        if stem != word and (
            stem in _COMMON_ADJECTIVES or stem.endswith(_ADJECTIVE_SUFFIXES)
        ):
            return True
    return False


# Words that follow an adjective used as a noun ('für die kleinen etwas kaufen')
_NOT_NOUNS_AFTER_ADJECTIVE = frozenset(
    ["etwas", "was", "nichts", "viel", "mal", "noch", "auch", "nur", "schon",
     "zusammen", "schnell", "gleich", "bald", "später", "wieder", "dann",
     "heute", "morgen", "jetzt", "sofort", "und", "oder", "aber", "sowie",
     "bitte", "doch", "sehr", "gern", "gerne", "kurz", "eben"]
)


def _is_adjective_before_noun(word: str, words: list[str], idx: int) -> bool:
    """Return whether words[idx] is an adjective that a noun follows (v1.30.19).

    'über den langsamen fallback nachdenken': the word after 'langsamen' is a
    known noun, or a word that is no verb, adverb or adjective with more text
    behind it; 'mit dem großen roten auto' looks past the second adjective.
    'für die kleinen', 'die neuen, …' and nouns ending like an adjective
    ('teller') stay nouns.
    """
    if (
        idx + 1 >= len(words)
        or words[idx].endswith((",", ";", ":", ".", "!", "?"))
        or not _is_sure_adjective(word)
        or _is_noun(word)
    ):
        return False
    next_word = words[idx + 1].lower().strip(_PUNCTUATION)
    if _is_noun(next_word):
        return True
    if _is_sure_adjective(next_word):
        return _is_adjective_before_noun(next_word, words, idx + 1)
    return (
        idx + 2 < len(words)
        and len(next_word) > 2
        and next_word not in ARTICLES_AND_PRONOUNS
        and next_word not in _NOT_NOUNS_AFTER_ADJECTIVE
        and not next_word.endswith(("en", "ern", "eln"))
    )


def _is_noun_after_preposition(
    preposition: str,
    word: str,
    next_word: str | None = None,
    *,
    more_follows: bool = False,
) -> bool:
    """Return whether a word following a preposition should be capitalized."""
    if word in ARTICLES_AND_PRONOUNS or len(word) <= 2:
        return False
    # An adjective in front of its noun ('mit neuen batterien'); a sure adjective
    # also before a dative plural the word list lacks ('an alten fenstern')
    if (
        next_word
        and word.endswith(("e", "en", "em", "er", "es"))
        and not _is_noun(word)
        and (
            _is_noun(next_word)
            or (
                _is_sure_adjective(word)
                and _is_dative_plural_noun(next_word, more_follows=more_follows)
            )
        )
    ):
        return False
    if word in TIME_ADVERBS:
        return preposition in CONTRACTED_PREPOSITIONS
    # 'zu' + infinitive ('zu reparieren')
    return not (preposition == "zu" and word.endswith("en"))


def _participle_stem_to_infinitive(stem: str) -> str:
    """Build an infinitive from a participle stem ('liefer' -> 'liefern')."""
    if stem.endswith(("iel", "eer", "eel")):
        return stem + "en"
    return stem + ("n" if stem.endswith(("e", "er", "el")) else "en")


def participle_to_infinitive(word: str) -> str | None:
    """Return the infinitive of a German participle, None if it cannot be derived."""
    lowered = word.lower()
    if lowered in PARTIZIP_TO_INFINITIVE:
        return PARTIZIP_TO_INFINITIVE[lowered]
    if lowered.endswith("iert"):
        return lowered[:-1] + "en"
    if lowered.startswith("ge") and lowered.endswith("t") and len(lowered) > 4:
        return _participle_stem_to_infinitive(lowered[2:-1])
    for prefix in SEPARABLE_PREFIXES:
        if lowered.startswith(prefix) and len(lowered) > len(prefix) + 2:
            rest = lowered[len(prefix) :]
            if rest.startswith("ge") and (core := participle_to_infinitive(rest)):
                return prefix + core
    if lowered.startswith(INSEPARABLE_PREFIXES) and lowered.endswith("t"):
        return _participle_stem_to_infinitive(lowered[:-1])
    return None


def _rewrite_as_task(text: str, after_reminder_opener: bool) -> str:
    """Reduce a whole sentence to its task, or leave it exactly as it was."""
    if (
        _RE_KEEP_SENTENCE.search(text)
        or _RE_QUESTION_START.match(text)
        or _RE_LEADING_MODAL.match(text)
        or "?" in text
    ):
        return text
    s = text.rstrip(" .!")

    if (
        (match := _RE_SUBORDINATE_NEED.match(s))
        and not _RE_CLAUSE_WORD.search(match.group(1))
        # 'die kinder neue schuhe brauchen' names who needs them, keep it
        and (s.split()[0].lower() in {"ich", "wir", "man"} or not _RE_DEFINITE.match(s))
    ):
        return match.group(1)
    if (match := _RE_SUBORDINATE_MODAL.match(s)) and not _RE_CLAUSE_WORD.search(
        re.sub(r"\s+werden$", "", match.group(1), flags=re.IGNORECASE)
    ):
        s = match.group(1)
        if inner := _RE_FINAL_PASSIVE.match(s):
            before, participle = inner.group(1, 2)
            infinitive = participle_to_infinitive(participle)
            return f"{before or ''}{infinitive}" if infinitive else text
        return s

    if match := _RE_SUBJECT_MODAL_START.match(s):
        s = s[match.end() :]
    elif match := _RE_INVERTED_MODAL.match(s):
        s = f"{match.group(1)} {match.group(2)}"

    if match := _RE_PASSIVE_MODAL.match(s):
        subject, rest, participle = match.group(1, 2, 3)
        infinitive = participle_to_infinitive(participle)
        if infinitive is None or _RE_CLAUSE_WORD.search(rest):
            return text
        return " ".join(part for part in (subject, rest.strip(), infinitive) if part)

    if match := _RE_FINAL_PASSIVE.match(s):
        before, participle = match.group(1, 2)
        infinitive = participle_to_infinitive(participle)
        if infinitive is None:
            return text
        return f"{before or ''}{infinitive}"

    if match := _RE_FINAL_MODAL.match(s):
        before, last_word = match.group(1, 2)
        return f"{before or ''}{participle_to_infinitive(last_word) or last_word}"

    if (match := _RE_ACTIVE_MODAL.match(s)) and not _RE_CLAUSE_WORD.search(match.group(3)):
        if match.group(1).lower() in SUBJECT_PRONOUNS:
            return text
        return f"{match.group(1)} {match.group(3)}"

    if match := _RE_STATE.match(s) or _RE_FINAL_STATE.match(s):
        return f"{match.group('subject')} {match.group('state')}"

    if after_reminder_opener:
        s = _RE_ZU_COMPOUND.sub(r"\1\2", s)
        s = _RE_ZU_INFINITIVE.sub(r"\1", s)
    return s


def _drop_fillers(text: str) -> str:
    """Remove words that carry no information in a short task."""
    s = _RE_NOCH_MAL.sub("nochmal", text)
    s = _RE_FILLERS.sub(" ", s)
    s = _RE_COMMA_AFTER_OPENING.sub(r"\1\2", s)
    return re.sub(r"\s+", " ", s).strip(" ,")


def _drop_articles(text: str) -> str:
    """Drop articles, keeping those of prepositional phrases and genitives.

    'heute die kinder' -> 'heute kinder', but 'in die werkstatt' and 'tür der
    garage' are preserved.
    """
    raw_words = text.split()
    filtered_words: list[str] = []
    articles = {"der", "die", "das", "den", "dem", "des"}
    for idx, w in enumerate(raw_words):
        w_lower = w.lower().strip("\"'([<.,!?:;)]>")
        if w_lower in articles:
            if idx == 0:
                continue
            prev_word = raw_words[idx - 1].lower().strip("\"'([<.,!?:;)]>")
            if prev_word in PREPOSITION_TRIGGERS or w_lower in ("der", "des"):
                filtered_words.append(w)
        else:
            filtered_words.append(w)
    return " ".join(filtered_words).strip()


_INDEFINITE_ARTICLES = {"ein", "eine", "einen", "einem", "einer", "eines"}
_NOT_NOUNS_AFTER_ARTICLE = {"paar", "bisschen", "wenig", "mal", "bis", "und", "oder"}

# Words in front of a plural noun ('meine decken', 'zwei rollen')
_PLURAL_DETERMINERS = {
    "die", "meine", "deine", "seine", "ihre", "unsere", "eure", "alle", "diese",
    "welche", "viele", "einige", "mehrere", "paar", "zwei", "drei", "vier", "fünf",
    "sechs", "sieben", "acht", "neun", "zehn", "zwölf",
}
# Words ending like an adjective that do not mark a noun ('bitte tanken')
_NOT_ADJECTIVES = {
    "bitte", "gerne", "ohne", "eher", "sie", "wie", "oder", "aber", "wieder",
    "immer", "später", "vorher", "nachher", "sehr", "mehr", "weiter", "lieber",
    "über", "unter", "hinter", "jeder", "jede", "jedes", "ganze",
}

# Stems of adjectives that stand in front of a plural ('neue decken')
_COMMON_ADJECTIVES = frozenset(
    ["alt", "neu", "groß", "gross", "klein", "warm", "kalt", "dick", "dünn", "weich", "hart", "schön", "gut", "schlecht", "rot", "blau", "grün", "gelb", "weiß", "weiss", "schwarz", "grau", "braun", "bunt", "hell", "dunkel", "frisch", "sauber", "lang", "kurz", "breit", "schmal", "billig", "teur", "günstig", "leer", "voll", "weit", "nah", "hoch", "tief", "leicht", "schwer", "stark", "schwach", "ganz", "halb", "ander", "weiter", "extra", "letzt", "nächst", "erst", "zweit", "dritt", "eigen", "best", "fest", "dicht", "glatt", "rund", "eckig", "flach"]
)
_ADJECTIVE_SUFFIXES = ("ig", "isch", "lich", "bar", "sam", "haft", "los", "ell", "iv")


def _is_ambiguous_plural_noun(word: str, previous: str) -> bool:
    """Return whether a word like 'decken' is the noun, judged by the word before.

    'neue decken kaufen' and 'zwei decken' name blankets, 'tisch decken' sets
    the table.
    """
    if word not in AMBIGUOUS_PLURALS:
        return False
    previous = previous.strip("\"'([<>)].,!?:;").lower()
    if previous in _PLURAL_DETERMINERS or previous.isdigit():
        return True
    if previous in _NOT_ADJECTIVES or previous in ARTICLES_AND_PRONOUNS:
        return False
    # Only a word that is sure to be an adjective ('neue', 'warme', 'günstige');
    # an unknown noun like 'firmware' ends in '-e' as well
    for ending in ("e", "er", "es", "en"):
        stem = previous.removesuffix(ending)
        if stem != previous and (
            stem in _COMMON_ADJECTIVES or stem.endswith(_ADJECTIVE_SUFFIXES)
        ):
            return True
    return False


_OPENING_PUNCTUATION = "\"'([<„“‚"
_CLOSING_PUNCTUATION = "\"')]>.,!?:;“”‘"
_PUNCTUATION = _OPENING_PUNCTUATION + _CLOSING_PUNCTUATION


def _format_words(text: str) -> str:
    """Correct spelling and apply German capitalization, word by word."""
    words = text.split()
    formatted_words: list[str] = []

    for idx, w in enumerate(words):
        prefix_punct = w[:len(w) - len(w.lstrip(_OPENING_PUNCTUATION))]
        suffix_punct = w[len(w.rstrip(_CLOSING_PUNCTUATION)):]
        clean_w = w[len(prefix_punct):len(w) - len(suffix_punct)] if suffix_punct else w[len(prefix_punct):]
        lower_w = clean_w.lower()

        # Spell correction check
        if lower_w in SPELL_CORRECTIONS:
            clean_w = SPELL_CORRECTIONS[lower_w]
            lower_w = clean_w.lower()

        # Capitalization rules
        if idx == 0 or _is_noun(lower_w) or _is_ambiguous_plural_noun(lower_w, words[idx - 1]):
            word_cap = capitalize_first(clean_w)
        elif (
            idx > 1
            and words[idx - 2].lower().strip(_PUNCTUATION) in PREPOSITION_TRIGGERS
            and _is_sure_adjective(words[idx - 1].lower().strip(_PUNCTUATION))
            and _is_dative_plural_noun(lower_w, more_follows=idx + 1 < len(words))
        ):
            # 'an alten fenstern': the noun after preposition and adjective
            word_cap = capitalize_first(clean_w)
        elif (
            words[idx - 1].lower() in PREPOSITION_TRIGGERS
            and _is_noun_after_preposition(
                words[idx - 1].lower(),
                lower_w,
                (
                    words[idx + 1].lower().strip(_PUNCTUATION)
                    if idx + 1 < len(words)
                    else None
                ),
                more_follows=idx + 2 < len(words),
            )
        ):
            word_cap = capitalize_first(clean_w)
        elif (
            words[idx - 1].lower() in _INDEFINITE_ARTICLES
            and lower_w not in _NOT_NOUNS_AFTER_ARTICLE
            and not lower_w.endswith(("e", "en", "er", "es", "em"))
            and len(lower_w) > 2
        ):
            # 'ein regelwerk': an indefinite article without an adjective
            # stands in front of a noun
            word_cap = capitalize_first(clean_w)
        elif (
            idx > 1
            and words[idx - 2].lower() in PREPOSITION_TRIGGERS
            and words[idx - 1].lower() in ARTICLES_AND_PRONOUNS
            and len(lower_w) > 2
        ):
            # 'über den langsamen fallback': an adjective before its noun
            # stays small (v1.30.19); alone it is used as a noun ('die kleinen')
            word_cap = (
                clean_w
                if _is_adjective_before_noun(lower_w, words, idx)
                else capitalize_first(clean_w)
            )
        elif (
            idx > 2
            and words[idx - 3].lower() in PREPOSITION_TRIGGERS
            and words[idx - 2].lower() in ARTICLES_AND_PRONOUNS
            and _is_adjective_before_noun(
                words[idx - 1].lower().strip(_PUNCTUATION), words, idx - 1
            )
            and not _is_adjective_before_noun(lower_w, words, idx)
        ):
            # ... and the noun after it is capitalized
            word_cap = capitalize_first(clean_w)
        else:
            word_cap = clean_w

        formatted_words.append(f"{prefix_punct}{word_cap}{suffix_punct}")

    return " ".join(formatted_words)


def format_typed_text(raw_text: str) -> str:
    """Correct typos of a typed text and otherwise keep what the person wrote."""
    words = raw_text.strip().split()
    corrected: list[str] = []
    for word in words:
        core = word.strip("\"'([<>)]>.,!?:;")
        replacement = SPELL_CORRECTIONS.get(core.lower())
        corrected.append(word.replace(core, replacement) if core and replacement else word)
    if corrected:
        corrected[0] = capitalize_first(corrected[0])
    return " ".join(corrected)


def build_glossary(custom_terms: str | None, names: list[str]) -> dict[str, str]:
    """Build the spellings to enforce from names and the person's own list."""
    return merge_glossary(BUILTIN_GLOSSARY, custom_terms, names, _RE_SENTENCE_WORD)


# Letters spoken one by one ('w. l. e. d.'), which Alexa writes apart
_RE_SPELLED_LETTERS = re.compile(
    r"(?<![\w.])(?:[a-zäöü]\.?[ \t]+)+[a-zäöü]\.?(?!\w)", re.IGNORECASE
)
# Abbreviations that are written with dots and stay as they are
_DOTTED_ABBREVIATIONS = frozenset(
    {"zb", "dh", "ua", "uu", "oä", "ia", "iw", "sg", "evtl", "ca", "bzw"}
)


def _join_spelled_letters(text: str) -> str:
    """Write letters spoken one by one as one word: 'w. l. e. d.' -> 'WLED'."""

    def join(match: re.Match[str]) -> str:
        letters = re.sub(r"[^\w]", "", match.group(0))
        if letters.lower() in _DOTTED_ABBREVIATIONS:
            return match.group(0)
        return letters.upper()

    return _RE_SPELLED_LETTERS.sub(join, text)


def clean_and_format_idea_text(
    raw_text: str, glossary: dict[str, str] | None = None
) -> str:
    """Reduce a spoken German sentence to a short task note.

    Transforms 'im brainstorm dass heute die kinder vom flughafen abgeholt werden
    müssen' into 'Heute Kinder vom Flughafen abholen'. A sentence that cannot be
    reduced completely keeps its articles and only gets its spelling corrected.
    """
    if not raw_text or not raw_text.strip():
        return ""

    s = _join_spelled_letters(raw_text.strip())

    # 1. Strip conversational prefixes repeatedly
    after_reminder_opener = False
    changed = True
    while changed:
        changed = False
        if match := REMINDER_OPENER.match(s):
            s = s[match.end() :].strip()
            after_reminder_opener = True
            changed = True
        for pat in CONVERSATIONAL_PREFIXES:
            new_s = re.sub(pat, "", s, flags=re.IGNORECASE).strip()
            if new_s != s:
                s = new_s
                changed = True
    s = _RE_NOT_FORGET_SUFFIX.sub("", s).strip()

    # 2. Reduce the sentence to a task, all or nothing
    s = _rewrite_as_task(s, after_reminder_opener)

    # 3. Only a real short task loses its fillers and articles
    if not (
        _RE_SENTENCE_WORD.search(s) or _RE_QUESTION_START.match(s) or "?" in s
    ):
        s = _drop_articles(_drop_fillers(s))

    # 4. Spelling and capitalization
    result = _format_words(s)
    result = apply_glossary(result, BUILTIN_GLOSSARY if glossary is None else glossary)
    # Strip any trailing punctuation that might look like conversational fragment
    if not result.endswith("?"):
        result = re.sub(r"[\.,;:!\?]+$", "", result).strip()
    return result


_NUMBER_WORDS: dict[str, int] = {
    "null": 0,
    "ein": 1,
    "eins": 1,
    "eine": 1,
    "einem": 1,
    "einer": 1,
    "zwei": 2,
    "drei": 3,
    "vier": 4,
    "fünf": 5,
    "sechs": 6,
    "sieben": 7,
    "acht": 8,
    "neun": 9,
    "zehn": 10,
    "elf": 11,
    "zwölf": 12,
    "dreizehn": 13,
    "vierzehn": 14,
    "fünfzehn": 15,
    "sechzehn": 16,
    "siebzehn": 17,
    "achtzehn": 18,
    "neunzehn": 19,
}
# Minutes up to 59: 'zwölf Uhr fünfundfünfzig' (v1.30.9)
for _tens, _value in (("zwanzig", 20), ("dreißig", 30), ("vierzig", 40), ("fünfzig", 50)):
    _NUMBER_WORDS[_tens] = _value
    for _unit, _add in (
        ("ein", 1), ("zwei", 2), ("drei", 3), ("vier", 4), ("fünf", 5),
        ("sechs", 6), ("sieben", 7), ("acht", 8), ("neun", 9),
    ):
        _NUMBER_WORDS[f"{_unit}und{_tens}"] = _value + _add
_NUMBER = r"\d{1,2}|" + "|".join(
    sorted(_NUMBER_WORDS, key=len, reverse=True)
)


def _build_ordinals() -> dict[str, int]:
    """Spell the days of a month as ordinal numbers: erste, zweiten, einunddreißigster."""
    stems = {
        1: ["erst"], 2: ["zweit"], 3: ["dritt"], 4: ["viert"], 5: ["fünft"],
        6: ["sechst"], 7: ["siebt", "siebent"], 8: ["acht"], 9: ["neunt"],
        10: ["zehnt"], 11: ["elft"], 12: ["zwölft"], 13: ["dreizehnt"],
        14: ["vierzehnt"], 15: ["fünfzehnt"], 16: ["sechzehnt"], 17: ["siebzehnt"],
        18: ["achtzehnt"], 19: ["neunzehnt"], 20: ["zwanzigst"], 30: ["dreißigst"],
    }
    units = {1: "ein", 2: "zwei", 3: "drei", 4: "vier", 5: "fünf", 6: "sechs",
             7: "sieben", 8: "acht", 9: "neun"}
    for unit, word in units.items():
        stems[20 + unit] = [f"{word}undzwanzigst"]
    stems[31] = ["einunddreißigst"]
    return {
        stem + ending: number
        for number, words in stems.items()
        for stem in words
        for ending in ("e", "en", "er", "em", "es")
    }


_ORDINALS = _build_ordinals()
_ORDINAL = "|".join(sorted(_ORDINALS, key=len, reverse=True))
_ORDINAL_MONTH = "|".join(
    sorted((word for word, number in _ORDINALS.items() if number <= 12), key=len, reverse=True)
)
_WEEKDAYS = (
    "montag",
    "dienstag",
    "mittwoch",
    "donnerstag",
    "freitag",
    "samstag",
    "sonntag",
)
_MONTHS = (
    "januar",
    "februar",
    "märz",
    "april",
    "mai",
    "juni",
    "juli",
    "august",
    "september",
    "oktober",
    "november",
    "dezember",
)
_DAY_PARTS: dict[str, tuple[int, bool]] = {
    "früh": (8, False),
    "morgens": (8, False),
    "vormittag": (10, False),
    "vormittags": (10, False),
    "mittag": (12, False),
    "mittags": (12, False),
    "nachmittag": (15, True),
    "nachmittags": (15, True),
    "abend": (19, True),
    "abends": (19, True),
    "nacht": (22, True),
    "nachts": (22, True),
}
_DEFAULT_DUE_TIME = time(9, 0)
_DAY_PART = "|".join(sorted(_DAY_PARTS, key=len, reverse=True))

_RE_RELATIVE = re.compile(
    rf"\bin\s+({_NUMBER}|ner|einem)\s+"
    r"(minuten?|stunden?|tag(?:en)?|wochen?|monat(?:en)?|jahr(?:en)?)\b",
    re.IGNORECASE,
)
_RE_DAY = re.compile(r"\b(übermorgen|morgen|heute|diese(?=\s+nacht\b))\b", re.IGNORECASE)
# 'übernächste Woche' is the Monday a week after 'nächste Woche' (v1.30.30)
_RE_NEXT_WEEK = re.compile(r"\b(?:(über)?nächste|kommende)\s+woche\b", re.IGNORECASE)
# 'in einer halben Stunde', 'in anderthalb Stunden', 'in einer Viertelstunde' (v1.30.29)
_RE_PART_HOUR = re.compile(
    r"\bin\s+(?:(?:einer|ner)\s+(halben\s+stunde|viertel\s?stunde|dreiviertel\s?stunde)"
    r"|(anderthalb|eineinhalb)\s+stunden)\b",
    re.IGNORECASE,
)
# 'heute in einer Woche' counts from that day (v1.30.30)
_RE_DAY_BEFORE_RELATIVE = re.compile(
    rf"\b(heute|morgen|übermorgen)(?=\s+in\s+(?:{_NUMBER}|ner)\s+(?:tag|woche))",
    re.IGNORECASE,
)
# 'heute in 2 Stunden': the 'heute' says nothing more and leaves the text (v1.30.33)
_RE_TODAY_BEFORE_HOURS = re.compile(
    rf"\bheute(?=\s+in\s+(?:{_NUMBER}|ner|anderthalb|eineinhalb)\s)", re.IGNORECASE
)
# 'Montagabend', 'Freitagnachmittag', 'Sonntagmorgen' in one word (v1.30.30)
_WEEKDAY_PARTS = "morgen|früh|vormittag|mittag|nachmittag|abend|nacht"
# 'in 2 Wochen am Freitag', 'nächste Woche Montagabend': a weekday in that week
# 'in 2 Wochen den übernächsten Freitag' takes its words along too (v1.30.33)
_RE_PLAIN_WEEKDAY = re.compile(
    r"\b(?:am\s+|(?:den\s+)?(?:über)?nächsten\s+|den\s+)?("
    + "|".join(_WEEKDAYS)
    + rf")({_WEEKDAY_PARTS})?\b",
    re.IGNORECASE,
)
# 'übernächsten Freitag' is a week later than 'nächsten Freitag' (v1.30.29)
_RE_WEEKDAY = re.compile(
    r"\b(?:am\s+|nächsten\s+|kommenden\s+|(?:an\s+)?(diese[mn])\s+|(übernächsten)\s+)?("
    + "|".join(_WEEKDAYS)
    + rf")({_WEEKDAY_PARTS})?\b",
    re.IGNORECASE,
)
# 'am Wochenende' is the coming Saturday; 'übers Wochenende' describes the task
# 'Ende des Monats', 'Mitte nächster Woche', 'nächsten Monat', 'nächstes Jahr'
_RE_FUZZY_DATE = re.compile(
    r"\b(?:(?P<part>anfang|mitte|ende)\s+(?:"
    r"(?P<month_det>des\s+(?:nächsten|kommenden)|des|dieses|nächsten|kommenden)\s+monats"
    r"|(?P<week_det>der|dieser|nächster|kommender)\s+woche"
    r"|(?P<year_det>des\s+(?:nächsten|kommenden)|des|dieses|nächsten|kommenden)\s+jahres"
    r"|(?P<part_month>" + "|".join(_MONTHS) + r"))"
    r"|(?P<next_month>(?:(?:über)?nächsten|kommenden)\s+monat)"
    r"|(?P<next_year>(?:(?:über)?nächstes|kommendes)\s+jahr))\b",
    re.IGNORECASE,
)
_RE_WEEKEND = re.compile(
    r"\b(?:am\s+(?:(nächsten|kommenden)\s+)?|an\s+diesem\s+|(nächstes|kommendes|dieses)\s+)"
    r"wochenende\b",
    re.IGNORECASE,
)
# A year follows the date directly ('24.12.26') or as four digits after a
# space; '1.12. 10 Uhr' and '1.12. 15:30' carry a time, not the year 2010
_RE_DATE = re.compile(
    r"\b(?:am\s+)?(\d{1,2})\.\s?(\d{1,2})\."
    r"(?:(\d{4}|\d{2})(?![\d:]|\s*uhr)|\s(\d{4})(?![\d:]))?",
    re.IGNORECASE,
)
_RE_MONTH_DATE = re.compile(
    rf"\b(?:am\s+|den\s+|der\s+)?(\d{{1,2}}(?=\.?\s)|{_ORDINAL})\.?\s+(" + "|".join(_MONTHS) + r")\b"
    r"(?:\s+(\d{4})\b)?",
    re.IGNORECASE,
)
# 'am zweiten zwölften': both day and month spoken as ordinal numbers
_RE_ORDINAL_DATE = re.compile(
    rf"\b(?:am\s+|den\s+|der\s+)?({_ORDINAL})\s+({_ORDINAL_MONTH})\b(?!\s+(?:{_ORDINAL}))",
    re.IGNORECASE,
)
# Named holidays count as a date only after 'an', 'am' or 'bis': 'Geschenke zu
# Weihnachten kaufen' or 'Silvester Raketen kaufen' keep the word (v1.30.2)
_HOLIDAYS: tuple[tuple[str, str], ...] = (
    *(
        (rf"(?:{word}|{number}\.)\s+advent(?:ssonntag)?", f"advent_{number}")
        for number, word in ((1, "ersten"), (2, "zweiten"), (3, "dritten"), (4, "vierten"))
    ),
    (r"nikolaus(?:tag)?", "nikolaus"),
    (r"heilig(?:en)?\s*abend", "christmas_eve"),
    (r"(?:zweiten|2\.)\s+weihnachts(?:feier)?tag", "christmas_2"),
    (r"(?:(?:ersten|1\.)\s+)?weihnachts(?:feier)?tag|weihnachten", "christmas"),
    (r"s[iy]lvester", "new_years_eve"),
    (r"neujahr(?:stag)?", "new_year"),
    (r"valentinstag", "valentine"),
    (r"halloween", "halloween"),
    (r"karfreitag", "good_friday"),
    (r"ostersonntag|ostern", "easter"),
    (r"ostermontag", "easter_monday"),
    (r"pfingstsonntag|pfingsten", "pentecost"),
    (r"pfingstmontag", "pentecost_monday"),
)
_HOLIDAY_NAMES = "(" + "|".join(pattern for pattern, _key in _HOLIDAYS) + ")"
_RE_HOLIDAY = re.compile(
    r"\b(?:(?:bis\s+)?spätestens\s+)?(?:"
    # 'erinnere mich an Halloween', 'an Weihnachten denken' and 'Brief an Nikolaus'
    # name what to think of, 'am Nikolaus' is the day
    r"(?<!mich\s)(?<!dich\s)(?<!uns\s)(?<!euch\s)(?<!denk\s)(?<!denke\s)(?<!dran\s)"
    rf"an(?!\s+nikolaus\b)\s+{_HOLIDAY_NAMES}\b(?!\s+(?:zu\s+)?denken\b)"
    rf"|(?:am|bis(?:\s+spätestens)?(?:\s+(?:zum|an))?)\s+{_HOLIDAY_NAMES}\b)",
    re.IGNORECASE,
)


# 'am 24.' or 'am vierundzwanzigsten um 14 Uhr': a day of the month without the
# month. It only counts before a time, 'an', a part of the day said as an adverb,
# a punctuation mark or the end: 'am dritten Fenster', 'zum 2. Mal' and 'am ersten
# Abend' are no dates (v1.30.4)
_RE_DAY_OF_MONTH = re.compile(
    r"\b(?:(?:bis\s+)?spätestens\s+|bis\s+)?(?:am|zum)\s+"
    rf"(?:(3[01]|[12]\d|0?[1-9])\.(?!\s?\d)|({_ORDINAL}))"
    r"(?=\s+(?:um|gegen|ab|an|früh|morgens|vormittags|mittags|nachmittags|abends"
    r"|nachts|kurz\s+(?:vor|nach))\b|\s*[,.!?]|\s*$)",
    re.IGNORECASE,
)


def _holiday_key(name: str) -> str:
    """Return the holiday key of a spoken holiday name."""
    return next(key for pattern, key in _HOLIDAYS if re.fullmatch(pattern, name, re.IGNORECASE))


_AROUND = r"(?:so\s+)?gegen\s+"
_CLOCK_PREFIX = rf"(?:um\s+|{_AROUND})"
_RE_HALF = re.compile(rf"\b{_CLOCK_PREFIX}?halb\s+({_NUMBER})\b", re.IGNORECASE)
_RE_QUARTER = re.compile(
    rf"\b{_CLOCK_PREFIX}?viertel\s+(vor|nach)\s+({_NUMBER})\b", re.IGNORECASE
)
# 'fünf vor eins', 'zehn nach drei', 'fünf nach halb vier' (v1.30.9)
_MINUTE = "|".join(word for word, value in _NUMBER_WORDS.items() if 1 <= value <= 29)
_HOUR = "|".join(word for word, value in _NUMBER_WORDS.items() if 1 <= value <= 12)
_RE_MINUTES = re.compile(
    rf"\b(?:um\s+)?([12]?\d|{_MINUTE})\s+(?:minuten\s+)?(vor|nach)\s+(halb\s+)?"
    rf"(1[0-2]|[1-9]|{_HOUR})\b(?!\s*uhr)",
    re.IGNORECASE,
)
_RE_CLOCK = re.compile(
    rf"\b{_CLOCK_PREFIX}({_NUMBER})(?:[:.](\d{{2}}))?(?:\s*uhr)?(?:\s+({_NUMBER}))?(?=\s|$|[,.])"
    rf"|\b({_NUMBER})(?:[:.](\d{{2}}))?\s*uhr(?:\s+({_NUMBER}))?(?=\s|$|[,.])",
    re.IGNORECASE,
)
_RE_DAY_PART = re.compile(rf"\b(?:am\s+|in\s+der\s+)?({_DAY_PART})\b", re.IGNORECASE)
_RE_LEADING_WORDS = re.compile(r"^(?:an|am|um|dass|daran|zu|bitte|mich|ans?)\b\s*", re.IGNORECASE)
_RE_TRAILING_WORDS = re.compile(r"\s*\b(?:an|erinnern|bitte)$", re.IGNORECASE)


def _number(value: str) -> int:
    """Convert a spoken or written number."""
    lowered = value.lower()
    if lowered in ("ner", "einem"):
        return 1
    return int(lowered) if lowered.isdigit() else _NUMBER_WORDS[lowered]


def _day_number(value: str) -> int:
    """Turn '2', '2.' or 'zweiten' into the day of the month."""
    lowered = value.lower().rstrip(".")
    return int(lowered) if lowered.isdigit() else _ORDINALS[lowered]


# 'zwölf Uhr fünf und fünfzig': Alexa writes the minutes apart (v1.30.19)
_RE_SPLIT_MINUTES = re.compile(
    r"\b(uhr\s+|(?:um|gegen)\s+(?:\d{1,2}|ein|eins|zwei|drei|vier|fünf|sechs|"
    r"sieben|acht|neun|zehn|elf|zwölf)\s+)"
    r"(ein|zwei|drei|vier|fünf|sechs|sieben|acht|neun)\s+und\s+"
    r"(zwanzig|dreißig|vierzig|fünfzig)\b",
    re.IGNORECASE,
)


# 'Morgen gegen drei Mannschaften spielen' still gives only the date.
_ROUGH_HOUR = rf"(?:(?:halb|viertel\s+(?:vor|nach))\s+)?({_NUMBER})\b"
_RE_ROUGH_CLOCK = re.compile(rf"\b{_AROUND}{_ROUGH_HOUR}", re.IGNORECASE)
_RE_BEFORE_ROUGH = re.compile(
    rf"(?:^|[,.]|\b(?:mich|uns|so|heute|morgen|übermorgen|wochenende|{_DAY_PART}|"
    rf"{'|'.join(_WEEKDAYS)}))\s*$",
    re.IGNORECASE,
)
_RE_AFTER_ROUGH = re.compile(
    rf"(?:[:.]\d{{2}}(?!\d)|\s*[,.!?](?!\d)|\s*$|\s+(?:uhr|an|dass|heute|morgen|{_DAY_PART})\b)",
    re.IGNORECASE,
)
# After a bare hour, these words can start a task without looking like a quantity.
_RE_ROUGH_TASK = re.compile(
    r"\s+(?:den|die|das|der|dem|mama|papa|oma|opa|müll|mittagessen|abendessen|frühstück)\b",
    re.IGNORECASE,
)
_RE_NOT_BEFORE_TIME = re.compile(r"\bnicht\s*$", re.IGNORECASE)
_RE_TIME_CORRECTION = re.compile(
    rf"\bnicht\s+{_AROUND}{_ROUGH_HOUR}(?:[:.]\d{{2}})?(?:\s*uhr\b)?\s*,?\s+sondern\s+",
    re.IGNORECASE,
)
_RE_SHORTLY = re.compile(
    rf"\b(?:um\s+)?kurz\s+(?P<direction>vor|nach)\s+(?P<half>halb\s+)?(?P<hour>{_NUMBER})\b"
    rf"(?:[:.](?P<minute>\d{{2}})(?:\s*uhr\b)?|(?P<clock>\s*uhr\b)"
    rf"(?:\s+(?P<spoken_minute>{_NUMBER})\b)?)?"
    r"(?![:.]\d)",
    re.IGNORECASE,
)
# 'kurz vor 2 Wochen Urlaub' counts something, it names no time
_RE_COUNTED = re.compile(
    r"\s*(?:minuten?|stunden?|tag(?:en?)?|wochen?|monat(?:en?)?|jahr(?:en?)?|"
    r"(?:kilo)?metern?|mal)\b",
    re.IGNORECASE,
)
_RE_RECURRING_TIME = re.compile(
    rf"\b(?:täglich|wöchentlich|monatlich|jährlich|werktags|wochentags|"
    rf"(?:{'|'.join(_WEEKDAYS)})s|(?:jede[nmrs]?|alle)\s+"
    rf"(?:(?:{_NUMBER})\s+)?(?:tage?|wochen?|monate?|jahre?|wochenende|"
    rf"morgen|vormittag|mittag|nachmittag|abend|nacht|"
    rf"(?:{'|'.join(_WEEKDAYS)})(?:{_WEEKDAY_PARTS})?))\b",
    re.IGNORECASE,
)


def _is_around_time(match: re.Match[str]) -> bool:
    text = match.string
    before = text[: match.start()]
    end = match.end()
    return (
        _number(match.group(1)) <= 24
        and not _RE_NOT_BEFORE_TIME.search(before)
        and bool(
            _RE_AFTER_ROUGH.match(text, end)
            or (_RE_BEFORE_ROUGH.search(before) and _RE_ROUGH_TASK.match(text, end))
        )
    )


def _is_shortly_time(match: re.Match[str]) -> bool:
    hour = match.group("hour").lower()
    return (
        hour not in {"ein", "eine", "einem", "einer"}
        and _number(hour) <= 24
        and not _RE_NOT_BEFORE_TIME.search(match.string[: match.start()])
        and not _RE_COUNTED.match(match.string, match.end())
    )


def _has_rough_time(text: str) -> bool:
    return any(_is_around_time(match) for match in _RE_ROUGH_CLOCK.finditer(text)) or any(
        _is_shortly_time(match) for match in _RE_SHORTLY.finditer(text)
    )


def parse_due(text: str, now: datetime) -> tuple[datetime | None, str]:
    """Find a spoken German date and time, returning it and the remaining text.

    Without a date, a time in the past means tomorrow. Without a time, a day
    means 09:00, or the next full hour when that is today and 09:00 has
    passed. The result carries the time zone of now.
    """
    try:
        return _parse_due(text, now, None)
    except InvalidDue:
        return None, text.strip()


def _parse_due(
    text: str, now: datetime, repeat_part: str | None
) -> tuple[datetime | None, str]:
    """Parse a single or recurring due date, distinguishing invalid input."""
    spoken = text
    if _RE_RECURRING_TIME.search(text):
        # 'jeden Montag Sport' is no date: a one-time reminder would be wrong
        # and would eat words of the sentence
        return None, text.strip()
    text = _RE_SPLIT_MINUTES.sub(r"\1\2und\3", text)
    correction = _RE_TIME_CORRECTION.search(text)
    spans: list[tuple[int, int]] = []

    def take(pattern: re.Pattern[str]) -> re.Match[str] | None:
        """Search outside of what was already found and remember the match."""
        for match in pattern.finditer(text):
            start, end = match.span()
            if any(s < end and start < e for s, e in spans):
                continue
            if correction and correction.start() <= start < correction.end():
                continue
            if pattern is _RE_SHORTLY and not _is_shortly_time(match):
                continue
            if (around := _RE_ROUGH_CLOCK.match(text, start)) and not _is_around_time(around):
                continue
            spans.append((start, end))
            return match
        return None

    due: datetime | None = None
    if match := take(_RE_PART_HOUR):
        part_hour = (match.group(1) or match.group(2)).lower()
        minutes = (
            30 if part_hour.startswith("halb")
            else 45 if part_hour.startswith("dreiviertel")
            else 15 if part_hour.startswith("viertel")
            else 90
        )
        due = add_elapsed(now, timedelta(minutes=minutes))
        take(_RE_TODAY_BEFORE_HOURS)
    elif match := take(_RE_RELATIVE):
        amount = _number(match.group(1))
        unit = match.group(2).lower()
        if unit.startswith("minute"):
            due = add_elapsed(now, timedelta(minutes=amount))
            take(_RE_TODAY_BEFORE_HOURS)
        elif unit.startswith("stunde"):
            due = add_elapsed(now, timedelta(hours=amount))
            take(_RE_TODAY_BEFORE_HOURS)
        elif unit.startswith(("monat", "jahr")):
            # 'in einem Monat', 'in 2 Jahren': the same day, the last of a shorter month
            months = amount * (12 if unit.startswith("jahr") else 1)
            index = now.year * 12 + now.month - 1 + months
            day = _clamp_day(index // 12, index % 12 + 1, now.day)
            due = _combine(now, day, take)
        else:
            days = amount * 7 if unit.startswith("woche") else amount
            start = now.date()
            if before := take(_RE_DAY_BEFORE_RELATIVE):
                # 'morgen in einer Woche' is a day after 'in einer Woche'
                start += timedelta(
                    days={"heute": 0, "morgen": 1, "übermorgen": 2}[before.group(1).lower()]
                )
            day = start + timedelta(days=days)
            part_name = None
            if not unit.startswith("woche"):
                # 'in 2 Tagen am Freitag' (v1.30.33): only the weekday of that very
                # day leaves the text, any other weekday is part of the note
                if weekday := take(
                    re.compile(
                        rf"\b(?:am\s+|den\s+)?({_WEEKDAYS[day.weekday()]})"
                        rf"({_WEEKDAY_PARTS})?\b",
                        re.IGNORECASE,
                    )
                ):
                    part_name = weekday.group(2)
            elif weekday := take(_RE_PLAIN_WEEKDAY):
                # 'in 2 Wochen am Freitag': the Friday nearest to that day
                ahead = (_WEEKDAYS.index(weekday.group(1).lower()) - day.weekday()) % 7
                day += timedelta(days=ahead - 7 if ahead > 3 else ahead)
                part_name = weekday.group(2)
            due = _combine(now, day, take, part_name=part_name)
    else:
        day = None
        month_day = 0
        weekend = False
        tonight = this_day = tomorrow_night = False
        part_name: str | None = None
        if match := take(_RE_DATE):
            day = calendar_date(
                now, int(match.group(1)), int(match.group(2)), match.group(3) or match.group(4)
            )
        elif match := take(_RE_MONTH_DATE):
            month = _MONTHS.index(match.group(2).lower()) + 1
            day = calendar_date(now, _day_number(match.group(1)), month, match.group(3))
        elif match := take(_RE_ORDINAL_DATE):
            month = _ORDINALS[match.group(2).lower()]
            day = calendar_date(now, _ORDINALS[match.group(1).lower()], month, None)
        elif match := take(_RE_HOLIDAY):
            # after the dates: 'am ersten ersten an Neujahr' keeps 'Neujahr' as text
            day = holiday_date(_holiday_key(match.group(1) or match.group(2)), now.date())
        elif match := take(_RE_DAY):
            offset = {"heute": 0, "diese": 0, "morgen": 1, "übermorgen": 2}[
                match.group(1).lower()
            ]
            day = now.date() + timedelta(days=offset)
            tonight = offset == 0
            tomorrow_night = offset == 1
        elif match := take(_RE_NEXT_WEEK):
            day = now.date() + timedelta(days=(14 if match.group(1) else 7) - now.weekday())
            if weekday := take(_RE_PLAIN_WEEKDAY):
                # 'übernächste Woche Freitag' is the Friday of that week
                day += timedelta(days=_WEEKDAYS.index(weekday.group(1).lower()))
                part_name = weekday.group(2)
        elif match := take(_RE_WEEKDAY):
            ahead = (_WEEKDAYS.index(match.group(3).lower()) - now.weekday()) % 7
            part_name = match.group(4)
            # 'diesen Freitag' said on a Friday is today, 'Freitag' alone next week
            this_day = bool(match.group(1)) and ahead == 0
            day = now.date() + timedelta(
                days=ahead if this_day else (ahead or 7) + (7 if match.group(2) else 0)
            )
        elif match := take(_RE_WEEKEND):
            word = (match.group(1) or match.group(2) or "").lower()
            following = word in ("nächsten", "kommenden", "nächstes", "kommendes")
            day = weekend_day(now.date(), following)
            weekend = True
        elif match := take(_RE_FUZZY_DATE):
            day = _fuzzy_date(match, now.date())
        elif match := take(_RE_DAY_OF_MONTH):
            # last: 'morgen' or 'am Montag' said in the same sentence wins
            month_day = _day_number(match.group(1) or match.group(2))
            day = next_day_of_month(now.date(), month_day)
        due = _combine(
            now,
            day,
            take,
            tonight=tonight,
            tomorrow_night=tomorrow_night,
            part_name=part_name or repeat_part,
        )
        if this_day and due is not None and due <= now:
            # 'diesen Freitag um 8' at 10:00 on that Friday: the next one
            due += timedelta(days=7)
        if weekend and due is not None and due <= now:
            # 'am Wochenende um 15 Uhr' on Sunday evening: that weekend is over
            due += timedelta(days=1 if now.weekday() == 5 else 6)
        if month_day and due is not None and due < now:
            # 'am 29. um 5:30' at 6:00 on the 29th: the next month with a 29th
            due = move_to_next_day_of_month(due, month_day)

    if due is None:
        return None, spoken.strip()

    if correction and any(start == correction.end() for start, _end in spans):
        spans.append(correction.span())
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


def _fuzzy_date(match: re.Match[str], today: date) -> date:
    """Return the day a rough date like 'Ende des Monats' means."""
    part = (match.group("part") or "").lower()
    if match.group("part_month"):
        # 'Mitte Januar', 'Ende Februar': the coming one, this year or the next
        month = _MONTHS.index(match.group("part_month").lower()) + 1
        last = calendar.monthrange(today.year, month)[1]
        day = date(today.year, month, {"anfang": 1, "mitte": 15, "ende": last}[part])
        if day < today:
            last = calendar.monthrange(today.year + 1, month)[1]
            day = date(today.year + 1, month, {"anfang": 1, "mitte": 15, "ende": last}[part])
        return day
    if match.group("week_det"):
        later = match.group("week_det").lower() in ("nächster", "kommender")
        monday = today - timedelta(days=today.weekday()) + timedelta(days=7 * later)
        day = monday + timedelta(days={"anfang": 0, "mitte": 2, "ende": 4}[part])
        return day + timedelta(days=7) if day < today else day
    if match.group("year_det") or match.group("next_year"):
        word = (match.group("year_det") or match.group("next_year")).lower()
        later = 2 if word.startswith("über") else int(
            bool(match.group("next_year")) or "nächst" in word or "kommend" in word
        )
        year = today.year + later
        if not part:
            return _clamp_day(year, today.month, today.day)
        day = {
            "anfang": date(year, 1, 1),
            "mitte": date(year, 7, 1),
            "ende": date(year, 12, 31),
        }[part]
        if day < today and not later:
            # 'Anfang des Jahres' said in December means the next year
            day = day.replace(year=year + 1)
        return day
    word = (match.group("next_month") or match.group("month_det") or "").lower()
    later = 2 if word.startswith("über") else int("nächst" in word or "kommend" in word)
    year, month = today.year, today.month + later
    if month > 12:
        year, month = year + 1, month - 12
    if not part:
        return _clamp_day(year, month, today.day)
    last = calendar.monthrange(year, month)[1]
    day = date(year, month, {"anfang": 1, "mitte": 15, "ende": last}[part])
    if day < today and not later:
        # 'Anfang des Monats' said late in the month means the next one
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
        last = calendar.monthrange(year, month)[1]
        day = date(year, month, {"anfang": 1, "mitte": 15, "ende": last}[part])
    return day


def _clamp_day(year: int, month: int, day: int) -> date:
    """Return the day, or the last of the month when the month is shorter."""
    return date(year, month, min(day, calendar.monthrange(year, month)[1]))


def _combine(
    now: datetime,
    day: date | None,
    take: Callable[[re.Pattern[str]], re.Match[str] | None],
    *,
    tonight: bool = False,
    tomorrow_night: bool = False,
    part_name: str | None = None,
) -> datetime | None:
    """Add the spoken time of day to a date, which may not be known yet."""
    hour: int | None = None
    minute = 0
    offset = timedelta()
    # 'um 03:00' or 'um 4:45' is a deliberate time, 'um 3' or 'halb drei' is not
    written_24h = False
    if match := take(_RE_SHORTLY):
        hour_text = match.group("hour")
        hour = _number(hour_text)
        written_24h = hour_text.startswith("0") or hour == 0 or bool(match.group("minute"))
        minute_text = match.group("minute") or match.group("spoken_minute")
        if match.group("half"):
            hour, minute = (hour - 1) % 24, 30
        elif minute_text:
            minute = _number(minute_text)
        offset = timedelta(minutes=-5 if match.group("direction").lower() == "vor" else 5)
    elif match := take(_RE_MINUTES):
        minutes, before, half, base = (
            _number(match.group(1)), match.group(2).lower() == "vor",
            bool(match.group(3)), _number(match.group(4)),
        )
        start = (base - 1) * 60 + 30 if half else base * 60
        total = (start - minutes if before else start + minutes) % (24 * 60)
        hour, minute = divmod(total, 60)
    elif match := take(_RE_HALF):
        hour = (_number(match.group(1)) - 1) % 24
        minute = 30
    elif match := take(_RE_QUARTER):
        base = _number(match.group(2))
        hour, minute = ((base - 1) % 24, 45) if match.group(1).lower() == "vor" else (base, 15)
    elif match := take(_RE_CLOCK):
        hour_text = match.group(1) or match.group(4)
        hour = _number(hour_text)
        written_24h = (
            hour_text.startswith("0") or hour == 0 or bool(match.group(2) or match.group(5))
        )
        minute_text = match.group(2) or match.group(5) or match.group(3) or match.group(6)
        if minute_text:
            minute = _number(minute_text)
    if hour == 24 and minute:
        raise InvalidDue
    if hour is not None and (hour > 24 or minute > 59):
        return None

    # 'Montagabend' brings its part of the day along, 'Montagmorgen' means 'früh'
    name = None
    if part_name:
        name = "früh" if part_name.lower() == "morgen" else part_name.lower()
    elif part := take(_RE_DAY_PART):
        name = part.group(1).lower()
    if name:
        default_hour, afternoon = _DAY_PARTS[name]
        if hour is None:
            hour = default_hour
        elif name.startswith("nacht"):
            # '3 Uhr nachts' stays at night, '11 Uhr nachts' is 23:00
            # and '12 Uhr nachts' midnight
            if 6 <= hour < 12:
                hour += 12
            elif hour == 12:
                hour = 0
        elif name.startswith("mittag"):
            # 'halb eins mittags' is 12:30, 'um 2 Uhr mittags' 14:00
            if hour <= 5:
                hour += 12
        elif afternoon and hour < 12:
            hour += 12
    elif hour is not None and hour <= 5 and not written_24h:
        # Nobody plans a task at 'halb drei' in the night: 01:00-05:59 without
        # 'früh', 'morgens' or 'nachts' means the afternoon (v1.28.2)
        hour += 12

    if day is None and hour is None:
        return None
    if hour is None:
        return default_due(day, _DEFAULT_DUE_TIME, now)
    if hour == 24:
        midnight = datetime.combine(day or now.date(), time(), now.tzinfo)
        return midnight + timedelta(days=1) + offset
    due = datetime.combine(day or now.date(), time(hour, minute), now.tzinfo) + offset
    if tomorrow_night and name is not None and name.startswith("nacht") and hour % 24 < 6:
        # 'morgen nacht um drei' is the night after tomorrow, like 'heute nacht'
        # is the coming one
        return due + timedelta(days=0 if now.hour < 6 else 1)
    if (
        tonight
        and name is not None
        and name.startswith("nacht")
        and hour % 24 < 6
        and due <= now
    ):
        # 'heute nacht um drei' said in the morning means the coming night (v1.30.29)
        return due + timedelta(days=1)
    if (
        day == now.date()
        and name is None
        and not written_24h
        and hour < 12
        and due <= now
    ):
        # 'heute um elf' said at noon means 23:00, not a time already gone
        later = due + timedelta(hours=12)
        if later > now:
            return later
    if day is None:
        due = datetime.combine(now.date(), due.time(), now.tzinfo)
        if due <= now:
            due += timedelta(days=1)
    return due


# A spoken date only counts when it clearly means a day; 'am morgen' or a lone
# 'abends' describes the task, and a past or recurring day is not a due date
_RE_SPOKEN_DATE = re.compile(
    r"\b(?:übermorgen|heute)\b|\bdiese\s+nacht\b"
    r"|(?<!am )(?<!jeden )(?<!guten )(?<!den )\bmorgen\b"
    rf"|{_RE_RELATIVE.pattern}"
    rf"|{_RE_PART_HOUR.pattern}"
    rf"|{_RE_NEXT_WEEK.pattern}"
    rf"|{_RE_WEEKEND.pattern}"
    rf"|{_RE_FUZZY_DATE.pattern}"
    rf"|\b(?:{'|'.join(_WEEKDAYS)})(?:{_WEEKDAY_PARTS})?\b"
    r"|\b\d{1,2}\.\s?\d{1,2}\.(?:\s?\d{2,4})?(?![\d.])"
    rf"|{_RE_MONTH_DATE.pattern}"
    rf"|{_RE_ORDINAL_DATE.pattern}"
    rf"|{_RE_HOLIDAY.pattern}"
    rf"|{_RE_DAY_OF_MONTH.pattern}",
    re.IGNORECASE,
)
_RE_NO_DUE_DATE = re.compile(
    r"\b(?:seit|letzte[nrs]?|vorige[nrs]?|jede[nrs]?|gestern|vorgestern|war|waren|"
    r"wurde|wurden)\b|\?",
    re.IGNORECASE,
)
_RE_DATE_CONNECTOR = re.compile(
    r"\b(?:bis\s+(?:spätestens\s+)?|spätestens\s+|für\s+|ab\s+)"
    # 'ab dem Montag', 'bis zum Freitag' take the article along (v1.30.34)
    rf"(?:(?:dem|den|zum)\s+(?=(?:{'|'.join(_WEEKDAYS)})))?"
    rf"(?=(?:übermorgen|heute|morgen|nächste|kommende|am\s|um\s|halb\s|viertel\s"
    rf"|(?:nächstes|kommendes|dieses)\s+wochenende"
    rf"|dreiviertel\s|\d+|übernächsten\s"
    rf"|(?:an\s+)?diese[mn]\s+(?:{'|'.join(_WEEKDAYS)})"
    rf"|übernächste\s+woche|(?:anfang|mitte|ende)\s+(?:des|dieses|der|dieser|nächst\w+|kommend\w+)\s"
    rf"|(?:anfang|mitte|ende)\s+(?:{'|'.join(_MONTHS)})\b"
    rf"|(?:nächsten|kommenden)\s+monat\b|(?:nächstes|kommendes)\s+jahr\b"
    rf"|(?:{'|'.join(_WEEKDAYS)})(?:{_WEEKDAY_PARTS})?)\b"
    rf"|(?:{_NUMBER})\s+uhr\b)",
    re.IGNORECASE,
)
# A note that says it is an appointment may give only a time of day
_RE_APPOINTMENT = re.compile(r"\btermin\b", re.IGNORECASE)
_RE_SPOKEN_TIME = re.compile(
    rf"\b(?:{_NUMBER})\s+uhr\b|\bum\s+(?:{_NUMBER})\b"
    rf"|{_RE_HALF.pattern}|{_RE_QUARTER.pattern}",
    re.IGNORECASE,
)
_RE_APPOINTMENT_WORDS = re.compile(
    r"^(?:(?:ein(?:en)?|neue[nr]?)\s+)?termin(?:\s+(?:für|am|um))?\s+", re.IGNORECASE
)

_SPOKEN_PRIORITIES: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r"\b(?:ganz\s+|sehr\s+)?(?:dringend|eilig|sofort)\b", re.IGNORECASE),
        PRIORITY_URGENT,
    ),
    (
        re.compile(
            r"\b(?:ganz\s+|sehr\s+|total\s+|super\s+|extrem\s+)?wichtig\b|\bunbedingt\b",
            re.IGNORECASE,
        ),
        PRIORITY_HIGH,
    ),
    (
        re.compile(r"\birgendwann(?:\s+mal)?\b|\bwenn\s+zeit\s+ist\b", re.IGNORECASE),
        PRIORITY_LOW,
    ),
)
_RE_NO_SPOKEN_PRIORITY = re.compile(
    r"\b(?:nicht|kein\w*|wie|so)\s+(?:so\s+|ganz\s+|sehr\s+)?(?:dringend|eilig|wichtig)\b"
    r"|\b(?:ist|sind|wird|war)\s+(?:\w+\s+)?(?:dringend|eilig|wichtig)\b|\?",
    re.IGNORECASE,
)
# The verb directly after a category name shows that it is the subject of the sentence
_RE_VERB_AFTER_SUBJECT = re.compile(
    r"^(?:muss|müssen|müsste|müssten|soll|sollen|sollte|sollten|braucht|brauchen|ist|"
    r"sind|war|waren|hat|haben|kann|können|könnte|könnten|wird|werden|fehlt|fehlen|"
    r"läuft|laufen|geht|gehen|funktioniert|funktionieren|klemmt|spinnt|hängt)\b",
    re.IGNORECASE,
)


def starts_with_verb(text: str) -> bool:
    """Return whether a text begins with a verb, so what stood before it was the subject."""
    return bool(_RE_VERB_AFTER_SUBJECT.match(text))


def _strip_connectors(text: str) -> tuple[str, dict[int, str]]:
    """Remove 'bis', 'für', 'ab' before a date, remembering the word after each."""
    parts: list[str] = []
    connectors: dict[int, str] = {}
    pos = 0
    for match in _RE_DATE_CONNECTOR.finditer(text):
        parts.append(text[pos : match.start()])
        connectors[len("".join(parts).split())] = match.group(0).strip()
        pos = match.end()
    parts.append(text[pos:])
    return "".join(parts), connectors


def _restore_connectors(
    stripped: str, remaining: str, connectors: dict[int, str]
) -> str:
    """Put a connector back before its word when that word was no date (v1.30.34).

    'Präsentation für Montag vorbereiten in 2 Tagen' keeps 'für', because 'Montag'
    stays in the note; 'bis Freitag' leaves the text together with 'Freitag'.
    """
    if not connectors:
        return remaining
    words = stripped.split()
    kept = remaining.split()
    result: list[str] = []
    position = 0
    for index, word in enumerate(words):
        if position < len(kept) and kept[position].lower() == word.lower():
            if index in connectors:
                result.append(connectors[index])
            result.append(kept[position])
            position += 1
    if position < len(kept):
        # The words changed on the way, leave the text as the parser made it
        return remaining
    if result and remaining[:1].isupper() and result[0] != kept[0]:
        result[0] = result[0][:1].upper() + result[0][1:]
        result[1] = kept[0]
    return " ".join(result)


# Stands in for 'für Freitag' while the date is parsed from the other 'Freitag'
_PURPOSE_MARK = "zzzfuerwochentagzzz"
_RE_PURPOSE_WEEKDAY = re.compile(
    rf"\bfür\s+(?:(?:den|dem|zum|diese[mn])\s+)?"
    rf"({'|'.join(_WEEKDAYS)})(?:{_WEEKDAY_PARTS})?\b",
    re.IGNORECASE,
)


def _purpose_mark(index: int) -> str:
    """The stand-in for the index-th 'für Freitag' of a sentence.

    Digits become letters so the date parser sees no number, and the closing
    'z' keeps one mark from being the start of another.
    """
    letters = "".join(chr(ord("a") + int(digit)) for digit in str(index))
    return f"{_PURPOSE_MARK}{letters}z"


def _protect_purpose_weekday(text: str) -> tuple[str, list[str]]:
    """Hide 'für Freitag' when 'Freitag' comes once more (v1.30.36).

    In 'Kuchen für Freitag backen bis Freitag' the second 'Freitag' is the date
    and 'für Freitag' belongs to the note; the date parser takes the first one.
    When that other 'Freitag' stands without 'für', every 'für <Wochentag>' of
    the sentence belongs to the note, so 'Kuchen für Freitag und Brot für Montag
    bis Freitag' does not turn into a Monday (v1.30.37).
    """
    matches = list(_RE_PURPOSE_WEEKDAY.finditer(text))
    masked = text
    for index, match in reversed(list(enumerate(matches))):
        masked = masked[: match.start()] + _purpose_mark(index) + masked[match.end() :]
    first_repeated = None
    for match in matches:
        # 'Freitagabend' is the same day as 'Freitag'
        same_day = re.compile(
            rf"\b{re.escape(match.group(1))}(?:{_WEEKDAY_PARTS})?\b", re.IGNORECASE
        )
        if same_day.search(masked):
            return masked, [match.group(0) for match in matches]
        if first_repeated is None and same_day.search(
            text[: match.start()] + " " + text[match.end() :]
        ):
            first_repeated = match
    if first_repeated is None:
        return text, []
    # The day only comes after 'für' each time: keep the later one as the date
    return (
        text[: first_repeated.start()]
        + _purpose_mark(0)
        + text[first_repeated.end() :],
        [first_repeated.group(0)],
    )


def _parse_spoken_due(
    text: str, now: datetime, appointment: bool
) -> tuple[datetime | None, str]:
    """Parse the date without its connectors, keeping a 'für Freitag' of the note.

    An appointment keeps parsing as before: its 'Termin für Freitag' says the date.
    """
    protected, purposes = (
        (text, []) if appointment else _protect_purpose_weekday(text)
    )
    if purposes:
        stripped, connectors = _strip_connectors(protected)
        due, remaining = parse_due(stripped, now)
        marks = [_purpose_mark(index) for index in range(len(purposes))]
        if (
            due is not None
            and due > now
            and all(remaining.count(mark) == 1 for mark in marks)
        ):
            remaining = _restore_connectors(stripped, remaining, connectors)
            for mark, purpose in zip(marks, purposes, strict=True):
                remaining = remaining.replace(mark, purpose)
            return due, remaining
        # The other weekday was no date, parse the sentence as it is
    stripped, connectors = _strip_connectors(text)
    due, remaining = parse_due(stripped, now)
    if due is None or not remaining:
        return due, remaining
    return due, _restore_connectors(stripped, remaining, connectors)


def extract_spoken_due(text: str, now: datetime) -> tuple[datetime | None, str]:
    """Find a date in a spoken note, returning it and the text without it.

    The text stays as it is if nothing is left of it or the time has passed, which
    keeps 'heute' in the text in the evening instead of reminding at once.
    """
    if _RE_NO_DUE_DATE.search(text):
        return None, text
    appointment = bool(_RE_APPOINTMENT.search(text))
    if not _RE_SPOKEN_DATE.search(text) and not (
        appointment and (_RE_SPOKEN_TIME.search(text) or _has_rough_time(text))
    ):
        return None, text
    due, remaining = _parse_spoken_due(text, now, appointment)
    if due is None or due <= now or not remaining:
        return None, text
    if appointment:
        # 'ein Termin Lenia Essen bringen' is about Lenia, the due date says the rest
        rest = _RE_APPOINTMENT_WORDS.sub("", remaining, count=1)
        # 'Termin machen' needs the word, a lone verb would say nothing
        if rest and not re.fullmatch(r"\w+en", rest):
            remaining = rest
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


_RE_NEGATION = re.compile(r"\b(?:nicht|nie|niemals|nichts|kein\w*)\b", re.IGNORECASE)
_AI_ALLOWED_WORDS: frozenset[str] = frozenset(
    {
        "der", "die", "das", "den", "dem", "des", "ein", "eine", "einen", "einem",
        "einer", "und", "für", "fürs", "von", "vom", "zum", "zur", "mit", "auf", "aufs",
        "aus", "bei", "beim", "nach", "ans", "ins", "als", "wegen",
    }
)


def validate_ai_rewrite(spoken: str, rule_text: str, candidate: str) -> str | None:
    """Return the AI's text if it only shortens what was said, otherwise None."""
    return validate_rewrite(
        spoken, rule_text, candidate, _RE_NEGATION, _AI_ALLOWED_WORDS, r"[a-zäöüß]+"
    )


def ai_cleanup_prompt(spoken_text: str, rule_text: str) -> str:
    """Return the instructions for an AI to improve a spoken note."""
    return (
            "Forme diese gesprochene Notiz in einen kurzen deutschen Stichpunkt für "
            "eine Aufgabenliste um, mit richtiger Rechtschreibung und Großschreibung. "
            "Antworte nur mit dem Stichpunkt. Erfinde keine Inhalte, Namen oder Zahlen "
            "und ändere nie eine Verneinung. Lasse Füllwörter und Wörter wie 'wichtig' "
            "oder 'dringend' weg. Eine Aufgabe endet mit dem Verb im Infinitiv.\n"
            f"Gesprochen: {spoken_text}\n"
            f"Bisheriger Stichpunkt: {rule_text}"
    )


CATEGORY_ALIASES: dict[str, list[str]] = {
    CATEGORY_HOME_GARDEN: [
        "haus & garten",
        "haus und garten",
        "haus & gartenbereich",
        "garten",
        "haus",
        "gartenarbeit",
        "gartenbereich",
        "balkon",
        "terrasse",
        "terasse",
    ],
    CATEGORY_SMARTHOME: [
        "smarthome",
        "smart home",
        "hausautomation",
        "homeautomation",
        "home assistant",
        "homeassistant",
        "iot",
    ],
    CATEGORY_PROJECTS: [
        "projekte",
        "projekt",
        "bauprojekte",
        "bauprojekt",
        "bastelprojekte",
        "bastelprojekt",
        "basteln",
        "werkstatt",
        "diy",
    ],
    CATEGORY_DAILY: [
        "alltag",
        "haushalt",
        "erledigungen",
        "erledigung",
        "einkauf",
        "einkäufe",
        "familie",
        "privat",
        "persönlich",
    ],
    CATEGORY_BRAINSTORM: [
        "brainstorm",
        "brainstorming",
        "brain storm",
        "brain-storm",
        "brainstorm hub",
        "brainstorm app",
        "mindmap",
        "mind map",
    ],
}

CATEGORY_KEYWORDS: dict[str, list[str]] = {
    CATEGORY_BRAINSTORM: [
        "brainstorm",
        "brainstorming",
        "mindmap",
        "synapse",
        "synapsen",
        "gedanken",
        "geistesblitz",
        "ideenkarte",
        "ideensammlung",
        "kartendarstellung",
        "visualisierung",
        "radial",
        "app",
        "notiz-app",
        "logbuch",
        "funktion",
        "karten",
    ],
    CATEGORY_HOME_GARDEN: [
        "garten",
        "rasen",
        "rasenmähen",
        "rasensprengen",
        "mähen",
        "sprengen",
        "blume",
        "blumen",
        "sonnenblume",
        "sonnenblumen",
        "rose",
        "rosen",
        "pflanze",
        "pflanzen",
        "beet",
        "hochbeet",
        "hecke",
        "heckenschere",
        "unkraut",
        "gießen",
        "wässern",
        "balkon",
        "terrasse",
        "terasse",
        "baum",
        "bäume",
        "ast",
        "äste",
        "schneiden",
        "laub",
        "kompost",
        "dünger",
        "düngen",
        "gewächshaus",
        "pool",
        "poolpumpe",
        "poolroboter",
        "zaun",
        "schuppen",
        "dachrinne",
        "gartenhaus",
        "trampolin",
        "vogelhaus",
        "grill",
        "sandkasten",
        "bewässerung",
        "bewässern",
        "tomate",
        "tomaten",
    ],
    CATEGORY_SMARTHOME: [
        "smarthome",
        "smart home",
        "home assistant",
        "homeassistant",
        "automation",
        "automatisieren",
        "shelly",
        "zigbee",
        "zha",
        "z2m",
        "zigbee2mqtt",
        "esphome",
        "esp32",
        "esp8266",
        "tasmota",
        "mqtt",
        "bwm",
        "bewegungsmelder",
        "präsenzmelder",
        "präsenz",
        "sensor",
        "sensoren",
        "temperatur",
        "feuchtigkeit",
        "luftfeuchtigkeit",
        "licht",
        "lichter",
        "beleuchtung",
        "lampe",
        "lampen",
        "dimmen",
        "dimmer",
        "steckdose",
        "steckdosen",
        "schalter",
        "relais",
        "frigate",
        "kamera",
        "kameras",
        "dashboard",
        "lovelace",
        "tablet",
        "wlan",
        "wifi",
        "netzwerk",
        "router",
        "fritzbox",
        "blueprint",
        "yaml",
        "alexa",
        "echo",
        "thermostat",
        "heizkörper",
        "heizung",
        "bkw",
        "balkonkraftwerk",
        "wechselrichter",
        "inverter",
        "stromzähler",
        "powercalc",
    ],
    CATEGORY_PROJECTS: [
        "projekt",
        "projekte",
        "erweitern",
        "feature",
        "entwicklung",
        "entwickeln",
        "programmieren",
        "implementieren",
        "konzept",
        "bauen",
        "basteln",
        "umbau",
        "umbauen",
        "renovieren",
        "renovierung",
        "streichen",
        "lackieren",
        "abschleifen",
        "schleifen",
        "bohren",
        "bohrer",
        "sägen",
        "kreissäge",
        "werkstatt",
        "werkzeug",
        "3d-druck",
        "3d druck",
        "drucken",
        "filament",
        "löten",
        "lötkolben",
        "schrauben",
        "dübel",
        "holz",
        "brett",
        "bretter",
        "latte",
        "latten",
        "metall",
        "konstruieren",
        "designen",
        "reparieren",
        "reparatur",
        "werkbank",
    ],
    CATEGORY_DAILY: [
        "alltag",
        "haushalt",
        "einkaufen",
        "einkauf",
        "einkaufsliste",
        "supermarkt",
        "kaufen",
        "besorgen",
        "mitbringen",
        "apotheke",
        "medikament",
        "kinder",
        "kind",
        "flughafen",
        "bahnhof",
        "schule",
        "kita",
        "kindergarten",
        "arzt",
        "zahnarzt",
        "termin",
        "rechnung",
        "bezahlen",
        "überweisen",
        "brief",
        "post",
        "paket",
        "abholen",
        "abgeben",
        "wäsche",
        "waschen",
        "bügeln",
        "trockner",
        "spülmaschine",
        "wischen",
        "saugen",
        "staubsauger",
        "putzen",
        "fenster",
        "müll",
        "biotonne",
        "restmüll",
        "altpapier",
        "gelber sack",
        "müllabfuhr",
        "auto waschen",
        "tüv",
        "tanken",
        "ölwechsel",
        "tierarzt",
        "futter",
        "kochen",
        "rezept",
        "backen",
        "geburtstag",
        "geschenk",
        "brot",
        "brötchen",
        "milch",
        "eier",
        "butter",
        "käse",
        "joghurt",
        "obst",
        "gemüse",
        "salz",
        "pfeffer",
        "zucker",
        "mehl",
        "öl",
        "olivenöl",
        "essig",
        "gewürz",
        "gewürze",
        "mittagessen",
        "abendessen",
    ],
}

VOICE_PREFIXES: tuple[str, ...] = (
    "setze auf meine einkaufsliste ",
    "setz auf meine einkaufsliste ",
    "setze auf die einkaufsliste ",
    "setz auf die einkaufsliste ",
    "setze auf meine to-do-liste ",
    "setz auf meine to-do-liste ",
    "setze auf die to-do-liste ",
    "setz auf die to-do-liste ",
    "setze auf meine todoliste ",
    "setz auf meine todoliste ",
    "setze auf meine liste ",
    "setz auf meine liste ",
    "setze auf die liste ",
    "setz auf die liste ",
    "packe auf meine liste ",
    "pack auf meine liste ",
    "schreibe auf meine einkaufsliste ",
    "schreib auf meine einkaufsliste ",
    "schreibe auf die einkaufsliste ",
    "schreib auf die einkaufsliste ",
    "packe auf meine einkaufsliste ",
    "pack auf meine einkaufsliste ",
    "packe auf die einkaufsliste ",
    "pack auf die einkaufsliste ",
    "schreibe auf meine to-do-liste ",
    "schreib auf meine to-do-liste ",
    "schreibe auf die to-do-liste ",
    "schreib auf die to-do-liste ",
    "schreibe auf meine liste ",
    "schreib auf meine liste ",
    "schreibe auf die liste ",
    "schreib auf die liste ",
    "packe auf die liste ",
    "pack auf die liste ",
    "setze ",
    "setz ",
    "packe ",
    "pack ",
    "schreibe ",
    "schreib ",
    "erinnere mich an ",
    "erinnere mich ",
    "erinnere ",
    "neue idee für den ",
    "neue idee für das ",
    "neue idee für die ",
    "neue idee für ",
    "neue idee ",
    "idee für den ",
    "idee für das ",
    "idee für die ",
    "idee für ",
    "idee ",
    "notiz für den ",
    "notiz für das ",
    "notiz für die ",
    "notiz für ",
    "notiz ",
    "notiere für den ",
    "notiere für das ",
    "notiere für die ",
    "notiere für ",
    "notiere ",
    "merke dir für den ",
    "merke dir für ",
    "merke dir ",
    "merke ",
    "brainstorm ",
)
VOICE_SUFFIXES: tuple[str, ...] = (
    " auf meine einkaufsliste",
    " auf die einkaufsliste",
    " auf meine to do liste",
    " auf die to do liste",
    " auf meine liste",
    " auf die liste",
    " auf meine to-do-liste",
    " auf die to-do-liste",
    " auf meine todoliste",
    " auf die todoliste",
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
                        "notiere {text}",
                        "notier {text}",
                        "notiz {text}",
                        "neue notiz {text}",
                        "idee {text}",
                        "neue idee {text}",
                        "eintrag {text}",
                        "neuer eintrag {text}",
                        "merke dir {text}",
                        "merke {text}",
                        "setze {text}",
                        "setz {text}",
                        "packe {text}",
                        "pack {text}",
                        "schreibe {text}",
                        "schreib {text}",
                        "schreib auf {text}",
                        "notiere mir {text}",
                        "notier mal {text}",
                        # Alexa often hears 'notiere' as 'Nokia'
                        "nokia {text}",
                        # Natural sentences without a command word
                        "wir brauchen {text}",
                        "wir müssen {text}",
                        "wir sollten {text}",
                        "ich brauche {text}",
                        "ich muss {text}",
                        "ich sollte {text}",
                        "dass {text}",
                    ],
                },
                {
                    "name": "ReminderIntent",
                    "slots": [{"name": "text", "type": "AMAZON.SearchQuery"}],
                    "samples": [
                        "erinnere mich an {text}",
                        "erinnere mich {text}",
                        "erinnere {text}",
                        "erinnere mich um {text}",
                        "erinnere mich am {text}",
                        "erinner mich an {text}",
                        "erinner mich {text}",
                        "termin {text}",
                    ],
                },
                {
                    "name": "DailyOverviewIntent",
                    "samples": [
                        "was steht heute an",
                        "was liegt heute an",
                        "tagesübersicht",
                    ],
                },
                {
                    "name": "DoneIntent",
                    "slots": [{"name": "text", "type": "AMAZON.SearchQuery"}],
                    "samples": [
                        "erledigt",
                        "ist erledigt",
                        "fertig",
                        "erledigt {text}",
                        "hake ab {text}",
                        "fertig mit {text}",
                        "{text} erledigt",
                        "{text} ist erledigt",
                        "{text} abhaken",
                        "{text} abgehakt",
                        "{text} ist fertig",
                        "erledige {text}",
                        "hake {text} ab",
                        "hak {text} ab",
                        "streiche {text}",
                        "liste {text} erledigt",
                        "ich habe {text} erledigt",
                        "ich hab {text} erledigt",
                        "{text} habe ich erledigt",
                        "{text} hab ich erledigt",
                        "{text} gekauft",
                        "{text} ist gekauft",
                        "ich habe {text} gekauft",
                        "{text} besorgt",
                        "ich habe {text} besorgt",
                        "{text} gemacht",
                        "{text} ist gemacht",
                        "ich habe {text} gemacht",
                        "{text} bezahlt",
                        "ich habe {text} bezahlt",
                        "{text} angerufen",
                        "ich habe {text} angerufen",
                        "{text} geputzt",
                        "{text} aufgeräumt",
                        "{text} gewaschen",
                        "{text} gemäht",
                        "{text} gegossen",
                        "{text} repariert",
                        "{text} abgeholt",
                        "{text} weggebracht",
                        "{text} rausgebracht",
                        "{text} bestellt",
                        "{text} abgegeben",
                    ],
                },
                {
                    "name": "UndoIntent",
                    "samples": [
                        "rückgängig",
                        "rückgängig machen",
                        "mach das rückgängig",
                        "mach rückgängig",
                        "das war falsch",
                        "doch nicht erledigt",
                        "das ist nicht erledigt",
                        "wieder öffnen",
                    ],
                },
                {
                    "name": "AnswerIntent",
                    "slots": [{"name": "answer", "type": "BRAINSTORM_ANSWER"}],
                    "samples": [
                        "{answer}",
                        "in {answer}",
                        "im {answer}",
                        "auf {answer}",
                        "aus {answer}",
                        "liste {answer}",
                        "die liste {answer}",
                        "in der liste {answer}",
                        "der {answer}",
                        "die {answer}",
                        "das {answer}",
                        "den {answer}",
                    ],
                },
                {"name": "AMAZON.YesIntent", "samples": ["genau", "richtig", "stimmt"]},
                {"name": "AMAZON.NoIntent", "samples": ["falsch", "keins davon"]},
                {
                    "name": "SnoozeIntent",
                    "samples": ["später", "später erinnern", "nochmal später"],
                },
                {
                    "name": "ShowIdeasIntent",
                    "slots": [{"name": "category", "type": "AMAZON.SearchQuery"}],
                    "samples": [
                        "anzeigen",
                        "liste anzeigen",
                        "listen anzeigen",
                        "zeige liste",
                        "zeige listen",
                        "zeige meine listen",
                        "zeige {category}",
                        "zeig {category}",
                        "zeige mir {category}",
                        "zeig mir {category}",
                        "zeige die liste {category}",
                        "zeige mir die liste {category}",
                        "zeig mir die liste {category}",
                    ],
                },
                {
                    "name": "ShowMapIntent",
                    "slots": [{"name": "category", "type": "AMAZON.SearchQuery"}],
                    "samples": [
                        "mindmap",
                        "mindmap anzeigen",
                        "zeige mindmap",
                        "zeig mindmap",
                        "zeige mir mindmap",
                        "zeig mir mindmap",
                        "zeige die mindmap",
                        "zeig die mindmap",
                        "zeige mir die mindmap",
                        "zeig mir die mindmap",
                        "mindmap {category}",
                        "zeige mindmap {category}",
                        "zeig mir mindmap {category}",
                        "zeige mir mindmap {category}",
                        "zeige die mindmap {category}",
                        "zeige mir die mindmap {category}",
                        "zeig mir die mindmap {category}",
                    ],
                },
                {
                    "name": "ReadAllIdeasIntent",
                    "samples": [
                        "alle einträge",
                        "alle notizen",
                        "alles vorlesen",
                        "notizen vorlesen",
                    ],
                },
                {
                    "name": "ReadIdeasIntent",
                    "slots": [{"name": "category", "type": "AMAZON.SearchQuery"}],
                    "samples": [
                        "ansage",
                        "vorlesen",
                        "abfragen",
                        "abhören",
                        "was steht drin",
                        "ansage für {category}",
                        "ansage {category}",
                        "lies {category}",
                        "lies vor {category}",
                        "kategorie {category}",
                        "was steht auf {category}",
                        "was steht auf meiner liste {category}",
                        "was ist auf {category}",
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
                        {"name": {"value": "erste", "synonyms": ["ersten", "erster", "erstes"]}},
                        {"name": {"value": "zweite", "synonyms": ["zweiten", "zweiter", "zweites"]}},
                        {"name": {"value": "dritte", "synonyms": ["dritten", "dritter", "drittes"]}},
                    ],
                }
            ],
        }
    }
}

MESSAGES: dict[str, str] = {
    "and": "und",
    "reminder_spoken": "Erinnerung: {text}.",
    "battery_jumps": "⚠️ Der Sensor springt zwischen schwach und gut. Die Batterie ist vermutlich wirklich bald leer, deshalb bleibt die Aufgabe offen.",
    "battery_jumps_range": "⚠️ Der Sensor springt zwischen {low} % und {high} %. Die Batterie ist vermutlich wirklich bald leer, deshalb bleibt die Aufgabe offen.",
    "battery_task": "Batterie wechseln: {name}",
    "message_saved": "✅ Notiert in {category}: {text}",
    "battery_task_level": "Batterie wechseln: {name} ({level} %)",
    "battery_task_type": "Batterie wechseln: {name} · {battery}",
    "battery_task_level_type": "Batterie wechseln: {name} ({level} %) · {battery}",
    "battery_bring_item": "Batterien {type}",
    "sensor_task_description": "Ausgelöst von {name}: {value}",
    "waste_task": "{icon} {name} rausstellen",
    "waste_task_description": "Laut {calendar}: {summary}",
    "reminder_title": "Brainstorm: Erinnerung",
    "comment_title": "Brainstorm: {author} hat kommentiert",
    "comment_message": "„{text}“: {comment}",
    "action_done": "Erledigt",
    "action_snooze": "1 Stunde später",
    "action_tomorrow": "Morgen",
    "digest_title": "Brainstorm: Heute",
    "review_title": "Brainstorm: Wochenrückblick",
    "digest_one": "Heute steht an: {item}.",
    "digest_many": "Heute stehen {count} Dinge an: {items}.",
    "digest_my_day": "Für heute vorgenommen: {parts}.",
    "digest_habits": "Gewohnheiten für heute: {items}.",
    "digest_woke": "Heute wieder da: {items}.",
    "review_upcoming": "In den nächsten {days} Tagen kommt zurück: {items}.",
    "digest_points": "Punktestand: {items}.",
    "points_entry": "{name} {points}",
    "streak_bonus_reason": "{days} Tage Serie: {text}",
    "my_day_morning": "morgens {items}",
    "my_day_day": "tagsüber {items}",
    "my_day_evening": "abends {items}",
    "review": (
        "Wochenrückblick: {count} Einträge sind seit über {days} Tagen offen. "
        "Die ältesten sind: {items}. Kann davon etwas weg?"
    ),
    "plan_prompt": (
        "Plane 3 bis {count} kurze, konkrete deutsche Unteraufgaben. Berücksichtige "
        "Aufwand und Abhängigkeiten. Wähle aufsteigende Fälligkeitstage zwischen "
        "{start} und {end}, höchstens eine Aufgabe pro Tag. Wiederhole keine "
        "vorhandenen Aufgaben. Antworte nur mit einer Zeile pro Schritt im Format "
        "Aufgabe | YYYY-MM-DD.\nAufgabe: {text}\nKategorie: {category}\n"
        "Vorhandene Unteraufgaben: {existing}"
    ),
    "subtasks_prompt": (
        "Zerlege diese Aufgabe aus einer Aufgabenliste in drei bis sechs kurze, "
        "konkrete Unteraufgaben in sinnvoller Reihenfolge. Antworte nur mit den "
        "Unteraufgaben, eine pro Zeile, ohne Nummern und ohne Einleitung. Schreibe "
        "sie als knappe deutsche Stichpunkte, die mit dem Verb im Infinitiv enden. "
        "Wiederhole keine vorhandene Unteraufgabe und erfinde keine Namen, Zahlen "
        "oder Termine.\n"
        "Aufgabe: {text}\n"
        "Kategorie: {category}\n"
        "Vorhandene Unteraufgaben: {existing}"
    ),
    "speech_tasks_prompt": (
        "Zerlege diesen frei gesprochenen Text in einzelne Aufgaben für eine "
        "Aufgabenliste. Antworte nur mit einer Zeile pro Aufgabe im Format "
        "Aufgabe | Termin | Person, ohne Nummern und ohne Einleitung. Die Aufgabe "
        "ist ein knapper deutscher Stichpunkt ohne Termin und ohne Person. Der "
        "Termin steht als JJJJ-MM-TT oder JJJJ-MM-TT HH:MM, sonst ein -. Rechne "
        "Angaben wie morgen oder Freitag vom heutigen Tag aus um. Die Person ist "
        "der Name von jemandem aus der Liste, der die Aufgabe übernehmen soll, "
        "sonst ein -. Erfinde keine Aufgaben, Termine oder Namen.\n"
        "Heute: {today}\n"
        "Personen: {people}\n"
        "Text: {text}"
    ),
    "branch_summary_prompt": (
        "Fasse diesen Zweig einer Mindmap in zwei bis vier kurzen deutschen Sätzen "
        "zusammen: worum es geht, was erledigt ist (✓) und was noch offen ist. "
        "Antworte nur mit der Zusammenfassung, ohne Überschrift und ohne Liste. "
        "Erfinde keine Namen, Zahlen oder Termine.\n"
        "Notiz: {text}\n"
        "Unterpunkte:\n{outline}"
    ),
    "map_prompt": (
        "Erstelle aus der folgenden Eingabe eine Mindmap als eingerückte "
        "Markdown-Liste. Ist die Eingabe ein kurzes Thema, sammle dazu vier bis "
        "sieben Hauptäste mit je zwei bis vier Unterpunkten. Ist sie ein längerer "
        "Text, gliedere seinen Inhalt und erfinde nichts dazu. Die erste Zeile ist "
        "das Thema als kurzer Titel ohne Einrückung, darunter die Äste mit je zwei "
        "Leerzeichen Einrückung pro Ebene, höchstens drei Ebenen unter dem Titel "
        "und höchstens {limit} Zeilen. Jede Zeile ist ein knapper deutscher "
        "Stichpunkt. Antworte nur mit der Liste, ohne Einleitung, ohne Nummern und "
        "ohne Codeblock.\n"
        "Eingabe:\n{text}"
    ),
    "parents_prompt": (
        "In der Liste „{category}“ stehen lose Notizen ohne Zuordnung (L). Ordne "
        "jede lose Notiz der Notiz (K) zu, unter die sie inhaltlich am besten "
        "passt. Lass eine lose Notiz weg, wenn keine gut passt. Antworte nur mit "
        "Zeilen wie „L1 -> K3“, eine pro Zeile, ohne Erklärung.\n"
        "Mögliche Oberpunkte:\n{candidates}\n"
        "Lose Notizen:\n{loose}"
    ),
    "chore_points_prompt": (
        "Schlage Punkte für diese Aufgaben im Haushalt vor. Sie gehen an "
        "ChoreOps, ein Punktesystem für die Familie: Wer eine Aufgabe erledigt, "
        "bekommt die Punkte. Eine kurze Aufgabe von etwa fünf Minuten ist "
        "{base} Punkte wert, längere oder unbeliebte Aufgaben entsprechend mehr. "
        "Antworte nur mit Zeilen wie „L1: {base}“, eine Aufgabe pro Zeile, ganze "
        "Zahlen, ohne Erklärung.\n"
        "Aufgaben:\n{items}"
    ),
    "reward_cost_prompt": (
        "Schlage für diese Wünsche einen Preis in Punkten vor. Sie werden "
        "Belohnungen in ChoreOps, einem Punktesystem für die Familie: Eine kurze "
        "Aufgabe bringt etwa {base} Punkte. Eine kleine Belohnung soll mehrere "
        "Aufgaben kosten, ein großer Wunsch deutlich mehr; Stimmen zeigen, wie "
        "begehrt ein Wunsch ist. Antworte nur mit Zeilen wie „L1: {base}0“, ein "
        "Wunsch pro Zeile, ganze Zahlen, ohne Erklärung.\n"
        "Wünsche:\n{items}"
    ),
    "points_subtasks": " (Unteraufgaben: {count})",
    "points_votes": " (Stimmen: {count})",
    "cluster_prompt": (
        "In der Liste „{category}“ stehen lose Notizen (L). Fasse sie zu drei bis "
        "sieben Themen zusammen und gib jedem Thema einen kurzen deutschen Titel, "
        "der als Oberpunkt taugt. Jede Notiz gehört zu höchstens einem Thema, ein "
        "Thema hat mindestens zwei Notizen, und was nirgends passt, lässt du weg. "
        "Antworte nur mit Zeilen wie „Garten: L1, L4, L7“, ein Thema pro Zeile, "
        "ohne Erklärung.\n"
        "Lose Notizen:\n{loose}"
    ),
    "summarize_prompt": (
        "Fasse diese Erinnerung als kurzen, natürlichen deutschen Satz zum "
        "Vorlesen zusammen. Erfinde nichts dazu und lasse keinen Eintrag weg: "
        "{message}"
    ),
    "list_line": "{category}: {items}.",
    "overview_empty": "Du hast aktuell keine offenen Notizen in Brainstorm.",
    "overview": "Du hast {total} Einträge: {parts}. Welche Kategorie?",
    "overview_part": "{count} in {category}",
    "category_empty": "In der Kategorie {category} gibt es aktuell keine offenen Einträge.",
    "category_items": "{category} hat {count}: {items}.",
    "prio_urgent": "🔥 Dringend",
    "prio_high": "🔴 Hoch",
    "prio_low": "🟢 Niedrig",
    "todo_priority": "Priorität: {label}",
    "todo_source": "Quelle: {value}",
    "todo_device": "Gerät: {value}",
    "sensor_category_count": "{category} offen",
    "log_private": "Privater Eintrag",
    "log_unknown": "Unbekannte Notiz",
    "log_added": "Idee erfasst",
    "log_completed": "Idee erledigt",
    "log_updated": "Idee geändert",
    "log_deleted": "Idee gelöscht",
    "log_unblocked": "Kann losgehen: „{by}“ ist erledigt",
    "unblocked_title": "Brainstorm: Kann losgehen",
    "unblocked_message": "„{text}“ wartet nicht mehr, „{by}“ ist erledigt.",
    "log_restored": "Idee wiederhergestellt",
    "log_imported": "{count} Ideen aus JSON importiert",
    "export_active": "## Aktive Ideen",
    "export_none": "_Keine aktiven Ideen_",
    "export_done": "## Erledigt / Archiviert",
    "llm_added": "Idee erfolgreich in '{category}' (Priorität: {priority}) erfasst.",
    "llm_completed": "'{text}' wurde als erledigt markiert.",
    "llm_deleted": "Idee '{text}' wurde gelöscht.",
    "llm_delete_failed": "Löschen fehlgeschlagen.",
    "skill_unreachable": "Home Assistant ist nicht erreichbar. Es wurde nichts gespeichert.",
    "skill_buffered": "Home Assistant ist gerade nicht erreichbar. Ich habe es mir gemerkt und trage es nach, sobald du Brainstorm das nächste Mal benutzt.",
    "skill_inactive": "Der Skill-Modus ist in Brainstorm nicht aktiv. Es wurde nichts gespeichert.",
    "skill_aborted": "Okay, abgebrochen.",
    "skill_fallback_aborted": (
        "„{text}“ habe ich nicht notiert, weil der Satz mit einem Abbruch "
        "wie „nein stopp“ endete."
    ),
    # Endings that break a sentence off; "stopp" alone stays a word of the note
    "skill_abort_endings": (
        "nein stopp|nein stop|stopp stopp|stop stop|halt stopp|nein abbrechen|"
        "stopp abbrechen|vergiss es|vergiss das|nein vergiss es|nein bitte stopp"
    ),
    "skill_abort_polite": (
        "bitte|danke|dankeschön|danke schön|vielen dank|danke sehr|danke dir|"
        "bitte schön|bitteschön"
    ),
    "skill_no_text": "Ich habe keinen Text verstanden.",
    "skill_help": (
        "Sage zum Beispiel: notiere Kellerlicht dimmen, erinnere mich morgen um 8 an die "
        "Tonnen, oder Ansage Alltag."
    ),
    "skill_fallback": (
        "Das habe ich nicht verstanden. Fang mit notiere an, zum Beispiel: notiere "
        "Duschgel kaufen. Oder sage: erinnere mich morgen um 8 an die Tonnen."
    ),
    "skill_fallback_later": "Okay, notiert.",
    "skill_fallback_lost": (
        "Alexa hat einen Satz an Brainstorm nicht im Verlauf gemeldet, deshalb wurde er "
        "nicht gespeichert. Sage ihn bitte noch einmal, am besten mit notiere davor."
    ),
    "skill_launch": "Brainstorm bereit. Sage notiere und deine Notiz, oder sage Ansage.",
    "skill_save_failed": "Das konnte ich nicht speichern.",
    "skill_saved_no_time": "Gespeichert, aber ohne Erinnerung. Ich habe keinen Zeitpunkt verstanden.",
    "skill_saved": "Gespeichert{when}.",
    "skill_already_there": "{text} steht schon unter {category}, ich habe es nach oben geholt.",
    "mealplan_title": "Essensplan {start} – {end}",
    "mealplan_date": "{day:02d}.{month:02d}.",
    "skill_saved_in": "Gespeichert unter {category}{when}.",
    "skill_due": ", Termin {when}",
    "skill_repeat_daily": " und dann jeden Tag",
    "skill_repeat_weekdays": " und dann werktags",
    "skill_repeat_weekly": " und dann jede Woche",
    "skill_repeat_biweekly": " und dann alle zwei Wochen",
    "skill_repeat_monthly": " und dann jeden Monat",
    "skill_repeat_yearly": " und dann jedes Jahr",
    "skill_you": "dich",
    "skill_remind": "Okay, ich erinnere {who} {when} an {text}.",
    "skill_at_home": "beim Heimkommen",
    "skill_at": "bei {name}",
    "skill_here": "an diesem Ort",
    "skill_reminders_off": "Gespeichert, aber Erinnerungen sind ausgeschaltet.",
    "skill_in_past": "Dieser Zeitpunkt liegt in der Vergangenheit.",
    "skill_not_found": "Diesen Eintrag habe ich nicht gefunden.",
    "skill_done": "Erledigt: {text}.",
    "or": "oder",
    "done_filler_words": "der|die|das|den|dem|des|für|zum|zur|am|an|ein|eine|einen|einem|bitte|mal|noch|doch|schon|jetzt|ich|habe|hab|hat|ist|sind|und|liste|erledigt|erledige|erledigen|abhaken|abgehakt|hake|ab|fertig|mit|in|im|auf|aus|von|vom|bei|unter|meiner|meine|mein|kategorie|soll|sollte|werden|worden|wird|wurde",
    "done_list_words": "in|im|auf|aus|von|vom|bei|unter|liste|kategorie|der|die|dem|meiner|meine",
    "done_yes_words": "ja|jo|jep|genau|richtig|stimmt|jawohl|klar|okay|ok|gerne|korrekt|sicher",
    "done_no_words": "nein|nee|ne|nö|falsch|nicht|abbrechen|stopp|keins|keine|keinen",
    "done_number_words": "null|eins|zwei|drei|vier|fünf|sechs|sieben|acht|neun|zehn|elf|zwölf",
    "done_verb_position": "last",
    # "Zahnarzt anrufen soll erledigt werden"; "muss erledigt werden" is a new task
    "done_sentence_pattern": r"(?!.*\b(?:muss|müssen|musst|nicht)\b).+\s(?:ist\s+|sind\s+|wird\s+|wurde\s+)?(?:erledigt|abgehakt)(?:\s+(?:werden|worden))?[.!]?",
    "done_participle_pattern": r"(?:ab|an|auf|aus|ein|mit|nach|vor|weg|zu|zurück|her|hin|raus|rein|rüber|runter|hoch|fest|los|sauber|fertig)?ge\w{2,}(?:t|en)|(?:be|ver|er|zer|ent)\w{3,}t|\w{3,}iert",
    "done_ordinal_words": "erste,ersten,erster,erstes,eins,1|zweite,zweiten,zweiter,zweites,zwei,2|dritte,dritten,dritter,drittes,drei,3",
    "done_confirm": "Meinst du {text}?",
    "done_confirm_other_list": "In {category} habe ich das nicht gefunden, aber in {other}: {text}. Meinst du das?",
    "done_choose_item": "Meinst du {choices}?",
    "done_choose_list": "Das gibt es in {lists}. Welche Liste?",
    "done_not_found": "Zu {text} habe ich nichts gefunden.",
    "done_next": "Nächstes Mal {when}.",
    "done_what": "Was ist erledigt? Sag zum Beispiel: Milch erledigt.",
    "done_not_found_in": "In {category} habe ich zu {text} nichts gefunden.",
    "done_cancelled": "Okay, es bleibt offen.",
    "done_not_understood": "Das habe ich nicht verstanden. {question}",
    "done_undone": "Okay, {text} ist wieder offen.",
    "done_nothing_to_undo": "Es gibt gerade nichts zum Rückgängigmachen.",
    "daily_due": "{when} {title}.",
    "daily_overdue": "Noch überfällig: {items}.",
    "daily_more": "Weitere Einträge: {count}.",
    "daily_waste_today": "Heute wird abgeholt: {items}.",
    "daily_waste_tomorrow": "Morgen wird abgeholt: {items}.",
    "daily_empty_today": "Heute steht nichts an. Genieß den Tag!",
    "daily_empty_tomorrow": "Morgen steht nichts an. Genieß den freien Tag!",
    "done_okay": "Okay.",
    "skill_here_is": "Hier ist {category}.",
    "skill_here_are": "Hier sind deine Listen.",
    "skill_no_reminder": "Es gibt gerade keine Erinnerung zum Verschieben.",
    "skill_snoozed": "Okay, ich erinnere dich {when} wieder.",
    "display_mark_done": "Als erledigt markieren",
    "display_no_open": "Keine offenen Ideen.",
    "display_open": "offen",
    "display_urgent": "dringend",
    "display_today": "Heute",
    "display_tomorrow": "Morgen",
    "display_more": "+ {count} weitere",
    "display_subtasks": "{count} Unterpunkte",
    "display_subtask": "1 Unterpunkt",
    "display_show_subtask": "Unterpunkt auf- oder zuklappen",
    "display_show_subtasks": "{count} Unterpunkte auf- oder zuklappen",
    "display_prio_urgent": "Dringend",
    "display_prio_high": "Hoch",
    "display_prio_low": "Niedrig",
    "display_show_map": "Mindmap",
    "display_show_list": "Liste",
    "skill_here_is_map": "Hier ist die Mindmap {category}.",
    "skill_here_are_maps": "Hier sind deine Mindmaps.",
    "skill_map_words": "mindmap|mind map|mind-map|gedankenkarte",
    "skill_device_ends": "an|aus|ein|anschalten|ausschalten|einschalten",
    "skill_device_starts": "schalte|schalt",
    "skill_device_keep": "nicht|kein|keine|geht|ging|mehr|reparieren|prüfen|tauschen|kaufen",
    "skill_device_command": "Das klingt nach einem Gerätebefehl, den habe ich nicht notiert. Sag ihn bitte ohne Brainstorm.",
    "skill_show_words": "zeige|zeig|zeigt|anzeigen|öffne",
    "skill_list_words": "liste|listen|einträge|notizen|aufgaben",
    # "Was steht auf meiner Liste Alltag": a question about a list, no note
    "skill_read_question_starts": (
        "was steht|was ist|was gibt es|was gibts|was hab ich|was habe ich|"
        "was haben wir"
    ),
    "skill_read_question_fillers": (
        "noch|alles|so|auf|in|im|der|die|dem|den|meiner|meine|meinem|unserer|"
        "unsere|unserem|liste|kategorie|drauf|drin|darauf|darin"
    ),
}


def format_due(due: datetime, today: date) -> str:
    """Return a local due time the way a person says it."""
    clock = f"{due.hour} Uhr" if due.minute == 0 else f"{due.hour} Uhr {due.minute}"
    day = due.date()
    if day == today:
        return f"heute um {clock}"
    if day == today + timedelta(days=1):
        return f"morgen um {clock}"
    if day == today + timedelta(days=2):
        return f"übermorgen um {clock}"
    weekday = (
        "Montag",
        "Dienstag",
        "Mittwoch",
        "Donnerstag",
        "Freitag",
        "Samstag",
        "Sonntag",
    )[day.weekday()]
    return f"am {weekday}, den {day.day}.{day.month}., um {clock}"


def count_entries(count: int) -> str:
    """Return a number of entries the way a person says it."""
    if count == 1:
        return "einen Eintrag"
    words = {
        2: "zwei",
        3: "drei",
        4: "vier",
        5: "fünf",
        6: "sechs",
        7: "sieben",
        8: "acht",
        9: "neun",
        10: "zehn",
    }
    return f"{words.get(count, str(count))} Einträge"


# Waste types in calendar entries and their sign, more specific words first
WASTE_ICONS: tuple[tuple[str, str], ...] = (
    ("gelb", "🟡"),
    ("verpackung", "🟡"),
    ("wertstoff", "🟡"),
    # Labels of Waste Collection Schedule 3.0
    ("getränkekarton", "🟡"),
    ("plastik", "🟡"),
    ("bio", "🟤"),
    ("kompost", "🟤"),
    ("lebensmittel", "🟤"),
    ("papier", "🔵"),
    ("pappe", "🔵"),
    ("glas", "🟢"),
    ("grün", "🌿"),
    ("garten", "🌿"),
    ("laub", "🌿"),
    ("baum", "🎄"),
    ("sperr", "🛋️"),
    ("schadstoff", "☣️"),
    ("problemstoff", "☣️"),
    ("elektro", "🔌"),
    ("kleider", "👕"),
    ("textil", "👕"),
    ("metall", "🔩"),
    ("rest", "⚫"),
    ("haus", "⚫"),
)


_SEASONS = {
    "frühling": "spring",
    "frühjahr": "spring",
    "sommer": "summer",
    "herbst": "autumn",
    "winter": "winter",
}
_NEXT_UNITS = {"woche": "week", "monat": "month", "jahr": "year"}
# "ab März", "erst im Frühjahr", "nicht vor dem 3. April", "ab nächster Woche"
_RE_SNOOZE = re.compile(
    r"[,;]?\s*\b(?:erst\s+(?:ab|im|wieder\s+im)|ab|nicht\s+vor)\s+"
    r"(?:(?:dem|den|im|anfang)\s+)?"
    r"(?:"
    r"(?P<day>\d{1,2})\.\s*(?:(?P<month_name>" + "|".join(_MONTHS) + r")|"
    r"(?P<month_num>\d{1,2})\.(?P<year>\d{4})?)"
    r"|(?P<month>" + "|".join(_MONTHS) + r")"
    r"|(?P<season>" + "|".join(_SEASONS) + r")"
    r"|nächste[nmrs]?\s+(?P<unit>woche|monat|jahr)"
    r")(?!\w)\.?",
    re.IGNORECASE,
)


_RE_TEMPLATE = (
    re.compile(
        r"^(?:die |meine |unsere )?vorlage (?P<name>.+?)"
        r"(?: (?:anlegen|erstellen|holen|nehmen|benutzen|verwenden))?$"
    ),
    re.compile(
        r"^(?:die |meine |unsere )?(?P<name>.+?) aus (?:der |meiner |unserer )?vorlage"
        r"(?: (?:anlegen|erstellen|holen))?$"
    ),
    re.compile(
        r"^(?:(?:die|meine|unsere|eine|einen|ein|neue|neuen) )*(?P<name>.+?)"
        r" (?:anlegen|erstellen)$"
    ),
)


def template_names(text: str) -> list[str]:
    """Return the template names a sentence may ask for, the surest first."""
    spoken = " ".join(text.casefold().strip(" .!?").split())
    return [match["name"] for pattern in _RE_TEMPLATE if (match := pattern.match(spoken))]


_WEEKDAY_RULE = "|".join(_WEEKDAYS)
_REPEAT_PATTERNS = (
    RepeatPattern(
        re.compile(
            r"\b(?:alle\s+(?:2|zwei)\s+wochen|jede\s+zweite\s+woche|"
            r"zweiwöchentlich|vierzehntägig|14[- ]?tägig)\b",
            re.IGNORECASE,
        ),
        "biweekly",
    ),
    RepeatPattern(
        re.compile(
            r"\b(?:werktags|wochentags|jeden\s+werktag|(?:an\s+)?werktagen|"
            r"montags?\s+bis\s+freitags?)\b",
            re.IGNORECASE,
        ),
        "weekdays",
    ),
    RepeatPattern(
        re.compile(
            rf"\b(?:jede[nmrs]?|alle)\s+(?P<day>(?:{_WEEKDAY_RULE})"
            rf"(?:{_WEEKDAY_PARTS})?)\b",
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
            r"\b(?:täglich|(?:jeden|an\s+jedem)\s+tag|(?:jeden|jede(?=\s+nacht\b))\s+"
            r"(?P<part>morgen|vormittag|mittag|nachmittag|abend|nacht))\b",
            re.IGNORECASE,
        ),
        "daily",
    ),
    RepeatPattern(
        re.compile(r"\b(?:wöchentlich|jede\s+woche)\b", re.IGNORECASE), "weekly"
    ),
    RepeatPattern(
        re.compile(r"\b(?:monatlich|jeden\s+monat)\b", re.IGNORECASE), "monthly"
    ),
    RepeatPattern(
        re.compile(r"\b(?:jährlich|jedes\s+jahr)\b", re.IGNORECASE), "yearly"
    ),
)


def extract_repeat(
    text: str, now: datetime
) -> tuple[str | None, datetime | None, str]:
    """Find "jeden Montag Müll raus": the rule, the first date and the rest."""
    return extract_repeat_by(text, now, _REPEAT_PATTERNS, _parse_due)


def extract_snooze(text: str, now: datetime) -> tuple[date | None, str]:
    """Find "ab März" in a note: the day it comes back, and the rest of the note.

    Only words that name a later start are read; "am 3. März" stays a due date.
    """
    match = _RE_SNOOZE.search(text)
    if match is None:
        return None, text
    today = now.date()
    groups = {key: (value or "").lower() for key, value in match.groupdict().items()}
    wanted: date | None
    if groups["day"]:
        month = (
            _MONTHS.index(groups["month_name"]) + 1
            if groups["month_name"]
            else int(groups["month_num"])
        )
        year = int(groups["year"]) if groups["year"] else None
        wanted = (
            snooze_day(today, int(groups["day"]), month, year)
            if 1 <= month <= 12
            else None
        )
    elif groups["month"]:
        wanted = snooze_month(today, _MONTHS.index(groups["month"]) + 1)
    elif groups["season"]:
        wanted = snooze_month(today, SEASON_MONTHS[_SEASONS[groups["season"]]])
    else:
        wanted = snooze_next(today, _NEXT_UNITS[groups["unit"]])
    if wanted is None:
        return None, text
    rest = " ".join((text[: match.start()] + " " + text[match.end() :]).split())
    return (wanted, rest) if rest.strip(" ,.;") else (None, text)


PACK = LanguagePack(
    code="de",
    default_categories=tuple(DEFAULT_CATEGORIES),
    category_names={
        CATEGORY_HOME_GARDEN: "Haus & Garten",
        CATEGORY_SMARTHOME: "Smarthome",
        CATEGORY_PROJECTS: "Projekte",
        CATEGORY_DAILY: "Alltag",
        CATEGORY_BRAINSTORM: "Brainstorm",
    },
    category_aliases=CATEGORY_ALIASES,
    category_keywords=CATEGORY_KEYWORDS,
    extract_snooze=extract_snooze,
    extract_repeat=extract_repeat,
    template_names=template_names,
    and_word="und",
    category_stop_words=frozenset({"und", "der", "die", "das"}),
    alias_lead=(
        r"^(?:(?:für|fürs|im|in\s+der|in\s+dem|auf\s+der|auf\s+dem|am|beim|zum|zur)\s+"
        r"(?:den\s+|das\s+|die\s+|dem\s+)?)?"
    ),
    alias_tail=r"(:|\s+dass\s+|\s+ich\s+|\s+wir\s+|\s*,\s*|\s+)(.+)$",
    topic_pattern=re.compile(
        r"^(?:im\s+|in\s+|für\s+|beim\s+)?(?:projekt|thema|bereich)\s+"
        r"([a-zA-Z0-9äöüÄÖÜß\-_&]{2,30})(?::|\s+dass\s+|\s+ich\s+|\s+wir\s+|\s*,\s*|\s+)(.+)$",
        re.IGNORECASE,
    ),
    priority_prefixes=(
        (
            re.compile(
                r"^(?:dringend|sofort|eilig|asap|notfall|höchste\s+priorität|"
                r"prio\s+dringend|prio\s+sofort)(?::|\s+|,)\s*(.+)$",
                re.IGNORECASE,
            ),
            PRIORITY_URGENT,
        ),
        (
            re.compile(
                r"^(?:wichtig|hohe\s+priorität|priorität\s+hoch|prio\s+1|prio\s+hoch)"
                r"(?::|\s+|,)\s*(.+)$",
                re.IGNORECASE,
            ),
            PRIORITY_HIGH,
        ),
        (
            re.compile(
                r"^(?:niedrige\s+priorität|priorität\s+niedrig|prio\s+3|prio\s+niedrig|"
                r"wenn\s+zeit(?:\s+ist)?|später\s+mal|irgendwann|optional)"
                r"(?::|\s+|,)\s*(.+)$",
                re.IGNORECASE,
            ),
            PRIORITY_LOW,
        ),
        (
            re.compile(
                r"^(?:normale\s+priorität|mittlere\s+priorität|priorität\s+normal|"
                r"priorität\s+mittel|prio\s+2|prio\s+mittel)(?::|\s+|,)\s*(.+)$",
                re.IGNORECASE,
            ),
            PRIORITY_MEDIUM,
        ),
    ),
    clean_text=clean_and_format_idea_text,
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
        place_command=r"\b(?:bitte\s+)?erinnere?\s+mich\b",
        place_clause=(
            r"\bwenn\s+ich\s+(?:im|in\s+der|in|beim|bei|am)\s+"
            r"(?P<name>[^,!?]+?)\s+bin\b"
        ),
        me=("ich",),
        others=("sie", "er"),
        when=r"wenn",
        home=(
            r"(?:wieder\s+)?(?:nach\s+hause\s+komm\w*|heim\s?komm\w*|zu\s?hause\s+(?:bin|ist)"
            r"|daheim\s+(?:bin|ist))"
        ),
        place=r"(?:im|in\s+der|in|beim|bei|am)",
        place_lead=r"(?:im|in\s+der|in|beim|bei|am)",
        place_end=r"(?:\s+(?:bin|ist))?",
    ),
    skill_model=INTERACTION_MODEL,
    voice_prefixes=VOICE_PREFIXES,
    voice_suffixes=VOICE_SUFFIXES,
    shopping_list="einkaufsliste",
    grocery_words=(
        "einkauf", "einkäufe", "einkaufen", "einkaufsliste", "supermarkt",
        "brot", "brötchen", "milch", "eier", "butter", "käse", "joghurt", "obst",
        "gemüse", "salz", "pfeffer", "zucker", "mehl", "öl", "olivenöl", "essig",
        "gewürz", "gewürze",
    ),
    # Whole words, so "Wachteleier" still ends in "eier" and not in "leier"
    grocery_false_endings=(
        "feier", "schleier", "drehleier", "geier", "meier", "speier", "schreier",
        "befreier", "blutzucker", "abendbrot", "muttermilch",
    ),
    common_words=frozenset({
        "aber", "alle", "alles", "also", "auch", "bitte", "dann", "dass", "denn",
        "diese", "dieser", "dieses", "doch", "eine", "einem", "einen", "einer",
        "eines", "etwas", "für", "heute", "hier", "immer", "jetzt", "kann",
        "machen", "mehr", "morgen", "muss", "müssen", "nach", "nicht", "noch",
        "oder", "schon", "sein", "sich", "sind", "soll", "sollte", "über", "unter",
        "vielleicht", "wenn", "werden", "wieder", "wird",
    }),
    item_separators=("und", "sowie"),
    item_pairs=(
        "salz und pfeffer",
        "pfeffer und salz",
        "öl und essig",
        "essig und öl",
        "obst und gemüse",
        "brot und butter",
        "milch und honig",
        "frucht und gemüse",
        "süß und sauer",
    ),
    garden_words=("garten", "haus"),
    garden_match="garten",
    ai_cleanup_prompt=ai_cleanup_prompt,
    waste_icons=WASTE_ICONS,
    waste_prefixes=("abfuhr", "abholung", "leerung", "entsorgung", "termin"),
)

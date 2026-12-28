"""Tests for the texts of the dashboard cards."""
from __future__ import annotations

import json
from pathlib import Path
import re

WWW = Path(__file__).parents[1] / "custom_components/brainstorm/cards"
MANIFEST = Path(__file__).parents[1] / "custom_components/brainstorm/manifest.json"
USED = re.compile(r"""\bt\(\s*(?:"((?:[^"\\]|\\.)*)"|'((?:[^'\\]|\\.)*)')""")
CHOICE = re.compile(r"""t\(item\.access === "view" \? "([^"]+)" : "([^"]+)\"""")


def _dictionaries() -> dict[str, dict[str, str]]:
    """Return each card dictionary, keyed by language."""
    return {
        language: json.loads((WWW / "translations" / f"{language}.json").read_text("utf-8"))
        for language in ("en", "de", "nl")
    }


def _used_texts() -> set[str]:
    """Return every text the cards ask for."""
    used: set[str] = set()
    for card in (
        "brainstorm-card.js",
        "brainstorm-mindmap-card.js",
        "brainstorm-i18n.js",
        "brainstorm-onboarding.js",
        "brainstorm-mindmap-export.js",
        "brainstorm-mindmap-generate.js",
        "brainstorm-mindmap-present.js",
    ):
        source = (WWW / card).read_text("utf-8")
        for double, single in USED.findall(source):
            used.add(double.replace('\\"', '"') if double else single)
        for choice in CHOICE.findall(source):
            used.update(choice)
    return used


def test_every_card_text_has_a_translation() -> None:
    """Every card key has an English fallback."""
    keys = _used_texts()
    assert keys <= _dictionaries()["en"].keys()
    assert all(re.fullmatch(r"[a-z][a-z0-9_]*", key) for key in keys)


def test_no_unused_translations() -> None:
    """Translations of texts that are gone only mislead."""
    used = _used_texts()
    for language, dictionary in _dictionaries().items():
        assert set(dictionary) - used == set(), language


def test_translations_keep_their_values() -> None:
    """Each translation interpolates the same values as the English text."""
    dictionaries = _dictionaries()
    for language, dictionary in dictionaries.items():
        for key, translated in dictionary.items():
            assert sorted(re.findall(r"{(\w+)}", dictionaries["en"][key])) == sorted(
                re.findall(r"{(\w+)}", translated)
            ), (language, key)


def test_card_dictionaries_are_complete() -> None:
    """All three shipped locales cover every card key."""
    dictionaries = _dictionaries()
    for language, dictionary in dictionaries.items():
        assert dictionary.keys() == dictionaries["en"].keys(), language
        assert all(text.strip() for text in dictionary.values()), language


def test_cards_load_the_texts_of_their_own_version() -> None:
    """An old cached file with new cards would break them."""
    version = json.loads(MANIFEST.read_text("utf-8"))["version"]
    for card in (
        "brainstorm-card.js",
        "brainstorm-mindmap-card.js",
        "brainstorm-mindmap-export.js",
        "brainstorm-mindmap-generate.js",
        "brainstorm-mindmap-present.js",
    ):
        assert f'"./brainstorm-i18n.js?v={version}"' in (WWW / card).read_text("utf-8")


def test_cards_show_idea_texts_only_through_the_safe_formatter() -> None:
    """Texts and result notes are escaped and formatted in one place."""
    for card, name in (
        ("brainstorm-card.js", "item"),
        ("brainstorm-mindmap-card.js", "idea"),
    ):
        source = (WWW / card).read_text("utf-8")
        assert f"formatText({name}.text)" in source
        assert f"formatText({name}.result)" in source
        assert f"_escapeHtml({name}.result)" not in source
        assert f"_escapeHtml({name}.text)" not in source


def test_formatter_only_links_web_and_mail_addresses() -> None:
    """A javascript: or data: link must never become a link."""
    source = (WWW / "brainstorm-i18n.js").read_text("utf-8")
    assert '["http:", "https:", "mailto:"].includes(parsed.protocol)' in source
    assert 'rel="noopener noreferrer"' in source

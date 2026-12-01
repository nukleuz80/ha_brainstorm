"""Any text is read without an error (2.0)."""

from __future__ import annotations

import random

import pytest
from homeassistant.core import HomeAssistant

from custom_components.brainstorm.const import VALID_PRIORITIES

from .conftest import SetupEntry

PIECES = ["Milch", "kaufen", "morgen", "um", "10", "Uhr", "#einkauf", "!", "!!"]
PIECES += ["wichtig", "Liste", "Einkauf", "Projekte:", "dringend", "", " ", "\t"]
PIECES += ["😀", "ß", "ÄÖÜ", "<script>", "&amp;", "%", "\\", '"', "'", "1,5", "kg"]
PIECES += ["in", "der", "Kategorie", "Inbox", "high", "low", "#", "##", "@", "..."]
PIECES += ["tomorrow", "buy", "milk", "list", "shopping", "x" * 300, "\u200b"]


@pytest.mark.parametrize("language", ["de", "en"])
@pytest.mark.parametrize("spoken", [True, False])
async def test_random_text_is_always_read(
    hass: HomeAssistant, setup_entry: SetupEntry, language: str, spoken: bool
) -> None:
    """2000 random texts give text, a known category, tags and a priority."""
    entry = await setup_entry()
    store = entry.runtime_data
    await store.async_add_category("Einkauf")
    await store.async_add_category("Projekte")
    rnd = random.Random(f"{language}{spoken}")

    for _ in range(2000):
        text = " ".join(rnd.choice(PIECES) for _ in range(rnd.randint(0, 12)))
        explicit = rnd.choice([None, None, "Einkauf", "projekte", "Unbekannt", " "])
        priority = rnd.choice([None, None, "high", "Hoch", "quatsch"])

        clean, category, tags, prio = store.parse_text_and_category(
            text, explicit, priority, spoken=spoken, language=language
        )

        assert isinstance(clean, str), text
        assert isinstance(tags, list), text
        assert prio in VALID_PRIORITIES, (text, prio)
        if explicit not in ("Unbekannt",):
            assert category in store.categories, (text, explicit, category)

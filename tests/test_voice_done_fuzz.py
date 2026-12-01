"""Any spoken "done" gets a sound decision (2.0)."""

from __future__ import annotations

import random

import pytest

from custom_components.brainstorm import voice_dialog, voice_done
from custom_components.brainstorm.languages import get_pack

WORDS = ["Milch", "gekauft", "Zahnarzt", "erledigt", "angerufen", "Müll", "raus"]
WORDS += ["Liste", "Einkauf", "die", "das", "ich", "habe", "bought", "milk", "done"]
WORDS += ["called", "mum", "list", "shopping", "", "😀", "ß", "123", "x" * 80, "-"]
CATEGORIES = ["Inbox", "Einkauf", "Alltag", "Shopping"]
KINDS = {
    voice_done.KIND_DONE,
    voice_done.KIND_CONFIRM,
    voice_done.KIND_CHOOSE_ITEM,
    voice_done.KIND_CHOOSE_LIST,
    voice_done.KIND_NONE,
}


def _phrase(rnd: random.Random, most: int) -> str:
    return " ".join(rnd.choice(WORDS) for _ in range(rnd.randint(0, most)))


@pytest.mark.parametrize("language", ["de", "en"])
def test_random_speech_gets_a_sound_decision(language: str) -> None:
    """3000 random sentences against random lists never fail or mislead."""
    words = voice_dialog.done_words(get_pack(language))
    rnd = random.Random(language)

    for _ in range(3000):
        ideas = [
            {
                "id": f"i{number}",
                "text": _phrase(rnd, 5) or "Notiz",
                "category": rnd.choice(CATEGORIES),
                "status": "active",
            }
            for number in range(rnd.randint(0, 8))
        ]
        spoken = _phrase(rnd, 7)

        decision = voice_done.decide(ideas, spoken, CATEGORIES, words)

        assert decision.kind in KINDS, (spoken, decision)
        ids = {idea["id"] for idea in ideas}
        assert all(match.idea["id"] in ids for match in decision.matches)
        if decision.kind in (voice_done.KIND_DONE, voice_done.KIND_CONFIRM):
            assert len(decision.matches) == 1, (spoken, decision)
        if decision.kind == voice_done.KIND_CHOOSE_ITEM:
            assert 1 < len(decision.matches) <= voice_done.MAX_CHOICES
        if decision.category is not None:
            assert decision.category in CATEGORIES, (spoken, decision)

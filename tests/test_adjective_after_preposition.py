"""An adjective after a preposition stays lowercase in front of its noun (v1.30.7)."""
from __future__ import annotations

import pytest

from custom_components.brainstorm.languages.de import clean_and_format_idea_text


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("an alten fenstern arbeiten", "An alten Fenstern arbeiten"),
        ("an ganzen wörtern erkennen", "An ganzen Wörtern erkennen"),
        ("mit ganzen sätzen schreiben", "Mit ganzen Sätzen schreiben"),
        ("mit alten freunden treffen", "Mit alten Freunden treffen"),
        ("zu günstigen preisen kaufen", "Zu günstigen Preisen kaufen"),
        ("an kalten tagen lüften", "An kalten Tagen lüften"),
        ("mit kleinen kindern basteln", "Mit kleinen Kindern basteln"),
        ("mit neuen möbeln einrichten", "Mit neuen Möbeln einrichten"),
        # Unchanged: a known noun after the adjective, a noun after a preposition
        ("mit neuen batterien testen", "Mit neuen Batterien testen"),
        ("mit hammer und nagel", "Mit Hammer und Nagel"),
        ("in garage aufräumen", "In Garage aufräumen"),
        ("an „alten fenstern“ arbeiten", "An „alten Fenstern“ arbeiten"),
        # A verb at the end is no dative plural, though 'spiel' is a noun
        ("mit anderen spielen", "Mit Anderen spielen"),
        ("mit anderen arbeiten", "Mit Anderen arbeiten"),
        ("mit kleinen spielen", "Mit Kleinen spielen"),
    ],
)
def test_adjective_after_preposition(raw: str, expected: str) -> None:
    """'an alten fenstern' keeps the adjective small and the dative plural big."""
    assert clean_and_format_idea_text(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (
            "„Ja, mehr Details“ zu aktuellen Fragen ohne Websuche",
            "„Mehr Details“ zu aktuellen Fragen ohne Websuche",
        ),
        # A comma after a closing quote stays
        ("Buch „Faust“, Band 2 kaufen", "Buch „Faust“, Band 2 kaufen"),
        ('"Faust", Band 2 kaufen', '"Faust", Band 2 kaufen'),
    ],
)
def test_filler_after_opening_quote_takes_its_comma(raw: str, expected: str) -> None:
    """A removed filler right after a quote mark leaves no lone comma behind."""
    assert clean_and_format_idea_text(raw) == expected

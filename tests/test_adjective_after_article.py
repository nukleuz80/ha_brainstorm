"""An adjective between preposition + article and its noun stays small (v1.30.19)."""

from __future__ import annotations

import pytest

from custom_components.brainstorm.languages.de import clean_and_format_idea_text


@pytest.mark.parametrize(
    ("spoken", "expected"),
    [
        ("über den langsamen fallback nachdenken", "Über den langsamen Fallback nachdenken"),
        ("mit dem neuen auto fahren", "Mit dem neuen Auto fahren"),
        ("zu der günstigen werkstatt bringen", "Zu der günstigen Werkstatt bringen"),
        ("in die alte garage stellen", "In die alte Garage stellen"),
        ("auf dem großen tisch ablegen", "Auf dem großen Tisch ablegen"),
    ],
)
def test_adjective_after_preposition_and_article(spoken: str, expected: str) -> None:
    assert clean_and_format_idea_text(spoken) == expected


@pytest.mark.parametrize(
    ("spoken", "expected"),
    [
        # Nouns that end like an adjective stay nouns
        ("auf den teller legen", "Auf den Teller legen"),
        ("in den keller bringen", "In den Keller bringen"),
        # An adjective without a word after it is used as a noun
        ("für die kleinen", "Für die Kleinen"),
        ("mit der zahnbürste putzen", "Mit der Zahnbürste putzen"),
    ],
)
def test_nouns_after_preposition_and_article_stay_capitalized(
    spoken: str, expected: str
) -> None:
    assert clean_and_format_idea_text(spoken) == expected


@pytest.mark.parametrize(
    ("spoken", "expected"),
    [
        # Review of v1.30.19: adjectives used as nouns before other words
        ("für die kleinen etwas kaufen", "Für die Kleinen etwas kaufen"),
        ("mit dem neuen zusammen kochen", "Mit dem Neuen zusammen kochen"),
        ("über das neue nachdenken und planen", "Über das Neue nachdenken und planen"),
        ("zu dem großen und kleinen tisch", "Zu dem Großen und kleinen Tisch"),
        # Two adjectives in a row
        ("mit dem großen roten auto fahren", "Mit dem großen roten Auto fahren"),
        # A comma ends the phrase
        ("über die neuen, fallback nachdenken", "Über die Neuen, fallback nachdenken"),
    ],
)
def test_review_cases(spoken: str, expected: str) -> None:
    assert clean_and_format_idea_text(spoken) == expected

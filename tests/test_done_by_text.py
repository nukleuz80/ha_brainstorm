"""Tick off by text for shortcuts, NFC tags and automations (2.0)."""

from __future__ import annotations

from typing import Any

import pytest
import voluptuous as vol
from homeassistant.core import Context, HomeAssistant

from custom_components.brainstorm import voice_dialog, voice_done
from custom_components.brainstorm.const import DOMAIN
from custom_components.brainstorm.languages.de import PACK as GERMAN

from .conftest import SetupEntry


async def _done(hass: HomeAssistant, text: str) -> dict:
    return await hass.services.async_call(
        DOMAIN,
        "done_by_text",
        {"text": text, "language": "de"},
        blocking=True,
        return_response=True,
    )


async def test_clear_match_is_ticked_off(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """'Milch gekauft' ticks off the milk and says so."""
    entry = await setup_entry()
    store = entry.runtime_data
    milk = await store.async_add_idea("Milch", category="Einkauf")
    await store.async_add_idea("Hafermilch", category="Einkauf")

    response = await _done(hass, "Milch gekauft")

    assert response["result"] == "done"
    assert response["idea"]["id"] == milk["id"]
    assert response["speech"] == "Erledigt: Milch."
    assert store.get_idea(milk["id"])["status"] == "completed"


async def test_unclear_match_ticks_off_nothing(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Nobody can answer a question here: nothing changes, the candidates return."""
    entry = await setup_entry()
    store = entry.runtime_data
    await store.async_add_idea("Zahnarzt anrufen", category="Alltag")
    await store.async_add_idea("Zahnarzt bezahlen", category="Alltag")

    response = await _done(hass, "Zahnarzt erledigt")

    assert response["result"] == "ask"
    assert response["speech"].endswith("?")
    assert {c["text"] for c in response["candidates"]} == {
        "Zahnarzt anrufen",
        "Zahnarzt bezahlen",
    }
    assert all(idea["status"] == "active" for idea in store.ideas)


async def test_nothing_found(hass: HomeAssistant, setup_entry: SetupEntry) -> None:
    """A sentence that fits nothing says so."""
    await setup_entry()

    response = await _done(hass, "Quatschwort erledigt")

    assert response["result"] == "none"
    assert response["speech"] == "Zu Quatschwort habe ich nichts gefunden."


def test_trim_filler_keeps_the_middle() -> None:
    """Only the ends lose their filler words."""
    words = voice_dialog.done_words(GERMAN)

    assert voice_done.trim_filler("ich habe E-Mail an Bernd erledigt", words) == (
        "E-Mail an Bernd"
    )
    assert voice_done.trim_filler("erledigt", words) == ""
    assert voice_done.trim_filler("Quatschwort rausgebracht", words) == "Quatschwort"
    assert voice_done.trim_filler("Bericht", words) == "Bericht"


async def test_guesses_tick_off_nothing(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """'Angerufen' alone or 'Gericht anrufen' only ask: nothing changes."""
    entry = await setup_entry()
    store = entry.runtime_data
    bank = await store.async_add_idea("Bank anrufen", category="Alltag")

    for text in ("angerufen", "Gericht anrufen"):
        response = await _done(hass, text)

        assert response["result"] == "ask"
        assert store.get_idea(bank["id"])["status"] == "active"


@pytest.mark.parametrize("text", ["erledigt", "   "])
async def test_naming_nothing_says_how_it_works(
    hass: HomeAssistant, setup_entry: SetupEntry, text: str
) -> None:
    """A lone 'erledigt' gets the help text instead of 'Zu ? …'."""
    await setup_entry()

    response = await _done(hass, text)

    assert response["result"] == "none"
    assert "Milch erledigt" in response["speech"]


async def test_a_whole_document_is_refused(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """More than 500 characters is no spoken sentence."""
    await setup_entry()

    with pytest.raises(vol.Invalid):
        await _done(hass, "Milch " * 100)


async def test_private_entries_of_others_stay_open(
    hass: HomeAssistant, setup_entry: SetupEntry, hass_admin_user: Any
) -> None:
    """With privacy, a person cannot tick off someone else's private entry."""
    other = await hass.auth.async_create_user("Gast")
    entry = await setup_entry(
        options={"privacy_enabled": True, "privacy_owner": other.id}
    )
    store = entry.runtime_data
    milk = await store.async_add_idea("Milch", category="Einkauf")
    store.get_idea(milk["id"])["owner"] = other.id

    response = await hass.services.async_call(
        DOMAIN,
        "done_by_text",
        {"text": "Milch gekauft", "language": "de"},
        blocking=True,
        return_response=True,
        context=Context(user_id=hass_admin_user.id),
    )

    assert response["result"] == "none"
    assert "Milch" not in str(response.get("candidates", ""))
    assert store.get_idea(milk["id"])["status"] == "active"


async def test_without_a_user_privacy_still_applies(
    hass: HomeAssistant, setup_entry: SetupEntry, hass_admin_user: Any
) -> None:
    """An automation or NFC tag acts as the voice owner, not as everybody."""
    owner = await hass.auth.async_create_user("Besitzer")
    entry = await setup_entry(
        options={"privacy_enabled": True, "privacy_owner": owner.id}
    )
    store = entry.runtime_data
    secret = await store.async_add_idea("Arzt anrufen", category="Alltag")
    store.get_idea(secret["id"])["owner"] = hass_admin_user.id
    own = await store.async_add_idea("Milch", category="Einkauf")
    store.get_idea(own["id"])["owner"] = owner.id

    hidden = await _done(hass, "Arzt erledigt")
    mine = await _done(hass, "Milch gekauft")

    assert hidden["result"] == "none"
    assert "Arzt" not in str(hidden.get("candidates", ""))
    assert store.get_idea(secret["id"])["status"] == "active"
    assert mine["result"] == "done"

"""Tests for the connection to the user's own Alexa skill."""
from __future__ import annotations

import asyncio
from datetime import timedelta
import io
import json
import re
from pathlib import Path
from typing import Any
from unittest.mock import patch

from homeassistant.components import persistent_notification
from homeassistant.core import Context, HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DATA_ENTITY_SOURCE
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.typing import ClientSessionGenerator

from custom_components.brainstorm import alexa_display
from custom_components.brainstorm import alexa_skill
from custom_components.brainstorm.languages import get_pack
from custom_components.brainstorm.languages.de import PACK as GERMAN
from custom_components.brainstorm.languages.en import PACK as ENGLISH
from custom_components.brainstorm.alexa_skill import (
    clean_voice_text,
    names_shopping_list,
)
from custom_components.brainstorm.const import OVERVIEW_ENTITY_ID
from custom_components.brainstorm.reminders import ReminderRequest

from .conftest import SetupEntry

SKILL_ID = "amzn1.ask.skill.mine"
DEVICE_ID = "amzn1.ask.device.kitchen"
ECHO_NAME = "Echo Show Küche"
ECHO_ENTITY = "media_player.echo_show_kuche"


async def _setup_skill(
    hass: HomeAssistant, setup_entry: SetupEntry, voice_mode: str = "skill"
) -> Any:
    """Set up the integration in a voice mode."""
    assert await async_setup_component(hass, "http", {})
    return await setup_entry(options={"voice_mode": voice_mode})


async def _post(
    hass_client_no_auth: ClientSessionGenerator, entry: Any, payload: Any
) -> Any:
    """Call the secret webhook without any authentication, like the skill does."""
    client = await hass_client_no_auth()
    skill = entry.runtime_data.alexa_skill
    return await client.post(f"/api/webhook/{skill._webhook_id}", json=payload)  # noqa: SLF001


async def test_skill_stores_idea_and_answers(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that an idea is stored and Alexa gets one answer."""
    entry = await _setup_skill(hass, setup_entry)

    response = await _post(
        hass_client_no_auth,
        entry,
        {"application_id": SKILL_ID, "text": "wir brauchen neue blumenerde"},
    )

    assert response.status == 200
    assert (await response.json())["speech"].startswith(("Saved", "Gespeichert"))
    ideas = [i for i in entry.runtime_data.ideas if i["source"] == "alexa_skill"]
    assert len(ideas) == 1
    assert entry.runtime_data.alexa_skill.is_linked
    assert entry.runtime_data.alexa_skill.last_request["text"] == ideas[0]["text"]


async def test_skill_puts_the_shopping_list_into_its_category(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that "Toast auf die Einkaufsliste" lands in the shopping category."""
    entry = await _setup_skill(hass, setup_entry)
    store = entry.runtime_data
    await store.async_set_categories([*store.categories, "Einkauf"])

    response = await _post(
        hass_client_no_auth,
        entry,
        {"application_id": SKILL_ID, "text": "Toast auf die Einkaufsliste"},
    )

    assert response.status == 200
    idea = next(i for i in store.ideas if i["source"] == "alexa_skill")
    assert (idea["text"], idea["category"]) == ("Toast", "Einkauf")


async def test_skill_splits_several_items_for_the_shopping_list(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that "Butter und Eier auf die Einkaufsliste" becomes two entries."""
    entry = await _setup_skill(hass, setup_entry)
    store = entry.runtime_data

    response = await _post(
        hass_client_no_auth,
        entry,
        {
            "application_id": SKILL_ID,
            "text": "setze Butter und Eier auf die Einkaufsliste",
        },
    )

    assert response.status == 200
    ideas = [i for i in store.ideas if i["source"] == "alexa_skill"]
    assert sorted(i["text"] for i in ideas) == ["Butter", "Eier"]
    assert {i["device"] for i in ideas} == {ideas[0]["device"]}


async def test_other_skill_is_rejected(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that only the first skill stays linked."""
    entry = await _setup_skill(hass, setup_entry)
    await _post(hass_client_no_auth, entry, {"application_id": SKILL_ID, "text": "abc def"})

    response = await _post(
        hass_client_no_auth, entry, {"application_id": "other", "text": "boese idee"}
    )

    assert response.status == 403
    assert not [i for i in entry.runtime_data.ideas if i["text"].lower() == "boese idee"]


async def test_invalid_requests_are_rejected(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test bad payloads, which must not link a skill either."""
    entry = await _setup_skill(hass, setup_entry)

    for payload in ([], {"text": "abc"}, {"application_id": SKILL_ID}):
        response = await _post(hass_client_no_auth, entry, payload)
        assert response.status == 400
    assert not entry.runtime_data.alexa_skill.is_linked


async def test_text_is_limited_and_empty_text_fails_cleanly(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test long and useless texts."""
    entry = await _setup_skill(hass, setup_entry)

    await _post(hass_client_no_auth, entry, {"application_id": SKILL_ID, "text": "x" * 900})
    assert all(len(i["text"]) <= 500 for i in entry.runtime_data.ideas)

    count = len(entry.runtime_data.ideas)
    response = await _post(hass_client_no_auth, entry, {"application_id": SKILL_ID, "text": "  "})
    assert response.status == 200
    assert not (await response.json())["speech"].startswith(("Saved", "Gespeichert"))
    assert len(entry.runtime_data.ideas) == count


async def test_native_mode_keeps_webhook_closed(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that the default mode accepts nothing from a skill."""
    assert await async_setup_component(hass, "http", {})
    entry = await setup_entry()
    assert hass.states.get(OVERVIEW_ENTITY_ID).attributes["voice_mode"] == "native"

    response = await _post(
        hass_client_no_auth, entry, {"application_id": SKILL_ID, "text": "abc def"}
    )

    assert await response.text() == ""
    assert not entry.runtime_data.ideas


async def test_reload_keeps_secret_and_unload_closes_webhook(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test the webhook lifecycle."""
    entry = await _setup_skill(hass, setup_entry)
    secret = entry.runtime_data.alexa_skill._webhook_id  # noqa: SLF001
    await _post(hass_client_no_auth, entry, {"application_id": SKILL_ID, "text": "abc def"})

    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    skill = entry.runtime_data.alexa_skill
    assert skill._webhook_id == secret  # noqa: SLF001
    assert skill.is_linked
    response = await _post(
        hass_client_no_auth, entry, {"application_id": "other", "text": "abc def"}
    )
    assert response.status == 403

    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_client_no_auth()
    response = await client.post(f"/api/webhook/{secret}", json={})
    assert await response.text() == ""


async def test_options_flow_shows_code_and_resets(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test choosing the mode, getting the code and replacing the secret."""
    hass.config.external_url = "https://home.example.org"
    assert await async_setup_component(hass, "http", {})
    entry = await setup_entry()
    old_secret = entry.runtime_data.alexa_skill._webhook_id  # noqa: SLF001

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "alexa_skill"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"voice_mode": "both"}
    )
    assert result["step_id"] == "alexa_skill_setup"
    fields = {str(k): k for k in result["data_schema"].schema}
    code = fields["skill_code"].description["suggested_value"]
    assert f'"https://home.example.org/api/webhook/{old_secret}"' in code
    assert "CaptureIdeaIntent" in fields["interaction_model"].description["suggested_value"]

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"reset_skill": True, "skill_code": code}
    )
    assert result["type"] is FlowResultType.MENU
    await hass.async_block_till_done()

    assert entry.options["voice_mode"] == "both"
    assert "skill_code" not in entry.options
    assert entry.runtime_data.alexa_skill._webhook_id != old_secret  # noqa: SLF001
    assert hass.states.get(OVERVIEW_ENTITY_ID).attributes["voice_mode"] == "both"


async def test_options_flow_without_public_url(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Test that a missing public address is explained instead of failing."""
    assert await async_setup_component(hass, "http", {})
    entry = await setup_entry()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "alexa_skill"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"voice_mode": "skill"}
    )

    assert result["errors"] == {"base": "no_public_url"}
    assert "skill_code" not in {str(k) for k in result["data_schema"].schema}


async def _open_skill_setup(hass: HomeAssistant, entry: Any) -> dict[str, Any]:
    """Open the setup step of the options flow."""
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "alexa_skill"}
    )
    return await hass.config_entries.options.async_configure(
        result["flow_id"], {"voice_mode": "skill"}
    )


async def test_options_flow_uses_home_assistant_cloud_address(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Test that a Home Assistant Cloud address is enough for the skill."""
    assert await async_setup_component(hass, "http", {})
    entry = await setup_entry()

    with patch(
        "homeassistant.helpers.network._get_cloud_url",
        return_value="https://abc.ui.nabu.casa",
    ):
        result = await _open_skill_setup(hass, entry)

    assert not result["errors"]
    secret = entry.runtime_data.alexa_skill._webhook_id  # noqa: SLF001
    fields = {str(k): k for k in result["data_schema"].schema}
    code = fields["skill_code"].description["suggested_value"]
    assert f'"https://abc.ui.nabu.casa/api/webhook/{secret}"' in code


async def test_options_flow_rejects_unencrypted_address(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Test that the secret address is never offered without HTTPS."""
    hass.config.external_url = "http://home.example.org"
    assert await async_setup_component(hass, "http", {})
    entry = await setup_entry()

    result = await _open_skill_setup(hass, entry)

    assert result["errors"] == {"base": "no_public_url"}


def _run_skill_code(
    reply: bytes | Exception,
    request_data: dict[str, Any] | None = None,
    interfaces: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], list[Any]]:
    """Run the generated skill code like Alexa would, with a fake network."""
    from custom_components.brainstorm.alexa_skill import SKILL_CODE_TEMPLATE  # noqa: PLC0415

    namespace: dict[str, Any] = {}
    code = SKILL_CODE_TEMPLATE.replace("__WEBHOOK_URL__", "https://home.example.org/x")
    exec(code, namespace)  # noqa: S102
    requests: list[Any] = []

    def fake_urlopen(request: Any, timeout: int) -> Any:
        requests.append(request)
        if isinstance(reply, Exception):
            raise reply
        return io.BytesIO(reply)

    event = {
        "context": {
            "System": {
                "application": {"applicationId": SKILL_ID},
                "device": {
                    "deviceId": DEVICE_ID,
                    "supportedInterfaces": interfaces or {},
                },
            }
        },
        "request": {"locale": "de-DE"}
        | (
            request_data
            or {
                "type": "IntentRequest",
                "intent": {
                    "name": "CaptureIdeaIntent",
                    "slots": {"text": {"value": "kellerlicht dimmen"}},
                },
            }
        ),
    }
    with patch("urllib.request.urlopen", fake_urlopen):
        return namespace["lambda_handler"](event, None), requests


def test_skill_code_explains_help_itself() -> None:
    """Test that help is answered without Home Assistant."""
    result, requests = _run_skill_code(
        b"", {"type": "IntentRequest", "intent": {"name": "AMAZON.HelpIntent"}}
    )

    assert requests == []
    assert result["response"]["outputSpeech"]["text"] == GERMAN.messages["skill_help"]
    assert result["response"]["shouldEndSession"] is False


def test_skill_code_hands_unknown_sentences_to_home_assistant() -> None:
    """Test that a sentence Alexa could not place goes to Home Assistant."""
    result, requests = _run_skill_code(
        json.dumps({"speech": "Gespeichert."}).encode(),
        {"type": "IntentRequest", "intent": {"name": "AMAZON.FallbackIntent"}},
    )

    assert json.loads(requests[0].data)["action"] == "fallback"
    assert result["response"]["outputSpeech"]["text"] == "Gespeichert."


def test_skill_model_has_natural_sentences() -> None:
    """Test that the model takes sentences people say without a command word."""
    model = GERMAN.skill_model["interactionModel"]["languageModel"]
    samples = {
        intent["name"]: intent["samples"] for intent in model["intents"]
    }
    for sample in ("wir brauchen {text}", "nokia {text}", "dass {text}"):
        assert sample in samples["CaptureIdeaIntent"]
    assert "zeige mir die liste {category}" in samples["ShowIdeasIntent"]
    assert "erinnere mich am {text}" in samples["ReminderIntent"]
    every = [s for intent in samples.values() for s in intent]
    assert len(every) == len(set(every))


def test_skill_code_speaks_answer_from_home_assistant() -> None:
    """Test that the generated code forwards the text and speaks the reply."""
    result, requests = _run_skill_code(b'{"speech": "Gespeichert."}')

    assert result["response"]["outputSpeech"]["text"] == "Gespeichert."
    assert json.loads(requests[0].data) == _capture_payload(
        display=False, locale="de-DE", request_id=None
    )


@pytest.mark.parametrize(
    ("spoken", "expected"),
    [
        ("kellerlicht dimmen", "kellerlicht dimmen"),
        # The category parser needs the preposition to see a list name
        ("für den garten tomaten düngen", "für den garten tomaten düngen"),
        ("testidee zwei auf meine to do liste", "testidee zwei"),
        ("ein buch auf die liste", "ein buch"),
        ("erinnere mich an den müll", "den müll"),
        ("neue idee kaffee kochen", "kaffee kochen"),
        # A comma or colon after the command word (v1.28.1)
        ("Merke dir, dass ich Reifen wechseln muss", "dass ich Reifen wechseln muss"),
        ("Merke dir , dass ich Reifen wechseln muss", "dass ich Reifen wechseln muss"),
        ("Notiere: Fenster putzen", "Fenster putzen"),
        ("Idee: Hochbeet bauen", "Hochbeet bauen"),
        # "schreib auf die Einkaufsliste" names the list like "setz auf" (v1.28.1)
        ("Schreib auf die Einkaufsliste zwei Packungen Kaffee", "zwei Packungen Kaffee"),
        ("schreibe auf meine einkaufsliste milch", "milch"),
        ("pack auf die einkaufsliste butter", "butter"),
        ("schreib auf die liste milch", "milch"),
        ("schreib auf die to-do-liste steuer", "steuer"),
        ("pack auf die liste brot", "brot"),
        # A word that only starts like a command stays
        ("merkel zitat suchen", "merkel zitat suchen"),
        ("ideenbuch kaufen", "ideenbuch kaufen"),
    ],
)
def test_clean_voice_text(spoken: str, expected: str) -> None:
    """Test that spoken text is cleaned like in the native capture."""
    assert clean_voice_text(spoken, GERMAN) == expected


def test_written_shopping_list_command_counts_as_shopping_list() -> None:
    """Test that "schreib auf die Einkaufsliste" picks the shopping list (v1.28.1)."""
    spoken = "Schreib auf die Einkaufsliste zwei Packungen Kaffee"
    assert names_shopping_list(spoken, clean_voice_text(spoken, GERMAN), GERMAN)


def _add_echo(hass: HomeAssistant, entity_id: str = ECHO_ENTITY, name: str = ECHO_NAME) -> None:
    """Add a media player that looks like one from Alexa Media."""
    hass.states.async_set(entity_id, "idle", {"friendly_name": name})
    hass.data.setdefault(DATA_ENTITY_SOURCE, {})[entity_id] = {
        "domain": "alexa_media",
        "custom_component": True,
    }


def _alexa_event(
    hass: HomeAssistant,
    summary: str,
    name: str = ECHO_NAME,
    response: str | None = None,
) -> None:
    """Fire the event Alexa Media sends for a spoken sentence."""
    data = {"name": name, "summary": summary}
    if response is not None:
        data["response"] = response
    hass.bus.async_fire("alexa_media_last_called_event", data)


def _capture_payload(text: str = "kellerlicht dimmen", **extra: Any) -> dict[str, Any]:
    """Return what the skill sends for a spoken idea."""
    return {
        "application_id": SKILL_ID,
        "device_id": DEVICE_ID,
        "text": text,
        "action": "capture",
    } | extra


async def test_echo_known_before_idea_is_stored(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that the first request waits for the Echo and later ones do not."""
    entry = await _setup_skill(hass, setup_entry)
    _add_echo(hass)
    client = await hass_client_no_auth()
    url = f"/api/webhook/{entry.runtime_data.alexa_skill._webhook_id}"  # noqa: SLF001

    request = asyncio.create_task(client.post(url, json=_capture_payload()))
    await asyncio.sleep(0.05)
    assert not entry.runtime_data.ideas
    _alexa_event(hass, "sage brainstorm notiere kellerlicht dimmen")
    assert (await request).status == 200
    assert entry.runtime_data.ideas[0]["device"] == ECHO_NAME

    # Now known: answers at once, even though Alexa has not reported anything
    with patch.object(alexa_skill, "DEVICE_WAIT_SECONDS", 0):
        await client.post(url, json=_capture_payload("rosen schneiden"))
    await hass.async_block_till_done()
    rosen = [i for i in entry.runtime_data.ideas if "rosen" in i["text"].lower()]
    assert rosen[0]["device"] == ECHO_NAME


async def test_alexa_event_before_request_is_used(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that the history entry may arrive before the skill's request."""
    entry = await _setup_skill(hass, setup_entry)
    _add_echo(hass)
    _alexa_event(hass, "sage brainstorm notiere kellerlicht dimmen")

    with patch.object(alexa_skill, "DEVICE_WAIT_SECONDS", 0):
        await _post(hass_client_no_auth, entry, _capture_payload())

    assert entry.runtime_data.ideas[0]["device"] == ECHO_NAME


async def test_late_echo_is_added_and_idea_never_lost(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that a slow Alexa history saves the idea and fills in the Echo later."""
    entry = await _setup_skill(hass, setup_entry)
    _add_echo(hass)

    with patch.object(alexa_skill, "DEVICE_WAIT_SECONDS", 0):
        response = await _post(hass_client_no_auth, entry, _capture_payload())
    assert (await response.json())["speech"]
    assert not entry.runtime_data.ideas[0].get("device")

    _alexa_event(hass, "sage brainstorm notiere kellerlicht dimmen")
    await hass.async_block_till_done()
    assert entry.runtime_data.ideas[0]["device"] == ECHO_NAME
    assert entry.runtime_data.alexa_skill._devices[DEVICE_ID]["entity_id"] == ECHO_ENTITY  # noqa: SLF001


async def test_echo_arriving_during_capture_is_added_to_the_idea(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """A history event can arrive while saving the idea after the Echo wait."""
    entry = await _setup_skill(hass, setup_entry)
    _add_echo(hass)
    store = entry.runtime_data
    add_idea = store.async_add_idea

    async def add_with_history(**kwargs: Any) -> dict[str, Any]:
        assert kwargs["device"] is None
        _alexa_event(hass, "sage brainstorm notiere kellerlicht dimmen")
        await asyncio.sleep(0)
        assert not store.alexa_skill._pending
        return await add_idea(**kwargs)

    with (
        patch.object(alexa_skill, "DEVICE_WAIT_SECONDS", 0),
        patch.object(store, "async_add_idea", side_effect=add_with_history),
    ):
        response = await _post(hass_client_no_auth, entry, _capture_payload())
    assert response.status == 200
    await hass.async_block_till_done()

    assert store.ideas[0]["device"] == ECHO_NAME
    assert store.alexa_skill.last_request["device"] == ECHO_NAME
    assert store.alexa_skill.last_unknown_device is None


async def test_unrelated_sentence_is_not_learned(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that another person's sentence cannot set the wrong Echo."""
    entry = await _setup_skill(hass, setup_entry)
    _add_echo(hass)

    with patch.object(alexa_skill, "DEVICE_WAIT_SECONDS", 0):
        await _post(hass_client_no_auth, entry, _capture_payload())
    _alexa_event(hass, "licht aus", name="Anderer Echo")
    _alexa_event(hass, "sage brainstorm notiere etwas anderes", name="Anderer Echo")
    await hass.async_block_till_done()

    assert not entry.runtime_data.ideas[0].get("device")
    assert not entry.runtime_data.alexa_skill._devices  # noqa: SLF001


async def test_echo_selection_applies_to_skill(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that an Echo outside the selection is ignored silently."""
    assert await async_setup_component(hass, "http", {})
    entry = await setup_entry(
        options={"voice_mode": "skill", "allowed_echos": ["media_player.other"]}
    )
    _add_echo(hass)
    _alexa_event(hass, "sage brainstorm notiere kellerlicht dimmen")

    response = await _post(hass_client_no_auth, entry, _capture_payload())

    assert await response.json() == {"silent": True}
    assert not entry.runtime_data.ideas

    response = await _post(
        hass_client_no_auth, entry, _capture_payload("kellerlicht dimmen nein stopp")
    )
    assert await response.json() == {"silent": True}


async def test_list_question_reads_the_list_instead_of_noting_it(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """"Was steht auf meiner Liste Alltag" reads the list (v1.30.22).

    03.12.: Alexa sent the question as free text and it became a note in
    the list it asked about.
    """
    entry = await _setup_skill(hass, setup_entry)
    store = entry.runtime_data
    await store.async_add_idea("rosen schneiden", category="Alltag")
    await store.async_add_idea("licht dimmen", category="Projekte")

    for sentence in (
        "was steht auf meiner liste alltag",
        "Was steht auf der Liste Alltag?",
        "was steht noch auf alltag drauf",
        "was ist auf meiner alltag liste",
        "was gibt es in alltag",
        "was gibt’s auf alltag",
    ):
        response = await _post(
            hass_client_no_auth, entry, {"application_id": SKILL_ID, "text": sentence}
        )
        speech = (await response.json())["speech"]
        assert "Alltag" in speech, sentence
        assert "Projekte" not in speech, sentence
    assert len(store.ideas) == 2

    # The default list with "&", spoken with "und"
    await store.async_add_idea("hecke schneiden", category="Haus & Garten")
    response = await _post(
        hass_client_no_auth,
        entry,
        {"application_id": SKILL_ID, "text": "was steht auf haus und garten"},
    )
    assert "hecke" in (await response.json())["speech"].lower()
    assert len(store.ideas) == 3

    # Asking about "my list" without a name gives the overview
    response = await _post(
        hass_client_no_auth,
        entry,
        {"application_id": SKILL_ID, "text": "was steht auf meiner liste"},
    )
    assert (await response.json())["speech"].startswith("Du hast 3 Einträge")
    assert len(store.ideas) == 3

    # A buffered question is no longer heard by anyone: it stays a note
    await _post(
        hass_client_no_auth,
        entry,
        {"application_id": SKILL_ID, "text": "was steht auf alltag", "buffered": True},
    )
    assert len(store.ideas) == 4

    # A sentence that only looks like it, or names no list, stays a note
    for sentence in (
        "was steht auf dem plan für samstag klären",
        "was steht auf meiner liste urlaub",
    ):
        await _post(
            hass_client_no_auth, entry, {"application_id": SKILL_ID, "text": sentence}
        )
    assert len(store.ideas) == 6


def test_english_list_question() -> None:
    """"What's on my list garden" is a question in English too."""
    categories = ["Garden", "Shopping list", "Home & Garden"]
    ask = alexa_skill.read_question
    assert ask("what's on my list garden", categories, ENGLISH) == (True, "Garden")
    assert ask("what is on the shopping list", categories, ENGLISH) == (
        True,
        "Shopping list",
    )
    assert ask("whats on home and garden", categories, ENGLISH) == (
        True,
        "Home & Garden",
    )
    assert ask("what's on my list", categories, ENGLISH) == (True, None)
    assert ask("what's on tv tonight", categories, ENGLISH) == (False, None)
    assert ask("what's on", categories, ENGLISH) == (False, None)


async def test_read_ideas_and_menu(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test the spoken announcement and the main menu of the native flow."""
    entry = await _setup_skill(hass, setup_entry)
    await entry.runtime_data.async_add_idea("rosen schneiden", category="Alltag")
    await entry.runtime_data.async_add_idea("licht dimmen", category="Projekte")

    response = await _post(
        hass_client_no_auth,
        entry,
        {"application_id": SKILL_ID, "action": "read", "text": "alltag"},
    )
    speech = (await response.json())["speech"]
    assert "Alltag" in speech
    assert "Projekte" not in speech

    response = await _post(
        hass_client_no_auth, entry, {"application_id": SKILL_ID, "action": "read"}
    )
    overview = await response.json()
    assert overview["speech"].startswith("Du hast 2 Einträge")
    assert "rosen" not in overview["speech"].lower()
    assert overview["end_session"] is False

    response = await _post(
        hass_client_no_auth, entry, {"application_id": SKILL_ID, "action": "read_all"}
    )
    assert "Projekte" in (await response.json())["speech"]

    response = await _post(
        hass_client_no_auth, entry, {"application_id": SKILL_ID, "action": "launch"}
    )
    assert (await response.json())["end_session"] is False


async def test_unknown_action_is_rejected(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that the webhook only does what the skill may ask for."""
    entry = await _setup_skill(hass, setup_entry)

    response = await _post(
        hass_client_no_auth,
        entry,
        {"application_id": SKILL_ID, "action": "delete", "text": "x"},
    )

    assert response.status == 400
    assert not entry.runtime_data.alexa_skill.is_linked


async def test_alexa_app_can_be_named(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test giving the Alexa app, which Alexa Media never reports, its own name."""
    hass.config.external_url = "https://home.example.org"
    entry = await _setup_skill(hass, setup_entry)

    with patch.object(alexa_skill, "DEVICE_WAIT_SECONDS", 0):
        await _post(hass_client_no_auth, entry, _capture_payload("erste idee"))
    assert entry.runtime_data.alexa_skill.last_unknown_device["device_id"] == DEVICE_ID

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "alexa_skill"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"voice_mode": "skill"}
    )
    assert "device_name" in {str(k) for k in result["data_schema"].schema}
    await hass.config_entries.options.async_configure(
        result["flow_id"], {"device_name": "Alexa App iPhone"}
    )
    await hass.async_block_till_done()

    store = entry.runtime_data
    assert store.ideas[0]["device"] == "Alexa App iPhone"
    assert store.alexa_skill.last_unknown_device is None

    # Known at once from now on, and a matching history entry cannot replace it
    await _post(hass_client_no_auth, entry, _capture_payload("zweite idee"))
    _alexa_event(hass, "sage brainstorm notiere zweite idee", name="Anderer Echo")
    await hass.async_block_till_done()
    assert all(i["device"] == "Alexa App iPhone" for i in store.ideas)
    assert store.alexa_skill.last_request["device"] == "Alexa App iPhone"


async def test_late_echo_clears_unknown_device(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that an Echo reported late is not offered for naming."""
    entry = await _setup_skill(hass, setup_entry)
    _add_echo(hass)

    with patch.object(alexa_skill, "DEVICE_WAIT_SECONDS", 0):
        await _post(hass_client_no_auth, entry, _capture_payload())
    _alexa_event(hass, "sage brainstorm notiere kellerlicht dimmen")
    await hass.async_block_till_done()

    assert entry.runtime_data.alexa_skill.last_unknown_device is None


def test_voice_model_matches_skill_code() -> None:
    """Test that the skill handles every custom intent of the voice model."""
    model = GERMAN.skill_model["interactionModel"]["languageModel"]
    assert model["invocationName"] == "brainstorm"
    for intent in model["intents"]:
        if not intent["name"].startswith("AMAZON."):
            assert intent["name"] in alexa_skill.SKILL_CODE_TEMPLATE
            for sample in intent["samples"]:
                # Amazon requires words next to a free text slot
                assert sample.replace("{text}", "").replace("{category}", "").strip()


def test_skill_code_never_claims_success_on_failure() -> None:
    """Test the answers when Home Assistant is down or the mode is off."""
    down, _ = _run_skill_code(TimeoutError())
    assert "nichts gespeichert" in down["response"]["outputSpeech"]["text"]

    # Home Assistant answers an unknown webhook with an empty 200
    closed, _ = _run_skill_code(b"")
    assert "nichts gespeichert" in closed["response"]["outputSpeech"]["text"]

    # An Echo outside the selection stays silent, like in the native capture
    silent, _ = _run_skill_code(b'{"silent": true}')
    assert "outputSpeech" not in silent["response"]


async def test_skill_refuses_a_broken_request(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test a request whose body is no JSON at all."""
    entry = await _setup_skill(hass, setup_entry)
    client = await hass_client_no_auth()
    skill = entry.runtime_data.alexa_skill
    response = await client.post(
        f"/api/webhook/{skill._webhook_id}",  # noqa: SLF001
        data="kein json",
    )
    assert response.status == 400


async def test_skill_says_when_an_idea_cannot_be_stored(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that a failed save is spoken, so that nobody relies on the idea."""
    hass.config.language = "en"
    entry = await _setup_skill(hass, setup_entry)
    with patch.object(
        type(entry.runtime_data),
        "async_add_idea",
        side_effect=HomeAssistantError("voll"),
    ):
        response = await _post(
            hass_client_no_auth,
            entry,
            {"application_id": SKILL_ID, "text": "wir brauchen neue blumenerde"},
        )
    assert (await response.json())["speech"] == "I could not save that."


async def test_skill_refuses_a_reminder_in_the_past(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test a spoken time that has already passed."""
    hass.config.language = "en"
    entry = await _setup_skill(hass, setup_entry)
    past = dt_util.now() - timedelta(hours=1)
    request = ReminderRequest(text="Regal bauen", due=past)
    with patch(
        "custom_components.brainstorm.alexa_skill.build_reminder_request",
        return_value=request,
    ):
        response = await _post(
            hass_client_no_auth,
            entry,
            {"application_id": SKILL_ID, "action": "remind", "text": "regal bauen"},
        )
    assert (await response.json())["speech"] == "That time is in the past."
    assert entry.runtime_data.ideas == []


APL = {"Alexa.Presentation.APL": {"runtime": {"maxVersion": "2024.3"}}}
SHOW_REQUEST = {
    "type": "IntentRequest",
    "intent": {"name": "ShowIdeasIntent", "slots": {"category": {"value": "alltag"}}},
}


def _pages(answer: dict[str, Any]) -> dict[str, Any]:
    """Return the data of the screen in a webhook answer."""
    assert answer["directives"][0]["type"] == "Alexa.Presentation.APL.RenderDocument"
    return answer["directives"][0]["datasources"][alexa_display.DATA_NAME]


async def test_lists_are_only_sent_to_a_screen(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that older skill code and Echos without a screen get voice only."""
    entry = await _setup_skill(hass, setup_entry)
    await entry.runtime_data.async_add_idea("rosen schneiden", category="Alltag")

    for action in ("read", "read_all", "show", "launch"):
        response = await _post(
            hass_client_no_auth,
            entry,
            {"application_id": SKILL_ID, "action": action, "text": "alltag"},
        )
        answer = await response.json()
        assert "directives" not in answer
        assert answer["speech"]

        response = await _post(
            hass_client_no_auth,
            entry,
            {
                "application_id": SKILL_ID,
                "action": action,
                "text": "alltag",
                "display": True,
            },
        )
        assert _pages(await response.json())["pages"][0]["category"] == "Alltag"


async def test_lists_have_a_page_per_category_and_start_on_the_spoken_one(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test the pages, subtasks, and text that would break the screen's markup."""
    hass.config.language = "de"
    entry = await _setup_skill(hass, setup_entry)
    store = entry.runtime_data
    parent = await store.async_add_idea("garage <aufräumen> & mehr", category="Alltag")
    await store.async_add_idea("regal bauen", category="Alltag", parent_id=parent["id"])
    await store.async_add_idea("licht dimmen", category="Projekte")

    response = await _post(
        hass_client_no_auth,
        entry,
        {
            "application_id": SKILL_ID,
            "action": "show",
            "text": "projekte",
            "display": True,
        },
    )
    answer = await response.json()
    payload = _pages(answer)

    assert answer["speech"] == "Hier ist Projekte."
    names = [page["category"] for page in payload["pages"]]
    assert sorted(names) == ["Alltag", "Projekte"]
    assert payload["start"] == names.index("Projekte")
    rows = payload["pages"][names.index("Alltag")]["items"]
    assert [row["subtask"] for row in rows] == [False]
    assert [child["subtask"] for child in rows[0]["children"]] == [True]
    assert rows[0]["text"] == "Garage &lt;aufräumen&gt; &amp; mehr"


async def test_touch_completes_an_idea_and_keeps_the_page(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test touching an idea, also twice, and an idea that is gone."""
    hass.config.language = "de"
    entry = await _setup_skill(hass, setup_entry)
    store = entry.runtime_data
    idea = await store.async_add_idea("rosen schneiden", category="Alltag")
    await store.async_add_idea("kompost", category="Alltag")
    await store.async_add_idea("licht dimmen", category="Projekte")

    payload = {
        "application_id": SKILL_ID,
        "action": "display_done",
        "text": idea["id"],
        "display": True,
    }
    for _ in range(2):
        answer = await (await _post(hass_client_no_auth, entry, payload)).json()
        assert answer["speech"].startswith("Erledigt")
        pages = _pages(answer)
        assert pages["pages"][pages["start"]]["category"] == "Alltag"
        assert "rosen" not in str(pages)
    assert store.get_idea(idea["id"])["status"] == "completed"

    payload["text"] = "gibtsnicht"
    answer = await (await _post(hass_client_no_auth, entry, payload)).json()
    assert "nicht gefunden" in answer["speech"]


async def test_screen_says_when_everything_is_done(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test the screen without any open ideas."""
    entry = await _setup_skill(hass, setup_entry)
    response = await _post(
        hass_client_no_auth,
        entry,
        {"application_id": SKILL_ID, "action": "show", "display": True},
    )
    payload = _pages(await response.json())
    assert payload["start"] == 0
    assert payload["pages"][0]["items"] == []
    assert payload["pages"][0]["hint"]


async def test_screen_and_touch_respect_private_ideas(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that an Echo shows and completes only the ideas of its person."""
    hass.config.language = "de"
    assert await async_setup_component(hass, "http", {})
    entry = await setup_entry(
        options={
            "voice_mode": "skill",
            "privacy_enabled": True,
            "privacy_owner": "owner-id",
        }
    )
    store = entry.runtime_data
    mine = await store.async_add_idea("meine idee", owner="owner-id")
    foreign = await store.async_add_idea("fremde idee", owner="other-id")

    response = await _post(
        hass_client_no_auth,
        entry,
        {"application_id": SKILL_ID, "action": "show", "display": True},
    )
    shown = str(_pages(await response.json())).lower()
    assert "meine idee" in shown
    assert "fremde idee" not in shown

    response = await _post(
        hass_client_no_auth,
        entry,
        {
            "application_id": SKILL_ID,
            "action": "display_done",
            "text": foreign["id"],
            "display": True,
        },
    )
    assert "nicht gefunden" in (await response.json())["speech"]
    assert store.get_idea(foreign["id"])["status"] == "active"
    assert store.get_idea(mine["id"])["status"] == "active"


def test_document_receives_its_data() -> None:
    """Test what a real Echo Show showed empty: no page data and a wrong page count."""
    directive = alexa_display.build_directive(
        [
            {"id": "a", "text": "eins", "category": "Alltag"},
            {"id": "b", "text": "zwei", "category": "Projekte"},
        ],
        ["Alltag", "Projekte"],
        {},
        None,
        GERMAN,
    )
    parameters = directive["document"]["mainTemplate"]["parameters"]
    document = json.dumps(directive["document"])

    assert "payload" not in parameters
    assert set(parameters) == set(directive["datasources"])
    # These count the neighbours of a nested component, not the pages
    assert "${index" not in document
    assert "${length" not in document
    pages = directive["datasources"][alexa_display.DATA_NAME]["pages"]
    on, off = alexa_display.TEXT_COLOR, alexa_display.INACTIVE_DOT_COLOR
    assert [page["dots"] for page in pages] == [[on, off], [off, on]]
    # Two categories without a chosen color do not look the same
    assert pages[0]["color"] != pages[1]["color"]


def test_tile_labels_priority_due_date_and_parent() -> None:
    """Test the labels below an idea, and an overdue date in red."""
    now = dt_util.now()
    ideas = [
        {
            "id": "a",
            "text": "eltern",
            "category": "Alltag",
            "priority": "urgent",
            "due": (now - timedelta(hours=3)).isoformat(),
        },
        {
            "id": "b",
            "text": "kind",
            "category": "Alltag",
            "priority": "medium",
            "parent_id": "a",
            "due": (now + timedelta(days=1)).isoformat(),
        },
        {"id": "c", "text": "ohne", "category": "Alltag", "due": "kein datum"},
    ]
    directive = alexa_display.build_directive(ideas, ["Alltag"], {}, None, GERMAN)
    page = directive["datasources"][alexa_display.DATA_NAME]["pages"][0]
    parent, plain = page["items"]
    (child,) = parent["children"]

    assert parent["has_children"] and not plain["has_children"]
    assert parent["chips"].pop(0) == {
        "toggle": True,
        "text": "+ 1 Unterpunkt",
        "text_open": "– 1 Unterpunkt",
    }
    assert page["subtitle"] == "3 offen · 1 dringend"
    assert parent["chips"][0]["color"] == alexa_display.OVERDUE_COLOR
    assert parent["chips"][1]["text"] == "Dringend"
    assert parent["accent"] == alexa_display.PRIORITY_COLORS["urgent"]
    assert child["chips"][0]["text"].startswith("Morgen")
    assert child["chips"][-1]["text"] == "↳ eltern"
    assert plain["chips"] == []


def test_subtasks_of_every_depth_open_on_the_echo() -> None:
    """Test what an Echo Show did not do: open the subtasks of a main task."""
    ideas = [
        {"id": "a", "text": "haupt", "category": "Alltag"},
        {"id": "b", "text": "kind", "category": "Alltag", "parent_id": "a"},
        {"id": "c", "text": "enkel", "category": "Alltag", "parent_id": "b"},
        {"id": "d", "text": "urenkel", "category": "Alltag", "parent_id": "c"},
        {"id": "e", "text": "ururenkel", "category": "Alltag", "parent_id": "d"},
        {"id": "f", "text": "zweites kind", "category": "Alltag", "parent_id": "a"},
    ]
    directive = alexa_display.build_directive(ideas, ["Alltag"], {}, None, GERMAN)
    page = directive["datasources"][alexa_display.DATA_NAME]["pages"][0]
    (group,) = page["items"]

    assert [child["text"] for child in group["children"]] == [
        "kind", "enkel", "urenkel", "ururenkel", "zweites kind"
    ]
    assert [child["indent"] for child in group["children"]] == [
        "33dp", "61dp", "89dp", "89dp", "33dp"
    ]
    assert group["children"][1]["chips"][-1]["text"] == "↳ kind"
    assert page["subtitle"] == "6 offen"
    document = json.dumps(directive["document"])
    # The touch flips a value on the group, the closed subtasks take no space
    assert '"componentId": "group-${data.id}"' in document
    assert "\"display\": \"${open ? 'normal' : 'none'}\"" in document


def test_subtasks_count_towards_the_screen_limit() -> None:
    """Test that a main task with many subtasks keeps the answer small."""
    ideas = [{"id": "p", "text": "haupt", "category": "Alltag"}] + [
        {"id": f"{index:08x}", "text": "x", "category": "Alltag", "parent_id": "p"}
        for index in range(400)
    ]
    directive = alexa_display.build_directive(ideas, ["Alltag"], {}, None, GERMAN)
    page = directive["datasources"][alexa_display.DATA_NAME]["pages"][0]

    assert len(page["items"][0]["children"]) == alexa_display.MAX_DISPLAY_ITEMS - 1
    assert page["hint"] == "+ 251 weitere"


def test_short_colors_can_be_tinted() -> None:
    """Test that every color from the settings still gives a valid tint."""
    ideas = [{"id": "a", "text": "b", "category": "Alltag"}]
    for color in ("#abc", "#aabbcc", "#aabbccdd"):
        directive = alexa_display.build_directive(
            ideas, ["Alltag"], {"Alltag": color}, None, GERMAN
        )
        page = directive["datasources"][alexa_display.DATA_NAME]["pages"][0]
        assert page["color"] == "#aabbcc"
        assert page["tint"] == "#aabbcc33"


def test_logo_address_points_to_a_file_of_this_repository() -> None:
    """Test that moving the logo cannot leave the screen without it."""
    prefix = "https://raw.githubusercontent.com/nukleuz80/ha_brainstorm/main/"
    assert alexa_display.LOGO_URL.startswith(prefix)
    path = alexa_display.LOGO_URL.removeprefix(prefix)
    assert (Path(__file__).parent.parent / path).is_file()
    assert alexa_display.LOGO_URL in json.dumps(alexa_display.DOCUMENT)


def test_screen_limits_keep_the_answer_small() -> None:
    """Test that many long ideas stay well below Alexa's limit of 120 KB."""
    ideas = [
        {"id": f"{index:08x}", "text": "x" * 500, "category": "Alltag"}
        for index in range(500)
    ]
    directive = alexa_display.build_directive(ideas, ["Alltag"], {}, None, GERMAN)

    page = directive["datasources"][alexa_display.DATA_NAME]["pages"][0]
    assert len(page["items"]) == alexa_display.MAX_DISPLAY_ITEMS
    assert page["hint"] == "+ 350 weitere"
    assert len(json.dumps(directive).encode()) < 60_000


def test_screen_ignores_a_broken_color() -> None:
    """Test that a color from the settings cannot break the document."""
    ideas = [{"id": "a", "text": "b", "category": "Alltag"}]
    for color, expected in (
        ("#123456", "#123456"),
        ("${viewport}", alexa_display.DEFAULT_COLOR),
    ):
        directive = alexa_display.build_directive(
            ideas, ["Alltag"], {"Alltag": color}, None, GERMAN
        )
        assert directive["datasources"][alexa_display.DATA_NAME]["pages"][0]["color"] == expected


def test_skill_code_passes_the_screen_on() -> None:
    """Test that the session stays open with a closed microphone below the lists."""
    directive = {"type": "Alexa.Presentation.APL.RenderDocument"}
    reply = json.dumps(
        {"speech": "Hier.", "end_session": True, "directives": [directive]}
    ).encode()

    answer, requests = _run_skill_code(reply, SHOW_REQUEST, APL)

    assert answer["response"]["directives"] == [directive]
    assert "shouldEndSession" not in answer["response"]
    sent = json.loads(requests[0].data)
    assert (sent["action"], sent["text"], sent["display"]) == ("show", "alltag", True)

    reply = json.dumps(
        {"speech": "Welche?", "end_session": False, "directives": [directive]}
    ).encode()
    answer, _ = _run_skill_code(reply, SHOW_REQUEST, APL)
    assert answer["response"]["shouldEndSession"] is False


def test_skill_code_reports_no_screen_without_the_interface() -> None:
    """Test Echos without a screen, and skills without APL switched on."""
    answer, requests = _run_skill_code(b'{"speech": "Hier."}', SHOW_REQUEST)

    assert json.loads(requests[0].data)["display"] is False
    assert answer["response"]["shouldEndSession"] is True


def test_skill_code_handles_touch_and_screen_errors() -> None:
    """Test touch events, and that a broken screen stays silent."""
    touch = {
        "type": "Alexa.Presentation.APL.UserEvent",
        "arguments": ["done", "abc12345"],
    }
    _, requests = _run_skill_code(b'{"speech": "Erledigt."}', touch, APL)
    sent = json.loads(requests[0].data)
    assert (sent["action"], sent["text"]) == ("display_done", "abc12345")

    for request_data in (
        {"type": "Alexa.Presentation.APL.UserEvent", "arguments": ["other"]},
        {"type": "Alexa.Presentation.APL.RuntimeError", "errors": [{"type": "x"}]},
    ):
        answer, requests = _run_skill_code(b"{}", request_data, APL)
        assert requests == []
        assert answer["response"] == {}


async def test_skill_says_a_date_it_found(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that a date from the sentence is announced, since it leads to a reminder."""
    hass.config.language = "de"
    entry = await _setup_skill(hass, setup_entry)

    response = await _post(
        hass_client_no_auth,
        entry,
        {"application_id": SKILL_ID, "text": "morgen um 10 uhr den arzt anrufen"},
    )

    assert "Termin morgen um 10 Uhr" in (await response.json())["speech"]
    idea = entry.runtime_data.ideas[0]
    assert idea["text"] == "Arzt anrufen"
    assert idea["due"] is not None


def _fallback_payload() -> dict[str, Any]:
    """Return what the skill sends for a sentence Alexa could not place."""
    return {
        "application_id": SKILL_ID,
        "device_id": DEVICE_ID,
        "text": "",
        "action": "fallback",
        "locale": "de-DE",
    }


@pytest.mark.parametrize(
    ("summary", "expected"),
    [
        ("sage brainstorm duschgel kaufen", "duschgel kaufen"),
        ("Sag Brainstorm, dass der Keller nass ist", "der Keller nass ist"),
        ("tell brainstorm that the lamp is broken", "the lamp is broken"),
        ("duschgel kaufen", "duschgel kaufen"),
    ],
)
def test_sentence_after_invocation(summary: str, expected: str) -> None:
    """Test that the skill's name and what comes before it are removed."""
    assert alexa_skill.sentence_after_invocation(summary) == expected


LATER = GERMAN.messages["skill_fallback_later"]


async def test_unplaced_sentence_is_answered_at_once_and_stored_later(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that Alexa answers at once and the history entry is stored after."""
    entry = await _setup_skill(hass, setup_entry)
    _add_echo(hass)

    response = await _post(hass_client_no_auth, entry, _fallback_payload())
    assert (await response.json())["speech"] == LATER
    assert not entry.runtime_data.ideas

    _alexa_event(hass, "sage brainstorm duschgel ist alle", response=LATER)
    await hass.async_block_till_done()
    idea = entry.runtime_data.ideas[0]
    assert idea["text"].lower().startswith("duschgel")
    assert idea["device"] == ECHO_NAME
    assert idea["source"] == "alexa_skill"


@pytest.mark.parametrize("action", ["capture", "remind", "done"])
async def test_unknown_echo_aborts_at_once_and_claims_its_history(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
    action: str,
) -> None:
    """An abort answers immediately and leaves the other Echo's fallback waiting."""
    entry = await _setup_skill(hass, setup_entry)
    store = entry.runtime_data
    skill = store.alexa_skill
    _add_echo(hass)
    _add_echo(hass, "media_player.echo_bad", "Echo Bad")

    await _post(hass_client_no_auth, entry, _fallback_payload())
    with patch.object(skill, "_async_resolve_echo", side_effect=AssertionError):
        response = await _post(
            hass_client_no_auth,
            entry,
            _capture_payload(
                "milch kaufen nein stopp",
                device_id="amzn1.ask.device.bathroom",
                action=action,
            ),
        )
    assert (await response.json())["speech"] == "Okay, abgebrochen."
    assert skill.last_unknown_device is None
    assert not store.ideas

    # Older Alexa Media sends the summary without a response to match against.
    _alexa_event(hass, "sage brainstorm milch kaufen nein stopp", name="Echo Bad")
    _alexa_event(hass, "sage brainstorm fenster putzen")
    await hass.async_block_till_done()

    assert skill.known_device_names() == {"Echo Bad"}
    assert [(idea["text"], idea["device"]) for idea in store.ideas] == [
        ("Fenster putzen", ECHO_NAME)
    ]


@pytest.mark.parametrize("unload", [False, True])
async def test_abort_releases_pending_request_without_history(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    unload: bool,
) -> None:
    """An abort reservation is released at expiry or when the skill stops."""
    entry = await _setup_skill(hass, setup_entry)
    skill = entry.runtime_data.alexa_skill
    with patch.object(
        alexa_skill, "ALEXA_EVENT_MAX_AGE_SECONDS", 30 if unload else 0.02
    ):
        response = await skill._async_handle_action(
            "capture", "milch kaufen nein stopp", DEVICE_ID, False, GERMAN
        )
    assert json.loads(response.body)["speech"] == "Okay, abgebrochen."
    (pending,) = skill._pending
    expiry = pending.expiry

    if unload:
        assert await hass.config_entries.async_unload(entry.entry_id)
    else:
        await asyncio.sleep(0.05)

    assert not skill._pending
    assert pending.future.cancelled()
    assert expiry is not None and expiry.cancelled()


async def test_empty_slot_keeps_the_older_history_fallback_available(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """An empty Done slot cannot identify somebody else's history entry."""
    entry = await _setup_skill(hass, setup_entry)
    _add_echo(hass)
    await _post(hass_client_no_auth, entry, _fallback_payload())
    with patch.object(alexa_skill, "DEVICE_WAIT_SECONDS", 0):
        response = await _post(
            hass_client_no_auth, entry, _capture_payload("", action="done")
        )
    assert response.status == 200
    _alexa_event(hass, "sage brainstorm fenster putzen")
    await hass.async_block_till_done()

    assert [idea["text"] for idea in entry.runtime_data.ideas] == ["Fenster putzen"]
    assert not entry.runtime_data.alexa_skill.known_device_names()


async def test_same_abort_from_two_known_echos_matches_the_reporting_echo(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Identical slots from two Echos can reach the history in reverse order."""
    entry = await _setup_skill(hass, setup_entry)
    skill = entry.runtime_data.alexa_skill
    _add_echo(hass)
    _add_echo(hass, "media_player.echo_bad", "Echo Bad")
    bathroom = "amzn1.ask.device.bathroom"

    _alexa_event(hass, "sage brainstorm notiere kellerlicht dimmen")
    await _post(hass_client_no_auth, entry, _capture_payload())
    _alexa_event(hass, "sage brainstorm notiere seife kaufen", name="Echo Bad")
    await _post(
        hass_client_no_auth, entry, _capture_payload("seife kaufen", device_id=bathroom)
    )

    abort_text = "milch kaufen nein stopp"
    await _post(hass_client_no_auth, entry, _capture_payload(abort_text))
    await _post(
        hass_client_no_auth, entry, _capture_payload(abort_text, device_id=bathroom)
    )
    _alexa_event(hass, f"sage brainstorm {abort_text}", name="Echo Bad")
    _alexa_event(hass, f"sage brainstorm {abort_text}")
    await hass.async_block_till_done()

    assert not skill._pending
    assert skill._known_echo(DEVICE_ID).name == ECHO_NAME
    assert skill._known_echo(bathroom).name == "Echo Bad"


async def test_abort_and_fallback_in_an_open_session_keep_their_own_history(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """An explicit fallback reply and a bare abort transcript identify two entries."""
    entry = await _setup_skill(hass, setup_entry)
    skill = entry.runtime_data.alexa_skill
    _add_echo(hass)
    await _post(hass_client_no_auth, entry, _fallback_payload())
    abort_text = "milch kaufen nein stopp"
    response = await _post(
        hass_client_no_auth,
        entry,
        _capture_payload(abort_text, device_id="amzn1.ask.device.bathroom"),
    )
    assert (await response.json())["speech"] == "Okay, abgebrochen."

    _alexa_event(
        hass, f"sage brainstorm {abort_text} war der Beispielsatz", response=LATER
    )
    _alexa_event(hass, abort_text, name="Echo Bad")
    await hass.async_block_till_done()

    assert not skill._pending
    assert skill.known_device_names() == {"Echo Bad"}
    assert [idea["text"] for idea in entry.runtime_data.ideas] == [
        "Milch kaufen nein stopp war der Beispielsatz"
    ]


async def test_unplaced_sentence_broken_off_is_not_stored(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """A history sentence ending in "nein stopp" stores nothing (v1.30.23)."""
    entry = await _setup_skill(hass, setup_entry)
    _add_echo(hass)

    await _post(hass_client_no_auth, entry, _fallback_payload())
    _alexa_event(hass, "sage brainstorm duschgel ist alle nein stopp", response=LATER)
    await hass.async_block_till_done()
    assert not entry.runtime_data.ideas
    # Alexa had already said "noted", so the dropped sentence is shown
    notes = persistent_notification._async_get_or_create_notifications(hass)
    assert any("duschgel ist alle" in n["message"] for n in notes.values())


async def test_unplaced_sentence_in_open_session_uses_its_own_answer(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that only the history entry with the skill's answer is stored."""
    entry = await _setup_skill(hass, setup_entry)
    _add_echo(hass)
    _add_echo(hass, "media_player.echo_bad", "Echo Bad")
    skill = entry.runtime_data.alexa_skill
    skill._devices[DEVICE_ID] = {"name": ECHO_NAME, "entity_id": ECHO_ENTITY}  # noqa: SLF001

    await _post(hass_client_no_auth, entry, _fallback_payload())
    # Another Echo, and another question on the same Echo, are no answer to it
    _alexa_event(hass, "licht im bad an", name="Echo Bad", response=LATER)
    _alexa_event(hass, "wie spät", response="Es ist 12:01.")
    _alexa_event(hass, "keller aufräumen", response=LATER)
    await hass.async_block_till_done()

    ideas = entry.runtime_data.ideas
    assert len(ideas) == 1
    assert ideas[0]["text"].lower().startswith("keller aufräumen")
    assert ideas[0]["device"] == ECHO_NAME


async def test_unplaced_sentence_without_answer_in_history_uses_the_echo(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test older Alexa Media versions, whose history has no answer."""
    entry = await _setup_skill(hass, setup_entry)
    _add_echo(hass)
    _add_echo(hass, "media_player.echo_bad", "Echo Bad")
    skill = entry.runtime_data.alexa_skill
    skill._devices[DEVICE_ID] = {"name": ECHO_NAME, "entity_id": ECHO_ENTITY}  # noqa: SLF001

    await _post(hass_client_no_auth, entry, _fallback_payload())
    _alexa_event(hass, "licht im bad an", name="Echo Bad")
    _alexa_event(hass, "fenster putzen")
    await hass.async_block_till_done()

    ideas = entry.runtime_data.ideas
    assert len(ideas) == 1
    assert ideas[0]["text"].lower().startswith("fenster putzen")


async def test_unplaced_sentence_without_history_is_reported(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that a sentence Alexa never reports is not lost silently."""
    entry = await _setup_skill(hass, setup_entry)
    _add_echo(hass)

    with patch.object(alexa_skill, "FALLBACK_LATE_SECONDS", 0.01):
        await _post(hass_client_no_auth, entry, _fallback_payload())
        await asyncio.sleep(0.05)
        await hass.async_block_till_done()

    assert not entry.runtime_data.ideas
    notifications = persistent_notification._async_get_or_create_notifications(hass)  # noqa: SLF001
    assert alexa_skill.FALLBACK_NOTIFICATION_ID in notifications


async def test_unplaced_sentence_from_named_sender_asks_for_command(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that the Alexa app, which leaves no history, gets the help text."""
    entry = await _setup_skill(hass, setup_entry)
    skill = entry.runtime_data.alexa_skill
    skill._devices[DEVICE_ID] = {"name": "Alexa App", "entity_id": None, "custom": True}  # noqa: SLF001

    response = await _post(hass_client_no_auth, entry, _fallback_payload())

    data = await response.json()
    assert data["speech"] == GERMAN.messages["skill_fallback"]
    assert data["end_session"] is False
    assert not entry.runtime_data.ideas


async def test_unplaced_sentence_is_dropped_on_unload(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that waiting for a late history entry ends with the integration."""
    entry = await _setup_skill(hass, setup_entry)
    _add_echo(hass)
    skill = entry.runtime_data.alexa_skill

    await _post(hass_client_no_auth, entry, _fallback_payload())
    assert skill._fallback_tasks  # noqa: SLF001

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert not skill._fallback_tasks  # noqa: SLF001
    assert not skill._fallbacks  # noqa: SLF001


def test_skill_code_sends_the_mind_map_intent_as_show() -> None:
    """Test that "zeige mir mindmap" opens the map, also without a category."""
    for slots, text in (({}, "mindmap"), ({"category": {"value": "garten"}}, "mindmap garten")):
        _result, requests = _run_skill_code(
            json.dumps({"speech": "Hier."}).encode(),
            {"type": "IntentRequest", "intent": {"name": "ShowMapIntent", "slots": slots}},
        )
        payload = json.loads(requests[0].data)
        assert payload["action"] == "show"
        assert payload["text"] == text
        assert alexa_skill.wants_mindmap(payload["text"], GERMAN)


def test_skill_models_know_the_mind_map() -> None:
    """Test that both voice models have the mind map without a category."""
    for pack, sample in ((GERMAN, "zeige mir mindmap"), (ENGLISH, "show me the mind map")):
        model = pack.skill_model["interactionModel"]["languageModel"]
        samples = {intent["name"]: intent["samples"] for intent in model["intents"]}
        assert sample in samples["ShowMapIntent"]
        every = [s for intent in samples.values() for s in intent]
        assert len(every) == len(set(every))


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        ("Zeige mir mindmap", True),
        ("zeig mir die mindmap haus und garten", True),
        ("zeige meine listen", True),
        ("zeige", True),
        ("zeige oma die fotos vom urlaub", False),
        ("mindmap für das projekt erstellen", False),
        ("duschgel kaufen", False),
    ],
)
def test_show_commands_are_recognised(sentence: str, expected: bool) -> None:
    """Test which sentences are a show command rather than an idea."""
    assert alexa_skill.is_show_command(sentence, GERMAN) is expected


async def test_unplaced_show_command_is_not_stored(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that "zeige mir mindmap" from the history is no idea."""
    entry = await _setup_skill(hass, setup_entry)
    _add_echo(hass)

    await _post(hass_client_no_auth, entry, _fallback_payload())
    _alexa_event(hass, "sage brainstorm zeige mir mindmap", response=LATER)
    await hass.async_block_till_done()
    assert not entry.runtime_data.ideas


NAMES = {"kücheschrank", "kitchenlight"}


@pytest.mark.parametrize(
    ("sentence", "pack", "expected"),
    [
        ("Küche Schrank an", GERMAN, True),
        ("küche schrank aus.", GERMAN, True),
        ("schalte das licht im bad ein", GERMAN, True),
        ("wohnzimmer regal an", GERMAN, False),
        ("flurlicht geht nicht an", GERMAN, False),
        ("termin mit anna ausmachen", GERMAN, False),
        ("rufe morgen oma an", GERMAN, False),
        ("an", GERMAN, False),
        ("kitchen light on", ENGLISH, True),
        ("turn the hallway lamp off", ENGLISH, True),
        ("porch light won't turn on", ENGLISH, False),
    ],
)
def test_device_commands_are_recognised(sentence: str, pack: Any, expected: bool) -> None:
    """Test which sentences switch a device rather than being an idea."""
    assert alexa_skill.is_device_command(sentence, pack, NAMES) is expected


async def test_unplaced_device_command_is_not_stored(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that "Küche Schrank an" said into the open skill is no idea."""
    entry = await _setup_skill(hass, setup_entry)
    _add_echo(hass)
    hass.states.async_set("light.kuche_l1", "off", {"friendly_name": "Küche Schrank"})

    await _post(hass_client_no_auth, entry, _fallback_payload())
    _alexa_event(hass, "küche schrank an", response=LATER)
    await hass.async_block_till_done()
    assert not entry.runtime_data.ideas
    caught = entry.runtime_data.intercepted_commands()
    assert [item["text"] for item in caught] == ["küche schrank an"]


async def test_captured_device_command_is_not_stored(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that a device command is refused, but stored with "notiere"."""
    entry = await _setup_skill(hass, setup_entry)
    _add_echo(hass)
    hass.states.async_set("light.kuche_l1", "off", {"friendly_name": "Küche Schrank"})

    with patch.object(alexa_skill, "DEVICE_WAIT_SECONDS", 0):
        response = await _post(hass_client_no_auth, entry, _capture_payload("küche schrank an"))
        answer = await response.json()
        assert "Gerätebefehl" in str(answer)
        assert not entry.runtime_data.ideas
        assert len(entry.runtime_data.intercepted_commands()) == 1

        await _post(hass_client_no_auth, entry, _capture_payload("notiere küche schrank an"))
    await hass.async_block_till_done()
    assert len(entry.runtime_data.ideas) == 1


async def test_skill_says_when_a_note_is_already_there(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """A note captured twice is not stored again, Alexa says where it is."""
    entry = await _setup_skill(hass, setup_entry)
    payload = {"application_id": SKILL_ID, "text": "wir brauchen neue blumenerde"}
    await _post(hass_client_no_auth, entry, payload)

    response = await _post(hass_client_no_auth, entry, payload)
    speech = (await response.json())["speech"]
    assert "steht schon unter" in speech
    ideas = [i for i in entry.runtime_data.ideas if i["source"] == "alexa_skill"]
    assert len(ideas) == 1


@pytest.mark.parametrize("code", ["de", "en"])
def test_no_sample_sits_in_two_intents(code: str) -> None:
    """Amazon refuses to build a model whose sample is in two intents (2.0).

    Slot names do not matter for that: "{text} erledigt" and
    "{category} erledigt" are the same sentence to Alexa.
    """
    from custom_components.brainstorm.languages import get_pack

    model = get_pack(code).skill_model["interactionModel"]["languageModel"]
    owner: dict[str, str] = {}
    for intent in model["intents"]:
        for sample in intent.get("samples", []):
            key = re.sub(r"\{\w+\}", "{slot}", sample.casefold().strip())
            assert owner.setdefault(key, intent["name"]) == intent["name"], sample


async def test_skill_ticks_off_a_done_sentence_taken_for_a_note(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that "Alltag soll der Zahnarzt anrufen erledigt werden" ticks off."""
    entry = await _setup_skill(hass, setup_entry)
    store = entry.runtime_data
    await store.async_set_categories([*store.categories, "Alltag"])
    dentist = await store.async_add_idea("Zahnarzt anrufen", category="Alltag")
    count = len(store.ideas)

    response = await _post(
        hass_client_no_auth,
        entry,
        {
            "application_id": SKILL_ID,
            "text": "Alltag soll der Zahnarzt anrufen erledigt werden",
        },
    )

    assert response.status == 200
    assert len(store.ideas) == count
    assert store.get_idea(dentist["id"])["status"] == "completed"


async def test_skill_keeps_a_task_that_must_be_done_as_a_note(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """Test that "Steuer muss erledigt werden" stays a new note."""
    entry = await _setup_skill(hass, setup_entry)
    store = entry.runtime_data
    tax = await store.async_add_idea("Steuer", category="Inbox")

    await _post(
        hass_client_no_auth,
        entry,
        {"application_id": SKILL_ID, "text": "Steuer muss erledigt werden"},
    )

    assert store.get_idea(tax["id"])["status"] != "completed"
    assert any(i["source"] == "alexa_skill" for i in store.ideas)


def test_done_sentences() -> None:
    """Test which whole sentences count as ticking off."""
    from custom_components.brainstorm import voice_dialog  # noqa: PLC0415

    german = voice_dialog.done_words(GERMAN)
    assert german.is_done_sentence("Alltag soll der Zahnarzt anrufen erledigt werden")
    assert german.is_done_sentence("Zahnarzt anrufen ist erledigt")
    assert german.is_done_sentence("Milch abgehakt")
    assert not german.is_done_sentence("Steuer muss erledigt werden")
    assert not german.is_done_sentence("Zahnarzt ist nicht erledigt")
    assert not german.is_done_sentence("Steuer erledigen")
    english = voice_dialog.done_words(ENGLISH)
    assert english.is_done_sentence("call the dentist is done")
    assert not english.is_done_sentence("the taxes must be done")


async def test_unplaced_sentence_broken_off_is_not_stored(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """A history sentence ending in "nein stopp" stores nothing (v1.30.23)."""
    entry = await _setup_skill(hass, setup_entry)
    _add_echo(hass)

    await _post(hass_client_no_auth, entry, _fallback_payload())
    _alexa_event(hass, "sage brainstorm duschgel ist alle nein stopp", response=LATER)
    await hass.async_block_till_done()
    assert not entry.runtime_data.ideas
    # Alexa had already said "noted", so the dropped sentence is shown
    notes = persistent_notification._async_get_or_create_notifications(hass)
    assert any("duschgel ist alle" in n["message"] for n in notes.values())


async def test_spoken_abort_at_the_end_stores_nothing(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """"… nein stopp" at the end of a sentence cancels the note (v1.30.23).

    04.12.: "chat assistant braucht unbedingt die auswahl nein stopp" was
    stored as a note, although the speaker broke the sentence off.
    """
    entry = await _setup_skill(hass, setup_entry)
    store = entry.runtime_data

    for sentence in (
        "chat assistant braucht unbedingt die auswahl nein stopp",
        "Milch kaufen, nein, stopp!",
        "rasen mähen stopp stopp",
        "Fenster putzen vergiss es",
        "erinnere mich morgen um 9 an den Zahnarzt nein abbrechen",
        "Milch kaufen – nein – stopp",
        "Brot backen: nein; stopp",
    ):
        response = await _post(
            hass_client_no_auth, entry, {"application_id": SKILL_ID, "text": sentence}
        )
        speech = (await response.json())["speech"]
        assert speech == "Okay, abgebrochen.", sentence
    assert not store.ideas

    # A buffered sentence was broken off just the same
    response = await _post(
        hass_client_no_auth,
        entry,
        {"application_id": SKILL_ID, "text": "auto waschen nein stopp", "buffered": True},
    )
    assert not store.ideas

    # "Stopp" inside a note, or a note that only mentions cancelling, stays
    for sentence in (
        "Stoppschild am Gartentor reparieren",
        "Bushaltestelle stopp beim Bäcker prüfen",
        "Training abbrechen",
        "nicht vergessen den Müll rauszubringen",
    ):
        await _post(
            hass_client_no_auth, entry, {"application_id": SKILL_ID, "text": sentence}
        )
    assert len(store.ideas) == 4


async def test_spoken_abort_ticks_nothing_off(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """"Duschgel kaufen erledigt, nein stopp" leaves the entry open (v1.30.23)."""
    entry = await _setup_skill(hass, setup_entry)
    store = entry.runtime_data
    await store.async_add_idea("duschgel kaufen", category="Einkauf")

    response = await _post(
        hass_client_no_auth,
        entry,
        {
            "application_id": SKILL_ID,
            "action": "done",
            "text": "duschgel kaufen nein stopp",
        },
    )
    assert (await response.json())["speech"] == "Okay, abgebrochen."
    assert store.ideas[0]["status"] == "active"


def test_english_spoken_abort() -> None:
    """English endings that break a sentence off (v1.30.23)."""
    pack = get_pack("en")
    for sentence in (
        "buy milk no stop",
        "never mind",
        "call the plumber, never mind",
        "call the plumber, never, mind",
        "call the plumber no never mind please",
        "wash the car, no, forget it",
        "clean the shed stop stop",
    ):
        assert alexa_skill.breaks_off(sentence, pack), sentence
    for sentence in (
        "bus stop sign",
        "cancel the gym membership",
        "stop watch",
        "call the dentist, don't forget it",
        "remember the keys, do not forget that",
        "buy Nirvana Nevermind",
        "buy the CD Never Mind",
        "buy the cd never mind please",
        "replace the old track, never mind, with never, mind",
        "call the gym and cancel that",
    ):
        assert not alexa_skill.breaks_off(sentence, pack), sentence


def test_spoken_abort_with_a_polite_word_after_it() -> None:
    """"… nein stopp bitte" breaks the sentence off too (v1.30.24)."""
    for code, sentences, notes in (
        (
            "de",
            (
                "milch kaufen nein stopp bitte",
                "auto waschen, vergiss es, danke",
                "brot backen nein stopp danke schön",
                "rasen mähen nein stopp, vielen Dank",
                "keller fegen nein stopp bitte danke",
                "fenster putzen, nein, bitte stopp",
            ),
            ("milch kaufen bitte", "danke sagen", "stopp bitte"),
        ),
        (
            "en",
            (
                "buy milk no stop please",
                "wash the car, never mind, thanks",
                "call mom no stop thank you very much",
                "buy milk, no, please stop",
            ),
            ("buy milk please", "say thanks"),
        ),
    ):
        pack = get_pack(code)
        for sentence in sentences:
            assert alexa_skill.breaks_off(sentence, pack), sentence
        for sentence in notes:
            assert not alexa_skill.breaks_off(sentence, pack), sentence


async def test_english_title_is_captured(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """A note with the title Never Mind survives an English skill request."""
    entry = await _setup_skill(hass, setup_entry)
    response = await _post(
        hass_client_no_auth,
        entry,
        {
            "application_id": SKILL_ID,
            "text": "Buy the CD Never Mind, please",
            "locale": "en-US",
        },
    )
    assert (await response.json())["speech"].startswith("Saved")
    [idea] = entry.runtime_data.ideas
    assert "never mind" in idea["text"].lower()


async def test_spoken_abort_with_a_polite_word_answers_cancelled(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """The skill drops "… nein stopp, danke" and says so (v1.30.24)."""
    entry = await _setup_skill(hass, setup_entry)
    response = await _post(
        hass_client_no_auth,
        entry,
        {"application_id": SKILL_ID, "text": "Milch kaufen, nein stopp, danke"},
    )
    assert (await response.json())["speech"] == "Okay, abgebrochen."
    assert not entry.runtime_data.ideas


async def test_disabled_reminder_without_text(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    await async_setup_component(hass, "http", {})
    entry = await setup_entry(
        options={"voice_mode": "skill", "reminders_enabled": False}
    )
    response = await _post(
        hass_client_no_auth,
        entry,
        {"application_id": SKILL_ID, "action": "remind", "text": ""},
    )
    assert (await response.json())["speech"] == "Ich habe keinen Text verstanden."
    assert not entry.runtime_data.ideas


async def test_whole_category_names(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    store = (await _setup_skill(hass, setup_entry)).runtime_data
    await store.async_set_categories(["Haus & Garten", "Garten am See"])
    match = store.alexa_skill._category_from_speech
    assert match("Hausaufgaben") is None
    assert match("Zeige Garten am See") == "Garten am See"
    assert match("im Garten") == "Haus & Garten"


async def test_daily_overview_from_skill_model(
    hass: HomeAssistant,
    setup_entry: SetupEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """A slotless request reaches the assigned Echo user's overview via Lambda."""
    assert await async_setup_component(hass, "http", {})
    entry = await setup_entry(
        options={
            "voice_mode": "skill",
            "privacy_enabled": True,
            "privacy_owner": "default",
            "voice_owners": {ECHO_NAME: "kitchen"},
        }
    )
    store = entry.runtime_data
    skill = store.alexa_skill
    skill._devices[DEVICE_ID] = {"name": ECHO_NAME, "custom": True}
    await store.async_add_idea("Secret", owner="default", due=dt_util.now())
    await store.async_add_idea("Lunch", owner="kitchen", due=dt_util.now())
    for language, samples in (
        ("de", {"was steht heute an", "was liegt heute an", "tagesübersicht"}),
        ("en", {"what's on today"}),
    ):
        model = json.loads(skill.get_interaction_model(language))
        intents = model["interactionModel"]["languageModel"]["intents"]
        overview = next(i for i in intents if i["name"] == "DailyOverviewIntent")
        assert samples.issubset(overview["samples"])
        _, (request,) = _run_skill_code(
            b'{"speech": "OK"}',
            {
                "type": "IntentRequest",
                "locale": language,
                "intent": {"name": overview["name"], "slots": {}},
            },
        )
        payload = json.loads(request.data)
        response = await _post(hass_client_no_auth, entry, payload)
        speech = (await response.json())["speech"]
        assert "Lunch" in speech and "Secret" not in speech
        assert ("Heute um" if language == "de" else "Today at") in speech
        assert payload["action"] == "daily_overview"
        payload.update(action="intent", text="DailyOverviewIntent")
        legacy = await _post(hass_client_no_auth, entry, payload)
        assert (await legacy.json())["speech"] == speech
    assert len(store.ideas) == 2
    reminder = {
        "application_id": SKILL_ID,
        "device_id": DEVICE_ID,
        "action": "remind",
        "text": "morgen um 8 an die Mülltonnen",
    }
    await _post(hass_client_no_auth, entry, reminder)
    result = await hass.services.async_call(
        "brainstorm",
        "daily_overview",
        {"date": "tomorrow"},
        blocking=True,
        return_response=True,
        context=Context(user_id="kitchen"),
    )
    assert result["speech"].count("Mülltonnen") == 1
    assert "8 Uhr" in result["speech"]

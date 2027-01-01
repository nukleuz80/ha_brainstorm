"""Place reminders use the person's state, never a zone's head count."""

from __future__ import annotations

from datetime import timedelta

import pytest
import voluptuous as vol
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.brainstorm.reminders import build_reminder_request

from .conftest import SetupEntry

OPTIONS = {"reminder_notify": ["notify.mobile_app_phone"]}


async def test_place_services(hass: HomeAssistant, setup_entry: SetupEntry) -> None:
    """A zone can be set, edited, kept on unrelated edits and removed."""
    entry = await setup_entry()
    response = await hass.services.async_call(
        "brainstorm",
        "add_idea",
        {"text": "Milk", "place": "zone.shop"},
        blocking=True,
        return_response=True,
    )
    store = entry.runtime_data
    idea_id = response["idea"]["id"]
    assert store.get_overview_attributes()["ideas"][0]["place"] == "zone.shop"
    for fields, expected in [
        ({"place": "zone.office"}, "zone.office"),
        ({"text": "Bread"}, "zone.office"),
        ({"place": None}, None),
    ]:
        await hass.services.async_call(
            "brainstorm", "update_idea", {"id": idea_id, **fields}, blocking=True
        )
        assert store.get_idea(idea_id).get("place") == expected
    for service, data in [
        ("add_idea", {"text": "Milk"}),
        ("update_idea", {"id": idea_id}),
    ]:
        with pytest.raises(vol.Invalid):
            await hass.services.async_call(
                "brainstorm", service, {**data, "place": "sensor.shop"}, blocking=True
            )


async def test_place_owner_and_cooldown(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """A late person entity maps by user ID and a reload keeps the cooldown."""
    push = async_mock_service(hass, "notify", "mobile_app_phone")
    entry = await setup_entry(options=OPTIONS)
    store = entry.runtime_data
    hass.states.async_set("zone.shop", "0", {"friendly_name": "Market"})
    idea = await store.async_add_idea("Milk", owner="a", place="zone.shop")
    for user in ("a", "b"):
        hass.states.async_set(f"person.{user}", "not_home", {"user_id": user})
    await hass.async_block_till_done()
    hass.states.async_set("person.b", "Market", {"user_id": "b"})
    hass.states.async_set("zone.shop", "1", {"friendly_name": "Market"})
    await hass.async_block_till_done()
    assert not push

    async def arrive() -> None:
        hass.states.async_set("person.a", "not_home", {"user_id": "a"})
        hass.states.async_set("person.a", "Market", {"user_id": "a"})
        await hass.async_block_till_done()

    await arrive()
    assert len(push) == 1
    assert not idea.get("reminded_at")
    await hass.config_entries.async_reload(entry.entry_id)
    store = entry.runtime_data
    await arrive()
    assert len(push) == 1
    await store.async_mark_fields(
        idea["id"],
        {"place_reminded_at": (dt_util.now() - timedelta(hours=6)).isoformat()},
    )
    hass.states.async_set("person.a", "Market", {"user_id": "a", "battery": 99})
    await hass.async_block_till_done()
    assert len(push) == 1
    await arrive()
    assert len(push) == 2
    manager = store.reminders
    assert manager._remove_people and manager._remove_added
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert not manager._remove_people and not manager._remove_added


async def test_place_assignment_and_visibility(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Only an awake, open entry tracks the assignee instead of the owner."""
    push = async_mock_service(hass, "notify", "mobile_app_phone")
    entry = await setup_entry(options=OPTIONS)
    store = entry.runtime_data
    hass.states.async_set("person.a", "not_home", {"user_id": "a"})
    hass.states.async_set("person.b", "unavailable")
    assert not store.reminders._remove_people
    idea = await store.async_add_idea(
        "Mail", owner="a", assignee="person.b", place="zone.home"
    )
    hass.states.async_set("person.a", "home", {"user_id": "a"})
    hass.states.async_set("person.b", "home")
    await hass.async_block_till_done()
    assert not push
    tomorrow = dt_util.now().date() + timedelta(days=1)
    await store.async_update_idea(idea["id"], snoozed=tomorrow, update_snoozed=True)
    assert not store.reminders._remove_people
    hass.states.async_set("person.b", "not_home")
    hass.states.async_set("person.b", "home")
    await hass.async_block_till_done()
    assert not push
    await store.async_update_idea(idea["id"], update_snoozed=True)
    for _ in range(2):
        hass.states.async_set("person.b", "not_home")
        hass.states.async_set("person.b", "home")
    await hass.async_block_till_done()
    assert len(push) == 1
    await store.async_update_idea(idea["id"], status="completed")
    assert not store.reminders._remove_people


@pytest.mark.parametrize(
    ("language", "text", "zone", "title"),
    [
        ("de", "erinnere mich an Milch beim Supermarkt", "Supermarkt", "Milch"),
        (
            "de",
            "Milch erinnere mich, wenn ich beim Supermarkt bin",
            "Supermarkt",
            "Milch",
        ),
        ("de", "wenn ich im Büro bin an Post", "Büro", "Post"),
        ("de", "Post wenn ich im Buro bin", "Büro", "Post"),
        ("de", "Milch beim Supermakt", "Supermarkt", "Milch"),
        ("en", "remind me about milk at the supermarket", "Supermarket", "milk"),
        ("en", "remind me when I get to the office to call", "Office", "call"),
        ("en", "when I am at the office remind me to call", "Office", "call"),
        ("en", "mail when I'm at the office", "Office", "mail"),
        ("en", "when I am at the office, remind me to call", "Office", "call"),
    ],
)
async def test_place_phrases(
    hass: HomeAssistant, language: str, text: str, zone: str, title: str
) -> None:
    """A spoken zone must resolve before removing reminder words."""
    hass.states.async_set("zone.target", "0", {"friendly_name": zone})
    request = build_reminder_request(hass, {}, text, dt_util.now(), language)
    assert request.place == "zone.target"
    assert request.text == title
    assert request.trigger is None


async def test_spoken_place_capture(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Recognize place requests in regular speech and the reminder action."""
    entry = await setup_entry()
    store = entry.runtime_data
    hass.states.async_set("zone.shop", "0", {"friendly_name": "Supermarkt"})
    text = "Milch erinnere mich, wenn ich beim Supermarkt bin"
    request = build_reminder_request(
        hass, {"places_enabled": True}, text, dt_util.now(), "de"
    )
    assert request.place == "zone.shop"
    assert request.trigger is None
    assert store.preview_idea(text, "voice", "de")["zone"] == "zone.shop"
    split = await store.async_split_speech(text, "de")
    assert split["tasks"][0]["place"] == "zone.shop"
    idea = await store.async_add_idea(text, source="alexa_skill", language="de")
    assert idea["text"] == "Milch"
    assert idea["place"] == "zone.shop"
    response = await hass.services.async_call(
        "brainstorm",
        "add_idea",
        {
            "text": "erinnere mich an Milch beim Supermarkt",
            "parse_due": True,
            "language": "de",
        },
        blocking=True,
        return_response=True,
    )
    assert response["idea"]["place"] == "zone.shop"
    assert response["idea"]["text"] == "Milch"
    for phrase in ("Milch beim Supermarkt", "Milch wenn ich im Garten bin"):
        note = await store.async_add_idea(phrase, spoken=True, language="de")
        assert not note.get("place")
        assert phrase.split()[-2] in note["text"]
    hass.states.async_set("zone.other", "0", {"friendly_name": "Supermarkt"})
    note = await store.async_add_idea(text, spoken=True, language="de")
    assert not note.get("place")
    assert "Supermarkt" in note["text"]


async def test_place_and_legacy_trigger(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """One arrival sends once even if both fields name the same zone."""
    push = async_mock_service(hass, "notify", "mobile_app_phone")
    entry = await setup_entry(options={**OPTIONS, "places_enabled": True})
    store = entry.runtime_data
    hass.states.async_set("person.a", "not_home")
    hass.states.async_set("zone.shop", "0", {"friendly_name": "Market"})
    hass.states.async_set("zone.work", "0", {"friendly_name": "Office"})
    idea = await store.async_add_idea(
        "Mail",
        assignee="person.a",
        place="zone.shop",
        trigger={"zone": "zone.shop", "person": "person.a"},
    )
    hass.states.async_set("person.a", "Market")
    await hass.async_block_till_done()
    assert len(push) == 1
    assert not idea.get("reminded_at")

    await store.async_update_idea(idea["id"], update_place=True, place="zone.work")
    hass.states.async_set("person.a", "Office")
    await hass.async_block_till_done()
    assert len(push) == 2
    await store.async_update_idea(idea["id"], update_place=True)
    assert not store.reminders._remove_people
    assert "place_reminded_at" not in idea

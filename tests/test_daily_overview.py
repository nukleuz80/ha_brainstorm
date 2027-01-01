"""Daily overview action and sentence tester."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest
import voluptuous as vol
from homeassistant.core import Context, HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.brainstorm.const import DOMAIN

from .conftest import SetupEntry


async def _overview(hass: HomeAssistant, user: str | None = None, **data: str) -> str:
    response = await hass.services.async_call(
        DOMAIN,
        "daily_overview",
        data,
        blocking=True,
        return_response=True,
        context=Context(user_id=user),
    )
    assert set(response) == {"speech"}
    return response["speech"]


async def test_local_day_and_reminders(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Active reminders appear once, ordered by local time regardless of offset."""
    await hass.config.async_set_time_zone("Europe/Berlin")
    store = (await setup_entry()).runtime_data
    day = dt_util.start_of_local_day()
    await store.async_add_idea("Abend", due=day.replace(hour=18, minute=30))
    await store.async_add_idea("Früh", due=dt_util.as_utc(day.replace(hour=1)))
    await store.async_add_idea("Gestern", due=day - timedelta(minutes=1))
    await store.async_add_idea("Später", due=day + timedelta(days=1))
    await store.async_add_idea("Ohne Termin")
    await store.async_add_idea(
        "Vertagt", due=day, snoozed=day.date() + timedelta(days=2)
    )
    done = await store.async_add_idea("Erledigt", due=day)
    await store.async_update_idea(done["id"], status="completed")
    speech = await _overview(hass)
    assert speech.count("Früh") == 1
    assert speech.index("1 Uhr Früh") < speech.index("18 Uhr 30 Abend")
    assert "überfällig: Gestern" in speech
    assert all(word not in speech for word in ("Später", "Ohne", "Erledigt", "Vertagt"))
    assert "Später" in await _overview(hass, date="tomorrow")
    assert "Gestern" not in await _overview(hass, date="tomorrow")
    with pytest.raises(vol.Invalid):
        await _overview(hass, date="yesterday")


async def test_pickups_and_category(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Use waste.py's collection dates instead of the previous evening."""
    store = (await setup_entry()).runtime_data
    day = dt_util.now()
    for offset, key in enumerate(("restmull", "gelbe_tonne", "glas")):
        task = await store.async_add_idea(
            ("⚫ Restmüll rausstellen" if offset == 0 else f"Tonne {key}"),
            category="Alltag",
            due=day + timedelta(days=offset - 1),
        )
        info = {"date": (day.date() + timedelta(days=offset)).isoformat(), "key": key}
        await store.async_set_fields({task["id"]: {"waste": info}})
    await store.async_add_idea("Lampe", category="Smarthome", due=day)
    speech = await _overview(hass, category="Alltag")
    assert speech == "Heute wird abgeholt: Restmüll. Morgen wird abgeholt: gelbe tonne."
    assert (
        await _overview(hass, date="tomorrow") == "Morgen wird abgeholt: gelbe tonne."
    )
    assert "nichts" in await _overview(hass, category="Inbox")


async def test_short_overview(hass: HomeAssistant, setup_entry: SetupEntry) -> None:
    """Long lists are shortened with a count of the omitted entries."""
    store = (await setup_entry()).runtime_data
    for hour in range(7):
        await store.async_add_idea(
            f"Termin {hour}", due=dt_util.now().replace(hour=hour)
        )
    speech = await _overview(hass)
    assert speech.count("Termin") == 5
    assert "Weitere Einträge: 2" in speech


async def test_private_overview(
    hass: HomeAssistant, setup_entry: SetupEntry, hass_admin_user: Any
) -> None:
    """Use the caller, voice default or only public entries in the options flow."""
    owner = hass_admin_user.id
    entry = await setup_entry(options={"privacy_enabled": True, "privacy_owner": owner})
    store = entry.runtime_data
    now = dt_util.now()
    await store.async_add_idea("Privat", due=now, owner=owner)
    await store.async_add_idea("Gast", due=now, owner="guest")
    await store.async_add_idea("Alle", due=now, owner=owner, shares={"all": "view"})
    speech = await _overview(hass)
    assert "Privat" in speech and "Gast" not in speech
    speech = await _overview(hass, "guest")
    assert "Gast" in speech and "Privat" not in speech and "Alle" in speech
    flow = hass.config_entries.options
    result = await flow.async_init(entry.entry_id)
    await flow.async_configure(result["flow_id"], {"next_step_id": "sentence_test"})
    result = await flow.async_configure(result["flow_id"], {"mode": "daily_overview"})
    speech = result["description_placeholders"]["result"]
    assert "Alle" in speech and "Privat" not in speech and "Gast" not in speech

"""Private notes never reach what every user can read (2.0)."""

from __future__ import annotations

import json
import random

from homeassistant.core import HomeAssistant

from .conftest import SetupEntry

CATEGORIES = ["Inbox", "Alltag", "Tagebuch"]


async def _public_text(hass: HomeAssistant) -> str:
    """Return all states and to-do items every user can read, as one text."""
    states = [
        {"id": s.entity_id, "state": s.state, "attributes": dict(s.attributes)}
        for s in hass.states.async_all()
        if "brainstorm" in s.entity_id
    ]
    todo_ids = [s["id"] for s in states if s["id"].startswith("todo.")]
    items = await hass.services.async_call(
        "todo",
        "get_items",
        {"entity_id": todo_ids},
        blocking=True,
        return_response=True,
    )
    return json.dumps([states, items], default=str, ensure_ascii=False)


async def test_private_notes_stay_private_in_any_sequence(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Forty seeded random steps never show a private note to everyone."""
    olaf = await hass.auth.async_create_user("Olaf")
    frida = await hass.auth.async_create_user("Frida")
    entry = await setup_entry(
        options={"privacy_enabled": True, "privacy_owner": olaf.id}
    )
    store = entry.runtime_data
    await store.async_add_category("Tagebuch")
    rnd = random.Random(2026)
    owners = [olaf.id, frida.id]

    for number in range(40):
        ids = [i["id"] for i in store.ideas]
        action = rnd.choice(
            ["add", "add", "share", "unshare", "category", "move", "done", "rename"]
        )
        if action == "add" or not ids:
            await store.async_add_idea(
                f"Geheimnis{number}x",
                category=rnd.choice(store.categories),
                owner=rnd.choice(owners),
                verbatim=True,
            )
        elif action in ("share", "unshare"):
            idea = store.get_idea(rnd.choice(ids))
            await store.async_set_idea_shares(
                [idea["id"]],
                {"all": "view" if action == "share" else None},
                store.owner_of(idea),
            )
        elif action == "category":
            await store.async_set_category_shares(
                rnd.choice(owners),
                rnd.choice(store.categories),
                {"all": rnd.choice(["view", None])},
            )
        elif action == "move":
            await store.async_update_idea(
                rnd.choice(ids), category=rnd.choice(store.categories)
            )
        elif action == "done":
            await store.async_update_idea(rnd.choice(ids), status="completed")
        else:
            own = [c for c in store.categories if c != "Inbox"]
            if own:
                old = rnd.choice(own)
                await store.async_rename_category(old, f"{old[:4]}{number}")
        await hass.async_block_till_done()

        public = await _public_text(hass)
        for idea in store.ideas:
            marker = idea["text"]
            if store.is_shared_with_all(idea):
                if idea["status"] == "active":
                    assert marker in public, (number, action, marker)
            else:
                assert marker not in public, (number, action, marker)

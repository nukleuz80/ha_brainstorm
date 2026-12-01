"""A removed category leaves nothing behind (v1.30.11)."""

from __future__ import annotations

from homeassistant.core import HomeAssistant

from .conftest import SetupEntry


async def _shared_diary(hass: HomeAssistant, setup_entry: SetupEntry) -> tuple:
    """Return a store whose owner shares the category Tagebuch with a guest."""
    owner = await hass.auth.async_create_user("Owner")
    guest = await hass.auth.async_create_user("Gast")
    entry = await setup_entry(
        options={"privacy_enabled": True, "privacy_owner": owner.id}
    )
    store = entry.runtime_data
    await store.async_add_category("Tagebuch")
    await store.async_set_category_shares(owner.id, "Tagebuch", {guest.id: "view"})
    return store, guest


async def test_a_category_made_again_is_not_shared_again(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Removing and adding 'Tagebuch' again does not share it with the guest."""
    store, guest = await _shared_diary(hass, setup_entry)

    await store.async_remove_category("Tagebuch")
    await store.async_add_category("Tagebuch")
    idea = await store.async_add_idea("Geheimer Gedanke", category="Tagebuch")

    assert not store.can_access(store.get_idea(idea["id"]), guest.id)


async def test_removing_in_the_comma_list_forgets_the_shares_too(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """The comma list of the settings removes like the delete field does."""
    store, guest = await _shared_diary(hass, setup_entry)
    await store.async_set_category_style("Tagebuch", icon="mdi:book")

    await store.async_set_categories(
        [name for name in store.categories if name != "Tagebuch"]
    )
    await store.async_add_category("Tagebuch")
    idea = await store.async_add_idea("Geheimer Gedanke", category="Tagebuch")

    assert not store.can_access(store.get_idea(idea["id"]), guest.id)
    assert "Tagebuch" not in store.category_icons


async def test_other_categories_keep_their_shares(
    hass: HomeAssistant, setup_entry: SetupEntry
) -> None:
    """Only the removed category forgets its shares."""
    store, guest = await _shared_diary(hass, setup_entry)
    owner = store.options["privacy_owner"]
    await store.async_set_category_shares(owner, "Alltag", {guest.id: "view"})

    await store.async_remove_category("Tagebuch")
    idea = await store.async_add_idea("Einkaufen", category="Alltag")

    assert store.can_access(store.get_idea(idea["id"]), guest.id)

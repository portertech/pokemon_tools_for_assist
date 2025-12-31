"""Tests for Pokemon Tools for Assist initialization."""

from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant

from custom_components.pokemon_tools_for_assist.const import DOMAIN


async def test_async_setup(hass: HomeAssistant):
    """Test async_setup initializes domain data."""
    from custom_components.pokemon_tools_for_assist import async_setup

    result = await async_setup(hass, {})

    assert result is True
    assert DOMAIN in hass.data


async def test_async_setup_entry(hass: HomeAssistant):
    """Test async_setup_entry sets up from config entry."""
    from custom_components.pokemon_tools_for_assist import async_setup_entry
    from custom_components.pokemon_tools_for_assist.const import DOMAIN

    # Initialize domain data
    hass.data.setdefault(DOMAIN, {})

    # Create a mock config entry
    from homeassistant.config_entries import ConfigEntry

    entry = ConfigEntry(
        version=1,
        domain=DOMAIN,
        title="Pokemon Tools for Assist",
        data={
            "pokemon_pokedex_enabled": True,
            "pokemon_tcg_enabled": False,
            "pokemon_games_enabled": False,
        },
        source="user",
        entry_id="test_entry_id",
    )

    # Add the entry to hass
    hass.config_entries._entries[entry.entry_id] = entry

    with patch(
        "custom_components.pokemon_tools_for_assist.llm_functions.llm.async_register_api"
    ) as mock_register:
        mock_register.return_value = lambda: None
        result = await async_setup_entry(hass, entry)

    assert result is True


async def test_async_unload_entry(hass: HomeAssistant):
    """Test async_unload_entry cleans up properly."""
    from custom_components.pokemon_tools_for_assist import (
        async_setup_entry,
        async_unload_entry,
    )
    from custom_components.pokemon_tools_for_assist.const import DOMAIN

    # Initialize domain data
    hass.data.setdefault(DOMAIN, {})

    # Create a mock config entry
    from homeassistant.config_entries import ConfigEntry

    entry = ConfigEntry(
        version=1,
        domain=DOMAIN,
        title="Pokemon Tools for Assist",
        data={
            "pokemon_pokedex_enabled": True,
            "pokemon_tcg_enabled": False,
            "pokemon_games_enabled": False,
        },
        source="user",
        entry_id="test_entry_id",
    )

    # Add the entry to hass
    hass.config_entries._entries[entry.entry_id] = entry

    with patch(
        "custom_components.pokemon_tools_for_assist.llm_functions.llm.async_register_api"
    ) as mock_register:
        mock_register.return_value = lambda: None
        await async_setup_entry(hass, entry)

    result = await async_unload_entry(hass, entry)

    assert result is True
    assert DOMAIN not in hass.data

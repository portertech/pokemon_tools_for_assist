"""Tests for Pokemon Tools for Assist config flow."""

from unittest.mock import patch

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.pokemon_tools_for_assist.const import DOMAIN


async def test_form_user_step(hass: HomeAssistant):
    """Test the initial user step shows the form."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "user"


async def test_form_user_step_no_services(hass: HomeAssistant):
    """Test completing setup without selecting any services."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "pokemon_pokedex_enabled": False,
            "pokemon_tcg_enabled": False,
            "pokemon_games_enabled": False,
        },
    )

    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["title"] == "Pokemon Tools for Assist"


async def test_form_user_step_with_pokedex(hass: HomeAssistant):
    """Test completing setup with Pokedex enabled."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    # Select Pokedex
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "pokemon_pokedex_enabled": True,
            "pokemon_tcg_enabled": False,
            "pokemon_games_enabled": False,
        },
    )

    # Should show Pokedex configuration step
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "pokemon_pokedex"

    # Configure Pokedex settings
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"pokemon_pokedex_num_results": 3},
    )

    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"]["pokemon_pokedex_enabled"] is True
    assert result["data"]["pokemon_pokedex_num_results"] == 3


async def test_single_instance_allowed(hass: HomeAssistant):
    """Test that only one instance is allowed."""
    # Create an existing entry
    from homeassistant.config_entries import ConfigEntry

    entry = ConfigEntry(
        version=1,
        domain=DOMAIN,
        title="Pokemon Tools for Assist",
        data={},
        source="user",
        entry_id="existing_entry",
    )
    hass.config_entries._entries[entry.entry_id] = entry

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    assert result["type"] == FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"

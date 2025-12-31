"""Pytest fixtures for Pokemon Tools for Assist tests."""

import pytest

from custom_components.pokemon_tools_for_assist.const import DOMAIN


@pytest.fixture
def mock_config_entry():
    """Return a mock config entry."""
    from homeassistant.config_entries import ConfigEntry

    return ConfigEntry(
        version=1,
        domain=DOMAIN,
        title="Pokemon Tools for Assist",
        data={
            "pokemon_pokedex_enabled": True,
            "pokemon_tcg_enabled": True,
            "pokemon_games_enabled": True,
        },
        source="user",
        entry_id="test_entry_id",
    )

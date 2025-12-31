"""LLM function implementations for Pokemon data services."""

import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import llm

from .const import (
    CONF_POKEMON_GAMES_ENABLED,
    CONF_POKEMON_POKEDEX_ENABLED,
    DOMAIN,
    POKEMON_API_NAME,
    POKEMON_SERVICES_PROMPT,
)
from .pokemon_games import SearchPokemonGamesTool
from .pokemon_pokedex import SearchPokemonPokedexTool

_LOGGER = logging.getLogger(__name__)

POKEMON_CONF_ENABLED_MAP = [
    (CONF_POKEMON_POKEDEX_ENABLED, SearchPokemonPokedexTool),
    (CONF_POKEMON_GAMES_ENABLED, SearchPokemonGamesTool),
]


class PokemonAPI(llm.API):
    """Pokemon Database API for LLM integration."""

    def __init__(self, hass: HomeAssistant, name: str) -> None:
        """Initialize the API."""
        super().__init__(hass=hass, id=DOMAIN, name=name)

    def get_enabled_tools(self) -> list:
        """Get list of enabled Pokemon tools."""
        config_data = self.hass.data[DOMAIN].get("config", {})
        entry = next(iter(self.hass.config_entries.async_entries(DOMAIN)))
        config_data = {**config_data, **entry.options}
        tools = []

        for key, tool_class in POKEMON_CONF_ENABLED_MAP:
            tool_enabled = config_data.get(key)
            if tool_enabled:
                tools.append(tool_class())

        return tools

    async def async_get_api_instance(
        self, llm_context: llm.LLMContext
    ) -> llm.APIInstance:
        """Get API instance."""
        return llm.APIInstance(
            api=self,
            api_prompt=POKEMON_SERVICES_PROMPT,
            llm_context=llm_context,
            tools=self.get_enabled_tools(),
        )


async def setup_llm_functions(hass: HomeAssistant, config_data: dict[str, Any]) -> None:
    """Set up LLM functions for Pokemon data services."""
    # Check if already set up with same config to avoid unnecessary work
    if (
        DOMAIN in hass.data
        and "api" in hass.data[DOMAIN]
        and hass.data[DOMAIN].get("config") == config_data
    ):
        return

    # Only clean up if we already have an API registered
    if DOMAIN in hass.data and "api" in hass.data[DOMAIN]:
        await cleanup_llm_functions(hass)

    # Store API instance and config in hass.data
    hass.data.setdefault(DOMAIN, {})
    pokemon_api = PokemonAPI(hass, POKEMON_API_NAME)

    hass.data[DOMAIN]["api"] = pokemon_api
    hass.data[DOMAIN]["config"] = config_data.copy()
    hass.data[DOMAIN]["unregister_api"] = None

    # Register the API with Home Assistant's LLM system
    try:
        if pokemon_api.get_enabled_tools():
            hass.data[DOMAIN]["unregister_api"] = llm.async_register_api(
                hass, pokemon_api
            )
    except Exception:
        _LOGGER.exception("Failed to register Pokemon LLM API")
        raise


async def cleanup_llm_functions(hass: HomeAssistant) -> None:
    """Clean up LLM functions."""
    if DOMAIN in hass.data:
        # Unregister API if we have the unregister function
        unreg_func = hass.data[DOMAIN].get("unregister_api")
        if unreg_func:
            try:
                unreg_func()
            except Exception as e:
                _LOGGER.debug("Error unregistering Pokemon LLM API: %s", e)

        # Clean up stored data
        hass.data.pop(DOMAIN, None)

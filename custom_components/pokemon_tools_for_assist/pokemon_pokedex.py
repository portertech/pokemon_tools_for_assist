"""Tool for searching Pokemon data on PokemonDB."""

import logging
import re
import urllib.parse

import voluptuous as vol
from bs4 import BeautifulSoup
from homeassistant.core import HomeAssistant
from homeassistant.helpers import llm
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util.json import JsonObjectType

from .cache import SQLiteCache
from .const import (
    CONF_POKEMON_POKEDEX_NUM_RESULTS,
    DOMAIN,
    POKEMONDB_BASE_URL,
)
from .pokemondb_search import (
    ResultType,
    filter_results_by_type,
    parse_search_results,
    search_result_to_dict,
)

_LOGGER = logging.getLogger(__name__)

# Cache TTL for Pokemon data (24 hours in seconds)
CACHE_TTL_SECONDS = 86400


def extract_pokemon_data(html: str, pokemon_name: str) -> dict:
    """Extract Pokemon data from PokemonDB HTML content."""
    soup = BeautifulSoup(html, "html.parser")
    data = {"name": pokemon_name}

    # Get Pokemon types
    type_cell = soup.find("th", string="Type")
    if type_cell:
        type_links = type_cell.find_next_sibling("td")
        if type_links:
            types = [a.get_text(strip=True) for a in type_links.find_all("a")]
            data["types"] = types

    # Get base stats
    stats_table = soup.find("h2", string="Base stats")
    if stats_table:
        stats_div = stats_table.find_next("div", class_="resp-scroll")
        if stats_div:
            stats = {}
            for row in stats_div.find_all("tr"):
                stat_name = row.find("th")
                stat_value = row.find("td", class_="cell-num")
                if stat_name and stat_value:
                    name = stat_name.get_text(strip=True)
                    value = stat_value.get_text(strip=True)
                    stats[name] = value
            if stats:
                data["base_stats"] = stats

    # Get species info
    species_cell = soup.find("th", string="Species")
    if species_cell:
        species_td = species_cell.find_next_sibling("td")
        if species_td:
            data["species"] = species_td.get_text(strip=True)

    # Get height and weight
    height_cell = soup.find("th", string="Height")
    if height_cell:
        height_td = height_cell.find_next_sibling("td")
        if height_td:
            data["height"] = height_td.get_text(strip=True)

    weight_cell = soup.find("th", string="Weight")
    if weight_cell:
        weight_td = weight_cell.find_next_sibling("td")
        if weight_td:
            data["weight"] = weight_td.get_text(strip=True)

    # Get abilities
    abilities_cell = soup.find("th", string="Abilities")
    if abilities_cell:
        abilities_td = abilities_cell.find_next_sibling("td")
        if abilities_td:
            abilities = []
            for a in abilities_td.find_all("a"):
                ability_name = a.get_text(strip=True)
                # Check if it's a hidden ability
                small = a.find_next_sibling("small")
                if small and "hidden" in small.get_text().lower():
                    ability_name += " (Hidden)"
                abilities.append(ability_name)
            if abilities:
                data["abilities"] = abilities

    # Get Pokedex entry/description
    flavor_div = soup.find("h2", string=re.compile(r"Pok.dex entries"))
    if flavor_div:
        entries_table = flavor_div.find_next("table")
        if entries_table:
            # Get the first entry
            first_row = entries_table.find("tr")
            if first_row:
                entry_td = first_row.find("td", class_="cell-pokemon-desc")
                if entry_td:
                    data["pokedex_entry"] = entry_td.get_text(strip=True)

    # Get evolution chain
    evo_section = soup.find("h2", string="Evolution chart")
    if evo_section:
        evo_div = evo_section.find_next("div", class_="infocard-list-evo")
        if evo_div:
            evolutions = []
            for card in evo_div.find_all("div", class_="infocard"):
                poke_name = card.find("a", class_="ent-name")
                if poke_name:
                    evolutions.append(poke_name.get_text(strip=True))
            if evolutions:
                data["evolution_chain"] = evolutions

    return data


class SearchPokemonPokedexTool(llm.Tool):
    """Tool for searching Pokemon data on PokemonDB."""

    name = "search_pokemon_pokedex"
    description = (
        "Use this tool to retrieve Pokemon data from PokemonDB. "
        "This includes Pokedex entries, base stats (HP, Attack, Defense, Sp. Atk, "
        "Sp. Def, Speed), types, abilities, height, weight, evolution chains, "
        "and other Pokemon information. Search by Pokemon name or Pokedex number."
    )

    parameters = vol.Schema(
        {
            vol.Required(
                "query",
                description="The Pokemon name or Pokedex number to search for "
                "(e.g., 'Pikachu', 'Charizard', '25', 'Eevee evolutions')",
            ): str,
        }
    )

    async def async_call(
        self,
        hass: HomeAssistant,
        tool_input: llm.ToolInput,
        llm_context: llm.LLMContext,
    ) -> JsonObjectType:
        """Execute the Pokemon search."""
        config_data = hass.data[DOMAIN].get("config", {})
        entry = next(iter(hass.config_entries.async_entries(DOMAIN)))
        config_data = {**config_data, **entry.options}

        query = tool_input.tool_args["query"]
        num_results = config_data.get(CONF_POKEMON_POKEDEX_NUM_RESULTS, 1)

        _LOGGER.info("PokemonDB Pokedex search requested for: %s", query)

        cache = SQLiteCache()
        cache_key = f"pokedex_{query.lower()}"

        # Check cache first
        cached_response = cache.get(cache_key, {"query": query}, max_age=CACHE_TTL_SECONDS)
        if cached_response:
            return cached_response

        try:
            session = async_get_clientsession(hass)

            # First try direct Pokemon page for exact matches
            pokemon_slug = query.lower().strip().replace(" ", "-")
            direct_url = f"{POKEMONDB_BASE_URL}/pokedex/{urllib.parse.quote(pokemon_slug)}"

            async with session.get(direct_url, timeout=30) as resp:
                if resp.status == 200:
                    html = await resp.text()

                    # Check if this is actually a Pokemon page
                    if "Pokedex" in html and "Base stats" in html:
                        pokemon_data = extract_pokemon_data(html, query.title())
                        pokemon_data["url"] = direct_url

                        result = {"results": [pokemon_data]}
                        cache.set(cache_key, {"query": query}, result)
                        return result

            # Use the unified search endpoint
            search_url = f"{POKEMONDB_BASE_URL}/search"
            search_params = {"q": query}

            async with session.get(search_url, params=search_params, timeout=30) as resp:
                if resp.status != 200:
                    _LOGGER.error(
                        "PokemonDB search received HTTP %s error", resp.status
                    )
                    return {"error": f"PokemonDB search error: {resp.status}"}

                html = await resp.text()

                # Parse and filter for Pokemon results
                all_results = parse_search_results(html)
                pokemon_results = filter_results_by_type(
                    all_results,
                    [ResultType.POKEMON]
                )

                if not pokemon_results:
                    return {"result": f"No Pokemon found for '{query}'"}

                # Limit results
                pokemon_results = pokemon_results[:num_results]

                # Get detailed info for each Pokemon
                detailed_results = []
                for result in pokemon_results:
                    pokemon_url = result.url

                    try:
                        async with session.get(pokemon_url, timeout=30) as detail_resp:
                            if detail_resp.status == 200:
                                detail_html = await detail_resp.text()
                                pokemon_data = extract_pokemon_data(
                                    detail_html, result.name
                                )
                                pokemon_data["url"] = pokemon_url
                                detailed_results.append(pokemon_data)
                            else:
                                # Fall back to basic info from search
                                detailed_results.append(search_result_to_dict(result))
                    except Exception as e:
                        _LOGGER.debug(
                            "Failed to get details for %s: %s", result.name, e
                        )
                        detailed_results.append(search_result_to_dict(result))

                response = {"results": detailed_results}
                cache.set(cache_key, {"query": query}, response)
                return response

        except Exception:
            _LOGGER.exception("PokemonDB Pokedex search error")
            return {"error": "Error searching PokemonDB Pokedex"}

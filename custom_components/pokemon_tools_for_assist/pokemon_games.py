"""Tool for searching Pokemon video game information on PokemonDB."""

import logging

import voluptuous as vol
from bs4 import BeautifulSoup
from homeassistant.core import HomeAssistant
from homeassistant.helpers import llm
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util.json import JsonObjectType

from .cache import SQLiteCache
from .const import (
    CONF_POKEMON_GAMES_NUM_RESULTS,
    DOMAIN,
    POKEMONDB_BASE_URL,
    POKEMON_GAMES,
)
from .pokemondb_search import (
    ResultType,
    filter_results_by_type,
    parse_search_results,
    search_result_to_dict,
)

_LOGGER = logging.getLogger(__name__)

# Cache TTL for game data (24 hours in seconds)
CACHE_TTL_SECONDS = 86400


def normalize_game_name(game: str) -> str | None:
    """
    Normalize game name to URL slug format.

    Attempts to match user input to a known game slug.
    """
    if not game:
        return None

    # Convert to lowercase and replace spaces with hyphens
    slug = game.lower().strip().replace(" ", "-").replace("&", "-")
    # Remove duplicate hyphens
    while "--" in slug:
        slug = slug.replace("--", "-")

    # Check if it matches a known game
    if slug in POKEMON_GAMES:
        return slug

    # Try partial match
    for known_game in POKEMON_GAMES:
        if slug in known_game or known_game in slug:
            return known_game

    # Try matching by game name
    for known_game, info in POKEMON_GAMES.items():
        game_name_slug = info["name"].lower().replace(" ", "-").replace("&", "-")
        if slug in game_name_slug or game_name_slug in slug:
            return known_game

    return None


def extract_game_content(html: str, source_url: str) -> list[dict]:
    """Extract game-specific content from PokemonDB HTML."""
    soup = BeautifulSoup(html, "html.parser")
    sections = []

    # Find all heading elements that mark section starts
    headings = soup.find_all(["h1", "h2", "h3", "h4"])

    for heading in headings:
        title = heading.get_text(strip=True)
        if not title:
            continue

        # Collect content until next heading
        content_parts = []
        for sibling in heading.find_next_siblings():
            if sibling.name in ["h1", "h2", "h3", "h4"]:
                break
            text = sibling.get_text(strip=True)
            if text:
                content_parts.append(text)

        content = " ".join(content_parts)

        # Only include sections with actual content
        if content:
            sections.append({
                "title": title,
                "content": content[:2000],  # Limit content length
                "url": source_url,
            })

    return sections


def extract_pokemon_list(html: str) -> list[dict]:
    """Extract Pokemon list from a game's Pokedex page."""
    soup = BeautifulSoup(html, "html.parser")
    pokemon_list = []

    # Find Pokemon infocards
    infocards = soup.find_all("div", class_="infocard")

    for card in infocards[:50]:  # Limit to first 50
        name_elem = card.find("a", class_="ent-name")
        if name_elem:
            name = name_elem.get_text(strip=True)
            href = name_elem.get("href", "")

            # Get types
            types = []
            type_links = card.find_all("a", class_="itype")
            for type_link in type_links:
                types.append(type_link.get_text(strip=True))

            # Get Pokedex number
            small = card.find("small")
            number = small.get_text(strip=True) if small else ""

            pokemon_list.append({
                "name": name,
                "number": number,
                "types": types,
                "url": f"{POKEMONDB_BASE_URL}{href}" if href else "",
            })

    return pokemon_list


def search_sections(sections: list[dict], query: str, num_results: int) -> list[dict]:
    """Search sections for query matches, prioritizing title matches."""
    query_lower = query.lower()
    title_matches = []
    content_matches = []

    for section in sections:
        title_lower = section.get("title", "").lower()
        content_lower = section.get("content", "").lower()

        if query_lower in title_lower:
            title_matches.append(section)
        elif query_lower in content_lower:
            content_matches.append(section)

    # Combine results, prioritizing title matches
    results = title_matches + content_matches
    return results[:num_results]


class SearchPokemonGamesTool(llm.Tool):
    """Tool for searching Pokemon video game information on PokemonDB."""

    name = "search_pokemon_games"
    description = (
        "Use this tool to retrieve Pokemon video game information from PokemonDB. "
        "This includes game-specific Pokedex, new Pokemon, regional forms, "
        "game mechanics, and features. Supports games like Scarlet & Violet, "
        "Legends: Arceus, Sword & Shield, and more. Optionally specify a game title "
        "to search game-specific information."
    )

    parameters = vol.Schema(
        {
            vol.Required(
                "query",
                description="The game topic to search for "
                "(e.g., 'new Pokemon', 'Paldea region', 'Terastallization', "
                "'gym leaders', 'legendary Pokemon')",
            ): str,
            vol.Optional(
                "game",
                description="Optional game title to search within "
                "(e.g., 'Scarlet Violet', 'Sword Shield', 'Legends Arceus')",
            ): str,
        }
    )

    async def async_call(
        self,
        hass: HomeAssistant,
        tool_input: llm.ToolInput,
        llm_context: llm.LLMContext,
    ) -> JsonObjectType:
        """Execute the Pokemon games search."""
        config_data = hass.data[DOMAIN].get("config", {})
        entry = next(iter(hass.config_entries.async_entries(DOMAIN)))
        config_data = {**config_data, **entry.options}

        query = tool_input.tool_args["query"]
        game_input = tool_input.tool_args.get("game")
        num_results = config_data.get(CONF_POKEMON_GAMES_NUM_RESULTS, 3)

        _LOGGER.info(
            "PokemonDB Games search requested for: %s (game: %s)", query, game_input
        )

        cache = SQLiteCache()
        cache_key = f"games_{query.lower()}_{game_input or 'all'}"

        # Check cache first
        cached_response = cache.get(
            cache_key, {"query": query, "game": game_input}, max_age=CACHE_TTL_SECONDS
        )
        if cached_response:
            return cached_response

        try:
            session = async_get_clientsession(hass)
            all_sections = []

            # First, try the unified search endpoint
            search_query = f"{query} {game_input}" if game_input else query
            search_url = f"{POKEMONDB_BASE_URL}/search"
            search_params = {"q": search_query}

            async with session.get(search_url, params=search_params, timeout=30) as resp:
                if resp.status == 200:
                    html = await resp.text()

                    # Parse and filter for game-related results
                    search_results = parse_search_results(html)
                    game_results = filter_results_by_type(
                        search_results,
                        [ResultType.GAME, ResultType.POKEMON, ResultType.LOCATION]
                    )

                    # Convert to dict format and add to results
                    for result in game_results[:num_results]:
                        result_dict = search_result_to_dict(result)
                        result_dict["source"] = "search"
                        all_sections.append(result_dict)

            # Also check game-specific pages for more detailed info
            if game_input:
                game_slug = normalize_game_name(game_input)
                if not game_slug:
                    # List known games if unknown
                    known_games = [info["name"] for info in POKEMON_GAMES.values()]
                    return {
                        "error": f"Unknown game: {game_input}. "
                        f"Known games include: {', '.join(known_games[:5])}..."
                    }
                games_to_search = {game_slug: POKEMON_GAMES[game_slug]}
            else:
                # Default to most recent games
                games_to_search = {
                    k: v
                    for k, v in list(POKEMON_GAMES.items())[:3]
                }

            # Fetch and parse each game's pages
            for game_slug, game_info in games_to_search.items():
                base_url = f"{POKEMONDB_BASE_URL}{game_info['url']}"

                # Fetch main game page
                try:
                    async with session.get(base_url, timeout=30) as resp:
                        if resp.status == 200:
                            html = await resp.text()
                            sections = extract_game_content(html, base_url)
                            for section in sections:
                                section["game"] = game_info["name"]
                            all_sections.extend(sections)
                        else:
                            _LOGGER.warning(
                                "PokemonDB returned HTTP %s for %s",
                                resp.status,
                                base_url,
                            )
                except Exception as e:
                    _LOGGER.warning("Failed to fetch %s: %s", base_url, e)

                # Also try to fetch Pokedex page for the game
                pokedex_url = f"{base_url}/pokedex"
                try:
                    async with session.get(pokedex_url, timeout=30) as resp:
                        if resp.status == 200:
                            html = await resp.text()

                            # Add Pokedex summary as a section
                            pokemon_list = extract_pokemon_list(html)
                            if pokemon_list:
                                # Create a summary section
                                summary = f"The {game_info['name']} Pokedex contains Pokemon such as: "
                                summary += ", ".join([p["name"] for p in pokemon_list[:20]])
                                if len(pokemon_list) > 20:
                                    summary += f", and {len(pokemon_list) - 20} more..."

                                all_sections.append({
                                    "title": f"{game_info['name']} Pokedex",
                                    "content": summary,
                                    "url": pokedex_url,
                                    "game": game_info["name"],
                                    "pokemon_count": len(pokemon_list),
                                })

                except Exception as e:
                    _LOGGER.debug("Failed to fetch Pokedex for %s: %s", game_slug, e)

        except Exception:
            _LOGGER.exception("PokemonDB Games search error")
            return {"error": "Error searching PokemonDB Games"}

        if not all_sections:
            source = game_input if game_input else "Pokemon games"
            return {"result": f"No content found for {source}"}

        # Search the sections
        results = search_sections(all_sections, query, num_results)

        if not results:
            # If no specific matches, return general results
            results = all_sections[:num_results]

        response = {"results": results}
        cache.set(cache_key, {"query": query, "game": game_input}, response)
        return response

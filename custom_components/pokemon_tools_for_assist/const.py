"""
Constants for the pokemon_tools_for_assist custom component.

This module defines configuration keys and domain names for Pokemon
data integrations using pokemondb.net.
"""

DOMAIN = "pokemon_tools_for_assist"
ADDON_NAME = "Pokemon Tools for Assist"

POKEMON_API_NAME = "Pokemon Database"

# SQLite Cache

CONF_CACHE_MAX_AGE = "cache_max_age"

POKEMON_SERVICES_PROMPT = """
You may use the Pokemon tools to look up information about the Pokemon universe.
- Use the Pokedex tool for Pokemon data including stats, types, abilities, evolution chains, and Pokedex entries.
- Use the Games tool for Pokemon video game information including region details and game-specific features.
""".strip()

# Pokemon Pokedex-specific constants

CONF_POKEMON_POKEDEX_ENABLED = "pokemon_pokedex_enabled"
CONF_POKEMON_POKEDEX_NUM_RESULTS = "pokemon_pokedex_num_results"

# Pokemon Games-specific constants

CONF_POKEMON_GAMES_ENABLED = "pokemon_games_enabled"
CONF_POKEMON_GAMES_NUM_RESULTS = "pokemon_games_num_results"

# PokemonDB base URL
POKEMONDB_BASE_URL = "https://pokemondb.net"

# Pokemon game generations and their games
POKEMON_GAMES = {
    "scarlet-violet": {
        "name": "Scarlet & Violet",
        "generation": 9,
        "url": "/scarlet-violet",
    },
    "legends-arceus": {
        "name": "Legends: Arceus",
        "generation": 8,
        "url": "/legends-arceus",
    },
    "brilliant-diamond-shining-pearl": {
        "name": "Brilliant Diamond & Shining Pearl",
        "generation": 8,
        "url": "/brilliant-diamond-shining-pearl",
    },
    "sword-shield": {
        "name": "Sword & Shield",
        "generation": 8,
        "url": "/sword-shield",
    },
    "lets-go-pikachu-eevee": {
        "name": "Let's Go Pikachu & Eevee",
        "generation": 7,
        "url": "/lets-go-pikachu-eevee",
    },
    "ultra-sun-ultra-moon": {
        "name": "Ultra Sun & Ultra Moon",
        "generation": 7,
        "url": "/ultra-sun-ultra-moon",
    },
    "sun-moon": {
        "name": "Sun & Moon",
        "generation": 7,
        "url": "/sun-moon",
    },
}

# Pokemon types for reference
POKEMON_TYPES = [
    "normal",
    "fire",
    "water",
    "electric",
    "grass",
    "ice",
    "fighting",
    "poison",
    "ground",
    "flying",
    "psychic",
    "bug",
    "rock",
    "ghost",
    "dragon",
    "dark",
    "steel",
    "fairy",
]

# Service defaults

SERVICE_DEFAULTS = {
    CONF_POKEMON_POKEDEX_NUM_RESULTS: 1,
    CONF_POKEMON_GAMES_NUM_RESULTS: 1,
}

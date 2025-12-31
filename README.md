# Pokemon Tools for Assist _(Custom Integration for Home Assistant)_

Gotta catch 'em all with your Home Assistant! This custom integration provides Pokemon data tools for LLM-backed Assist, allowing your AI assistant to answer questions about the Pokemon universe using data from [PokemonDB](https://pokemondb.net/).

## Features

* **Pokedex** - Pokemon stats, types, abilities, evolution chains, and Pokedex entries
* **Games** - Pokemon video game information including Scarlet & Violet, Legends: Arceus, and more

Each tool is optional and configurable via the integrations UI. No API keys required!

A caching layer reduces latency on repeated requests for the same information within a 2-hour period.

---

## Installation

### Install via HACS (recommended)

Have [HACS](https://hacs.xyz/) installed, this will allow you to update easily.

* Add Pokemon Tools for Assist to HACS as a custom repository:
  - In HACS, go to **Integrations**
  - Click the three dots in the top right and select **Custom repositories**
  - Add `https://github.com/portertech/pokemon_tools_for_assist` as a custom repository
  - Category: **Integration**

* Click **Download** on the `Pokemon Tools for Assist` integration.
* Restart Home Assistant.

<details><summary>Manual Install</summary>

* Copy the `pokemon_tools_for_assist` folder from [latest release](https://github.com/portertech/pokemon_tools_for_assist/releases/latest) to the [
  `custom_components` folder](https://developers.home-assistant.io/docs/creating_integration_file_structure/#where-home-assistant-looks-for-integrations) in your config directory.
* Restart Home Assistant.

</details>

## Integration Configuration

After installation, configure the integration through Home Assistant's UI:

1. Go to `Settings` → `Devices & Services`.
2. Click `Add Integration`.
3. Search for `Pokemon Tools for Assist`.
4. Follow the setup wizard to enable your desired data sources.

## Conversation Agent Configuration

Once the integration is installed and configured, you will need to enable it within your Conversation Agent entities.

For the Ollama and OpenAI Conversation integrations, this can be found within your Conversation Agent configuration options, beneath
the `Control Home Assistant` heading. Enable the following API:

- **Pokemon Database**

Now you can ask your assistant questions like:
- "What are Pikachu's stats?"
- "What type is Charizard?"
- "How does Eevee evolve?"
- "What Pokemon are in Scarlet and Violet?"
- "What is Terastallization?"

---

## Tools

### Pokedex

Searches [PokemonDB](https://pokemondb.net/pokedex) for Pokemon data including stats, types, abilities, evolution chains, and Pokedex entries.

#### Requirements

* No API key required
* Scrapes and caches PokemonDB pages (24-hour cache)

#### Configuration Steps

1. Select "Pokemon Pokedex" during setup
2. Configure the number of results to return (1-10)

#### Options

| Setting             | Required | Default | Description                     |
|---------------------|----------|---------|---------------------------------|
| `Number of Results` | Yes      | `1`     | Number of Pokemon to return     |

---

### Games

Searches [PokemonDB](https://pokemondb.net/) for Pokemon video game information including game-specific Pokedex, new Pokemon, and game mechanics.

#### Requirements

* No API key required
* Scrapes and caches PokemonDB pages (24-hour cache)

#### Configuration Steps

1. Select "Pokemon Games" during setup
2. Configure the number of results to return (1-10)

#### Options

| Setting             | Required | Default | Description                     |
|---------------------|----------|---------|---------------------------------|
| `Number of Results` | Yes      | `1`     | Number of game results to return |

#### Supported Games

The Pokemon Games tool supports information for games including:

- Scarlet & Violet
- Legends: Arceus
- Brilliant Diamond & Shining Pearl
- Sword & Shield
- Let's Go Pikachu & Eevee
- Ultra Sun & Ultra Moon
- Sun & Moon

---

## Usage Examples

Ask your Home Assistant about:

### Pokedex
- **Pokemon Stats**: "What are Pikachu's base stats?", "How much HP does Snorlax have?"
- **Types**: "What type is Gengar?", "What are Gyarados's types?"
- **Evolution**: "How does Eevee evolve?", "What does Charmander evolve into?"
- **Abilities**: "What abilities does Dragonite have?"
- **Pokedex Entries**: "Tell me about Mewtwo", "What is Bulbasaur?"

### Games
- **New Pokemon**: "What new Pokemon are in Scarlet and Violet?"
- **Game Mechanics**: "What is Terastallization?", "How does Mega Evolution work?"
- **Regional Info**: "Tell me about the Paldea region"
- **Game Features**: "What are the starters in Sword and Shield?"

The integration will search enabled sources based on the query, giving your assistant access to comprehensive Pokemon data.

---

## Acknowledgements

This integration is inspired by [WH40k Tools for Assist](https://github.com/portertech/wh40k_tools_for_assist), adapted to provide Pokemon data tools.

Data sourced from [PokemonDB](https://pokemondb.net/) - a comprehensive Pokemon database.

[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

---

Gotta catch 'em all!

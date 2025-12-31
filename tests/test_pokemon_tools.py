"""Tests for Pokemon Tools for Assist tool implementations."""

import pytest

from custom_components.pokemon_tools_for_assist.pokemon_pokedex import (
    extract_pokemon_data,
)
from custom_components.pokemon_tools_for_assist.pokemon_games import (
    normalize_game_name,
    search_sections,
)
from custom_components.pokemon_tools_for_assist.pokemondb_search import (
    ResultType,
    SearchResult,
    classify_result_type,
    filter_results_by_type,
    parse_search_results,
    search_result_to_dict,
)


class TestPokemonDBSearch:
    """Tests for the shared PokemonDB search module."""

    def test_classify_result_type_pokemon(self):
        """Test classifying Pokemon URLs."""
        assert classify_result_type("/pokedex/pikachu") == ResultType.POKEMON
        assert classify_result_type("/pokedex/25") == ResultType.POKEMON

    def test_classify_result_type_move(self):
        """Test classifying move URLs."""
        assert classify_result_type("/move/thunderbolt") == ResultType.MOVE

    def test_classify_result_type_ability(self):
        """Test classifying ability URLs."""
        assert classify_result_type("/ability/static") == ResultType.ABILITY

    def test_classify_result_type_item(self):
        """Test classifying item URLs."""
        assert classify_result_type("/item/potion") == ResultType.ITEM

    def test_classify_result_type_game(self):
        """Test classifying game URLs."""
        assert classify_result_type("/scarlet-violet/pokedex") == ResultType.GAME
        assert classify_result_type("/sword-shield/moves") == ResultType.GAME

    def test_classify_result_type_other(self):
        """Test classifying unknown URLs."""
        assert classify_result_type("/unknown/path") == ResultType.OTHER

    def test_filter_results_by_type(self):
        """Test filtering results by type."""
        results = [
            SearchResult("Pikachu", "/pokedex/pikachu", ResultType.POKEMON),
            SearchResult("Thunderbolt", "/move/thunderbolt", ResultType.MOVE),
            SearchResult("Static", "/ability/static", ResultType.ABILITY),
        ]

        pokemon_only = filter_results_by_type(results, [ResultType.POKEMON])
        assert len(pokemon_only) == 1
        assert pokemon_only[0].name == "Pikachu"

        pokemon_and_moves = filter_results_by_type(
            results, [ResultType.POKEMON, ResultType.MOVE]
        )
        assert len(pokemon_and_moves) == 2

    def test_search_result_to_dict(self):
        """Test converting SearchResult to dict."""
        result = SearchResult(
            name="Pikachu",
            url="https://pokemondb.net/pokedex/pikachu",
            result_type=ResultType.POKEMON,
            description="Electric Mouse Pokemon",
            extra_info={"types": ["Electric"]},
        )

        result_dict = search_result_to_dict(result)

        assert result_dict["name"] == "Pikachu"
        assert result_dict["url"] == "https://pokemondb.net/pokedex/pikachu"
        assert result_dict["type"] == "pokemon"
        assert result_dict["description"] == "Electric Mouse Pokemon"
        assert result_dict["types"] == ["Electric"]

    def test_parse_search_results_empty_html(self):
        """Test parsing empty HTML."""
        result = parse_search_results("<html></html>")
        assert result == []


class TestPokemonPokedex:
    """Tests for Pokemon Pokedex tool."""

    def test_extract_pokemon_data_empty_html(self):
        """Test extracting data from empty HTML."""
        result = extract_pokemon_data("<html></html>", "Pikachu")
        assert result["name"] == "Pikachu"

    def test_extract_pokemon_data_with_type(self):
        """Test extracting Pokemon type from HTML."""
        html = """
        <html>
        <table>
            <tr><th>Type</th><td><a>Electric</a></td></tr>
        </table>
        </html>
        """
        result = extract_pokemon_data(html, "Pikachu")
        assert result["name"] == "Pikachu"
        assert result.get("types") == ["Electric"]


class TestPokemonGames:
    """Tests for Pokemon Games tool."""

    def test_normalize_game_name_exact_match(self):
        """Test normalizing exact game name matches."""
        assert normalize_game_name("scarlet-violet") == "scarlet-violet"
        assert normalize_game_name("sword-shield") == "sword-shield"

    def test_normalize_game_name_with_spaces(self):
        """Test normalizing game names with spaces."""
        assert normalize_game_name("scarlet violet") == "scarlet-violet"
        assert normalize_game_name("sword shield") == "sword-shield"

    def test_normalize_game_name_partial_match(self):
        """Test normalizing partial game name matches."""
        assert normalize_game_name("scarlet") == "scarlet-violet"
        assert normalize_game_name("arceus") == "legends-arceus"

    def test_normalize_game_name_unknown(self):
        """Test normalizing unknown game names."""
        assert normalize_game_name("unknown-game") is None
        assert normalize_game_name("") is None
        assert normalize_game_name(None) is None

    def test_search_sections_empty(self):
        """Test searching empty sections."""
        result = search_sections([], "test", 5)
        assert result == []

    def test_search_sections_title_match(self):
        """Test searching sections with title match."""
        sections = [
            {"title": "Paldea Region", "content": "Information about the region"},
            {"title": "Other Info", "content": "More content"},
        ]
        result = search_sections(sections, "paldea", 5)
        assert len(result) == 1
        assert result[0]["title"] == "Paldea Region"

    def test_search_sections_content_match(self):
        """Test searching sections with content match."""
        sections = [
            {"title": "Game Info", "content": "Terastallization is a new mechanic"},
            {"title": "Other", "content": "No match here"},
        ]
        result = search_sections(sections, "terastallization", 5)
        assert len(result) == 1
        assert result[0]["title"] == "Game Info"

    def test_search_sections_limit_results(self):
        """Test limiting search results."""
        sections = [
            {"title": "Match 1", "content": "test"},
            {"title": "Match 2", "content": "test"},
            {"title": "Match 3", "content": "test"},
        ]
        result = search_sections(sections, "match", 2)
        assert len(result) == 2

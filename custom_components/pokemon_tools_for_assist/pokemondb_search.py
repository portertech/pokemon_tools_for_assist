"""Shared search utility for PokemonDB."""

import logging
import re
from dataclasses import dataclass
from enum import Enum

from bs4 import BeautifulSoup

from .const import POKEMONDB_BASE_URL

_LOGGER = logging.getLogger(__name__)


class ResultType(Enum):
    """Types of search results from PokemonDB."""

    POKEMON = "pokemon"
    MOVE = "move"
    ABILITY = "ability"
    ITEM = "item"
    TYPE = "type"
    LOCATION = "location"
    TCG = "tcg"
    GAME = "game"
    OTHER = "other"


@dataclass
class SearchResult:
    """A search result from PokemonDB."""

    name: str
    url: str
    result_type: ResultType
    description: str = ""
    extra_info: dict | None = None


def classify_result_type(url: str, section_title: str = "") -> ResultType:
    """Classify a search result based on its URL and section."""
    url_lower = url.lower()
    section_lower = section_title.lower()

    if "/pokedex/" in url_lower or "pokémon" in section_lower or "pokemon" in section_lower:
        return ResultType.POKEMON
    elif "/move/" in url_lower or "move" in section_lower:
        return ResultType.MOVE
    elif "/ability/" in url_lower or "abilit" in section_lower:
        return ResultType.ABILITY
    elif "/item/" in url_lower or "item" in section_lower:
        return ResultType.ITEM
    elif "/type/" in url_lower:
        return ResultType.TYPE
    elif "/location/" in url_lower or "location" in section_lower:
        return ResultType.LOCATION
    elif "/tcg/" in url_lower or "card" in section_lower or "tcg" in section_lower:
        return ResultType.TCG
    elif any(game in url_lower for game in [
        "/scarlet-violet", "/sword-shield", "/sun-moon", "/legends-arceus",
        "/brilliant-diamond", "/lets-go", "/ultra-sun"
    ]) or "game" in section_lower:
        return ResultType.GAME
    else:
        return ResultType.OTHER


def parse_search_results(html: str) -> list[SearchResult]:
    """
    Parse PokemonDB search results page into categorized results.

    Args:
        html: The HTML content of the search results page.

    Returns:
        List of SearchResult objects with categorized results.
    """
    soup = BeautifulSoup(html, "html.parser")
    results = []
    current_section = ""

    # Find the main content area
    main_content = soup.find("main") or soup

    # Look for section headers (h2, h3) followed by result lists
    for element in main_content.find_all(["h2", "h3", "div", "table"]):
        # Track section headers
        if element.name in ["h2", "h3"]:
            current_section = element.get_text(strip=True)
            continue

        # Process infocard divs (Pokemon, items, etc.)
        if element.name == "div" and "infocard" in element.get("class", []):
            result = _parse_infocard(element, current_section)
            if result:
                results.append(result)

        # Process infocard containers
        elif element.name == "div" and "infocard-list" in " ".join(element.get("class", [])):
            for card in element.find_all("div", class_="infocard"):
                result = _parse_infocard(card, current_section)
                if result:
                    results.append(result)

        # Process table results (moves, abilities, etc.)
        elif element.name == "table":
            table_results = _parse_table_results(element, current_section)
            results.extend(table_results)

    # Also look for direct links in nav-pokemon links
    for link in main_content.find_all("a", class_="ent-name"):
        href = link.get("href", "")
        if href and not any(r.url.endswith(href) for r in results):
            name = link.get_text(strip=True)
            full_url = f"{POKEMONDB_BASE_URL}{href}" if href.startswith("/") else href
            result_type = classify_result_type(href, current_section)

            # Get surrounding text for description
            parent = link.parent
            description = ""
            if parent:
                small = parent.find("small")
                if small:
                    description = small.get_text(strip=True)

            results.append(SearchResult(
                name=name,
                url=full_url,
                result_type=result_type,
                description=description,
            ))

    return results


def _parse_infocard(card, section: str) -> SearchResult | None:
    """Parse a single infocard element."""
    name_link = card.find("a", class_="ent-name")
    if not name_link:
        # Try generic link
        name_link = card.find("a")
        if not name_link:
            return None

    name = name_link.get_text(strip=True)
    href = name_link.get("href", "")
    if not href:
        return None

    full_url = f"{POKEMONDB_BASE_URL}{href}" if href.startswith("/") else href
    result_type = classify_result_type(href, section)

    # Get extra info
    extra_info = {}

    # Types (for Pokemon)
    types = []
    for type_link in card.find_all("a", class_="itype"):
        types.append(type_link.get_text(strip=True))
    if types:
        extra_info["types"] = types

    # Small text (numbers, descriptions)
    small = card.find("small")
    description = small.get_text(strip=True) if small else ""

    return SearchResult(
        name=name,
        url=full_url,
        result_type=result_type,
        description=description,
        extra_info=extra_info if extra_info else None,
    )


def _parse_table_results(table, section: str) -> list[SearchResult]:
    """Parse table rows as search results."""
    results = []

    for row in table.find_all("tr"):
        # Skip header rows
        if row.find("th"):
            continue

        cells = row.find_all("td")
        if not cells:
            continue

        # Find the main link in the row
        link = row.find("a", class_="ent-name") or row.find("a")
        if not link:
            continue

        name = link.get_text(strip=True)
        href = link.get("href", "")
        if not href:
            continue

        full_url = f"{POKEMONDB_BASE_URL}{href}" if href.startswith("/") else href
        result_type = classify_result_type(href, section)

        # Collect description from other cells
        description_parts = []
        for cell in cells[1:]:  # Skip first cell (usually the name)
            text = cell.get_text(strip=True)
            if text and text != name:
                description_parts.append(text)

        results.append(SearchResult(
            name=name,
            url=full_url,
            result_type=result_type,
            description=" | ".join(description_parts),
        ))

    return results


def filter_results_by_type(
    results: list[SearchResult],
    result_types: list[ResultType],
) -> list[SearchResult]:
    """Filter search results by type."""
    return [r for r in results if r.result_type in result_types]


def search_result_to_dict(result: SearchResult) -> dict:
    """Convert a SearchResult to a dictionary."""
    data = {
        "name": result.name,
        "url": result.url,
        "type": result.result_type.value,
    }
    if result.description:
        data["description"] = result.description
    if result.extra_info:
        data.update(result.extra_info)
    return data

"""Tests for fuzzy search functionality."""

import pytest

from episode_owl_bot.api import search


def test_fuzzy_search_shows_empty():
    """Test fuzzy search with empty list."""
    result = search.fuzzy_search_shows("query", [])

    assert result == []


def test_fuzzy_search_shows():
    """Test fuzzy search with shows."""
    shows = [
        {"name": "It's Always Sunny in Philadelphia"},
        {"name": "Sunny Day"},
        {"name": "The Office"}
    ]
    result = search.fuzzy_search_shows("sunny", shows, limit=2)

    assert len(result) <= 2
    assert all("fuzzy_score" in show for show in result)
    # Should match "sunny" related shows
    assert any("Sunny" in show["name"] for show in result)


def test_rank_search_results_empty():
    """Test ranking with empty results."""
    result = search.rank_search_results("query", [])

    assert result == []


def test_rank_search_results():
    """Test ranking search results."""
    api_results = [
        {
            "score": 0.95,
            "show": {"name": "It's Always Sunny in Philadelphia"}
        },
        {
            "score": 0.50,
            "show": {"name": "Sunny Day"}
        }
    ]
    result = search.rank_search_results("sunny", api_results, max_results=2)

    assert len(result) == 2
    assert all("combined_score" in show for show in result)
    assert all("fuzzy_score" in show for show in result)
    # Results should be sorted by combined score
    assert result[0]["combined_score"] >= result[1]["combined_score"]


def test_find_show_by_name_exact_match():
    """Test finding show by exact name."""
    shows = [
        {"name": "The Office"},
        {"name": "It's Always Sunny"}
    ]
    result = search.find_show_by_name("The Office", shows, fuzzy=False)

    assert result is not None
    assert result["name"] == "The Office"


def test_find_show_by_name_case_insensitive():
    """Test finding show by name (case insensitive)."""
    shows = [
        {"name": "The Office"}
    ]
    result = search.find_show_by_name("the office", shows, fuzzy=False)

    assert result is not None
    assert result["name"] == "The Office"


def test_find_show_by_name_fuzzy():
    """Test finding show with fuzzy matching."""
    shows = [
        {"name": "It's Always Sunny in Philadelphia"}
    ]
    result = search.find_show_by_name("sunny", shows, fuzzy=True)

    assert result is not None
    assert "Sunny" in result["name"]


def test_find_show_by_name_not_found():
    """Test finding show when not found."""
    shows = [
        {"name": "The Office"}
    ]
    result = search.find_show_by_name("nonexistent", shows, fuzzy=False)

    assert result is None


def test_find_show_by_name_empty_list():
    """Test finding show in empty list."""
    result = search.find_show_by_name("query", [], fuzzy=True)

    assert result is None

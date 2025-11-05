"""Fuzzy search logic for show matching."""

from typing import Any, Dict, List

from rapidfuzz import fuzz, process


def fuzzy_search_shows(
    query: str,
    shows: List[Dict[str, Any]],
    limit: int = 5,
    score_cutoff: float = 60.0
) -> List[Dict[str, Any]]:
    """
    Perform fuzzy search on a list of shows.

    Args:
        query: Search query
        shows: List of show dicts from TVMaze API
        limit: Maximum number of results to return
        score_cutoff: Minimum fuzzy match score (0-100)

    Returns:
        List of shows sorted by fuzzy match score (highest first)

    Example:
        >>> shows = [{"name": "It's Always Sunny", ...}, ...]
        >>> fuzzy_search_shows("sunny", shows)
        [{"name": "It's Always Sunny", "fuzzy_score": 95.0, ...}, ...]
    """
    if not shows:
        return []

    # Extract show names for matching
    show_names = [show.get("name", "") for show in shows]

    # Perform fuzzy matching
    matches = process.extract(
        query,
        show_names,
        scorer=fuzz.WRatio,  # Weighted ratio for better matching
        limit=limit,
        score_cutoff=score_cutoff
    )

    # Build result list with fuzzy scores
    results = []
    for name, score, index in matches:
        show = shows[index].copy()
        show["fuzzy_score"] = score
        results.append(show)

    return results


def rank_search_results(
    query: str,
    api_results: List[Dict[str, Any]],
    max_results: int = 5
) -> List[Dict[str, Any]]:
    """
    Rank TVMaze search results using combined scoring.

    Combines TVMaze's built-in score with fuzzy matching for better results.

    Args:
        query: Original search query
        api_results: Results from TVMaze search API (with 'score' and 'show' keys)
        max_results: Maximum number of results to return

    Returns:
        List of show dicts sorted by combined score (highest first)

    Example:
        >>> api_results = [{"score": 0.95, "show": {...}}, ...]
        >>> rank_search_results("sunny", api_results)
        [{"name": "...", "combined_score": 0.97, ...}, ...]
    """
    if not api_results:
        return []

    # Extract shows from API results
    shows_with_api_score = []
    for result in api_results:
        show = result.get("show", {})
        api_score = result.get("score", 0.0)
        show["api_score"] = api_score
        shows_with_api_score.append(show)

    # Apply fuzzy matching
    show_names = [show.get("name", "") for show in shows_with_api_score]
    fuzzy_matches = process.extract(
        query,
        show_names,
        scorer=fuzz.WRatio,
        limit=len(show_names)
    )

    # Combine scores
    for name, fuzzy_score, index in fuzzy_matches:
        show = shows_with_api_score[index]
        api_score = show.get("api_score", 0.0)

        # Normalize fuzzy score to 0-1 range
        fuzzy_normalized = fuzzy_score / 100.0

        # Combined score: 60% API score + 40% fuzzy score
        combined_score = (0.6 * api_score) + (0.4 * fuzzy_normalized)

        show["fuzzy_score"] = fuzzy_score
        show["combined_score"] = combined_score

    # Sort by combined score (descending)
    shows_with_api_score.sort(key=lambda s: s.get("combined_score", 0.0), reverse=True)

    return shows_with_api_score[:max_results]


def find_show_by_name(
    name: str,
    tracked_shows: List[Dict[str, Any]],
    fuzzy: bool = True
) -> Dict[str, Any] | None:
    """
    Find a tracked show by name (exact or fuzzy match).

    Args:
        name: Show name to search for
        tracked_shows: List of tracked show dicts
        fuzzy: Whether to use fuzzy matching

    Returns:
        Matching show dict or None

    Example:
        >>> tracked = [{"name": "It's Always Sunny", ...}]
        >>> find_show_by_name("sunny", tracked)
        {"name": "It's Always Sunny", ...}
    """
    if not tracked_shows:
        return None

    # Try exact match first (case-insensitive)
    name_lower = name.lower()
    for show in tracked_shows:
        if show.get("name", "").lower() == name_lower:
            return show

    # Try fuzzy match if enabled
    if fuzzy:
        show_names = [show.get("name", "") for show in tracked_shows]
        matches = process.extract(
            name,
            show_names,
            scorer=fuzz.WRatio,
            limit=1,
            score_cutoff=70.0
        )

        if matches:
            _, _, index = matches[0]
            return tracked_shows[index]

    return None

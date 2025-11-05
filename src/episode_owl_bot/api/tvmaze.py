"""TVMaze API client with rate limiting."""

import asyncio
from datetime import datetime
from typing import Any, Dict, List, Optional

import httpx

from ..config import Config


class RateLimiter:
    """Simple rate limiter for TVMaze API (20 requests per 10 seconds)."""

    def __init__(self, max_requests: int = 20, time_window: float = 10.0):
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests: List[float] = []
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """Wait until a request slot is available."""
        async with self._lock:
            now = asyncio.get_event_loop().time()

            # Remove requests older than time_window
            self.requests = [
                req_time for req_time in self.requests
                if now - req_time < self.time_window
            ]

            # If at limit, wait until oldest request expires
            if len(self.requests) >= self.max_requests:
                sleep_time = self.time_window - (now - self.requests[0]) + 0.1
                await asyncio.sleep(sleep_time)
                # Recurse to check again
                await self.acquire()
                return

            # Add this request
            self.requests.append(now)


# Global rate limiter instance
_rate_limiter = RateLimiter(
    max_requests=Config.TVMAZE_RATE_LIMIT_PER_10S,
    time_window=10.0
)


async def _make_request(endpoint: str) -> Dict[str, Any] | List[Dict[str, Any]] | None:
    """
    Make a rate-limited request to TVMaze API.

    Args:
        endpoint: API endpoint (e.g., "/search/shows?q=sunny")

    Returns:
        Response JSON or None on error

    Raises:
        httpx.HTTPError: On network errors
    """
    await _rate_limiter.acquire()

    url = f"{Config.TVMAZE_API_BASE_URL}{endpoint}"

    async with httpx.AsyncClient(timeout=Config.API_TIMEOUT) as client:
        try:
            response = await client.get(url)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError:
            raise


async def search_shows(query: str) -> List[Dict[str, Any]]:
    """
    Search for shows by name.

    Args:
        query: Search query

    Returns:
        List of search results, each with 'score' and 'show' keys

    Example:
        [
            {
                "score": 0.95,
                "show": {
                    "id": 123,
                    "name": "It's Always Sunny in Philadelphia",
                    "type": "Scripted",
                    "status": "Running",
                    ...
                }
            },
            ...
        ]
    """
    try:
        results = await _make_request(f"/search/shows?q={query}")
        return results if results else []
    except httpx.HTTPError:
        return []


async def get_show(tvmaze_id: int) -> Dict[str, Any] | None:
    """
    Get show details by TVMaze ID.

    Args:
        tvmaze_id: TVMaze show ID

    Returns:
        Show details dict or None if not found

    Example:
        {
            "id": 123,
            "name": "It's Always Sunny in Philadelphia",
            "type": "Scripted",
            "status": "Running",
            "premiered": "2005-08-04",
            ...
        }
    """
    try:
        return await _make_request(f"/shows/{tvmaze_id}")
    except httpx.HTTPError:
        return None


async def get_episodes(tvmaze_id: int) -> List[Dict[str, Any]]:
    """
    Get all episodes for a show.

    Args:
        tvmaze_id: TVMaze show ID

    Returns:
        List of episode dicts

    Example:
        [
            {
                "id": 12345,
                "url": "...",
                "name": "The Gang Gets Analyzed",
                "season": 16,
                "number": 3,
                "type": "regular",
                "airdate": "2025-11-05",
                "airtime": "22:00",
                "airstamp": "2025-11-06T03:00:00+00:00",
                ...
            },
            ...
        ]
    """
    try:
        episodes = await _make_request(f"/shows/{tvmaze_id}/episodes")
        return episodes if episodes else []
    except httpx.HTTPError:
        return []


async def get_latest_episode(tvmaze_id: int) -> Dict[str, Any] | None:
    """
    Get the most recent episode for a show.

    Args:
        tvmaze_id: TVMaze show ID

    Returns:
        Latest episode dict or None
    """
    episodes = await get_episodes(tvmaze_id)
    if not episodes:
        return None

    # Filter out specials and future episodes
    today = datetime.utcnow().date()
    aired_episodes = [
        ep for ep in episodes
        if ep.get("type") == "regular" and ep.get("airdate")
        and datetime.fromisoformat(ep["airdate"]).date() <= today
    ]

    if not aired_episodes:
        return None

    # Return the latest one by season and episode number
    return max(
        aired_episodes,
        key=lambda ep: (ep.get("season", 0), ep.get("number", 0))
    )


async def get_new_episodes(
    tvmaze_id: int,
    last_seen_season: int,
    last_seen_episode: int
) -> List[Dict[str, Any]]:
    """
    Get new episodes since the last seen episode.

    Args:
        tvmaze_id: TVMaze show ID
        last_seen_season: Last seen season number
        last_seen_episode: Last seen episode number

    Returns:
        List of new episode dicts, sorted by (season, episode)

    Note:
        Only returns episodes that have already aired (not future episodes)
    """
    episodes = await get_episodes(tvmaze_id)
    if not episodes:
        return []

    today = datetime.utcnow().date()
    new_episodes = []

    for ep in episodes:
        # Skip non-regular episodes
        if ep.get("type") != "regular":
            continue

        # Skip future episodes
        airdate_str = ep.get("airdate")
        if not airdate_str:
            continue

        try:
            airdate = datetime.fromisoformat(airdate_str).date()
            if airdate > today:
                continue
        except (ValueError, TypeError):
            continue

        season = ep.get("season", 0)
        episode_num = ep.get("number", 0)

        # Check if it's newer than last seen
        if (season > last_seen_season or
            (season == last_seen_season and episode_num > last_seen_episode)):
            new_episodes.append(ep)

    # Sort by season and episode number
    new_episodes.sort(key=lambda ep: (ep.get("season", 0), ep.get("number", 0)))

    return new_episodes


def format_episode_title(episode: Dict[str, Any]) -> str:
    """
    Format episode title with fallback.

    Args:
        episode: Episode dict from TVMaze API

    Returns:
        Formatted title string

    Example:
        "The Gang Gets Analyzed" or "Episode 3" if no name
    """
    name = episode.get("name")
    if name:
        return name

    episode_num = episode.get("number", 0)
    return f"Episode {episode_num}"


def format_episode_code(episode: Dict[str, Any]) -> str:
    """
    Format episode code (S01E02).

    Args:
        episode: Episode dict from TVMaze API

    Returns:
        Episode code string

    Example:
        "S16E03"
    """
    season = episode.get("season", 0)
    episode_num = episode.get("number", 0)
    return f"S{season:02d}E{episode_num:02d}"

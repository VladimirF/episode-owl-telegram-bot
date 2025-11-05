"""Tests for message formatters."""

import pytest

from episode_owl_bot.formatters import messages


def test_format_show_search_result():
    """Test formatting a single search result."""
    show = {
        "name": "It's Always Sunny in Philadelphia",
        "status": "Running",
        "type": "Scripted"
    }
    result = messages.format_show_search_result(show, 1)

    assert "1️⃣" in result
    assert "It's Always Sunny in Philadelphia" in result
    assert "Running" in result
    assert "Scripted" in result


def test_format_search_results_empty():
    """Test formatting when no shows found."""
    result = messages.format_search_results([], "test query")

    assert "No shows found" in result
    assert "test query" in result


def test_format_search_results_multiple():
    """Test formatting multiple search results."""
    shows = [
        {"name": "Show 1", "status": "Running", "type": "Scripted"},
        {"name": "Show 2", "status": "Ended", "type": "Animation"},
    ]
    result = messages.format_search_results(shows, "test")

    assert "Found 2 matches" in result
    assert "Show 1" in result
    assert "Show 2" in result


def test_format_show_added():
    """Test formatting show added confirmation."""
    result = messages.format_show_added("Test Show", 5)

    assert "Added" in result
    assert "Test Show" in result
    assert "5" in result


def test_format_tracked_shows_empty():
    """Test formatting when no shows tracked."""
    result = messages.format_tracked_shows([])

    assert "not tracking any shows" in result


def test_format_tracked_shows():
    """Test formatting tracked shows list."""
    shows = [
        {
            "name": "Show 1",
            "status": "Running",
            "last_seen_season": 1,
            "last_seen_episode": 5,
            "last_checked": "2025-11-05T10:00:00"
        }
    ]
    result = messages.format_tracked_shows(shows)

    assert "1 tracked" in result
    assert "Show 1" in result
    assert "S01E05" in result


def test_format_notification():
    """Test formatting a single notification."""
    notif = {
        "show_name": "Test Show",
        "season": 2,
        "episode": 10,
        "episode_title": "Test Episode",
        "air_date": "2025-11-05"
    }
    result = messages.format_notification(notif)

    assert "Test Show" in result
    assert "S02E10" in result
    assert "Test Episode" in result


def test_format_new_episodes_notification_empty():
    """Test formatting when no new episodes."""
    result = messages.format_new_episodes_notification([])

    assert "No new episodes" in result


def test_format_new_episodes_notification():
    """Test formatting new episodes notification."""
    notifs = [
        {
            "show_name": "Show 1",
            "season": 1,
            "episode": 1,
            "episode_title": "Pilot",
            "air_date": "2025-11-05"
        },
        {
            "show_name": "Show 2",
            "season": 2,
            "episode": 3,
            "episode_title": "Episode 3",
            "air_date": "2025-11-04"
        }
    ]
    result = messages.format_new_episodes_notification(notifs)

    assert "2 new episode" in result
    assert "Show 1" in result
    assert "Show 2" in result


def test_format_timeline_empty_unwatched():
    """Test formatting timeline with no unwatched episodes."""
    result, pages = messages.format_timeline([], page=1, show_all=False)

    assert "No unwatched episodes" in result
    assert "all caught up" in result
    assert pages == 1


def test_format_timeline():
    """Test formatting timeline."""
    notifs = [
        {
            "show_name": "Test Show",
            "season": 1,
            "episode": 1,
            "episode_title": "Pilot",
            "air_date": "2025-11-05",
            "watched": False
        }
    ]
    result, pages = messages.format_timeline(notifs, page=1, page_size=5, show_all=False)

    assert "Timeline" in result
    assert "Test Show" in result
    assert "S01E01" in result
    assert pages == 1


def test_format_settings():
    """Test formatting settings display."""
    settings = {
        "check_time": "20:00",
        "timezone": "UTC",
        "notifications_enabled": True
    }
    result = messages.format_settings(settings, 10)

    assert "Settings" in result
    assert "20:00" in result
    assert "UTC" in result
    assert "Enabled" in result
    assert "10" in result


def test_format_stats():
    """Test formatting stats display."""
    result = messages.format_stats(
        show_count=5,
        unwatched_count=3,
        total_notifications=10
    )

    assert "Stats" in result
    assert "5" in result
    assert "3" in result
    assert "10" in result


def test_format_stats_all_caught_up():
    """Test formatting stats when all caught up."""
    result = messages.format_stats(
        show_count=5,
        unwatched_count=0,
        total_notifications=10
    )

    assert "all caught up" in result


def test_format_help_message():
    """Test help message contains expected content."""
    result = messages.format_help_message()

    assert "Episode Owl" in result
    assert "/add" in result
    assert "/list" in result
    assert "/timeline" in result


def test_format_welcome_message():
    """Test welcome message contains expected content."""
    result = messages.format_welcome_message()

    assert "Welcome" in result
    assert "Episode Owl" in result

"""Tests for TVMaze API utilities."""

import pytest

from episode_owl_bot.api import tvmaze


def test_format_episode_title_with_name():
    """Test formatting episode title when name is present."""
    episode = {"name": "The Gang Goes Bowling", "number": 3}
    result = tvmaze.format_episode_title(episode)

    assert result == "The Gang Goes Bowling"


def test_format_episode_title_without_name():
    """Test formatting episode title when name is missing."""
    episode = {"number": 5}
    result = tvmaze.format_episode_title(episode)

    assert result == "Episode 5"


def test_format_episode_code():
    """Test formatting episode code."""
    episode = {"season": 16, "number": 3}
    result = tvmaze.format_episode_code(episode)

    assert result == "S16E03"


def test_format_episode_code_single_digits():
    """Test formatting episode code with single digits."""
    episode = {"season": 1, "number": 5}
    result = tvmaze.format_episode_code(episode)

    assert result == "S01E05"


def test_format_episode_code_missing_data():
    """Test formatting episode code with missing data."""
    episode = {}
    result = tvmaze.format_episode_code(episode)

    assert result == "S00E00"

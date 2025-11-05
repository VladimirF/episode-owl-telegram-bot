"""JSON file storage operations with atomic writes."""

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from ..config import Config


def _atomic_write(filepath: Path, data: Dict[str, Any]) -> None:
    """
    Write JSON data to file atomically.

    Uses temp file + rename to prevent corruption on crashes.

    Args:
        filepath: Target file path
        data: Dictionary to write as JSON
    """
    temp_file = filepath.with_suffix('.tmp')
    try:
        with open(temp_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        # Atomic rename
        shutil.move(str(temp_file), str(filepath))
    except Exception as e:
        if temp_file.exists():
            temp_file.unlink()
        raise e


def _load_json_file(filepath: Path, default: Dict[str, Any]) -> Dict[str, Any]:
    """
    Load JSON file with fallback to default.

    Args:
        filepath: File to load
        default: Default data if file doesn't exist

    Returns:
        Loaded data or default
    """
    if not filepath.exists():
        _atomic_write(filepath, default)
        return default

    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        # Backup corrupted file
        backup_path = filepath.with_suffix('.backup')
        if filepath.exists():
            shutil.copy(str(filepath), str(backup_path))
        # Return default and recreate file
        _atomic_write(filepath, default)
        raise IOError(
            f"Corrupted file {filepath}, backed up to {backup_path}"
        ) from e


# Shows storage


def load_shows() -> Dict[str, Any]:
    """
    Load shows.json, create if doesn't exist.

    Returns:
        Dictionary with 'shows' list
    """
    default = {"shows": []}
    filepath = Config.get_data_file("shows.json")
    return _load_json_file(filepath, default)


def save_shows(data: Dict[str, Any]) -> None:
    """
    Save shows.json with atomic write.

    Args:
        data: Dictionary with 'shows' list
    """
    filepath = Config.get_data_file("shows.json")
    _atomic_write(filepath, data)


def add_show(
    tvmaze_id: int,
    name: str,
    show_type: str,
    status: str,
    last_seen_season: int = 0,
    last_seen_episode: int = 0,
) -> None:
    """
    Add a show to tracking.

    Args:
        tvmaze_id: TVMaze show ID
        name: Show name
        show_type: Show type (Scripted, Animation, etc.)
        status: Show status (Running, Ended, etc.)
        last_seen_season: Last seen season number
        last_seen_episode: Last seen episode number
    """
    data = load_shows()

    # Check if already exists
    for show in data["shows"]:
        if show["tvmaze_id"] == tvmaze_id:
            return  # Already tracked

    now = datetime.utcnow().isoformat()
    data["shows"].append({
        "tvmaze_id": tvmaze_id,
        "name": name,
        "type": show_type,
        "status": status,
        "last_seen_season": last_seen_season,
        "last_seen_episode": last_seen_episode,
        "last_checked": now,
        "added_at": now,
    })
    save_shows(data)


def remove_show(tvmaze_id: int) -> bool:
    """
    Remove a show from tracking.

    Args:
        tvmaze_id: TVMaze show ID

    Returns:
        True if removed, False if not found
    """
    data = load_shows()
    original_count = len(data["shows"])
    data["shows"] = [s for s in data["shows"] if s["tvmaze_id"] != tvmaze_id]

    if len(data["shows"]) < original_count:
        save_shows(data)
        return True
    return False


def get_show(tvmaze_id: int) -> Dict[str, Any] | None:
    """
    Get a show by TVMaze ID.

    Args:
        tvmaze_id: TVMaze show ID

    Returns:
        Show dict or None if not found
    """
    data = load_shows()
    for show in data["shows"]:
        if show["tvmaze_id"] == tvmaze_id:
            return show
    return None


def update_show_last_seen(tvmaze_id: int, season: int, episode: int) -> None:
    """
    Update the last seen episode for a show.

    Args:
        tvmaze_id: TVMaze show ID
        season: Season number
        episode: Episode number
    """
    data = load_shows()
    for show in data["shows"]:
        if show["tvmaze_id"] == tvmaze_id:
            show["last_seen_season"] = season
            show["last_seen_episode"] = episode
            show["last_checked"] = datetime.utcnow().isoformat()
            break
    save_shows(data)


# Notifications storage


def load_notifications() -> Dict[str, Any]:
    """
    Load notifications.json.

    Returns:
        Dictionary with 'notifications' list
    """
    default = {"notifications": []}
    filepath = Config.get_data_file("notifications.json")
    return _load_json_file(filepath, default)


def save_notifications(data: Dict[str, Any]) -> None:
    """
    Save notifications.json with atomic write.

    Args:
        data: Dictionary with 'notifications' list
    """
    filepath = Config.get_data_file("notifications.json")
    _atomic_write(filepath, data)


def add_notification(
    notification_id: str,
    tvmaze_id: int,
    show_name: str,
    season: int,
    episode: int,
    episode_title: str,
    air_date: str,
) -> None:
    """
    Add a new episode notification.

    Args:
        notification_id: Unique notification ID
        tvmaze_id: TVMaze show ID
        show_name: Show name
        season: Season number
        episode: Episode number
        episode_title: Episode title
        air_date: Air date (YYYY-MM-DD)
    """
    data = load_notifications()

    # Check for duplicate
    for notif in data["notifications"]:
        if (notif["tvmaze_id"] == tvmaze_id and
            notif["season"] == season and
            notif["episode"] == episode):
            return  # Already exists

    data["notifications"].append({
        "id": notification_id,
        "tvmaze_id": tvmaze_id,
        "show_name": show_name,
        "season": season,
        "episode": episode,
        "episode_title": episode_title,
        "air_date": air_date,
        "watched": False,
        "created_at": datetime.utcnow().isoformat(),
    })
    save_notifications(data)


def mark_notification_watched(notification_id: str) -> bool:
    """
    Mark a notification as watched.

    Args:
        notification_id: Notification ID

    Returns:
        True if found and marked, False otherwise
    """
    data = load_notifications()
    for notif in data["notifications"]:
        if notif["id"] == notification_id:
            notif["watched"] = True
            save_notifications(data)
            return True
    return False


def mark_all_watched() -> int:
    """
    Mark all unwatched notifications as watched.

    Returns:
        Number of notifications marked as watched
    """
    data = load_notifications()
    count = 0
    for notif in data["notifications"]:
        if not notif["watched"]:
            notif["watched"] = True
            count += 1
    if count > 0:
        save_notifications(data)
    return count


def get_unwatched_notifications() -> List[Dict[str, Any]]:
    """
    Get all unwatched notifications, sorted by air date (newest first).

    Returns:
        List of unwatched notification dicts
    """
    data = load_notifications()
    unwatched = [n for n in data["notifications"] if not n["watched"]]
    # Sort by air_date descending, then by created_at descending
    unwatched.sort(
        key=lambda n: (n.get("air_date", ""), n.get("created_at", "")),
        reverse=True
    )
    return unwatched


def get_all_notifications(limit: int | None = None) -> List[Dict[str, Any]]:
    """
    Get all notifications, sorted by air date (newest first).

    Args:
        limit: Optional limit on number of results

    Returns:
        List of notification dicts
    """
    data = load_notifications()
    notifications = data["notifications"]
    # Sort by air_date descending
    notifications.sort(
        key=lambda n: (n.get("air_date", ""), n.get("created_at", "")),
        reverse=True
    )
    if limit:
        return notifications[:limit]
    return notifications


# Settings storage


def load_settings() -> Dict[str, Any]:
    """
    Load settings.json with defaults.

    Returns:
        Settings dictionary
    """
    default = {
        "check_time": Config.CHECK_TIME,
        "timezone": Config.TIMEZONE,
        "notifications_enabled": True,
        "telegram_chat_id": Config.TELEGRAM_CHAT_ID,
        "last_check": None,
    }
    filepath = Config.get_data_file("settings.json")
    return _load_json_file(filepath, default)


def save_settings(data: Dict[str, Any]) -> None:
    """
    Save settings.json.

    Args:
        data: Settings dictionary
    """
    filepath = Config.get_data_file("settings.json")
    _atomic_write(filepath, data)


def update_setting(key: str, value: Any) -> None:
    """
    Update a single setting.

    Args:
        key: Setting key
        value: Setting value
    """
    data = load_settings()
    data[key] = value
    save_settings(data)

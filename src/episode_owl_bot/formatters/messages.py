"""Message formatting functions for Telegram bot responses."""

from datetime import datetime
from typing import Any, Dict, List


def format_show_search_result(show: Dict[str, Any], index: int) -> str:
    """
    Format a single show search result.

    Args:
        show: Show dict from TVMaze API
        index: Result index (1-based)

    Returns:
        Formatted string for display

    Example:
        "1️⃣ It's Always Sunny in Philadelphia\n   Status: Running | Type: Scripted"
    """
    number_emoji = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
    emoji = number_emoji[index - 1] if index <= 10 else f"{index}."

    name = show.get("name", "Unknown Show")
    status = show.get("status", "Unknown")
    show_type = show.get("type", "Unknown")

    return f"{emoji} {name}\n   Status: {status} | Type: {show_type}"


def format_search_results(shows: List[Dict[str, Any]], query: str) -> str:
    """
    Format multiple show search results.

    Args:
        shows: List of show dicts from TVMaze API
        query: Original search query

    Returns:
        Formatted message string
    """
    if not shows:
        return f'🔍 No shows found for "{query}"\n\nTry a different search term.'

    lines = [f'🔍 Found {len(shows)} matches for "{query}":\n']

    for i, show in enumerate(shows, start=1):
        lines.append(format_show_search_result(show, i))
        if i < len(shows):
            lines.append("")  # Empty line between results

    return "\n".join(lines)


def format_show_added(show_name: str, total_shows: int, latest_episode: Dict[str, Any] | None = None) -> str:
    """
    Format show added confirmation message.

    Args:
        show_name: Name of the added show
        total_shows: Total number of tracked shows
        latest_episode: Optional latest episode info

    Returns:
        Formatted message string
    """
    lines = [
        f'✅ Added "{show_name}"',
        "",
        f"📺 Currently tracking {total_shows} show{'s' if total_shows != 1 else ''}",
    ]

    if latest_episode:
        season = latest_episode.get("season", 0)
        episode = latest_episode.get("number", 0)
        title = latest_episode.get("name", "")
        lines.append(f"\nLatest episode: S{season:02d}E{episode:02d}")
        if title:
            lines.append(f'"{title}"')

    return "\n".join(lines)


def format_tracked_shows(shows: List[Dict[str, Any]]) -> str:
    """
    Format list of tracked shows.

    Args:
        shows: List of tracked show dicts

    Returns:
        Formatted message string
    """
    if not shows:
        return "📺 You're not tracking any shows yet.\n\nUse /add to start tracking!"

    total = len(shows)
    lines = [f"📺 Your Shows ({total} tracked)\n"]

    for show in shows:
        name = show.get("name", "Unknown")
        status_emoji = "✅" if show.get("status") == "Running" else "⏸️"
        season = show.get("last_seen_season", 0)
        episode = show.get("last_seen_episode", 0)

        # Calculate time since last check
        last_checked = show.get("last_checked")
        time_str = _format_time_ago(last_checked) if last_checked else "Never"

        lines.append(f"{status_emoji} {name}")
        lines.append(f"   S{season:02d}E{episode:02d} | Last checked: {time_str}")
        lines.append("")

    return "\n".join(lines)


def format_notification(notification: Dict[str, Any]) -> str:
    """
    Format a single episode notification.

    Args:
        notification: Notification dict

    Returns:
        Formatted string
    """
    show_name = notification.get("show_name", "Unknown Show")
    season = notification.get("season", 0)
    episode = notification.get("episode", 0)
    title = notification.get("episode_title", "")
    air_date = notification.get("air_date", "")

    lines = [
        f"📺 {show_name}",
        f"S{season:02d}E{episode:02d}",
    ]

    if title:
        lines.append(f'"{title}"')

    if air_date:
        date_str = _format_air_date(air_date)
        lines.append(f"Aired: {date_str}")

    return "\n".join(lines)


def format_new_episodes_notification(notifications: List[Dict[str, Any]]) -> str:
    """
    Format notification message for new episodes.

    Args:
        notifications: List of notification dicts

    Returns:
        Formatted message string
    """
    count = len(notifications)
    if count == 0:
        return "🦉 No new episodes found."

    lines = [
        f"🦉 {count} new episode{'s' if count != 1 else ''} available!\n"
    ]

    for notif in notifications:
        lines.append(format_notification(notif))
        lines.append("")

    return "\n".join(lines)


def format_timeline(
    notifications: List[Dict[str, Any]],
    page: int = 1,
    page_size: int = 5,
    show_all: bool = False
) -> tuple[str, int]:
    """
    Format timeline of episodes with pagination.

    Args:
        notifications: List of notification dicts (sorted by air date)
        page: Current page number (1-based)
        page_size: Number of items per page
        show_all: If True, show all episodes; if False, only unwatched

    Returns:
        Tuple of (formatted message, total pages)
    """
    # Filter if needed
    items = notifications if show_all else [n for n in notifications if not n.get("watched")]

    if not items:
        if show_all:
            return "📋 No episodes in your timeline yet.", 1
        else:
            return "📋 No unwatched episodes!\n\n🎯 You're all caught up!", 1

    # Calculate pagination
    total_items = len(items)
    total_pages = (total_items + page_size - 1) // page_size
    page = max(1, min(page, total_pages))

    start_idx = (page - 1) * page_size
    end_idx = min(start_idx + page_size, total_items)
    page_items = items[start_idx:end_idx]

    # Build message
    unwatched_count = sum(1 for n in notifications if not n.get("watched"))
    filter_str = "all episodes" if show_all else "unwatched"

    lines = [f"📋 Your Timeline ({filter_str})\n"]

    if not show_all and unwatched_count > 0:
        lines[0] = f"📋 Your Timeline ({unwatched_count} unwatched)\n"

    for notif in page_items:
        watched = notif.get("watched", False)
        status_emoji = "🔴" if not watched else "⚪"
        air_date = notif.get("air_date", "")
        date_str = _format_air_date_relative(air_date)

        show_name = notif.get("show_name", "Unknown")
        season = notif.get("season", 0)
        episode = notif.get("episode", 0)
        title = notif.get("episode_title", "")

        lines.append(f"{status_emoji} {date_str} | {show_name}")
        lines.append(f"   S{season:02d}E{episode:02d}")
        if title:
            lines.append(f'   "{title}"')
        lines.append("")

    # Add page indicator if multiple pages
    if total_pages > 1:
        lines.append(f"Page {page}/{total_pages}")

    return "\n".join(lines), total_pages


def format_settings(settings: Dict[str, Any], show_count: int) -> str:
    """
    Format settings display.

    Args:
        settings: Settings dict
        show_count: Number of tracked shows

    Returns:
        Formatted message string
    """
    check_time = settings.get("check_time", "20:00")
    timezone = settings.get("timezone", "UTC")
    notifications_enabled = settings.get("notifications_enabled", True)
    notif_status = "Enabled" if notifications_enabled else "Disabled"

    lines = [
        "⚙️ Your Settings\n",
        f"🕐 Check Time: {check_time}",
        f"🌍 Timezone: {timezone}",
        f"🔔 Notifications: {notif_status}",
        f"📺 Tracking: {show_count} shows",
    ]

    return "\n".join(lines)


def format_stats(show_count: int, unwatched_count: int, total_notifications: int) -> str:
    """
    Format quick stats dashboard.

    Args:
        show_count: Number of tracked shows
        unwatched_count: Number of unwatched episodes
        total_notifications: Total notifications count

    Returns:
        Formatted message string
    """
    lines = [
        "📊 Quick Stats\n",
        f"📺 Tracked Shows: {show_count}",
        f"🔴 Unwatched Episodes: {unwatched_count}",
        f"📋 Total Episodes: {total_notifications}",
    ]

    if unwatched_count == 0 and total_notifications > 0:
        lines.append("\n🎯 You're all caught up!")

    return "\n".join(lines)


def format_help_message() -> str:
    """Format help message with all commands."""
    return """🦉 Episode Owl - Your Personal TV Tracker

**Available Commands:**

/start - Welcome message
/help - Show this help message

**Managing Shows:**
/add <search> - Add a show to track
/remove <show name> - Remove a tracked show
/list - View all your tracked shows

**Episodes:**
/timeline - View recent episodes
/check - Manually check for new episodes
/markall - Mark all unwatched as watched

**Info & Settings:**
/stats - Quick stats dashboard
/settings - Configure preferences

**How It Works:**
I'll automatically check for new episodes daily at your configured time and send you a notification. You can also check manually anytime with /check.

**Getting Started:**
1. Use /add to search and add your favorite shows
2. I'll notify you when new episodes air
3. Use /timeline to see your episodes
4. Mark episodes as watched with inline buttons

Need help? Just ask!"""


def format_welcome_message() -> str:
    """Format welcome message."""
    return """🦉 Welcome to Episode Owl!

Your personal TV show tracker that keeps you updated on new episodes.

**Quick Start:**
• Use /add to search for and track shows
• I'll automatically check for new episodes daily
• Get notified right here in Telegram
• Use /timeline to see what's new

**Popular Commands:**
/add - Add a show to track
/list - View your tracked shows
/timeline - See recent episodes
/help - Full command list

Let's get started! Try /add to add your first show."""


def _format_time_ago(timestamp_str: str) -> str:
    """Format timestamp as relative time (e.g., '2 hours ago')."""
    try:
        timestamp = datetime.fromisoformat(timestamp_str)
        now = datetime.utcnow()
        delta = now - timestamp

        if delta.total_seconds() < 60:
            return "just now"
        elif delta.total_seconds() < 3600:
            minutes = int(delta.total_seconds() / 60)
            return f"{minutes}m ago"
        elif delta.total_seconds() < 86400:
            hours = int(delta.total_seconds() / 3600)
            return f"{hours}h ago"
        else:
            days = delta.days
            return f"{days}d ago"
    except (ValueError, TypeError):
        return "unknown"


def _format_air_date(date_str: str) -> str:
    """Format air date string (YYYY-MM-DD) to human readable."""
    try:
        date = datetime.fromisoformat(date_str)
        return date.strftime("%b %d, %Y")
    except (ValueError, TypeError):
        return date_str


def _format_air_date_relative(date_str: str) -> str:
    """Format air date as relative (e.g., 'TODAY', 'Yesterday', 'Nov 1')."""
    try:
        air_date = datetime.fromisoformat(date_str).date()
        today = datetime.utcnow().date()
        delta = (today - air_date).days

        if delta == 0:
            return "TODAY"
        elif delta == 1:
            return "Yesterday"
        elif delta < 7:
            return f"{delta} days ago"
        else:
            return air_date.strftime("%b %d")
    except (ValueError, TypeError):
        return date_str

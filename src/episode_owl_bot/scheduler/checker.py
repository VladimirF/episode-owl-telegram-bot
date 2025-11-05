"""Scheduled episode checking logic."""

import logging
import uuid
from datetime import datetime
from typing import List

from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.error import TelegramError

from ..api import tvmaze
from ..config import Config
from ..formatters import messages
from ..storage import files

logger = logging.getLogger(__name__)


async def check_shows_for_updates(bot: Bot | None = None) -> List[dict]:
    """
    Check all tracked shows for new episodes.

    Args:
        bot: Optional Telegram bot instance for sending notifications

    Returns:
        List of new notification dicts

    This function:
    1. Loads all tracked shows
    2. Queries TVMaze API for new episodes
    3. Creates notifications for new episodes
    4. Updates last_seen and last_checked for each show
    5. Optionally sends Telegram notification
    """
    logger.info("Starting scheduled episode check")

    shows_data = files.load_shows()
    shows = shows_data.get("shows", [])

    if not shows:
        logger.info("No shows tracked, skipping check")
        return []

    new_notifications = []

    for show in shows:
        tvmaze_id = show.get("tvmaze_id")
        show_name = show.get("name", "Unknown")
        last_seen_season = show.get("last_seen_season", 0)
        last_seen_episode = show.get("last_seen_episode", 0)

        logger.info(f"Checking show: {show_name} (ID: {tvmaze_id})")

        try:
            # Get new episodes from TVMaze
            new_episodes = await tvmaze.get_new_episodes(
                tvmaze_id,
                last_seen_season,
                last_seen_episode
            )

            if new_episodes:
                logger.info(f"Found {len(new_episodes)} new episodes for {show_name}")

                # Create notifications for each new episode
                for episode in new_episodes:
                    notification_id = str(uuid.uuid4())
                    season = episode.get("season", 0)
                    episode_num = episode.get("number", 0)
                    episode_title = tvmaze.format_episode_title(episode)
                    air_date = episode.get("airdate", "")

                    files.add_notification(
                        notification_id=notification_id,
                        tvmaze_id=tvmaze_id,
                        show_name=show_name,
                        season=season,
                        episode=episode_num,
                        episode_title=episode_title,
                        air_date=air_date,
                    )

                    new_notifications.append({
                        "id": notification_id,
                        "tvmaze_id": tvmaze_id,
                        "show_name": show_name,
                        "season": season,
                        "episode": episode_num,
                        "episode_title": episode_title,
                        "air_date": air_date,
                    })

                # Update last_seen to the latest episode
                latest_episode = new_episodes[-1]
                files.update_show_last_seen(
                    tvmaze_id,
                    latest_episode.get("season", 0),
                    latest_episode.get("number", 0)
                )
            else:
                logger.info(f"No new episodes for {show_name}")

                # Update last_checked timestamp
                show["last_checked"] = datetime.utcnow().isoformat()

        except Exception as e:
            logger.error(f"Error checking show {show_name}: {e}", exc_info=True)
            continue

    # Save updated shows data
    files.save_shows(shows_data)

    # Update last check time in settings
    files.update_setting("last_check", datetime.utcnow().isoformat())

    logger.info(f"Check complete. Found {len(new_notifications)} new episodes total")

    # Send notification if bot instance provided and there are new episodes
    if bot and new_notifications:
        await send_new_episodes_notification(bot, new_notifications)

    return new_notifications


async def send_new_episodes_notification(bot: Bot, notifications: List[dict]) -> None:
    """
    Send Telegram notification about new episodes.

    Args:
        bot: Telegram bot instance
        notifications: List of notification dicts
    """
    settings = files.load_settings()
    chat_id = settings.get("telegram_chat_id")
    notifications_enabled = settings.get("notifications_enabled", True)

    if not chat_id:
        logger.warning("No telegram_chat_id in settings, cannot send notification")
        return

    if not notifications_enabled:
        logger.info("Notifications disabled in settings, skipping")
        return

    try:
        # Format message
        message_text = messages.format_new_episodes_notification(notifications)

        # Create inline keyboard
        buttons = []

        # Mark all watched button
        buttons.append([
            InlineKeyboardButton("✅ Mark All Watched", callback_data="mark_all_watched")
        ])

        # View timeline button
        buttons.append([
            InlineKeyboardButton("📋 View Timeline", callback_data="timeline:1:unwatched")
        ])

        # Check again button
        buttons.append([
            InlineKeyboardButton("🔄 Check Again", callback_data="check_now")
        ])

        keyboard = InlineKeyboardMarkup(buttons)

        # Send message
        await bot.send_message(
            chat_id=chat_id,
            text=message_text,
            reply_markup=keyboard,
            parse_mode=None
        )

        logger.info(f"Sent notification to chat {chat_id} for {len(notifications)} new episodes")

    except TelegramError as e:
        logger.error(f"Error sending Telegram notification: {e}", exc_info=True)


async def send_error_notification(bot: Bot, error_message: str) -> None:
    """
    Send error notification to user.

    Args:
        bot: Telegram bot instance
        error_message: Error message to send
    """
    settings = files.load_settings()
    chat_id = settings.get("telegram_chat_id")

    if not chat_id:
        return

    try:
        message = f"⚠️ Episode Check Error\n\n{error_message}\n\nWill retry on next scheduled check."
        await bot.send_message(chat_id=chat_id, text=message)
    except TelegramError as e:
        logger.error(f"Error sending error notification: {e}", exc_info=True)


def get_next_check_time(settings: dict) -> str:
    """
    Calculate next check time based on settings.

    Args:
        settings: Settings dict with check_time and timezone

    Returns:
        Formatted string describing next check time
    """
    check_time = settings.get("check_time", "20:00")
    timezone = settings.get("timezone", "UTC")

    try:
        hour, minute = check_time.split(":")
        now = datetime.utcnow()

        # Simple calculation (assumes UTC for now)
        next_check = now.replace(hour=int(hour), minute=int(minute), second=0, microsecond=0)

        if next_check <= now:
            # If time has passed today, schedule for tomorrow
            from datetime import timedelta
            next_check = next_check + timedelta(days=1)

        delta = next_check - now
        hours_until = delta.total_seconds() / 3600

        if hours_until < 1:
            return f"in {int(delta.total_seconds() / 60)} minutes"
        elif hours_until < 24:
            return f"in {int(hours_until)} hours"
        else:
            return next_check.strftime("tomorrow at %I:%M %p")

    except (ValueError, TypeError):
        return f"at {check_time} {timezone}"

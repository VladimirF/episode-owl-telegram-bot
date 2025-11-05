"""Callback handlers for timeline pagination."""

import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from ..config import Config
from ..formatters import messages
from ..storage import files

logger = logging.getLogger(__name__)


async def timeline_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle timeline pagination and filter buttons.

    Callback data format: "timeline:<page>:<filter>"
    where filter is "all" or "unwatched"

    Args:
        update: Telegram update
        context: Callback context
    """
    query = update.callback_query
    await query.answer()

    try:
        _, page_str, filter_type = query.data.split(":", 2)
        page = int(page_str)
        show_all = (filter_type == "all")

        # Load notifications
        if show_all:
            notifications = files.get_all_notifications()
        else:
            notifications = files.get_unwatched_notifications()

        # Format timeline
        message_text, total_pages = messages.format_timeline(
            notifications,
            page=page,
            page_size=Config.TIMELINE_PAGE_SIZE,
            show_all=show_all
        )

        # Create inline keyboard for pagination and filters
        buttons = []

        # Pagination buttons (if multiple pages)
        if total_pages > 1:
            nav_buttons = []
            if page > 1:
                nav_buttons.append(
                    InlineKeyboardButton("⬅️ Prev", callback_data=f"timeline:{page-1}:{filter_type}")
                )
            if page < total_pages:
                nav_buttons.append(
                    InlineKeyboardButton("Next ➡️", callback_data=f"timeline:{page+1}:{filter_type}")
                )
            if nav_buttons:
                buttons.append(nav_buttons)

        # Filter toggle button
        if show_all:
            buttons.append([
                InlineKeyboardButton("🔴 Show Unwatched Only", callback_data="timeline:1:unwatched")
            ])
        else:
            buttons.append([
                InlineKeyboardButton("📋 Show All Episodes", callback_data="timeline:1:all")
            ])

        # Mark all watched button (if showing unwatched and there are unwatched episodes)
        if not show_all and notifications:
            buttons.append([
                InlineKeyboardButton("✅ Mark All Watched", callback_data="mark_all_watched")
            ])

        keyboard = InlineKeyboardMarkup(buttons) if buttons else None

        await query.edit_message_text(message_text, reply_markup=keyboard)

        logger.info(f"Timeline callback: page={page}, filter={filter_type}")

    except (ValueError, IndexError) as e:
        logger.error(f"Error parsing timeline callback: {e}")
        await query.answer("❌ Invalid request", show_alert=True)

"""Timeline command handler."""

import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from ..config import Config
from ..formatters import messages
from ..storage import files
from .help import is_authorized

logger = logging.getLogger(__name__)


async def timeline_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle /timeline command - show episode timeline.

    Args:
        update: Telegram update
        context: Callback context
    """
    if not is_authorized(update):
        await update.message.reply_text("⛔ Unauthorized")
        return

    # Get arguments (page number, filter)
    args = context.args
    page = 1
    show_all = False

    if args:
        # Check for "all" flag
        if "all" in args:
            show_all = True
            args = [a for a in args if a != "all"]

        # Try to parse page number
        if args:
            try:
                page = int(args[0])
            except ValueError:
                pass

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
                InlineKeyboardButton("⬅️ Prev", callback_data=f"timeline:{page-1}:{'all' if show_all else 'unwatched'}")
            )
        if page < total_pages:
            nav_buttons.append(
                InlineKeyboardButton("Next ➡️", callback_data=f"timeline:{page+1}:{'all' if show_all else 'unwatched'}")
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

    await update.message.reply_text(message_text, reply_markup=keyboard)

    logger.info(f"User {update.effective_user.id} viewed timeline (page {page}, filter: {'all' if show_all else 'unwatched'})")

"""List tracked shows command handler."""

import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from ..formatters import messages
from ..storage import files
from .help import is_authorized

logger = logging.getLogger(__name__)


async def list_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle /list command - show all tracked shows.

    Args:
        update: Telegram update
        context: Callback context
    """
    if not is_authorized(update):
        await update.message.reply_text("⛔ Unauthorized")
        return

    # Load tracked shows
    shows_data = files.load_shows()
    shows = shows_data.get("shows", [])

    # Format message
    message_text = messages.format_tracked_shows(shows)

    # Create inline keyboard
    buttons = []

    if shows:
        # Add "Check All Now" button
        buttons.append([
            InlineKeyboardButton("🔄 Check All Now", callback_data="check_now")
        ])

        # Add "Remove Show" button (opens removal flow)
        buttons.append([
            InlineKeyboardButton("🗑️ Remove Show", callback_data="remove_show_start")
        ])

    # Add "Add Show" button
    buttons.append([
        InlineKeyboardButton("➕ Add Show", callback_data="add_show_start")
    ])

    keyboard = InlineKeyboardMarkup(buttons) if buttons else None

    await update.message.reply_text(message_text, reply_markup=keyboard)

    logger.info(f"User {update.effective_user.id} listed shows ({len(shows)} tracked)")

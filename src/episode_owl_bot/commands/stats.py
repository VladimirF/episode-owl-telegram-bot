"""Stats command handler."""

import logging

from telegram import Update
from telegram.ext import ContextTypes

from ..formatters import messages
from ..storage import files
from .help import is_authorized

logger = logging.getLogger(__name__)


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle /stats command - show quick stats dashboard.

    Args:
        update: Telegram update
        context: Callback context
    """
    if not is_authorized(update):
        await update.message.reply_text("⛔ Unauthorized")
        return

    # Load data
    shows_data = files.load_shows()
    show_count = len(shows_data.get("shows", []))

    unwatched_notifications = files.get_unwatched_notifications()
    unwatched_count = len(unwatched_notifications)

    all_notifications = files.get_all_notifications()
    total_notifications = len(all_notifications)

    # Format message
    message_text = messages.format_stats(show_count, unwatched_count, total_notifications)

    await update.message.reply_text(message_text)

    logger.info(f"User {update.effective_user.id} viewed stats")

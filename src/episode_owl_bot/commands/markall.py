"""Mark all watched command handler."""

import logging

from telegram import Update
from telegram.ext import ContextTypes

from ..storage import files
from .help import is_authorized

logger = logging.getLogger(__name__)


async def markall_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle /markall command - mark all unwatched episodes as watched.

    Args:
        update: Telegram update
        context: Callback context
    """
    if not is_authorized(update):
        await update.message.reply_text("⛔ Unauthorized")
        return

    # Mark all as watched
    count = files.mark_all_watched()

    if count == 0:
        message = "✅ No unwatched episodes to mark.\n\n🎯 You're already all caught up!"
    else:
        message = f"✅ Marked {count} episode{'s' if count != 1 else ''} as watched\n\n🎯 All caught up!"

    await update.message.reply_text(message)

    logger.info(f"User {update.effective_user.id} marked {count} episodes as watched")

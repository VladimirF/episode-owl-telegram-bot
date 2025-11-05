"""Manual check command handler."""

import logging

from telegram import Update
from telegram.ext import ContextTypes

from ..scheduler import checker
from .help import is_authorized

logger = logging.getLogger(__name__)


async def check_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle /check command - manually check for new episodes.

    Args:
        update: Telegram update
        context: Callback context
    """
    if not is_authorized(update):
        await update.message.reply_text("⛔ Unauthorized")
        return

    # Send "checking" message
    status_message = await update.message.reply_text("🔄 Checking for new episodes...")

    try:
        # Perform check
        new_notifications = await checker.check_shows_for_updates()

        if new_notifications:
            count = len(new_notifications)
            result_message = f"✅ Check complete!\n\nFound {count} new episode{'s' if count != 1 else ''}.\n\nSending notification..."
        else:
            result_message = "✅ Check complete!\n\nNo new episodes found. You're all caught up! 🎯"

        # Update status message
        await status_message.edit_text(result_message)

        # If new episodes found, send the notification
        if new_notifications:
            await checker.send_new_episodes_notification(context.bot, new_notifications)

        logger.info(f"User {update.effective_user.id} manually checked for updates, found {len(new_notifications)} new episodes")

    except Exception as e:
        error_message = f"❌ Error checking for updates:\n\n{str(e)}\n\nPlease try again later."
        await status_message.edit_text(error_message)

        logger.error(f"Error during manual check by user {update.effective_user.id}: {e}", exc_info=True)

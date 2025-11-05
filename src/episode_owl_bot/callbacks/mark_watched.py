"""Callback handlers for marking episodes as watched."""

import logging

from telegram import Update
from telegram.ext import ContextTypes

from ..storage import files

logger = logging.getLogger(__name__)


async def mark_watched_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle mark watched button callback.

    Callback data format: "mark_watched:<notification_id>"

    Args:
        update: Telegram update
        context: Callback context
    """
    query = update.callback_query
    await query.answer()

    try:
        _, notification_id = query.data.split(":", 1)

        # Mark as watched
        success = files.mark_notification_watched(notification_id)

        if success:
            await query.answer("✅ Marked as watched", show_alert=False)

            # Update message to show it's been watched
            current_text = query.message.text
            if "✅ (watched)" not in current_text:
                new_text = current_text + "\n\n✅ Marked as watched"
                await query.edit_message_text(new_text, reply_markup=None)

            logger.info(f"Notification {notification_id} marked as watched")
        else:
            await query.answer("❌ Failed to mark as watched", show_alert=True)

    except (ValueError, IndexError) as e:
        logger.error(f"Error parsing mark_watched callback: {e}")
        await query.answer("❌ Invalid request", show_alert=True)


async def mark_all_watched_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle mark all watched button callback.

    Callback data: "mark_all_watched"

    Args:
        update: Telegram update
        context: Callback context
    """
    query = update.callback_query
    await query.answer()

    # Mark all as watched
    count = files.mark_all_watched()

    if count == 0:
        await query.answer("✅ No unwatched episodes", show_alert=False)
        await query.edit_message_text(
            query.message.text + "\n\n✅ No unwatched episodes to mark.",
            reply_markup=None
        )
    else:
        await query.answer(f"✅ Marked {count} episodes as watched", show_alert=False)
        await query.edit_message_text(
            query.message.text + f"\n\n✅ Marked {count} episode{'s' if count != 1 else ''} as watched",
            reply_markup=None
        )

    logger.info(f"Marked {count} episodes as watched via mark_all button")

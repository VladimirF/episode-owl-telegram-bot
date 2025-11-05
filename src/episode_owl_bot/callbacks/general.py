"""General callback handlers for various inline buttons."""

import logging

from telegram import Update
from telegram.ext import ContextTypes

from ..scheduler import checker
from ..storage import files

logger = logging.getLogger(__name__)


async def check_now_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle "Check Now" button callback.

    Callback data: "check_now"

    Args:
        update: Telegram update
        context: Callback context
    """
    query = update.callback_query
    await query.answer("🔄 Checking for new episodes...", show_alert=False)

    try:
        # Perform check
        new_notifications = await checker.check_shows_for_updates()

        if new_notifications:
            count = len(new_notifications)
            # Send notification
            await checker.send_new_episodes_notification(context.bot, new_notifications)
            await query.answer(f"✅ Found {count} new episode{'s' if count != 1 else ''}!", show_alert=True)
        else:
            await query.answer("✅ No new episodes found. You're all caught up!", show_alert=True)

        logger.info(f"Manual check via callback, found {len(new_notifications)} new episodes")

    except Exception as e:
        logger.error(f"Error during check_now callback: {e}", exc_info=True)
        await query.answer("❌ Error checking for updates", show_alert=True)


async def setting_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle settings button callbacks.

    Callback data format: "setting:<action>"

    Actions:
    - change_time: Change check time
    - change_timezone: Change timezone
    - toggle_notifications: Toggle notifications on/off

    Args:
        update: Telegram update
        context: Callback context
    """
    query = update.callback_query
    await query.answer()

    try:
        _, action = query.data.split(":", 1)

        if action == "toggle_notifications":
            # Toggle notifications
            settings = files.load_settings()
            current_state = settings.get("notifications_enabled", True)
            new_state = not current_state

            files.update_setting("notifications_enabled", new_state)

            status = "enabled" if new_state else "disabled"
            await query.answer(f"✅ Notifications {status}", show_alert=False)

            # Update settings message
            from ..commands.settings import settings_command
            # Just send a text response instead of re-rendering settings
            await query.edit_message_text(
                f"✅ Notifications {status}\n\n"
                "Use /settings to view your updated settings."
            )

            logger.info(f"Notifications toggled to: {new_state}")

        elif action == "change_time":
            await query.edit_message_text(
                "🕐 Change Check Time\n\n"
                "Please send the new check time in 24-hour format (HH:MM)\n\n"
                "Example: 18:00 for 6:00 PM\n\n"
                "Note: This feature requires a conversation handler to be implemented.\n"
                "For now, you can edit the CHECK_TIME in your .env file and restart the bot."
            )

        elif action == "change_timezone":
            await query.edit_message_text(
                "🌍 Change Timezone\n\n"
                "Please send your timezone (e.g., America/New_York, Europe/London)\n\n"
                "Note: This feature requires a conversation handler to be implemented.\n"
                "For now, you can edit the TIMEZONE in your .env file and restart the bot."
            )

    except (ValueError, IndexError) as e:
        logger.error(f"Error parsing setting callback: {e}")
        await query.answer("❌ Invalid request", show_alert=True)

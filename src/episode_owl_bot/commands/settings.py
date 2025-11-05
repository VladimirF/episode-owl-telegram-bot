"""Settings command handler."""

import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from ..formatters import messages
from ..storage import files
from .help import is_authorized

logger = logging.getLogger(__name__)


async def settings_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle /settings command - show and configure settings.

    Args:
        update: Telegram update
        context: Callback context
    """
    if not is_authorized(update):
        await update.message.reply_text("⛔ Unauthorized")
        return

    # Load settings and show count
    settings = files.load_settings()
    shows_data = files.load_shows()
    show_count = len(shows_data.get("shows", []))

    # Format message
    message_text = messages.format_settings(settings, show_count)

    # Create inline keyboard
    buttons = [
        [InlineKeyboardButton("🕐 Change Check Time", callback_data="setting:change_time")],
        [InlineKeyboardButton("🌍 Set Timezone", callback_data="setting:change_timezone")],
    ]

    # Toggle notifications button
    notifications_enabled = settings.get("notifications_enabled", True)
    if notifications_enabled:
        buttons.append([
            InlineKeyboardButton("🔕 Disable Notifications", callback_data="setting:toggle_notifications")
        ])
    else:
        buttons.append([
            InlineKeyboardButton("🔔 Enable Notifications", callback_data="setting:toggle_notifications")
        ])

    keyboard = InlineKeyboardMarkup(buttons)

    await update.message.reply_text(message_text, reply_markup=keyboard)

    logger.info(f"User {update.effective_user.id} viewed settings")

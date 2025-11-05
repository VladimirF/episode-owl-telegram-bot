"""Help and start command handlers."""

import logging

from telegram import Update
from telegram.ext import ContextTypes

from ..config import Config
from ..formatters import messages

logger = logging.getLogger(__name__)


def is_authorized(update: Update) -> bool:
    """
    Check if user is authorized to use the bot.

    Args:
        update: Telegram update

    Returns:
        True if authorized, False otherwise
    """
    if not update.effective_user:
        return False

    user_id = update.effective_user.id
    authorized_id = Config.TELEGRAM_CHAT_ID

    return user_id == authorized_id


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle /start command.

    Args:
        update: Telegram update
        context: Callback context
    """
    if not is_authorized(update):
        await update.message.reply_text("⛔ Unauthorized")
        logger.warning(f"Unauthorized access attempt from user {update.effective_user.id}")
        return

    message = messages.format_welcome_message()
    await update.message.reply_text(message)

    logger.info(f"User {update.effective_user.id} started the bot")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle /help command.

    Args:
        update: Telegram update
        context: Callback context
    """
    if not is_authorized(update):
        await update.message.reply_text("⛔ Unauthorized")
        return

    message = messages.format_help_message()
    await update.message.reply_text(message, parse_mode="Markdown")

    logger.info(f"User {update.effective_user.id} requested help")

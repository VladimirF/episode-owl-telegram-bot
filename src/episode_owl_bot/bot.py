"""Main bot application setup and entry point."""

import logging
import sys

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from telegram import Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ConversationHandler,
    MessageHandler,
    filters,
)

from .callbacks import general, mark_watched, pagination
from .commands import (
    add_show,
    check,
    help as help_cmd,
    list_shows,
    markall,
    remove_show,
    settings,
    stats,
    timeline,
)
from .config import Config
from .scheduler import checker
from .storage import files

# Configure logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=getattr(logging, Config.LOG_LEVEL),
    handlers=[
        logging.StreamHandler(sys.stdout),
    ]
)

logger = logging.getLogger(__name__)

# Global scheduler instance
scheduler = AsyncIOScheduler()


def setup_scheduler(application: Application) -> None:
    """
    Set up the APScheduler for daily episode checks.

    Args:
        application: Telegram bot application
    """
    settings = files.load_settings()
    check_time = settings.get("check_time", Config.CHECK_TIME)
    timezone = settings.get("timezone", Config.TIMEZONE)

    try:
        hour, minute = check_time.split(":")
        trigger = CronTrigger(
            hour=int(hour),
            minute=int(minute),
            timezone=timezone
        )

        # Define async job that passes bot to checker
        async def scheduled_check():
            """Wrapper function for scheduled checks."""
            try:
                logger.info("Running scheduled episode check")
                await checker.check_shows_for_updates(bot=application.bot)
            except Exception as e:
                logger.error(f"Error in scheduled check: {e}", exc_info=True)
                await checker.send_error_notification(
                    application.bot,
                    f"Could not check shows: {str(e)}"
                )

        scheduler.add_job(
            scheduled_check,
            trigger=trigger,
            id="daily_check",
            replace_existing=True,
            name="Daily Episode Check"
        )

        logger.info(f"Scheduled daily checks at {check_time} {timezone}")

    except Exception as e:
        logger.error(f"Error setting up scheduler: {e}", exc_info=True)


def main() -> None:
    """Start the bot."""
    logger.info("Starting Episode Owl Bot...")

    # Validate configuration
    try:
        Config.validate()
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        sys.exit(1)

    # Create application
    application = (
        Application.builder()
        .token(Config.TELEGRAM_BOT_TOKEN)
        .build()
    )

    # Add command handlers
    application.add_handler(CommandHandler("start", help_cmd.start_command))
    application.add_handler(CommandHandler("help", help_cmd.help_command))
    application.add_handler(CommandHandler("list", list_shows.list_command))
    application.add_handler(CommandHandler("check", check.check_command))
    application.add_handler(CommandHandler("timeline", timeline.timeline_command))
    application.add_handler(CommandHandler("stats", stats.stats_command))
    application.add_handler(CommandHandler("markall", markall.markall_command))
    application.add_handler(CommandHandler("settings", settings.settings_command))

    # Add conversation handler for /add
    add_conversation = ConversationHandler(
        entry_points=[CommandHandler("add", add_show.add_command)],
        states={
            add_show.SEARCH: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, add_show.handle_search)
            ],
            add_show.SELECT: [
                CallbackQueryHandler(add_show.handle_selection, pattern=r"^select_show:")
            ],
        },
        fallbacks=[CommandHandler("cancel", add_show.cancel_command)],
        per_user=True,
        per_chat=True,
    )
    application.add_handler(add_conversation)

    # Add conversation handler for /remove
    remove_conversation = ConversationHandler(
        entry_points=[CommandHandler("remove", remove_show.remove_command)],
        states={
            remove_show.CONFIRM: [
                CallbackQueryHandler(
                    remove_show.handle_remove_selection,
                    pattern=r"^(remove_show:|confirm_remove:)"
                )
            ],
        },
        fallbacks=[CommandHandler("cancel", add_show.cancel_command)],
        per_user=True,
        per_chat=True,
    )
    application.add_handler(remove_conversation)

    # Add callback query handlers
    application.add_handler(
        CallbackQueryHandler(mark_watched.mark_watched_callback, pattern=r"^mark_watched:")
    )
    application.add_handler(
        CallbackQueryHandler(mark_watched.mark_all_watched_callback, pattern=r"^mark_all_watched$")
    )
    application.add_handler(
        CallbackQueryHandler(pagination.timeline_callback, pattern=r"^timeline:")
    )
    application.add_handler(
        CallbackQueryHandler(general.check_now_callback, pattern=r"^check_now$")
    )
    application.add_handler(
        CallbackQueryHandler(general.setting_callback, pattern=r"^setting:")
    )

    # Set up scheduler
    setup_scheduler(application)
    scheduler.start()

    # Start polling
    logger.info("Bot is running. Press Ctrl+C to stop.")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
        scheduler.shutdown()
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        scheduler.shutdown()
        sys.exit(1)

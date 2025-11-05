"""Remove show command handler."""

import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes, ConversationHandler

from ..api import search
from ..storage import files
from .help import is_authorized

logger = logging.getLogger(__name__)

# Conversation states
CONFIRM = range(1)


async def remove_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """
    Handle /remove command - remove a tracked show.

    Args:
        update: Telegram update
        context: Callback context

    Returns:
        Next conversation state
    """
    if not is_authorized(update):
        await update.message.reply_text("⛔ Unauthorized")
        return ConversationHandler.END

    args = context.args

    if not args:
        # Show list of tracked shows for removal
        shows_data = files.load_shows()
        shows = shows_data.get("shows", [])

        if not shows:
            await update.message.reply_text(
                "📺 You're not tracking any shows yet.\n\n"
                "Use /add to start tracking!"
            )
            return ConversationHandler.END

        # Create selection keyboard
        buttons = []
        for i, show in enumerate(shows[:10]):  # Limit to 10 shows
            show_name = show.get("name", "Unknown")
            buttons.append([
                InlineKeyboardButton(show_name, callback_data=f"remove_show:{show.get('tvmaze_id')}")
            ])

        buttons.append([
            InlineKeyboardButton("❌ Cancel", callback_data="remove_show:cancel")
        ])

        keyboard = InlineKeyboardMarkup(buttons)

        await update.message.reply_text(
            "🗑️ Remove a Show\n\nSelect a show to remove:",
            reply_markup=keyboard
        )

        return CONFIRM

    # If arguments provided, search for show name
    query = " ".join(args)
    shows_data = files.load_shows()
    shows = shows_data.get("shows", [])

    # Find matching show
    matched_show = search.find_show_by_name(query, shows, fuzzy=True)

    if not matched_show:
        await update.message.reply_text(
            f'❌ Show "{query}" not found in your tracking list.\n\n'
            "Use /list to see your tracked shows."
        )
        return ConversationHandler.END

    # Store show in context and ask for confirmation
    context.user_data["remove_show_id"] = matched_show.get("tvmaze_id")
    context.user_data["remove_show_name"] = matched_show.get("name")

    # Create confirmation keyboard
    buttons = [
        [
            InlineKeyboardButton("✅ Yes, Remove", callback_data=f"confirm_remove:{matched_show.get('tvmaze_id')}"),
            InlineKeyboardButton("❌ Cancel", callback_data="remove_show:cancel")
        ]
    ]
    keyboard = InlineKeyboardMarkup(buttons)

    await update.message.reply_text(
        f'Are you sure you want to remove "{matched_show.get("name")}"?',
        reply_markup=keyboard
    )

    return CONFIRM


async def handle_remove_selection(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """
    Handle show removal selection from inline keyboard.

    Args:
        update: Telegram update (callback query)
        context: Callback context

    Returns:
        Next conversation state (END)
    """
    query = update.callback_query
    await query.answer()

    data = query.data

    # Handle cancel
    if data == "remove_show:cancel":
        await query.edit_message_text("❌ Cancelled removing show.")
        return ConversationHandler.END

    # Parse show ID
    try:
        if data.startswith("remove_show:"):
            _, tvmaze_id_str = data.split(":")
            tvmaze_id = int(tvmaze_id_str)

            # Get show name before removing
            show = files.get_show(tvmaze_id)
            if not show:
                await query.edit_message_text("❌ Show not found.")
                return ConversationHandler.END

            show_name = show.get("name", "Unknown")

            # Ask for confirmation
            buttons = [
                [
                    InlineKeyboardButton("✅ Yes, Remove", callback_data=f"confirm_remove:{tvmaze_id}"),
                    InlineKeyboardButton("❌ Cancel", callback_data="remove_show:cancel")
                ]
            ]
            keyboard = InlineKeyboardMarkup(buttons)

            await query.edit_message_text(
                f'Are you sure you want to remove "{show_name}"?',
                reply_markup=keyboard
            )
            return CONFIRM

        elif data.startswith("confirm_remove:"):
            _, tvmaze_id_str = data.split(":")
            tvmaze_id = int(tvmaze_id_str)

            # Get show name before removing
            show = files.get_show(tvmaze_id)
            if not show:
                await query.edit_message_text("❌ Show not found.")
                return ConversationHandler.END

            show_name = show.get("name", "Unknown")

            # Remove show
            success = files.remove_show(tvmaze_id)

            if success:
                # Get remaining show count
                shows_data = files.load_shows()
                remaining = len(shows_data.get("shows", []))

                await query.edit_message_text(
                    f'✅ Removed "{show_name}"\n\n'
                    f'📺 Now tracking {remaining} show{"s" if remaining != 1 else ""}'
                )

                logger.info(f"User {update.effective_user.id} removed show: {show_name} (ID: {tvmaze_id})")
            else:
                await query.edit_message_text(
                    f'❌ Failed to remove "{show_name}". Please try again.'
                )

            return ConversationHandler.END

    except (ValueError, IndexError) as e:
        logger.error(f"Error parsing remove show callback: {e}")
        await query.edit_message_text("❌ Invalid selection. Please try again with /remove.")

    return ConversationHandler.END

"""Add show command handler with conversation flow."""

import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes, ConversationHandler

from ..api import search, tvmaze
from ..formatters import messages
from ..storage import files
from .help import is_authorized

logger = logging.getLogger(__name__)

# Conversation states
SEARCH, SELECT = range(2)


async def add_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """
    Handle /add command - start add show conversation.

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
        await update.message.reply_text(
            "🔍 Add a Show\n\n"
            "Please send me the name of the show you want to track.\n\n"
            "Example: It's Always Sunny\n\n"
            "Or use: /add <show name>"
        )
        return SEARCH

    # If arguments provided, search immediately
    query = " ".join(args)
    return await handle_search(update, context, query)


async def handle_search(update: Update, context: ContextTypes.DEFAULT_TYPE, query: str | None = None) -> int:
    """
    Handle show search.

    Args:
        update: Telegram update
        context: Callback context
        query: Optional search query (if not provided, get from message)

    Returns:
        Next conversation state
    """
    if query is None:
        query = update.message.text

    # Send searching message
    search_msg = await update.message.reply_text(f'🔍 Searching for "{query}"...')

    try:
        # Search TVMaze API
        api_results = await tvmaze.search_shows(query)

        if not api_results:
            await search_msg.edit_text(
                f'🔍 No shows found for "{query}"\n\n'
                "Try a different search term or check your spelling.\n\n"
                "Send /cancel to stop adding shows."
            )
            return SEARCH

        # Rank results with fuzzy matching
        ranked_shows = search.rank_search_results(query, api_results, max_results=5)

        # Store search results in context for later selection
        context.user_data["search_results"] = ranked_shows
        context.user_data["search_query"] = query

        # Format search results
        result_message = messages.format_search_results(ranked_shows, query)

        # Create selection keyboard
        buttons = []
        for i in range(len(ranked_shows)):
            buttons.append([
                InlineKeyboardButton(f"{i + 1}", callback_data=f"select_show:{i}")
            ])
        buttons.append([
            InlineKeyboardButton("❌ Cancel", callback_data="select_show:cancel")
        ])

        keyboard = InlineKeyboardMarkup(buttons)

        await search_msg.edit_text(
            result_message + "\n\nSelect a show by tapping a number:",
            reply_markup=keyboard
        )

        return SELECT

    except Exception as e:
        logger.error(f"Error searching for shows: {e}", exc_info=True)
        await search_msg.edit_text(
            f"❌ Error searching for shows:\n\n{str(e)}\n\n"
            "Please try again or send /cancel to stop."
        )
        return SEARCH


async def handle_selection(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """
    Handle show selection from inline keyboard.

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
    if data == "select_show:cancel":
        await query.edit_message_text("❌ Cancelled adding show.")
        return ConversationHandler.END

    # Parse selection index
    try:
        _, index_str = data.split(":")
        index = int(index_str)
    except (ValueError, IndexError):
        await query.edit_message_text("❌ Invalid selection. Please try again with /add.")
        return ConversationHandler.END

    # Get selected show from context
    search_results = context.user_data.get("search_results", [])
    if index < 0 or index >= len(search_results):
        await query.edit_message_text("❌ Invalid selection. Please try again with /add.")
        return ConversationHandler.END

    selected_show = search_results[index]

    # Add show to tracking
    try:
        tvmaze_id = selected_show.get("id")
        show_name = selected_show.get("name", "Unknown")
        show_type = selected_show.get("type", "Unknown")
        status = selected_show.get("status", "Unknown")

        # Check if already tracked
        existing_show = files.get_show(tvmaze_id)
        if existing_show:
            await query.edit_message_text(
                f'✅ "{show_name}" is already in your tracking list!'
            )
            return ConversationHandler.END

        # Get latest episode info
        latest_episode = await tvmaze.get_latest_episode(tvmaze_id)

        # Add show
        if latest_episode:
            last_season = latest_episode.get("season", 0)
            last_episode = latest_episode.get("number", 0)
        else:
            last_season = 0
            last_episode = 0

        files.add_show(
            tvmaze_id=tvmaze_id,
            name=show_name,
            show_type=show_type,
            status=status,
            last_seen_season=last_season,
            last_seen_episode=last_episode,
        )

        # Get total show count
        shows_data = files.load_shows()
        total_shows = len(shows_data.get("shows", []))

        # Format success message
        success_message = messages.format_show_added(show_name, total_shows, latest_episode)

        # Create keyboard with actions
        buttons = [
            [InlineKeyboardButton("🔄 Check Now", callback_data="check_now")],
            [InlineKeyboardButton("📋 View Timeline", callback_data="timeline:1:unwatched")],
        ]
        keyboard = InlineKeyboardMarkup(buttons)

        await query.edit_message_text(success_message, reply_markup=keyboard)

        logger.info(f"User {update.effective_user.id} added show: {show_name} (ID: {tvmaze_id})")

    except Exception as e:
        logger.error(f"Error adding show: {e}", exc_info=True)
        await query.edit_message_text(
            f"❌ Error adding show:\n\n{str(e)}\n\nPlease try again with /add."
        )

    return ConversationHandler.END


async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """
    Handle /cancel command - cancel conversation.

    Args:
        update: Telegram update
        context: Callback context

    Returns:
        ConversationHandler.END
    """
    await update.message.reply_text("❌ Cancelled.")
    return ConversationHandler.END

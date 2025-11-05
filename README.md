# Episode Owl - Personal TV Show Tracker Bot

A personal Telegram bot that tracks your TV shows and anime, notifies you about new episodes, and provides a mobile-first interface for managing your watchlist.

## Features

- **Automatic Episode Tracking**: Daily scheduled checks for new episodes
- **Push Notifications**: Get notified directly on Telegram when new episodes air
- **Fuzzy Search**: Easily find and add shows with smart search
- **Timeline View**: See all your unwatched episodes in one place
- **Interactive Buttons**: Mark episodes as watched with inline keyboards
- **Single User**: Simple, secure, personal bot (no multi-user complexity)
- **File-Based Storage**: Simple JSON files (easy to backup, no database needed)
- **Free Hosting**: Deploy to Railway or Fly.io for free

## Quick Start

### 1. Create Your Telegram Bot

1. Message [@BotFather](https://t.me/BotFather) on Telegram
2. Send `/newbot` and follow the prompts
3. Save your bot token (looks like `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)
4. Get your Telegram user ID from [@userinfobot](https://t.me/userinfobot)

### 2. Local Setup

```bash
# Clone the repository
git clone <your-repo-url>
cd episode-owl-telegram-bot

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your bot token and chat ID

# Run the bot
python -m episode_owl_bot.bot
```

### 3. Configure Your Bot

Edit `.env` file:

```bash
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_telegram_user_id
DATA_DIR=./data
LOG_LEVEL=INFO
CHECK_TIME=20:00
TIMEZONE=UTC
```

### 4. Set Bot Commands (Optional)

Message [@BotFather](https://t.me/BotFather):
- Send `/mybots` → Select your bot → `Edit Bot` → `Edit Commands`
- Paste the following:

```
start - Welcome message
help - Show all commands
add - Add a show to track
remove - Remove a show
list - View tracked shows
timeline - See recent episodes
check - Check for updates now
stats - Quick stats dashboard
settings - Configure preferences
markall - Mark all as watched
```

## Commands

### Basic Commands

- `/start` - Welcome message and quick guide
- `/help` - Show all commands and usage examples

### Managing Shows

- `/add <show name>` - Search for and add a show
  - Example: `/add sunny` or `/add attack on titan`
- `/remove <show name>` - Remove a tracked show
- `/list` - View all your tracked shows

### Episodes

- `/timeline` - View recent episodes (unwatched by default)
  - `/timeline all` - Show all episodes including watched
- `/check` - Manually check for new episodes now
- `/markall` - Mark all unwatched episodes as watched

### Info & Settings

- `/stats` - Quick stats dashboard
- `/settings` - View and configure preferences

## Usage Examples

### Adding a Show

```
You: /add sunny

Bot: 🔍 Found 5 matches for "sunny":

     1️⃣ It's Always Sunny in Philadelphia
        Status: Running | Type: Scripted

     2️⃣ Sunny Day
        Status: Ended | Type: Animation

     [Tap a number to select]

You: [tap 1]

Bot: ✅ Added "It's Always Sunny in Philadelphia"

     📺 Currently tracking 13 shows

     [Check Now] [View Timeline]
```

### Viewing Timeline

```
You: /timeline

Bot: 📋 Your Timeline (5 unwatched)

     🔴 TODAY | It's Always Sunny
     S16E03 - "The Gang Gets Analyzed"

     🔴 Nov 4 | Attack on Titan
     S04E28 - "The Dawn of Humanity"

     [Mark All Watched] [Show All]
```

### Automatic Notifications

The bot will automatically send you notifications when new episodes are available:

```
Bot: 🦉 2 new episodes available!

     📺 It's Always Sunny in Philadelphia
     S16E03 - "The Gang Gets Analyzed"
     Aired: Nov 5, 2025

     [Mark All Watched] [View Timeline]
```

## Deployment

### Deploy to Railway

1. Create account at [Railway.app](https://railway.app)
2. Click "New Project" → "Deploy from GitHub repo"
3. Select your repository
4. Add environment variables:
   - `TELEGRAM_BOT_TOKEN`
   - `TELEGRAM_CHAT_ID`
   - `CHECK_TIME` (optional)
   - `TIMEZONE` (optional)
5. Add volume for data persistence:
   - Mount path: `/app/data`
6. Deploy!

### Deploy to Fly.io

```bash
# Install flyctl
curl -L https://fly.io/install.sh | sh

# Login to Fly.io
flyctl auth login

# Create and deploy app
flyctl launch

# Set secrets
flyctl secrets set TELEGRAM_BOT_TOKEN=your_token_here
flyctl secrets set TELEGRAM_CHAT_ID=your_chat_id_here

# Create volume for persistence
flyctl volumes create episode_owl_data --size 1

# Deploy
flyctl deploy
```

### Deploy with Docker

```bash
# Build image
docker build -t episode-owl-bot .

# Run container
docker run -d \
  --name episode-owl-bot \
  --env-file .env \
  -v $(pwd)/data:/app/data \
  episode-owl-bot
```

## Architecture

```
episode-owl-bot/
├── src/episode_owl_bot/
│   ├── bot.py              # Main bot setup and entry point
│   ├── config.py           # Configuration management
│   ├── commands/           # Command handlers
│   │   ├── add_show.py     # /add with conversation
│   │   ├── remove_show.py  # /remove command
│   │   ├── list_shows.py   # /list command
│   │   ├── timeline.py     # /timeline with pagination
│   │   ├── check.py        # /check command
│   │   ├── settings.py     # /settings command
│   │   ├── stats.py        # /stats command
│   │   ├── markall.py      # /markall command
│   │   └── help.py         # /start, /help commands
│   ├── callbacks/          # Inline button handlers
│   │   ├── mark_watched.py # Mark watched callbacks
│   │   ├── pagination.py   # Timeline pagination
│   │   └── general.py      # Other callbacks
│   ├── api/
│   │   ├── tvmaze.py       # TVMaze API client
│   │   └── search.py       # Fuzzy search logic
│   ├── storage/
│   │   └── files.py        # JSON file operations
│   ├── scheduler/
│   │   └── checker.py      # Scheduled episode checking
│   └── formatters/
│       └── messages.py     # Message formatting
├── data/                   # Your personal data (git-ignored)
│   ├── shows.json
│   ├── notifications.json
│   └── settings.json
└── tests/                  # Unit tests
```

## Data Storage

All data is stored in simple JSON files in the `data/` directory:

### shows.json
Tracks all your shows and their last seen episodes.

### notifications.json
Stores episode notifications and watched status.

### settings.json
Your preferences (check time, timezone, etc.)

**Backup**: Just copy the `data/` folder!

## Configuration Options

| Variable | Default | Description |
|----------|---------|-------------|
| `TELEGRAM_BOT_TOKEN` | (required) | Your bot token from BotFather |
| `TELEGRAM_CHAT_ID` | (required) | Your Telegram user ID |
| `DATA_DIR` | `./data` | Directory for JSON data files |
| `LOG_LEVEL` | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR) |
| `CHECK_TIME` | `20:00` | Daily check time (24-hour format) |
| `TIMEZONE` | `UTC` | Timezone for scheduled checks |

## TVMaze API

This bot uses the free [TVMaze API](https://www.tvmaze.com/api) to fetch show and episode data. No API key is required, but the bot respects their rate limit (20 requests per 10 seconds).

## Troubleshooting

### Bot doesn't respond

1. Check that bot is running: `ps aux | grep episode_owl`
2. Check logs for errors
3. Verify your chat ID matches the one in `.env`
4. Make sure bot token is correct

### No notifications received

1. Check `/settings` - ensure notifications are enabled
2. Manually run `/check` to test
3. Check logs for scheduler errors
4. Verify shows are tracked: `/list`

### Show not found

- Try different search terms (e.g., "sunny" instead of full name)
- Check if show exists on [TVMaze.com](https://www.tvmaze.com)
- Try searching by year: "sunny 2005"

### Episodes not updating

- Run `/check` manually to force update
- Check logs for API errors
- Verify show is still airing (not ended)
- TVMaze may take time to update after episode airs

### Data loss after restart

- **Railway/Fly.io**: Ensure you've mounted a persistent volume
- **Docker**: Use `-v` flag to mount data directory
- **Local**: Keep `data/` folder outside git and backup regularly

## Development

### Running Tests

```bash
# Install dev dependencies
pip install -r requirements-dev.txt

# Run tests
pytest

# Run with coverage
pytest --cov=episode_owl_bot --cov-report=html
```

### Code Style

- Type hints throughout
- Docstrings (Google style)
- Async/await for I/O operations
- Pure functions for formatting and search
- Separation of concerns

## Security

- **Single User**: Bot only responds to your Telegram chat ID
- **No Secrets in Code**: All credentials via environment variables
- **Data Privacy**: All data stored locally (not shared)
- **HTTPS**: Telegram API communication is encrypted

## Limitations

- Single user only (by design)
- TVMaze API rate limit: 20 requests per 10 seconds
- Relies on TVMaze.com data accuracy
- Scheduled checks run once daily (configurable)
- File-based storage (not suitable for thousands of shows)

## Future Enhancements

Potential features for future versions:

- Custom notifications per show
- Quiet hours (don't notify late at night)
- Export timeline to CSV/JSON
- Show recommendations based on tracking
- Episode descriptions and ratings
- Multi-language support
- Web dashboard

## Credits

- Built with [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot)
- Show data from [TVMaze.com](https://www.tvmaze.com)
- Fuzzy search via [rapidfuzz](https://github.com/maxbachmann/RapidFuzz)
- Scheduling by [APScheduler](https://github.com/agronholm/apscheduler)

## License

MIT License - feel free to use and modify for personal use!

## Support

Found a bug or have a suggestion? Open an issue on GitHub!

---

**Happy tracking!** 🦉
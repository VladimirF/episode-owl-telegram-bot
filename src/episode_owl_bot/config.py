"""Configuration management for Episode Owl Bot."""

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Application configuration."""

    # Telegram configuration
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID: Optional[int] = (
        int(os.getenv("TELEGRAM_CHAT_ID")) if os.getenv("TELEGRAM_CHAT_ID") else None
    )

    # Data storage
    DATA_DIR: Path = Path(os.getenv("DATA_DIR", "./data"))

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # Schedule configuration
    CHECK_TIME: str = os.getenv("CHECK_TIME", "20:00")
    TIMEZONE: str = os.getenv("TIMEZONE", "UTC")

    # TVMaze API configuration
    TVMAZE_API_BASE_URL: str = "https://api.tvmaze.com"
    TVMAZE_RATE_LIMIT_PER_10S: int = 20
    API_TIMEOUT: int = 10  # seconds

    # Pagination
    TIMELINE_PAGE_SIZE: int = 5

    @classmethod
    def validate(cls) -> None:
        """Validate required configuration."""
        if not cls.TELEGRAM_BOT_TOKEN:
            raise ValueError("TELEGRAM_BOT_TOKEN environment variable is required")

        if cls.TELEGRAM_CHAT_ID is None:
            raise ValueError("TELEGRAM_CHAT_ID environment variable is required")

        # Create data directory if it doesn't exist
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)

    @classmethod
    def get_data_file(cls, filename: str) -> Path:
        """Get path to a data file."""
        return cls.DATA_DIR / filename


# Validate configuration on import
Config.validate()

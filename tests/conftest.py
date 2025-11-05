"""Pytest configuration and fixtures."""

import os
import sys
from pathlib import Path

# Add src to path for imports
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

# Set test environment variables to avoid validation errors
os.environ["TELEGRAM_BOT_TOKEN"] = "test_token_123456789:ABCdefGHIjklMNOpqrsTUVwxyz"
os.environ["TELEGRAM_CHAT_ID"] = "123456789"
os.environ["DATA_DIR"] = "/tmp/episode_owl_test_data"

"""Application configuration, loaded from environment variables with sane defaults."""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("ED_DB_PATH", str(BASE_DIR.parent / "data" / "european_destiny.db")))
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

# News integration
NEWS_FETCH_TIMEOUT = int(os.getenv("ED_NEWS_TIMEOUT", "8"))
NEWS_FEEDS = [
    "https://news.google.com/rss/search?q=European+Union+economy+energy&hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/search?q=Europe+inflation+interest+rates&hl=en-US&gl=US&ceid=US:en",
]

# Optional AI provider (OpenAI-compatible chat completions API).
# When unset, a deterministic offline narrative generator is used.
AI_PROVIDER = os.getenv("ED_AI_PROVIDER", "offline").lower()  # 'offline' | 'openai'
AI_BASE_URL = os.getenv("ED_AI_BASE_URL", "https://api.openai.com/v1")
AI_API_KEY = os.getenv("ED_AI_API_KEY", "")
AI_MODEL = os.getenv("ED_AI_MODEL", "gpt-4o-mini")

START_DATE = os.getenv("ED_START_DATE", "2025-01-01")

APP_NAME = "European Destiny"
APP_VERSION = "1.0.0"

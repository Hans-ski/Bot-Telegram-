"""Application configuration loaded from environment variables."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

token_bot = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
modules_dir = str(BASE_DIR / "plugin")
LocalData = str(BASE_DIR / "Data" / "User")

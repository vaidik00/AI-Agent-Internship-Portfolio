"""Centralized configuration loader using environment variables."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root if present
ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


class Config:
    """Application configuration loaded from environment variables."""

    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
    GEMINI_EMBEDDING_MODEL: str = os.getenv(
        "GEMINI_EMBEDDING_MODEL", "gemini-embedding-001"
    ).strip()
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").strip().upper()
    MAX_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))

    @classmethod
    def has_valid_api_key(cls) -> bool:
        """Return True if a non-placeholder GEMINI_API_KEY is configured."""
        return bool(cls.GEMINI_API_KEY) and cls.GEMINI_API_KEY != "your_api_key_here"

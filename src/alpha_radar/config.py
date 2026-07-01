"""Configuration loader - reads from .env file."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from project root
_env_path = Path(__file__).parent.parent.parent / ".env"
load_dotenv(_env_path)


def get_env(key: str, default: str | None = None, required: bool = False) -> str:
    """Get environment variable with optional default and required check."""
    value = os.getenv(key, default)
    if required and not value:
        raise ValueError(f"Missing required environment variable: {key}")
    return value or ""


def require_env(key: str, default: str | None = None) -> str:
    """Get required environment variable, raises if missing."""
    return get_env(key, default, required=True)


# Telegram credentials (validation deferred to client creation)
TG_API_ID: int = int(get_env("TG_API_ID", "0") or "0")
TG_API_HASH: str = get_env("TG_API_HASH")
TG_SESSION_NAME: str = get_env("TG_SESSION_NAME", "sessions/alpha_radar")

# Target chats (comma-separated list of chat IDs)
TG_TARGET_CHAT_IDS: list[int] = [
    int(cid.strip())
    for cid in get_env("TG_TARGET_CHAT_IDS", "").split(",")
    if cid.strip()
]

# Keywords for alerts (comma-separated, case-insensitive)
ALERT_KEYWORDS: list[str] = [
    kw.strip().lower()
    for kw in get_env(
        "ALERT_KEYWORDS", "airdrop,whitelist,listing,launch,partnership,hack,scam,rug,funding"
    ).split(",")
    if kw.strip()
]

# Database path
DB_PATH: str = get_env("DB_PATH", "data/alpha_radar.sqlite3")

# Proxy settings (optional, for regions with Telegram restrictions)
# Format: socks5://user:pass@host:port or socks5://host:port
TG_PROXY: str = get_env("TG_PROXY")


def reload_config():
    """Reload configuration from .env file."""
    global TG_API_ID, TG_API_HASH, TG_SESSION_NAME, TG_TARGET_CHAT_IDS
    global ALERT_KEYWORDS, DB_PATH, TG_PROXY

    load_dotenv(_env_path, override=True)
    TG_API_ID = int(get_env("TG_API_ID", "0") or "0")
    TG_API_HASH = get_env("TG_API_HASH")
    TG_SESSION_NAME = get_env("TG_SESSION_NAME", "sessions/alpha_radar")
    TG_TARGET_CHAT_IDS = [
        int(cid.strip())
        for cid in get_env("TG_TARGET_CHAT_IDS", "").split(",")
        if cid.strip()
    ]
    ALERT_KEYWORDS = [
        kw.strip().lower()
        for kw in get_env(
            "ALERT_KEYWORDS", "airdrop,whitelist,listing,launch,partnership,hack,scam,rug,funding"
        ).split(",")
        if kw.strip()
    ]
    DB_PATH = get_env("DB_PATH", "data/alpha_radar.sqlite3")
    TG_PROXY = get_env("TG_PROXY")

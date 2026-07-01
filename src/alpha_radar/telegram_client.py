"""Telegram client wrapper using Telethon."""

from pathlib import Path
from urllib.parse import urlparse

from telethon import TelegramClient

from alpha_radar import config


def _parse_proxy(proxy_url: str) -> dict | None:
    """Parse proxy URL into Telethon proxy dict."""
    if not proxy_url:
        return None

    parsed = urlparse(proxy_url)
    if parsed.scheme not in ("socks5", "socks4"):
        return None

    proxy = {
        "proxy_type": parsed.scheme,
        "addr": parsed.hostname,
        "port": parsed.port,
        "rdns": True,
    }
    if parsed.username:
        proxy["username"] = parsed.username
        proxy["password"] = parsed.password

    return proxy


def get_client() -> TelegramClient:
    """Create and return a TelegramClient instance."""
    if not config.TG_API_HASH:
        raise ValueError(
            "TG_API_HASH is required. Copy .env.example to .env and fill in your credentials."
        )
    if not config.TG_API_ID:
        raise ValueError(
            "TG_API_ID is required. Copy .env.example to .env and fill in your credentials."
        )

    # Ensure session directory exists
    session_path = Path(config.TG_SESSION_NAME)
    session_path.parent.mkdir(parents=True, exist_ok=True)

    # Build client kwargs
    kwargs = {
        "api_id": config.TG_API_ID,
        "api_hash": config.TG_API_HASH,
    }

    # Add proxy if configured
    proxy = _parse_proxy(config.TG_PROXY)
    if proxy:
        kwargs["proxy"] = proxy

    return TelegramClient(str(session_path), **kwargs)

"""Shared Telegram client manager for all GUI modules."""

from telethon import TelegramClient

_client: TelegramClient | None = None


def get_current_client() -> TelegramClient | None:
    """Get the current active client."""
    return _client


def set_current_client(client: TelegramClient | None):
    """Set the current active client."""
    global _client
    _client = client

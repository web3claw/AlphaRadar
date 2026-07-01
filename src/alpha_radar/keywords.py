"""Keyword matching for alerts."""

from alpha_radar import config


def check_keywords(text: str | None) -> list[str]:
    """Check if text matches any alert keywords. Returns matched keywords."""
    if not text:
        return []

    text_lower = text.lower()
    return [kw for kw in config.ALERT_KEYWORDS if kw in text_lower]

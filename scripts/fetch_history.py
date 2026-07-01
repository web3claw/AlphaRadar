"""Fetch message history from a Telegram chat."""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import argparse
from alpha_radar.cli import fetch_history


def main():
    parser = argparse.ArgumentParser(description="Fetch chat history")
    parser.add_argument("--chat-id", type=int, required=True, help="Chat ID to fetch from")
    parser.add_argument("--limit", type=int, default=50, help="Number of messages to fetch")
    args = parser.parse_args()

    asyncio.run(fetch_history(chat_id=args.chat_id, limit=args.limit))


if __name__ == "__main__":
    main()

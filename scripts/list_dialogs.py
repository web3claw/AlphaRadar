"""List recent dialogs from Telegram."""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import argparse
from alpha_radar.cli import list_dialogs


def main():
    parser = argparse.ArgumentParser(description="List Telegram dialogs")
    parser.add_argument("-n", "--limit", type=int, default=20, help="Number of dialogs to list")
    args = parser.parse_args()

    asyncio.run(list_dialogs(limit=args.limit))


if __name__ == "__main__":
    main()

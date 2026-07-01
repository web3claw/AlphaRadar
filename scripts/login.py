"""Login to Telegram and save session."""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from alpha_radar.cli import login

if __name__ == "__main__":
    asyncio.run(login())

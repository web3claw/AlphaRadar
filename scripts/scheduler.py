"""Hourly scheduler: fetch unread messages and summarize by chat."""

import asyncio
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from rich.console import Console
from rich.markdown import Markdown
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from alpha_radar import config, db
from alpha_radar.telegram_client import get_client
from alpha_radar.summarizer import summarize_messages

console = Console()


async def fetch_and_summarize():
    """Fetch unread messages from all target chats and summarize."""
    console.print(f"\n[cyan]{'='*60}[/cyan]")
    console.print(f"[cyan]Running hourly digest at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}[/cyan]")
    console.print(f"[cyan]{'='*60}[/cyan]\n")

    client = get_client()
    await client.start()

    db.init_db()

    # Get all dialogs to check unread counts
    dialog_map = {}
    async for dialog in client.iter_dialogs():
        dialog_map[dialog.id] = dialog

    # Process each target chat
    for chat_id in config.TG_TARGET_CHAT_IDS:
        try:
            dialog = dialog_map.get(chat_id)
            if not dialog:
                console.print(f"[dim]Chat {chat_id} not found, skipping[/dim]")
                continue

            chat_title = dialog.name or str(chat_id)
            unread_count = dialog.unread_count or 0

            if unread_count == 0:
                console.print(f"[dim]{chat_title}: no unread messages[/dim]")
                continue

            console.print(f"[yellow]Processing: {chat_title} ({unread_count} unread)[/yellow]")

            # Get last message_id we have in DB for this chat
            last_msg_id = db.get_last_message_id(chat_id)

            # Fetch only unread messages
            messages = []
            if last_msg_id:
                # Fetch messages newer than our last stored message
                async for msg in client.iter_messages(
                    chat_id,
                    min_id=last_msg_id,
                    limit=unread_count + 10,  # slight buffer
                ):
                    messages.append(msg)
            else:
                # First run: fetch only the unread count
                async for msg in client.iter_messages(chat_id, limit=unread_count):
                    messages.append(msg)

            if not messages:
                console.print(f"  [dim]No new messages to process[/dim]")
                continue

            # Process and save messages
            saved_count = 0
            for msg in messages:
                sender = await msg.get_sender()
                sender_name = None
                sender_username = None
                if sender:
                    sender_username = getattr(sender, 'username', None)
                    first = getattr(sender, 'first_name', '') or ''
                    last = getattr(sender, 'last_name', '') or ''
                    sender_name = f"{first} {last}".strip()

                inserted = db.insert_message(
                    chat_id=chat_id,
                    chat_title=chat_title,
                    message_id=msg.id,
                    sender_id=sender.id if sender else None,
                    sender_username=sender_username,
                    sender_name=sender_name,
                    text=msg.text,
                    date=msg.date,
                    reply_to_msg_id=msg.reply_to_msg_id,
                )
                if inserted:
                    saved_count += 1

            console.print(f"  [green]Saved {saved_count} new messages[/green]")

            # Summarize the unread messages
            msg_dicts = [
                {
                    "message_id": m.id,
                    "text": m.text,
                    "date": m.date,
                    "sender_name": getattr(m, '_sender_name', None),
                    "sender_username": getattr(m, '_sender_username', None),
                }
                for m in messages
            ]

            console.print(f"  [cyan]Summarizing {len(messages)} unread messages...[/cyan]")
            summary = summarize_messages(chat_title, msg_dicts)
            console.print(f"\n[bold green]=== {chat_title} ({unread_count} unread) ===[/bold green]")
            console.print(Markdown(summary))
            console.print()

            # Mark as read
            await client.send_read_acknowledge(chat_id)
            console.print(f"  [dim]Marked as read[/dim]")

        except Exception as e:
            console.print(f"  [red]Error processing {chat_id}: {e}[/red]")

    await client.disconnect()
    console.print(f"[green]Digest complete.[/green]\n")


async def main():
    """Run immediately then schedule hourly."""
    # Run immediately on start
    await fetch_and_summarize()

    # Schedule hourly
    scheduler = AsyncIOScheduler()
    scheduler.add_job(fetch_and_summarize, 'interval', hours=1)
    scheduler.start()

    console.print("[cyan]Scheduler started. Will run every hour. Press Ctrl+C to stop.[/cyan]")

    try:
        while True:
            await asyncio.sleep(1)
    except (KeyboardInterrupt, SystemExit):
        console.print("\n[yellow]Stopping scheduler...[/yellow]")
        scheduler.shutdown()


if __name__ == "__main__":
    asyncio.run(main())

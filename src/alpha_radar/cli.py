"""CLI entry points for AlphaRadar commands."""

import asyncio
import json
from datetime import datetime

from rich.console import Console
from rich.table import Table

from alpha_radar import config, db
from alpha_radar.keywords import check_keywords
from alpha_radar.telegram_client import get_client

console = Console()


async def login() -> None:
    """Login to Telegram and print current user info."""
    client = get_client()
    await client.start()

    me = await client.get_me()
    console.print(f"[green]Logged in as:[/green]")
    console.print(f"  ID: {me.id}")
    console.print(f"  Name: {me.first_name} {me.last_name or ''}".strip())
    console.print(f"  Username: @{me.username}" if me.username else "  Username: (none)")
    console.print(f"  Phone: {me.phone}")

    await client.disconnect()


async def list_dialogs(limit: int = 20) -> None:
    """List recent dialogs with ID, name, and type."""
    client = get_client()
    await client.start()

    console.print(f"[cyan]Listing up to {limit} dialogs...[/cyan]\n")

    table = Table(title="Dialogs")
    table.add_column("ID", style="yellow")
    table.add_column("Name", style="green")
    table.add_column("Type", style="blue")
    table.add_column("Unread", style="red")

    async for dialog in client.iter_dialogs(limit=limit):
        # Determine dialog type
        entity = dialog.entity
        if hasattr(entity, 'megagroup') or hasattr(entity, 'gigagroup'):
            dtype = "Supergroup"
        elif hasattr(entity, 'chat'):
            dtype = "Group"
        elif hasattr(entity, 'channel'):
            dtype = "Channel"
        else:
            dtype = "User"

        table.add_row(
            str(dialog.id),
            dialog.name or "(no name)",
            dtype,
            str(dialog.unread_count) if dialog.unread_count else "0",
        )

    console.print(table)
    await client.disconnect()


async def fetch_history(chat_id: int, limit: int = 50) -> None:
    """Fetch message history from a chat and save to database."""
    client = get_client()
    await client.start()

    db.init_db()

    console.print(f"[cyan]Fetching {limit} messages from chat {chat_id}...[/cyan]")

    count = 0
    async for message in client.iter_messages(chat_id, limit=limit):
        sender = await message.get_sender()
        sender_id = sender.id if sender else None
        sender_username = getattr(sender, 'username', None) if sender else None
        sender_name = None
        if sender:
            sender_name = getattr(sender, 'first_name', '') or ''
            last = getattr(sender, 'last_name', '') or ''
            if last:
                sender_name = f"{sender_name} {last}".strip()

        chat = await client.get_entity(chat_id)
        chat_title = getattr(chat, 'title', None) or getattr(chat, 'first_name', None)

        raw = message.to_dict() if hasattr(message, 'to_dict') else None

        inserted = db.insert_message(
            chat_id=chat_id,
            chat_title=chat_title,
            message_id=message.id,
            sender_id=sender_id,
            sender_username=sender_username,
            sender_name=sender_name,
            text=message.text,
            date=message.date,
            reply_to_msg_id=message.reply_to_msg_id,
            raw_json=raw,
        )
        if inserted:
            count += 1

    console.print(f"[green]Saved {count} new messages to database[/green]")
    await client.disconnect()


async def monitor() -> None:
    """Monitor target chats in real-time with keyword alerts."""
    if not config.TG_TARGET_CHAT_IDS:
        console.print("[red]Error: No TG_TARGET_CHAT_IDS configured in .env[/red]")
        return

    db.init_db()

    client = get_client()
    await client.start()

    console.print(f"[cyan]Monitoring {len(config.TG_TARGET_CHAT_IDS)} chats...[/cyan]")
    console.print(f"[cyan]Keywords: {', '.join(config.ALERT_KEYWORDS)}[/cyan]\n")

    from telethon import events

    @client.on(events.NewMessage(chats=config.TG_TARGET_CHAT_IDS))
    async def handler(event):
        msg = event.message
        chat = await event.get_chat()
        chat_title = getattr(chat, 'title', None) or "Unknown"
        sender = await event.get_sender()

        sender_id = sender.id if sender else None
        sender_username = getattr(sender, 'username', None) if sender else None
        sender_name = None
        if sender:
            sender_name = getattr(sender, 'first_name', '') or ''
            last = getattr(sender, 'last_name', '') or ''
            if last:
                sender_name = f"{sender_name} {last}".strip()

        # Save message to database
        raw = msg.to_dict() if hasattr(msg, 'to_dict') else None
        db.insert_message(
            chat_id=event.chat_id,
            chat_title=chat_title,
            message_id=msg.id,
            sender_id=sender_id,
            sender_username=sender_username,
            sender_name=sender_name,
            text=msg.text,
            date=msg.date,
            reply_to_msg_id=msg.reply_to_msg_id,
            raw_json=raw,
        )

        # Print message
        console.print(f"[dim]{chat_title}[/dim] | {sender_name or sender_username or 'Unknown'}: {msg.text or '(media)'}")

        # Check keywords
        matched = check_keywords(msg.text)
        if matched:
            for keyword in matched:
                console.print(f"  [bold red]ALERT![/bold red] Keyword: [yellow]{keyword}[/yellow]")
                db.insert_alert(
                    chat_id=event.chat_id,
                    message_id=msg.id,
                    keyword=keyword,
                    text=msg.text,
                )

    console.print("[green]Listening for new messages... (Ctrl+C to stop)[/green]\n")

    try:
        await client.run_until_disconnected()
    except KeyboardInterrupt:
        console.print("\n[yellow]Stopping monitor...[/yellow]")
    finally:
        await client.disconnect()

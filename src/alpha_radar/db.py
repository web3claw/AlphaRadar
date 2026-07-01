"""SQLite database operations."""

import json
import sqlite3
from datetime import datetime
from pathlib import Path

from alpha_radar import config


class DateTimeEncoder(json.JSONEncoder):
    """JSON encoder that handles datetime and bytes objects."""
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, bytes):
            return obj.hex()
        if isinstance(obj, set):
            return list(obj)
        return super().default(obj)


def _get_connection() -> sqlite3.Connection:
    """Get database connection, creating directory if needed."""
    db_path = Path(config.DB_PATH)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Initialize database tables."""
    conn = _get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL,
            chat_title TEXT,
            message_id INTEGER NOT NULL,
            sender_id INTEGER,
            sender_username TEXT,
            sender_name TEXT,
            text TEXT,
            date TEXT,
            reply_to_msg_id INTEGER,
            raw_json TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            UNIQUE(chat_id, message_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL,
            message_id INTEGER NOT NULL,
            keyword TEXT NOT NULL,
            text TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)

    conn.commit()
    conn.close()


def insert_message(
    chat_id: int,
    chat_title: str | None,
    message_id: int,
    sender_id: int | None,
    sender_username: str | None,
    sender_name: str | None,
    text: str | None,
    date: datetime,
    reply_to_msg_id: int | None,
    raw_json: dict | None = None,
) -> bool:
    """Insert a message, returns True if inserted (False if duplicate)."""
    conn = _get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            INSERT OR IGNORE INTO messages
            (chat_id, chat_title, message_id, sender_id, sender_username,
             sender_name, text, date, reply_to_msg_id, raw_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                chat_id,
                chat_title,
                message_id,
                sender_id,
                sender_username,
                sender_name,
                text,
                date.isoformat() if isinstance(date, datetime) else str(date),
                reply_to_msg_id,
                json.dumps(raw_json, cls=DateTimeEncoder) if raw_json else None,
            ),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def insert_alert(
    chat_id: int,
    message_id: int,
    keyword: str,
    text: str | None,
) -> None:
    """Insert an alert record."""
    conn = _get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO alerts (chat_id, message_id, keyword, text) VALUES (?, ?, ?, ?)",
            (chat_id, message_id, keyword, text),
        )
        conn.commit()
    finally:
        conn.close()


def get_messages(chat_id: int, limit: int = 100) -> list[dict]:
    """Get messages for a chat, ordered by date descending."""
    conn = _get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            SELECT * FROM messages
            WHERE chat_id = ?
            ORDER BY date DESC
            LIMIT ?
        """,
            (chat_id, limit),
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_last_message_id(chat_id: int) -> int | None:
    """Get the latest message_id stored for a chat."""
    conn = _get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT MAX(message_id) FROM messages WHERE chat_id = ?",
            (chat_id,),
        )
        row = cursor.fetchone()
        return row[0] if row and row[0] else None
    finally:
        conn.close()

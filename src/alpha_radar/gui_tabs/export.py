"""Export tab - Export messages to files."""

from datetime import datetime
from pathlib import Path

import gradio as gr
import pandas as pd

from alpha_radar import config, db

EXPORT_DIR = Path(__file__).parent.parent.parent.parent / "data" / "exports"
EXPORT_DIR.mkdir(parents=True, exist_ok=True)


def _export_messages(chat_id: int, start_date: str, end_date: str, format_type: str):
    """Export messages to file."""
    conn = db._get_connection()
    cursor = conn.cursor()

    query = "SELECT * FROM messages WHERE 1=1"
    params = []

    if chat_id:
        query += " AND chat_id = ?"
        params.append(chat_id)

    if start_date:
        query += " AND date >= ?"
        params.append(start_date)

    if end_date:
        query += " AND date <= ?"
        params.append(end_date + " 23:59:59")

    query += " ORDER BY date ASC"

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return None, "No messages found for export."

    data = []
    for row in rows:
        data.append({
            "date": row["date"],
            "chat_id": row["chat_id"],
            "chat_title": row["chat_title"],
            "message_id": row["message_id"],
            "sender_username": row["sender_username"],
            "sender_name": row["sender_name"],
            "text": row["text"],
        })

    df = pd.DataFrame(data)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if format_type == "CSV":
        filepath = EXPORT_DIR / f"messages_{timestamp}.csv"
        df.to_csv(filepath, index=False, encoding="utf-8-sig")
    elif format_type == "JSON":
        filepath = EXPORT_DIR / f"messages_{timestamp}.json"
        df.to_json(filepath, orient="records", force_ascii=False, indent=2)
    elif format_type == "Markdown":
        filepath = EXPORT_DIR / f"messages_{timestamp}.md"
        lines = [f"# Export {timestamp}\n"]
        for _, row in df.iterrows():
            lines.append(f"**{row['date']}** | {row['sender_username'] or row['sender_name']}: {row['text']}\n")
        filepath.write_text("\n".join(lines), encoding="utf-8")

    return str(filepath), f"Exported {len(data)} messages to {format_type}"


async def _refresh_chats():
    """Get list of all chats in DB."""
    conn = db._get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT chat_id, chat_title FROM messages ORDER BY chat_title")
    rows = cursor.fetchall()
    conn.close()

    choices = [f"{row['chat_title']} ({row['chat_id']})" for row in rows]
    return gr.update(choices=["All"] + choices)


def create_export_tab():
    """Create the export tab."""
    with gr.TabItem("Export"):
        gr.Markdown("## Export Messages")

        with gr.Row():
            refresh_btn = gr.Button("Refresh Chats", variant="secondary")
            chat_filter = gr.Dropdown(
                label="Group",
                choices=["All"],
                value="All",
                interactive=True,
            )

        with gr.Row():
            start_date = gr.Textbox(label="Start Date (YYYY-MM-DD)", placeholder="2024-01-01")
            end_date = gr.Textbox(label="End Date (YYYY-MM-DD)", placeholder="2024-12-31")

        format_radio = gr.Radio(
            label="Export Format",
            choices=["CSV", "JSON", "Markdown"],
            value="CSV",
        )

        export_btn = gr.Button("Export", variant="primary")
        export_status = gr.Textbox(label="Status", interactive=False)
        export_file = gr.File(label="Download")

        def extract_chat_id(choice):
            if not choice or choice == "All":
                return 0
            try:
                return int(choice.split("(")[-1].rstrip(")"))
            except:
                return 0

        refresh_btn.click(fn=_refresh_chats, outputs=[chat_filter])

        export_btn.click(
            fn=lambda chat, start, end, fmt: _export_messages(
                extract_chat_id(chat), start, end, fmt
            ),
            inputs=[chat_filter, start_date, end_date, format_radio],
            outputs=[export_file, export_status],
        )

    return {"chat_filter": chat_filter}

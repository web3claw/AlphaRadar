"""Search tab - Search messages by criteria."""

import gradio as gr
import pandas as pd

from alpha_radar import config, db


def _search_messages(chat_id: int, keyword: str, start_date: str, end_date: str, sender: str):
    """Search messages with filters."""
    conn = db._get_connection()
    cursor = conn.cursor()

    query = "SELECT * FROM messages WHERE 1=1"
    params = []

    if chat_id:
        query += " AND chat_id = ?"
        params.append(chat_id)

    if keyword:
        query += " AND text LIKE ?"
        params.append(f"%{keyword}%")

    if start_date:
        query += " AND date >= ?"
        params.append(start_date)

    if end_date:
        query += " AND date <= ?"
        params.append(end_date + " 23:59:59")

    if sender:
        query += " AND (sender_username LIKE ? OR sender_name LIKE ?)"
        params.extend([f"%{sender}%", f"%{sender}%"])

    query += " ORDER BY date DESC LIMIT 500"

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return pd.DataFrame(columns=["date", "chat", "sender", "text"])

    data = []
    for row in rows:
        data.append({
            "date": row["date"],
            "chat": row["chat_title"],
            "sender": row["sender_username"] or row["sender_name"] or "Unknown",
            "text": (row["text"] or "")[:200],
        })

    return pd.DataFrame(data)


async def _refresh_chats():
    """Get list of all chats in DB."""
    conn = db._get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT chat_id, chat_title FROM messages ORDER BY chat_title")
    rows = cursor.fetchall()
    conn.close()

    choices = [f"{row['chat_title']} ({row['chat_id']})" for row in rows]
    return gr.update(choices=["All"] + choices)


def create_search_tab():
    """Create the search tab."""
    with gr.TabItem("Search"):
        gr.Markdown("## Search Messages")

        with gr.Row():
            refresh_btn = gr.Button("Refresh Chats", variant="secondary")
            chat_filter = gr.Dropdown(
                label="Group",
                choices=["All"],
                value="All",
                interactive=True,
            )

        with gr.Row():
            keyword_input = gr.Textbox(label="Keyword")
            sender_input = gr.Textbox(label="Sender")

        with gr.Row():
            start_date = gr.Textbox(label="Start Date (YYYY-MM-DD)", placeholder="2024-01-01")
            end_date = gr.Textbox(label="End Date (YYYY-MM-DD)", placeholder="2024-12-31")

        search_btn = gr.Button("Search", variant="primary")
        results_df = gr.Dataframe(
            headers=["date", "chat", "sender", "text"],
            label="Results",
            interactive=False,
        )

        def extract_chat_id(choice):
            if not choice or choice == "All":
                return 0
            try:
                return int(choice.split("(")[-1].rstrip(")"))
            except:
                return 0

        refresh_btn.click(fn=_refresh_chats, outputs=[chat_filter])

        search_btn.click(
            fn=lambda chat, kw, start, end, sender: _search_messages(
                extract_chat_id(chat), kw, start, end, sender
            ),
            inputs=[chat_filter, keyword_input, start_date, end_date, sender_input],
            outputs=[results_df],
        )

    return {"chat_filter": chat_filter}

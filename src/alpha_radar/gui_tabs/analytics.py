"""Analytics tab - Message statistics."""

import gradio as gr
import pandas as pd

from alpha_radar import db


def _get_analytics(chat_id: int, start_date: str, end_date: str):
    """Generate analytics data."""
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

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return None, None, None, "No data found."

    df = pd.DataFrame([dict(row) for row in rows])
    df["date"] = pd.to_datetime(df["date"], utc=True, format="mixed")

    # Messages per day
    daily = df.groupby(df["date"].dt.date).size().reset_index(name="count")
    daily.columns = ["date", "messages"]

    # Top senders
    senders = df["sender_username"].fillna(df["sender_name"]).fillna("Unknown")
    top_senders = senders.value_counts().head(10).reset_index()
    top_senders.columns = ["sender", "count"]

    # Hourly distribution
    df["hour"] = df["date"].dt.hour
    hourly = df.groupby("hour").size().reset_index(name="count")
    hourly.columns = ["hour", "messages"]

    # Keyword frequency (from alerts table)
    conn2 = db._get_connection()
    cursor2 = conn2.cursor()
    cursor2.execute(
        "SELECT keyword, COUNT(*) as count FROM alerts GROUP BY keyword ORDER BY count DESC LIMIT 10"
    )
    keywords = cursor2.fetchall()
    keyword_df = pd.DataFrame(
        [{"keyword": row["keyword"], "count": row["count"]} for row in keywords]
    ) if keywords else pd.DataFrame(columns=["keyword", "count"])
    conn2.close()

    stats = f"Total messages: {len(df)}\nDate range: {df['date'].min()} to {df['date'].max()}\nUnique senders: {senders.nunique()}"

    return daily, top_senders, hourly, stats


async def _refresh_chats():
    """Get list of all chats in DB."""
    conn = db._get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT chat_id, chat_title FROM messages ORDER BY chat_title")
    rows = cursor.fetchall()
    conn.close()

    choices = [f"{row['chat_title']} ({row['chat_id']})" for row in rows]
    return gr.update(choices=["All"] + choices)


def create_analytics_tab():
    """Create the analytics tab."""
    with gr.TabItem("Analytics"):
        gr.Markdown("## Message Analytics")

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

        analyze_btn = gr.Button("Generate Analytics", variant="primary")

        stats_text = gr.Textbox(label="Statistics", interactive=False, lines=3)

        daily_plot = gr.BarPlot(
            label="Messages per Day",
            x="date",
            y="messages",
        )
        sender_plot = gr.BarPlot(
            label="Top Senders",
            x="sender",
            y="count",
        )
        hourly_plot = gr.BarPlot(
            label="Hourly Distribution",
            x="hour",
            y="messages",
        )

        def extract_chat_id(choice):
            if not choice or choice == "All":
                return 0
            try:
                return int(choice.split("(")[-1].rstrip(")"))
            except:
                return 0

        refresh_btn.click(fn=_refresh_chats, outputs=[chat_filter])

        analyze_btn.click(
            fn=lambda chat, start, end: _get_analytics(
                extract_chat_id(chat), start, end
            ),
            inputs=[chat_filter, start_date, end_date],
            outputs=[daily_plot, sender_plot, hourly_plot, stats_text],
        )

    return {"chat_filter": chat_filter}

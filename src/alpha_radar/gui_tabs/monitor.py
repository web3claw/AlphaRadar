"""Monitor tab - Real-time message monitoring."""

import asyncio
from datetime import timezone, timedelta

import gradio as gr

from alpha_radar import config, db
from alpha_radar.client_manager import get_current_client
from alpha_radar.keywords import check_keywords

BEIJING_TZ = timezone(timedelta(hours=8))

_monitor_running = False
_monitor_messages = []
_last_msg_ids: dict[int, int] = {}
_auto_read = True


def _format_time(dt):
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(BEIJING_TZ).strftime("%H:%M:%S")


def _get_chat_title(chat):
    return getattr(chat, 'title', None) or getattr(chat, 'first_name', None) or "Unknown"


async def _poll_messages():
    global _monitor_messages, _last_msg_ids

    client = get_current_client()
    if not client or not _monitor_running or not client.is_connected():
        return

    for chat_id in config.TG_TARGET_CHAT_IDS:
        try:
            last_id = _last_msg_ids.get(chat_id, 0)
            max_seen_id = last_id
            chat = await client.get_entity(chat_id)
            chat_title = _get_chat_title(chat)

            async for msg in client.iter_messages(chat_id, min_id=last_id, limit=10):
                if msg.id <= last_id:
                    continue
                if msg.id > max_seen_id:
                    max_seen_id = msg.id

                msg_key = f"{chat_id}_{msg.id}"
                if any(m.get("key") == msg_key for m in _monitor_messages):
                    continue

                sender = await msg.get_sender()
                sender_name = None
                sender_username = None
                if sender:
                    sender_username = getattr(sender, 'username', None)
                    first = getattr(sender, 'first_name', '') or ''
                    last = getattr(sender, 'last_name', '') or ''
                    sender_name = f"{first} {last}".strip()

                raw = msg.to_dict() if hasattr(msg, 'to_dict') else None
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
                    raw_json=raw,
                )

                matched = check_keywords(msg.text)
                if inserted and matched:
                    for keyword in matched:
                        db.insert_alert(
                            chat_id=chat_id,
                            message_id=msg.id,
                            keyword=keyword,
                            text=msg.text,
                        )

                _monitor_messages.append({
                    "key": msg_key,
                    "chat": chat_title,
                    "sender": sender_name or sender_username or "Unknown",
                    "text": msg.text or "(media)",
                    "time": _format_time(msg.date),
                    "alerts": matched,
                })

                if _auto_read:
                    await client.send_read_acknowledge(chat_id)

            if max_seen_id > last_id:
                _last_msg_ids[chat_id] = max_seen_id

        except Exception as e:
            print(f"Monitor error chat {chat_id}: {e}")


def _render_messages():
    """Render messages as formatted text."""
    if not _monitor_messages:
        return "等待新消息..."

    lines = []
    for m in _monitor_messages[-30:]:
        alert_tag = f" [ALERT: {', '.join(m['alerts'])}]" if m.get("alerts") else ""
        lines.append(f"**{m['time']}** | `{m['chat']}` | **{m['sender']}**{alert_tag}: {m['text']}")
    return "\n\n".join(lines)


async def _get_messages_display():
    if _monitor_running:
        await _poll_messages()
    return _render_messages()


async def _start_monitor(auto_read: bool):
    global _monitor_messages, _last_msg_ids, _auto_read, _monitor_running

    client = get_current_client()
    if not client:
        return "Not logged in. Please login first.", "等待登录...", gr.update(interactive=True), gr.update(interactive=False)

    if not config.TG_TARGET_CHAT_IDS:
        return "No target chats configured. Add groups first.", "等待配置...", gr.update(interactive=True), gr.update(interactive=False)

    db.init_db()
    _monitor_messages.clear()
    _last_msg_ids.clear()
    _auto_read = auto_read
    _monitor_running = True

    for chat_id in config.TG_TARGET_CHAT_IDS:
        last_id = db.get_last_message_id(chat_id)
        if last_id:
            _last_msg_ids[chat_id] = last_id

    await _poll_messages()

    return (
        f"Monitoring {len(config.TG_TARGET_CHAT_IDS)} chats...",
        _render_messages(),
        gr.update(interactive=False),
        gr.update(interactive=True),
    )


async def _stop_monitor():
    global _monitor_running
    _monitor_running = False
    return (
        "Monitor stopped.",
        gr.update(interactive=True),
        gr.update(interactive=False),
    )


def create_monitor_tab():
    with gr.TabItem("Monitor"):
        gr.Markdown("## Real-time Monitoring")

        with gr.Row():
            start_btn = gr.Button("Start Monitoring", variant="primary", interactive=True)
            stop_btn = gr.Button("Stop Monitor", variant="stop", interactive=False)

        auto_read = gr.Checkbox(label="Auto-mark as read", value=True)
        monitor_status = gr.Textbox(label="Status", interactive=False)

        message_display = gr.Markdown(label="Messages", value="等待监控启动...")

        start_btn.click(
            fn=_start_monitor,
            inputs=[auto_read],
            outputs=[monitor_status, message_display, start_btn, stop_btn],
        )

        stop_btn.click(
            fn=_stop_monitor,
            outputs=[monitor_status, start_btn, stop_btn],
        )

        timer = gr.Timer(2)
        timer.tick(fn=_get_messages_display, outputs=[message_display])

    return {"message_display": message_display}

"""Summarize tab - AI summarization of unread messages."""

import asyncio

import gradio as gr

from alpha_radar import config, db
from alpha_radar.summarizer import summarize_messages
from alpha_radar.client_manager import get_current_client

DEFAULT_PROMPT = """请用中文总结以下 Telegram 群聊的最近未读消息。

要求：
1. 提炼主要话题和讨论要点
2. 标记重要信息（如空投、白名单、上线、合作、安全事件等）
3. 用简洁的要点列出
4. 如果有值得关注的链接或项目，请特别标注"""


async def _summarize(chat_id: int, prompt: str, progress=gr.Progress()):
    """Summarize all unread messages from a chat."""
    client = get_current_client()
    if not client:
        return "Not logged in. Please login first.", False

    if not chat_id:
        return "Please select a group.", False

    progress(0.1, desc="Fetching chat & unread messages...")
    db.init_db()

    try:
        chat = await client.get_entity(chat_id)
        chat_title = getattr(chat, 'title', None) or str(chat_id)
    except Exception as e:
        return f"Error getting chat: {e}", False

    # Get all messages (no limit - fetch all unread)
    last_msg_id = db.get_last_message_id(chat_id)

    messages = []
    if last_msg_id:
        async for msg in client.iter_messages(chat_id, min_id=last_msg_id):
            messages.append(msg)
    else:
        # No messages in DB, fetch recent 200 as fallback
        async for msg in client.iter_messages(chat_id, limit=200):
            messages.append(msg)

    if not messages:
        await client.send_read_acknowledge(chat_id, max_id=0, clear_mentions=True)
        return "No unread messages found.", True

    # Prepare messages for summarization
    msg_dicts = []
    for msg in messages:
        sender = await msg.get_sender()
        sender_name = None
        sender_username = None
        if sender:
            sender_username = getattr(sender, 'username', None)
            first = getattr(sender, 'first_name', '') or ''
            last = getattr(sender, 'last_name', '') or ''
            sender_name = f"{first} {last}".strip()

        msg_dicts.append({
            "message_id": msg.id,
            "text": msg.text,
            "date": msg.date,
            "sender_name": sender_name,
            "sender_username": sender_username,
        })

        # Save to DB
        db.insert_message(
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

    try:
        # Step 1: Mark messages in the chat as read BEFORE calling the AI
        progress(0.3, desc="Marking group messages as read...")
        max_msg_id = max(m.id for m in messages)
        read_res = await client.send_read_acknowledge(chat_id, max_id=0, clear_mentions=True)
        print(
            f"[AI Summary] chat={chat_id} ({chat_title}) fetched={len(messages)} "
            f"max_msg_id={max_msg_id} marked_read={read_res}",
            flush=True,
        )

        # Step 2: Send fetched messages to AI for summarization
        progress(0.5, desc=f"Summarizing {len(msg_dicts)} messages with AI...")
        summary = await asyncio.to_thread(summarize_messages, chat_title, msg_dicts, prompt)

        # Step 3: Caller refreshes the group list
        progress(0.9, desc="Refreshing group list...")
        return f"## {chat_title}\n\n{summary}", True
    except Exception as e:
        return f"Summarization error: {e}", False


async def _refresh_chats(exclude_chat_id: int | None = None):
    """Get dialogs with unread messages, sorted descending by unread count."""
    client = get_current_client()
    if not client:
        return gr.update(choices=[], value=None)

    items: list[tuple[int, tuple[str, str]]] = []
    async for dialog in client.iter_dialogs():
        entity = dialog.entity
        if hasattr(entity, 'megagroup') or hasattr(entity, 'gigagroup') or hasattr(entity, 'chat') or hasattr(entity, 'channel'):
            unread = dialog.unread_count or 0
            if exclude_chat_id and dialog.id == exclude_chat_id:
                if unread > 0:
                    print(
                        f"[AI Summary] Telegram still reports unread={unread} for "
                        f"just-summarized chat={dialog.id} ({dialog.name}); hiding from list.",
                        flush=True,
                    )
                continue
            if unread <= 0:
                continue
            name = dialog.name or str(dialog.id)
            label = f"{name} ({dialog.id}) [{unread} unread]"
            items.append((unread, (label, str(dialog.id))))

    items.sort(key=lambda x: x[0], reverse=True)
    return gr.update(choices=[choice for _, choice in items], value=None)


def create_summarize_tab():
    """Create the summarization tab."""
    with gr.TabItem("AI Summary"):
        gr.Markdown("## Summarize Unread Messages")

        with gr.Row():
            with gr.Column(scale=2):
                refresh_chats_btn = gr.Button("Refresh Chat List", variant="primary")
                chat_radio = gr.Radio(
                    label="Select Group",
                    choices=[],
                    interactive=True,
                    elem_classes=["vertical-radio"],
                )
                prompt_box = gr.Textbox(
                    label="Custom Prompt",
                    value=DEFAULT_PROMPT,
                    lines=6,
                )
                summarize_btn = gr.Button("Summarize", variant="primary")

            with gr.Column(scale=3):
                summary_output = gr.Markdown(label="Summary")

        refresh_chats_btn.click(
            fn=_refresh_chats,
            outputs=[chat_radio],
            show_progress="full",
        )

        def extract_chat_id(choice):
            if not choice:
                return 0
            try:
                return int(choice)
            except (ValueError, TypeError):
                return 0

        async def _do_summarize(chat, prompt, progress=gr.Progress()):
            chat_id = extract_chat_id(chat)
            summary, ok = await _summarize(chat_id, prompt, progress=progress)
            chat_update = await _refresh_chats(exclude_chat_id=chat_id if ok else None)
            return summary, chat_update

        summarize_btn.click(
            fn=_do_summarize,
            inputs=[chat_radio, prompt_box],
            outputs=[summary_output, chat_radio],
            show_progress="full",
        )

    return {"chat_radio": chat_radio}

"""Groups tab - List and manage target groups."""

from pathlib import Path

import gradio as gr

from alpha_radar import config
from alpha_radar.client_manager import get_current_client

ENV_PATH = Path(__file__).parent.parent.parent.parent / ".env"


def _load_monitored_ids() -> list[int]:
    """Load currently monitored chat IDs from .env file."""
    if not ENV_PATH.exists():
        return []
    for line in ENV_PATH.read_text().splitlines():
        stripped = line.strip()
        if stripped.startswith("TG_TARGET_CHAT_IDS="):
            _, _, value = stripped.partition("=")
            value = value.strip()
            if value:
                return [int(cid.strip()) for cid in value.split(",") if cid.strip()]
    return []


def _insert_chat_name_if_needed(chat_id: int, chat_name: str):
    """Insert chat name into messages table if not exists."""
    try:
        import sqlite3
        from alpha_radar import config as cfg
        conn = sqlite3.connect(cfg.DB_PATH)
        cursor = conn.cursor()
        # Check if chat exists
        cursor.execute(
            "SELECT COUNT(*) FROM messages WHERE chat_id = ? LIMIT 1",
            (chat_id,)
        )
        if cursor.fetchone()[0] == 0:
            # Insert a placeholder message with the chat name
            cursor.execute(
                "INSERT INTO messages (chat_id, chat_title, message_id, text, date) VALUES (?, ?, 0, '', datetime('now'))",
                (chat_id, chat_name)
            )
            conn.commit()
        conn.close()
    except Exception:
        pass


def _save_monitored_ids(ids: list[int]):
    """Save monitored chat IDs to .env and reload config."""
    lines = []
    found = False
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text().splitlines():
            stripped = line.strip()
            if stripped.startswith("TG_TARGET_CHAT_IDS="):
                lines.append(f"TG_TARGET_CHAT_IDS={','.join(str(i) for i in ids)}")
                found = True
            else:
                lines.append(line)

    if not found:
        lines.append(f"TG_TARGET_CHAT_IDS={','.join(str(i) for i in ids)}")

    ENV_PATH.write_text("\n".join(lines) + "\n")
    config.reload_config()


async def _refresh_groups():
    """Fetch all dialogs from Telegram."""
    client = get_current_client()
    if not client:
        return gr.update(choices=[], value=[]), "Not logged in. Please login first."

    groups = []
    async for dialog in client.iter_dialogs():
        entity = dialog.entity
        if hasattr(entity, 'megagroup') or hasattr(entity, 'gigagroup') or hasattr(entity, 'chat'):
            groups.append({
                "id": dialog.id,
                "name": dialog.name or str(dialog.id),
                "unread": dialog.unread_count or 0,
            })

    choices = [f"{g['name']} ({g['id']}) [{g['unread']} unread]" for g in groups]
    return gr.update(choices=choices, value=[]), f"Found {len(groups)} groups"


def _get_monitored_display():
    """Get current monitored IDs for display with chat info."""
    ids = _load_monitored_ids()
    if not ids:
        return "(none)"

    # Try to get chat names from database first
    chat_names = {}
    try:
        import sqlite3
        from alpha_radar import config as cfg
        conn = sqlite3.connect(cfg.DB_PATH)
        cursor = conn.cursor()
        for chat_id in ids:
            cursor.execute(
                "SELECT DISTINCT chat_title FROM messages WHERE chat_id = ? LIMIT 1",
                (chat_id,)
            )
            row = cursor.fetchone()
            if row and row[0]:
                chat_names[chat_id] = row[0]
        conn.close()
    except Exception:
        pass

    # For chats not in DB, use the name from groups list if available
    lines = []
    for chat_id in ids:
        name = chat_names.get(chat_id)
        if not name:
            # Default to showing just the ID
            name = f"Chat {chat_id}"
        lines.append(f"{name} ({chat_id})")
    return "\n".join(lines)


def create_groups_tab():
    """Create the groups management tab."""
    with gr.TabItem("Groups"):
        gr.Markdown("## Group Management")

        refresh_btn = gr.Button("Refresh Groups", variant="primary")
        group_status = gr.Textbox(label="Status", interactive=False)

        all_groups = gr.CheckboxGroup(
            label="Available Groups",
            choices=[],
            interactive=True,
        )

        with gr.Row():
            add_btn = gr.Button("Add to Monitor", variant="primary")
            remove_btn = gr.Button("Remove from Monitor", variant="stop")

        monitored_display = gr.Textbox(
            label="Currently Monitored",
            value=_get_monitored_display(),
            interactive=False,
            lines=5,
        )

        # Button to refresh monitored list
        refresh_monitored_btn = gr.Button("Refresh Monitored List", variant="secondary")
        refresh_monitored_btn.click(fn=_get_monitored_display, outputs=[monitored_display])

        def add_groups(selected):
            if not selected:
                return "No groups selected", _get_monitored_display()

            current = _load_monitored_ids()
            for item in selected:
                # Extract ID and name from "Name (ID) [N unread]"
                try:
                    # Find the ID in parentheses
                    id_start = item.index("(") + 1
                    id_end = item.index(")")
                    group_id = int(item[id_start:id_end])
                    if group_id not in current:
                        current.append(group_id)
                        # Also insert chat name into DB if not exists
                        name = item[:item.index("(")].strip()
                        if name:
                            _insert_chat_name_if_needed(group_id, name)
                except (IndexError, ValueError):
                    continue

            _save_monitored_ids(current)
            return f"Added {len(selected)} groups", _get_monitored_display()

        def remove_groups(selected):
            if not selected:
                return "No groups selected", _get_monitored_display()

            current = _load_monitored_ids()
            for item in selected:
                try:
                    group_id = int(item.split("(")[1].split(")")[0])
                    current = [i for i in current if i != group_id]
                except (IndexError, ValueError):
                    continue

            _save_monitored_ids(current)
            return f"Removed {len(selected)} groups", _get_monitored_display()

        refresh_btn.click(
            fn=_refresh_groups,
            outputs=[all_groups, group_status],
        )

        add_btn.click(
            fn=add_groups,
            inputs=[all_groups],
            outputs=[group_status, monitored_display],
        )

        remove_btn.click(
            fn=remove_groups,
            inputs=[all_groups],
            outputs=[group_status, monitored_display],
        )

    return {"monitored_display": monitored_display}

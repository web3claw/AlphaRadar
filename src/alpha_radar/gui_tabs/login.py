"""Login tab - Telegram authentication."""

import asyncio
import os
from pathlib import Path

import gradio as gr
from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError

from alpha_radar.telegram_client import get_client
from alpha_radar.client_manager import get_current_client, set_current_client

_login_state = {"awaiting_code": False, "phone": None}


def _get_session_path() -> str:
    """Get session file path from config."""
    from alpha_radar import config
    return config.TG_SESSION_NAME


def _session_exists() -> bool:
    """Check if session file exists."""
    session_path = Path(_get_session_path() + ".session")
    return session_path.exists()


async def _start_login(phone: str):
    """Start login process."""
    try:
        # Disconnect existing client if any
        current = get_current_client()
        if current:
            try:
                await current.disconnect()
            except:
                pass
            set_current_client(None)

        # Small delay to release session lock
        await asyncio.sleep(0.5)

        client = get_client()
        set_current_client(client)
        await client.connect()
        await client.send_code_request(phone)
        _login_state["awaiting_code"] = True
        _login_state["phone"] = phone
        return "Code sent! Enter the verification code below."
    except Exception as e:
        return f"Error: {e}"


async def _submit_code(code: str, password: str):
    """Submit verification code and optional password."""
    client = get_current_client()
    if not client or not _login_state["awaiting_code"]:
        return "Error: Please request code first.", ""

    try:
        try:
            await client.sign_in(_login_state["phone"], code)
        except SessionPasswordNeededError:
            # Two-step verification required
            if not password:
                return "Two-step verification enabled. Please enter your password.", ""
            await client.sign_in(password=password)

        me = await client.get_me()
        _login_state["awaiting_code"] = False
        user_info = f"ID: {me.id}\nName: {me.first_name} {me.last_name or ''}\nUsername: @{me.username or 'N/A'}"
        return "Login successful!", user_info
    except Exception as e:
        return f"Login failed: {e}", ""


async def _check_session():
    """Check if already logged in."""
    try:
        # Disconnect existing client if any
        current = get_current_client()
        if current:
            try:
                await current.disconnect()
            except:
                pass
            set_current_client(None)

        # Small delay to release session lock
        await asyncio.sleep(0.5)

        if not _session_exists():
            return "No session file found. Please login.", ""

        client = get_client()
        set_current_client(client)
        await client.connect()
        if await client.is_user_authorized():
            me = await client.get_me()
            user_info = f"ID: {me.id}\nName: {me.first_name} {me.last_name or ''}\nUsername: @{me.username or 'N/A'}"
            return "Already logged in!", user_info
        else:
            await client.disconnect()
            set_current_client(None)
            return "Not logged in. Please login.", ""
    except Exception as e:
        return f"Session error: {e}", ""


def create_login_tab():
    """Create the login tab."""
    with gr.TabItem("Login"):
        gr.Markdown("## Telegram Login")

        check_btn = gr.Button("Check Session", variant="secondary")
        status = gr.Textbox(label="Status", interactive=False)
        user_info = gr.Textbox(label="User Info", interactive=False, lines=4)

        gr.Markdown("---")
        gr.Markdown("### Login with Phone Number")

        phone = gr.Textbox(label="Phone Number", placeholder="+8613800138000")
        request_btn = gr.Button("Request Code", variant="primary")

        code = gr.Textbox(label="Verification Code", visible=False)
        password = gr.Textbox(label="Password (if 2FA enabled)", visible=False, type="password")
        submit_btn = gr.Button("Submit", visible=False)

        request_btn.click(
            fn=_start_login,
            inputs=[phone],
            outputs=[status],
        ).then(
            lambda: gr.update(visible=True),
            outputs=[code],
        ).then(
            lambda: gr.update(visible=True),
            outputs=[password],
        ).then(
            lambda: gr.update(visible=True),
            outputs=[submit_btn],
        )

        submit_btn.click(
            fn=_submit_code,
            inputs=[code, password],
            outputs=[status, user_info],
        )

        check_btn.click(
            fn=_check_session,
            outputs=[status, user_info],
        )

    return {}

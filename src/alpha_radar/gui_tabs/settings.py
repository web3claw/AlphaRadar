"""Settings tab - Configure API and AI settings."""

import os
from pathlib import Path

import gradio as gr

ENV_PATH = Path(__file__).parent.parent.parent.parent / ".env"


def _load_env() -> dict:
    """Load current .env values."""
    values = {}
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                values[key.strip()] = value.strip()
    return values


def _save_env(updates: dict):
    """Update .env file with new values."""
    lines = []
    existing = {}

    if ENV_PATH.exists():
        for line in ENV_PATH.read_text().splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith("#") and "=" in stripped:
                key, _, value = stripped.partition("=")
                existing[key.strip()] = value.strip()
            else:
                lines.append(line)

    existing.update(updates)

    content = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            key = stripped.partition("=")[0].strip()
            if key in existing:
                content.append(f"{key}={existing[key]}")
            else:
                content.append(line)
        else:
            content.append(line)

    for key, value in updates.items():
        if key not in "\n".join(content):
            content.append(f"{key}={value}")

    ENV_PATH.write_text("\n".join(content) + "\n")


def create_settings_tab():
    """Create the settings tab."""
    env = _load_env()

    with gr.TabItem("Settings"):
        gr.Markdown("## API & AI Configuration")

        with gr.Row():
            with gr.Column():
                api_id = gr.Number(
                    label="TG_API_ID",
                    value=int(env.get("TG_API_ID", "0")),
                    precision=0,
                )
                api_hash = gr.Textbox(
                    label="TG_API_HASH",
                    value=env.get("TG_API_HASH", ""),
                    type="password",
                )
                proxy = gr.Textbox(
                    label="TG_PROXY (optional)",
                    value=env.get("TG_PROXY", ""),
                    placeholder="socks5://127.0.0.1:7890",
                )

            with gr.Column():
                ai_base = gr.Textbox(
                    label="AI_API_BASE",
                    value=env.get("AI_API_BASE", "https://api.edgefn.net/v1"),
                )
                ai_key = gr.Textbox(
                    label="AI_API_KEY",
                    value=env.get("AI_API_KEY", ""),
                    type="password",
                )
                ai_model = gr.Dropdown(
                    label="AI_MODEL_ID",
                    choices=["DeepSeek-V4-Flash", "GLM-5.2", "gpt-4", "gpt-4o", "gpt-3.5-turbo", "claude-3-opus"],
                    value=env.get("AI_MODEL_ID", "DeepSeek-V4-Flash"),
                    allow_custom_value=True,
                )

        save_btn = gr.Button("Save Settings", variant="primary")
        save_status = gr.Textbox(label="Status", interactive=False)

        def save_settings(api_id, api_hash, proxy, ai_base, ai_key, ai_model):
            updates = {
                "TG_API_ID": str(int(api_id)),
                "TG_API_HASH": api_hash,
                "TG_PROXY": proxy,
                "AI_API_BASE": ai_base,
                "AI_API_KEY": ai_key,
                "AI_MODEL_ID": ai_model,
            }
            _save_env(updates)
            # Also update current process env so changes take effect immediately
            for key, value in updates.items():
                os.environ[key] = value
            return "Settings saved successfully! Changes take effect immediately."

        save_btn.click(
            fn=save_settings,
            inputs=[api_id, api_hash, proxy, ai_base, ai_key, ai_model],
            outputs=save_status,
        )

    return {
        "api_id": api_id,
        "api_hash": api_hash,
        "proxy": proxy,
        "ai_base": ai_base,
        "ai_key": ai_key,
        "ai_model": ai_model,
    }

"""Main Gradio GUI for AlphaRadar."""

import gradio as gr

from alpha_radar.gui_tabs.settings import create_settings_tab
from alpha_radar.gui_tabs.login import create_login_tab
from alpha_radar.gui_tabs.groups import create_groups_tab
from alpha_radar.gui_tabs.monitor import create_monitor_tab
from alpha_radar.gui_tabs.summarize import create_summarize_tab
from alpha_radar.gui_tabs.search import create_search_tab
from alpha_radar.gui_tabs.export import create_export_tab
from alpha_radar.gui_tabs.analytics import create_analytics_tab


async def _auto_connect():
    """Auto-connect to Telegram if session exists."""
    from alpha_radar.gui_tabs.login import _check_session
    await _check_session()


def create_app() -> gr.Blocks:
    """Create the main Gradio app."""
    with gr.Blocks(title="AlphaRadar - Telegram Group Monitor") as app:
        gr.Markdown("# AlphaRadar")
        gr.Markdown("Telegram group monitor with AI summarization and keyword alerts.")

        with gr.Tabs():
            settings_tab = create_settings_tab()
            create_login_tab()
            create_groups_tab()
            create_monitor_tab()
            create_summarize_tab()
            create_search_tab()
            create_export_tab()
            create_analytics_tab()

        # Auto-connect on page load and populate AI model list if configured
        app.load(fn=_auto_connect)
        app.load(
            fn=settings_tab["refresh_models"],
            inputs=[settings_tab["ai_base"], settings_tab["ai_key"], settings_tab["ai_model"]],
            outputs=[settings_tab["ai_model"], settings_tab["save_status"]],
        )

    return app

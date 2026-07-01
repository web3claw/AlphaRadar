"""Launch AlphaRadar GUI."""

import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

# Suppress Starlette deprecation warnings from Gradio
warnings.filterwarnings("ignore", message=".*HTTP_422.*")

import gradio as gr
from alpha_radar.gui import create_app

app = create_app()
app.launch(server_name="0.0.0.0", server_port=7860, share=False, theme=gr.themes.Soft())

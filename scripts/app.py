"""Launch AlphaRadar GUI."""

import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

# Suppress Starlette deprecation warnings from Gradio
warnings.filterwarnings("ignore", message=".*HTTP_422.*")

import gradio as gr
from alpha_radar.gui import create_app

CUSTOM_CSS = """
.vertical-radio .wrap {
    flex-direction: column !important;
    flex-wrap: nowrap !important;
    align-items: stretch !important;
}
.vertical-radio .wrap label {
    width: 100% !important;
    white-space: normal !important;
    word-break: break-word !important;
    align-items: flex-start !important;
}
.vertical-radio .wrap label span {
    white-space: normal !important;
    word-break: break-word !important;
}
.vertical-radio .wrap label span.svelte-orig-hidden {
    position: absolute !important;
    opacity: 0 !important;
    pointer-events: none !important;
    width: 0 !important;
    height: 0 !important;
    overflow: hidden !important;
}
.vertical-radio .wrap label span.unread-display {
    white-space: normal !important;
    word-break: break-word !important;
}
.unread-count-highlight {
    color: #ef4444 !important;
    font-weight: 700 !important;
}
"""

HIGHLIGHT_UNREAD_JS = """
() => {
    const syncLabel = (label) => {
        const orig = label.querySelector('span:not(.unread-display)');
        if (!orig) return;
        const text = orig.textContent || '';
        const match = text.match(/^(.*\\[)(\\d+)( unread\\])$/);
        let display = label.querySelector('span.unread-display');

        if (!match) {
            orig.classList.remove('svelte-orig-hidden');
            if (display) display.remove();
            return;
        }

        if (display && display.dataset.sourceText === text) return;

        orig.classList.add('svelte-orig-hidden');
        if (!display) {
            display = document.createElement('span');
            display.className = 'unread-display';
            orig.insertAdjacentElement('afterend', display);
        }
        display.dataset.sourceText = text;
        display.textContent = '';
        display.appendChild(document.createTextNode(match[1]));
        const num = document.createElement('strong');
        num.className = 'unread-count-highlight';
        num.textContent = match[2];
        display.appendChild(num);
        display.appendChild(document.createTextNode(match[3]));
    };

    const highlight = () => {
        document.querySelectorAll('.vertical-radio label').forEach(syncLabel);
    };

    const observer = new MutationObserver(highlight);
    observer.observe(document.body, { childList: true, subtree: true, characterData: true });
    highlight();
}
"""

app = create_app()
app.launch(
    server_name="0.0.0.0",
    server_port=7860,
    share=False,
    theme=gr.themes.Soft(),
    css=CUSTOM_CSS,
    js=HIGHLIGHT_UNREAD_JS,
)

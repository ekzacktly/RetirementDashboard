from pathlib import Path

import streamlit as st

MANUAL_PATH = Path(__file__).resolve().parent.parent / "USER_MANUAL.md"


def render_manual_tab() -> None:
    """Render the User Manual tab from the standalone USER_MANUAL.md file."""
    try:
        manual_markdown = MANUAL_PATH.read_text(encoding="utf-8")
        st.markdown(manual_markdown)
    except OSError as exc:
        st.error(f"Unable to load user manual ({MANUAL_PATH.name}): {exc}")

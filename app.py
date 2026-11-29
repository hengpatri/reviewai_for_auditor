"""Review AI: Streamlit entry point. Run with `uv run streamlit run app.py`.

This file sets up the page and the navigation; every mode draws its own pages (see review_app/modes.py)."""

import logging

import streamlit as st

from review_app.core import limits
from review_app.modes import MODES
from review_app.review.ui.state import get_state

st.set_page_config(page_title="Review AI", page_icon="📋", layout="wide")

if not logging.getLogger("review_app").handlers:
    # Metadata only (counts, ids, timings). Workbook contents and reviewer comments are never logged.
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logging.getLogger("review_app").addHandler(handler)
    logging.getLogger("review_app").setLevel(logging.INFO)

# The page starts below Streamlit's top bar; the right panel is as tall as the window and scrolls on its own
# (like the workbook pane).
st.html(
    f"<style>.block-container {{ padding-top: {limits.PAGE_TOP_PADDING_CSS}; padding-bottom: 0.5rem; }}"
    f".st-key-rai-panel {{ height: {limits.PANE_HEIGHT_CSS}; min-height: {limits.PANE_MIN_HEIGHT_PX}px;"
    " overflow-y: auto; overflow-x: hidden; }</style>"
)

# The page of the mode the session is in opens first, so a reload or a new tab returns to the work in progress.
current = get_state().mode
pages = [st.Page(m.render, title=m.label, url_path=m.key, default=m.key == current) for m in MODES]
st.navigation(pages, position="sidebar" if len(pages) > 1 else "hidden").run()

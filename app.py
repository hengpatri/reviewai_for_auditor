"""Review AI: Streamlit entry point. Run with `uv run streamlit run app.py`.

This file sets up the page and the navigation; every mode draws its own pages (see review_app/modes.py)."""

import logging

import streamlit as st

from review_app.core import limits
from review_app.modes import MODES
from review_app.review import session as rs
from review_app.review.ui.state import get_state

st.set_page_config(page_title="Review AI", page_icon="📋", layout="wide")

if not logging.getLogger("review_app").handlers:
    # Metadata only (counts, ids, timings). Workbook contents and reviewer comments are never logged.
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logging.getLogger("review_app").addHandler(handler)
    logging.getLogger("review_app").setLevel(logging.INFO)

# The page starts below Streamlit's top bar; the right panel is as tall as the window and scrolls on its own
# (like the workbook pane); the left sidebar is narrow (CSS, because Streamlit will not go below 200 px).
_SIDEBAR = f"width: {limits.SIDEBAR_WIDTH_CSS} !important; min-width: {limits.SIDEBAR_WIDTH_CSS} !important;"
st.html(
    f'<style>[data-testid="stSidebar"] {{ {_SIDEBAR} max-width: {limits.SIDEBAR_WIDTH_CSS} !important; }}'
    f".block-container {{ padding-top: {limits.PAGE_TOP_PADDING_CSS}; padding-bottom: 0.5rem; }}"
    f".st-key-rai-panel {{ height: {limits.PANE_HEIGHT_CSS}; min-height: {limits.PANE_MIN_HEIGHT_PX}px;"
    " overflow-y: auto; overflow-x: hidden; }</style>"
)

# The page of the mode the session is in opens first, so a reload or a new tab returns to the work in progress.
# The mode navigation (left sidebar) is shown only on the upload page: once the work starts it is gone, and
# "Start over" brings it back.
state = get_state()
pages = [st.Page(m.render, title=m.label, url_path=m.key, default=m.key == state.mode) for m in MODES]
show_nav = len(pages) > 1 and rs.at_upload(state)
st.navigation(pages, position="sidebar" if show_nav else "hidden").run()

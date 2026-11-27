"""The review mode: routes between its three screens (upload, review, complete)."""

from __future__ import annotations

import streamlit as st

from review_app.review.ui import completion, panel, upload, workbook_pane
from review_app.review.ui.state import get_state


def render() -> None:
    state = get_state()
    if state.page == "complete":
        completion.render()
    elif state.page == "review" and state.mode == "review":
        left, right = st.columns([7, 3], gap="small")
        with left:
            workbook_pane.render(state)
        with right, st.container(key="rai-panel", border=False):
            panel.render(state)
    else:  # "upload", or a page that belongs to another mode (the user switched mode in the navigation)
        upload.render(upload.REVIEW)

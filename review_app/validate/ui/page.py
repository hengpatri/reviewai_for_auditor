"""The validate mode: routes between its screens (upload, label, missed problems, check, results)."""

from __future__ import annotations

import streamlit as st

from review_app.review.ui import workbook_pane
from review_app.review.ui.state import get_state
from review_app.validate.ui import check, label, misses, results, upload

PAGES = ("v_label", "v_misses", "v_check", "v_results")


def render() -> None:
    state = get_state()
    page = state.page if state.mode == "validate" and state.page in PAGES else "upload"
    if page == "upload":
        upload.upload_page()
    elif page == "v_check":
        check.render()
    elif page == "v_results":
        results.render()
    else:
        left, right = st.columns([7, 3], gap="small")
        with left:
            workbook_pane.render(state, select_mode=page == "v_misses")
        with right, st.container(key="rai-panel", border=False):
            (label if page == "v_label" else misses).render()

"""Shared pieces of the validator pages: the step bar, Back / Next navigation and Save progress."""

from __future__ import annotations

import streamlit as st

from review_app.review.exporter import safe_stem
from review_app.review.ui.state import esc, get_state, reset, show_flash
from review_app.validate import session_file as validation_session

STEPS: list[tuple[str, str]] = [
    ("v_label", "1 Label"),
    ("v_misses", "2 Missed"),
    ("v_check", "3 Check"),
    ("v_results", "4 Results"),
]
STEP_NAMES: dict[str, str] = {
    "v_label": "label findings",
    "v_misses": "missed problems",
    "v_check": "check",
    "v_results": "results",
}
SAVE_NOTE = "The validation lives only in this browser tab. Use Save progress to continue later."


def go(page: str) -> None:
    get_state().page = page


def run_details() -> None:
    """Workbook and report run, as captions."""
    state = get_state()
    meta = state.report_meta
    st.caption(f"{esc(state.original_name)} · report run {esc(meta.run_id if meta else 'n/a')}")
    if meta:
        st.caption(f"Skill {esc(meta.skill_version)} · reviewed at {esc(meta.reviewed_at)}")


def save_progress_button(key: str) -> None:
    """Download the unfinished validation; upload it later with the same workbook and report to continue."""
    state = get_state()
    st.download_button(
        "Save progress (.json)",
        data=validation_session.dump(state),
        file_name=f"{safe_stem(state.original_name)}_validation_session.json",
        mime="application/json",
        key=key,
        help="Download this validation. Upload it on the start page with the same workbook and report to continue.",
    )


def step_bar(current: str) -> None:
    """The four steps in order (the current one bold, the others jump to their page), then the run menu."""
    cols = st.columns([*([1] * len(STEPS)), 1])
    for col, (page, text) in zip(cols, STEPS, strict=False):
        with col:
            if page == current:
                st.markdown(f"**{text}**")
            else:
                st.button(text, key=f"step:{page}", on_click=go, args=(page,), type="tertiary")
    with cols[-1].popover("⋯", width="stretch"):
        run_details()
        save_progress_button("v_save_menu")
        st.button("Start over", key="v_start_over", on_click=reset, width="stretch")
        st.caption(SAVE_NOTE)
    show_flash()


def nav_row(current: str) -> None:
    """Bottom of every step: Back to the previous step (not from step 1), Next to the following one, Save progress.

    Moving between steps never loses work: labels, comments and misses live in the session, not in the widgets."""
    pages = [p for p, _ in STEPS]
    i = pages.index(current)
    st.divider()
    back, save, nxt = st.columns(3)
    if i > 0:
        prev = pages[i - 1]
        back.button(f"◀ Back: {STEP_NAMES[prev]}", key="v_back", on_click=go, args=(prev,), width="stretch")
    with save:
        save_progress_button("v_save")
    if i < len(pages) - 1:
        following = pages[i + 1]
        nxt.button(
            f"Next: {STEP_NAMES[following]} ▶",
            key="v_next",
            on_click=go,
            args=(following,),
            type="primary",
            width="stretch",
        )

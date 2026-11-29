"""Validator upload page: the shared upload page plus the optional saved validation session."""

from __future__ import annotations

import streamlit as st

from review_app.review import session as rs
from review_app.review.ui import upload
from review_app.review.ui.state import flash, upload_key
from review_app.validate import session_file
from review_app.validate import state as vstate
from review_app.validate.start import start_validation

# Bytes of an uploaded saved validation session. The "up_" prefix keeps it through a soft reset, like the uploaders.
RESUME_KEY = "up_resume"
RESUME_ERRORS_KEY = "resume_errors"


def _extra_input() -> None:
    st.space("medium")
    st.markdown("**Optional: continue a saved validation**")
    st.caption(
        "Not needed for a new validation. Only if you clicked *Save progress* earlier: upload that file here "
        "together with the same workbook and report."
    )
    saved = st.file_uploader(
        "Saved validation session (.json), optional",
        type=["json"],
        key=upload_key("session"),
    )
    st.session_state[RESUME_KEY] = saved.getvalue() if saved else None


def _notices() -> None:
    failed, errors = st.session_state.get(RESUME_ERRORS_KEY) or (None, [])
    if failed is not None and failed == st.session_state.get(RESUME_KEY):
        for err in errors:
            st.error(err)


def _start(state: rs.SessionState) -> None:
    saved = st.session_state.get(RESUME_KEY)
    if not saved:
        start_validation(state)
        return
    restored = session_file.parse(state, saved)
    if restored.errors:
        st.session_state[RESUME_ERRORS_KEY] = (saved, restored.errors)  # shown while this file stays uploaded
        return
    st.session_state.pop(RESUME_ERRORS_KEY, None)
    start_validation(state)
    session_file.apply(state, restored)
    text = " ".join([session_file.summary(state), *restored.warnings])
    flash("warning" if restored.warnings else "success", text)


def _label() -> str:
    return "Resume validation" if st.session_state.get(RESUME_KEY) else "Start validation"


def _keeps_work(state: rs.SessionState) -> bool:
    v = vstate.of(state)
    return bool(v.labels or v.misses)


SPEC = upload.UploadSpec(
    mode="validate",
    title="Validate the skill",
    start=_start,
    start_label=_label,
    read_only=True,
    extra_input=_extra_input,
    notices=_notices,
    keeps_work=_keeps_work,
)


def upload_page() -> None:
    upload.render(SPEC)

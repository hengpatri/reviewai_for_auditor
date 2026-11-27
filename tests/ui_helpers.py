"""Shared helpers for the Streamlit UI tests. File uploads are not supported by AppTest, so a session is injected
directly (the same SessionState the upload page creates)."""

import json

from conftest import APP, SYN_NAME
from streamlit.testing.v1 import AppTest

from review_app.review import session as rs

APP_FILE = str(APP / "app.py")


def make_state(report, data, name=SYN_NAME, start=True):
    state = rs.start_session(name, data, "Synthetic_Leadsheet.review.json", json.dumps(report).encode())
    if start:
        rs.start_review(state)
    return state


def run_app(state=None):
    at = AppTest.from_file(APP_FILE, default_timeout=30)
    if state is not None:
        at.session_state["rs"] = state
    return at.run()


def texts(at):
    return " ".join(
        [m.value for m in at.markdown]
        + [m.value for m in at.text]
        + [m.value for m in at.caption]
        + [m.value for m in at.info]
        + [m.value for m in at.warning]
        + [m.value for m in at.success]
        + [m.value for m in at.error]
    )


def _render_validation():
    from review_app.review.ui.state import get_state
    from review_app.review.ui.upload import render_validation

    render_validation(get_state())


def _validation_at(state, render=_render_validation):
    at = AppTest.from_function(render, default_timeout=30)
    at.session_state["rs"] = state
    return at.run()

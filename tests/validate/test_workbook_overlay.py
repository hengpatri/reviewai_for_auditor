"""The validate mode's overlay on the workbook pane: missed problems and the picked cell or range."""

import json

import pytest
from conftest import SYN_NAME

from review_app.review import session as rs
from review_app.review.ui import state as ui_state
from review_app.review.ui import workbook_pane
from review_app.validate import mode as _validate_mode  # noqa: F401  (registers the overlay)
from review_app.validate import state as vstate
from review_app.validate.skill_validation import Miss


@pytest.fixture
def state(syn_report, syn_bytes, monkeypatch):
    s = rs.start_session(SYN_NAME, syn_bytes, "r.review.json", json.dumps(syn_report).encode())
    rs.start_review(s)
    monkeypatch.setattr(ui_state.st, "session_state", {"rs": s})
    return s


def test_pane_data_select_mode_and_misses(state):
    vstate.of(state).misses.append(Miss(id="M001", sheet="Lead", ref="B63", rule_id="OTHER"))
    vstate.of(state).misses.append(Miss(id="M002", sheet="Locked", ref="A1", rule_id="OTHER"))
    data = workbook_pane.pane_data(state, False, select_mode=True)
    json.dumps(data)
    assert data["select_mode"] is True and data["misses"]["B63"] == ["M001"]
    assert "A1" not in data["misses"]
    assert workbook_pane.pane_data(state, False)["select_mode"] is False


def test_pane_data_range_miss_flagged_on_top_left_visible_cell(state):
    vstate.of(state).misses.append(Miss(id="M001", sheet="Lead", ref="A5:B7", rule_id="OTHER"))  # row 5 is hidden
    data = workbook_pane.pane_data(state, False, select_mode=True)
    assert data["misses"] == {"A6": ["M001"]}


def test_selection_handler_stores_range(state):
    workbook_pane.handle_selection({"sheet": "Lead", "range": "C85:D86"})
    assert vstate.of(state).selection == ("Lead", "C85:D86")
    workbook_pane.handle_selection({"sheet": "Lead", "range": "B7"})
    assert vstate.of(state).selection == ("Lead", "B7")


def test_selection_handler_rejects_bad_input(state):
    for event in ({"sheet": "Nope", "range": "A1"}, {"sheet": "Lead", "range": "A1;DROP"}, None, {"sheet": 5}):
        workbook_pane.handle_selection(event)
    assert vstate.of(state).selection is None


def test_selection_handler_refuses_huge_range(state):
    workbook_pane.handle_selection({"sheet": "Lead", "range": "A1:XFD1048576"})
    assert vstate.of(state).selection is None


def test_huge_miss_range_renders_quickly_on_top_left_cell(state):
    import time

    vstate.of(state).misses.append(Miss(id="M001", sheet="Lead", ref="A5:XFD1048576", rule_id="OTHER"))
    started = time.monotonic()
    data = workbook_pane.pane_data(state, False, select_mode=True)
    assert time.monotonic() - started < 5
    assert data["misses"] == {"A6": ["M001"]}  # row 5 is hidden

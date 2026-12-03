"""Review mode UI tests (AppTest)."""

import pytest
from streamlit.testing.v1 import AppTest
from ui_helpers import APP_FILE, _render_validation, _validation_at, make_state, run_app, texts  # noqa: F401

from review_app.core.models import DecisionValue as D
from review_app.review import session as rs


def test_upload_page_renders_without_session():
    at = run_app()
    assert not at.exception
    assert at.title[0].value == "Review AI"
    assert "Upload both files" in texts(at)


def test_name_mismatch_gates_start(syn_report, syn_bytes):
    state = make_state(syn_report, syn_bytes, name="Other.xlsx", start=False)
    # The upload page shows the validation of the session that matches the current uploads; render it directly.
    at = AppTest.from_function(_render_validation, default_timeout=30)
    at.session_state["rs"] = state
    at.run()
    assert at.button(key="start_review").disabled
    at.checkbox(key="confirm_mismatch").check().run()
    assert state.name_mismatch_confirmed and not at.button(key="start_review").disabled
    at.button(key="start_review").click().run()
    assert state.page == "review"


@pytest.fixture
def at(syn_report, syn_bytes):
    return run_app(make_state(syn_report, syn_bytes))


def test_review_workspace_shows_the_first_quick_fix(at):
    assert not at.exception
    page = texts(at)
    assert "C002" in page and "QLT\\-FMT\\-01" in page
    assert at.button(key="apply:C002") and not at.button(key="apply:C002").disabled
    assert at.radio(key="nav_tab").value == rs.Resolution.QUICK_FIX and at.selectbox(key="nav_select").value == "C002"
    assert not at.sidebar.button and not at.sidebar.radio  # no sidebar on the review page


def test_review_next_follows_cell_order(position_report, syn_bytes):
    state = make_state(position_report, syn_bytes)
    at = run_app(state)
    assert state.current_id == "C006"
    at.button(key="nav_next").click().run()
    assert not at.exception and state.current_id == "C003"
    at.button(key="nav_next").click().run()
    assert not at.exception and state.current_id == "C002"


def test_apply_then_undo(at):
    state = at.session_state["rs"]
    at.button(key="apply:C002").click().run()
    assert not at.exception
    assert state.decisions["C002"].value == D.ACCEPTED and len(state.applied) == 1
    # The view moved on; go back to C002 and undo.
    rs.jump(state, "C002")
    at.run()
    at.button(key="undo:C002").click().run()
    assert state.applied == [] and "C002" not in state.decisions


def test_applied_fix_cannot_be_applied_again(at):
    """After Apply, the card offers Undo instead of Apply; repeated actions are ignored by the session."""
    state = at.session_state["rs"]
    at.button(key="apply:C002").click().run()
    rs.jump(state, "C002")
    at.run()
    assert not [b for b in at.button if b.key == "apply:C002"] and at.button(key="undo:C002")
    assert len(state.applied) == 1


def test_manual_resolution_requires_comment(at):
    state = at.session_state["rs"]
    rs.jump(state, "C005")
    at.run()
    assert at.button(key="apply:C005").disabled  # 'widen column H or wrap text enabled' is ambiguous
    at.button(key="manual:C005").click().run()
    assert "C005" not in state.decisions and "Placeholder" in texts(at)
    at.text_area(key="comment:C005").input("Widened column H in Excel.").run()
    at.button(key="manual:C005").click().run()
    assert state.decisions["C005"].value == D.MANUALLY_RESOLVED


def test_follow_up_decision_and_navigation(at):
    state = at.session_state["rs"]
    at.radio(key="nav_tab").set_value(rs.Resolution.FOLLOW_UP).run()
    rs.jump(state, "C001")
    at.run()
    assert state.current_id == "C001"
    at.radio(key="fu_choice:C001").set_value(D.RESOLVED).run()
    at.text_area(key="comment:C001").input("TBD").run()
    at.button(key="save:C001").click().run()
    assert "C001" not in state.decisions and "Placeholder" in texts(at)
    at.text_area(key="comment:C001").input("Conclusion added in row 41 of Lead.").run()
    at.button(key="save:C001").click().run()
    assert state.decisions["C001"].value == D.RESOLVED
    at.button(key="dup:C001:C016").click().run()
    assert state.current_id == "C016"
    ids = rs.visible_ids(state)
    at.button(key="nav_prev").click().run()
    assert state.current_id == ids[ids.index("C016") - 1]


def test_filters_keep_current_valid(at):
    state = at.session_state["rs"]
    at.multiselect(key="f_rules").set_value(["QLT-MTH-02"]).run()
    assert state.current_id == "C010" and at.button(key="apply:C010")


def test_stale_dialog_and_apply_anyway(syn_report):
    from conftest import build_workbook

    data = build_workbook(mutate=lambda wb: wb["Kunde's Daten"].__setitem__("C75", 999))
    state = make_state(syn_report, data)
    rs.jump(state, "C010")
    at = run_app(state)
    assert "has changed since this report was created" in texts(at)
    at.button(key="apply:C010").click().run()
    assert not state.applied
    at.button(key="stale_apply:C010").click().run()
    assert len(state.applied) == 1 and state.applied[0].stale_override


def test_completion_and_downloads(at):
    state = at.session_state["rs"]
    at.button(key="apply:C002").click().run()
    at.button(key="to_complete").click().run()
    assert state.page == "complete" and not at.exception
    at.button(key="generate").click().run()
    assert not state.output_dirty and "Synthetic_Leadsheet_reviewed.xlsx" in state.outputs
    assert "still open" in texts(at)


def test_hidden_location_reveal_toggle(at):
    state = at.session_state["rs"]
    rs.jump(state, "C015")
    at.run()
    key = "reveal:C015:sheet:Hidden Calc"
    at.checkbox(key=key).check().run()
    assert [r.ref for r in state.visibility_requests] == ["Hidden Calc"]
    at.checkbox(key=key).uncheck().run()
    assert state.visibility_requests == []


def test_review_page_has_workbook_and_panel(at):
    assert not at.exception
    assert any(type(e).__name__ == "UnknownElement" for e in at.main)  # the workbook component
    assert at.button(key="apply:C002") and at.button(key="to_complete")


def test_also_here_links(syn_report, syn_bytes):
    state = make_state(syn_report, syn_bytes)
    rs.jump(state, "C001")
    at = run_app(state)
    at.button(key="also:C001:C016").click().run()
    assert state.current_id == "C016"


def test_cell_chip_shows_the_finding_sheet(syn_report, syn_bytes):
    state = make_state(syn_report, syn_bytes)
    rs.jump(state, "C010")
    state.active_sheet = "Lead"  # the user browsed another sheet
    at = run_app(state)
    at.button(key="chip:C010").click().run()
    assert state.active_sheet == "Kunde's Daten"


def test_back_to_review_from_completion(at):
    state = at.session_state["rs"]
    at.button(key="to_complete").click().run()
    at.button(key="to_review").click().run()
    assert state.page == "review"


def test_review_mode_default_unchanged(syn_report, syn_bytes):
    state = make_state(syn_report, syn_bytes, start=False)
    at = _validation_at(state)
    at.button(key="start_review").click().run()
    assert state.page == "review" and state.mode == "review"


def test_discard_work_review_branch(syn_report, syn_bytes):
    state = make_state(syn_report, syn_bytes)
    assert rs.apply_fix(state, "C002", "apply:C002:1").status == "applied"
    assert state.applied and state.decisions
    assert state.working_bytes != state.original_bytes
    rs.discard_work(state)
    assert state.decisions == {} and state.applied == []
    assert state.working_bytes == state.original_bytes

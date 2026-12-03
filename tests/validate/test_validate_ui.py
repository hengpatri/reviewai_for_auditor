"""Validate mode UI tests (AppTest)."""

from conftest import APP, SYN_NAME  # noqa: F401
from streamlit.testing.v1 import AppTest
from ui_helpers import APP_FILE, _render_validation, _validation_at, make_state, run_app, texts  # noqa: F401

from review_app.core.models import DecisionValue as D  # noqa: F401
from review_app.validate import mode as _validate_mode  # noqa: F401  (registers the mode's hooks)
from review_app.validate import start
from review_app.validate import state as vstate
from review_app.validate.skill_validation import Label


def _render_validator_upload():
    from review_app.review.ui.state import get_state
    from review_app.review.ui.upload import render_validation
    from review_app.validate.ui.upload import SPEC

    render_validation(get_state(), SPEC)


def test_validate_mode_routes_to_label(syn_report, syn_bytes):
    state = make_state(syn_report, syn_bytes, start=False)
    at = _validation_at(state, _render_validator_upload)
    assert "Read only: nothing is changed" in texts(at)
    at.button(key="start_review").click().run()
    assert state.mode == "validate" and state.page == "v_label"
    assert vstate.of(state).started_at


def test_step_bar_navigates(syn_report, syn_bytes):
    state = make_state(syn_report, syn_bytes, start=False)
    start.start_validation(state)
    at = run_app(state)
    assert not at.exception
    assert "1 Label" in texts(at)
    at.button(key="step:v_check").click().run()
    assert not at.exception
    assert state.page == "v_check"


def test_mode_switch_with_work_needs_confirmation(syn_report, syn_bytes):
    from review_app.validate.skill_validation import Label

    state = make_state(syn_report, syn_bytes, start=False)
    start.start_validation(state)
    fid = state.order[0]
    vstate.of(state).labels[fid] = Label.REAL
    state.page = "upload"
    at = _validation_at(state)  # the review page's upload, opened from the navigation while validation has work
    at.button(key="start_review").click().run()
    assert at.warning and vstate.of(state).labels == {fid: Label.REAL} and state.mode == "validate"
    at.button(key="discard_review").click().run()
    at.button(key="start_review").click().run()
    assert vstate.of(state).labels == {} and state.mode == "review" and state.page == "review"


def _soft_reset_keeps_saved_session():
    import streamlit as st

    from review_app.review.ui.state import reset
    from review_app.validate.ui.upload import RESUME_KEY

    st.session_state[RESUME_KEY] = b"saved"
    reset(clear_uploads=False)
    st.session_state["kept"] = st.session_state.get(RESUME_KEY)


def test_saved_session_bytes_survive_a_soft_reset():
    at = AppTest.from_function(_soft_reset_keeps_saved_session, default_timeout=30).run()
    assert not at.exception and at.session_state["kept"] == b"saved"


def validator_app(syn_report, syn_bytes):
    state = make_state(syn_report, syn_bytes, start=False)
    start.start_validation(state)
    return state, run_app(state)


def test_label_finding_and_next(syn_report, syn_bytes):
    state, at = validator_app(syn_report, syn_bytes)
    assert not at.exception and state.page == "v_label"
    at.selectbox(key="v_select").set_value("C002").run()
    at.button(key="label:real:C002").click().run()
    assert vstate.of(state).labels["C002"] == "real"
    at.button(key="v_next_unlabelled").click().run()
    after = state.order[state.order.index("C002") + 1 :]
    expected = next(f for f in after if f not in vstate.of(state).labels)
    assert state.current_id == expected != "C002"
    assert at.get("progress")[0].proto.text == f"1 of {len(state.order)} labelled"


def test_next_unlabelled_follows_cell_order(position_report, syn_bytes):
    state, at = validator_app(position_report, syn_bytes)
    assert state.current_id == "C005"
    assert at.selectbox(key="v_select").value == "C005"
    at.button(key="label:real:C005").click().run()
    at.button(key="v_next_unlabelled").click().run()
    assert not at.exception and state.current_id == "C006"
    at.button(key="label:real:C006").click().run()
    at.button(key="v_next_unlabelled").click().run()
    assert not at.exception and state.current_id == "C003"


def test_label_comment_saved(syn_report, syn_bytes):
    state, at = validator_app(syn_report, syn_bytes)
    at.selectbox(key="v_select").set_value("C002").run()
    at.text_area(key="v_comment:C002").set_value("ok").run()
    assert vstate.of(state).comments["C002"] == "ok"


def test_validate_mode_has_no_fix_buttons(syn_report, syn_bytes):
    state, at = validator_app(syn_report, syn_bytes)
    keys = [b.key or "" for b in at.button]
    assert not any(k.startswith(("apply:", "decide:")) for k in keys)
    assert state.working_bytes == state.original_bytes
    # C015 points into a hidden sheet: review offers an "Unhide" checkbox, the validator must not
    at.selectbox(key="v_select").set_value("C015").run()
    assert not at.exception and state.current_id == "C015"
    assert not [c.key for c in at.checkbox if (c.key or "").startswith("reveal:")]
    assert "Cell details" in [e.label for e in at.expander]
    assert state.visibility_requests == []


def _misses_app(syn_report, syn_bytes):
    state, at = validator_app(syn_report, syn_bytes)
    state.page = "v_misses"
    return state, at.run()


def _add_miss_click(at, rule):
    at.selectbox(key="v_miss_rule").set_value(rule).run()
    at.button(key="v_add_miss").click().run()


def test_add_miss_from_selection(syn_report, syn_bytes):
    state, at = _misses_app(syn_report, syn_bytes)
    assert not at.exception
    assert at.button(key="v_add_miss").disabled
    assert "Select a cell or range in the workbook" in texts(at) and "10,000" in texts(at)
    vstate.of(state).selection = ("Lead", "B63")
    at.run()
    rule = state.rule_ids[0]
    at.text_input(key="v_miss_note").set_value("n")
    _add_miss_click(at, rule)
    ms = vstate.of(state).misses
    assert [(m.sheet, m.ref, m.rule_id, m.note) for m in ms] == [("Lead", "B63", rule, "n")]
    assert vstate.of(state).selection is None
    assert at.text_input(key="v_miss_note").value == ""
    assert "rm:M001" in [b.key for b in at.button]


def test_add_same_miss_twice_warns(syn_report, syn_bytes):
    state, at = _misses_app(syn_report, syn_bytes)
    rule = state.rule_ids[0]
    vstate.of(state).selection = ("Lead", "B63")
    at.run()
    _add_miss_click(at, rule)
    vstate.of(state).selection = ("Lead", "B63")
    at.run()
    _add_miss_click(at, rule)
    assert len(vstate.of(state).misses) == 1
    assert any("already listed" in w.value for w in at.warning)


def _seed_suggestions(state):
    from review_app.validate.skill_validation import Miss

    for i, ref in ((1, "A1"), (2, "A2")):
        vstate.of(state).suggested.append(
            Miss(id=f"M{i:03d}", sheet="Lead", ref=ref, rule_id=state.rule_ids[0], source="answer_key")
        )


def test_confirm_and_dismiss_suggestion(syn_report, syn_bytes):
    state, at = _misses_app(syn_report, syn_bytes)
    _seed_suggestions(state)
    at.run()
    assert "Suggested from the answer key (2)" in [e.label for e in at.expander]
    at.button(key="ok:M001").click().run()
    at.button(key="no:M002").click().run()
    assert [m.id for m in vstate.of(state).misses] == ["M001"]
    assert vstate.of(state).dismissed == {"M002"}
    assert "Suggested from the answer key (0)" in [e.label for e in at.expander]


def test_accept_duplicate_suggestion_warns(syn_report, syn_bytes):
    state, at = _misses_app(syn_report, syn_bytes)
    _seed_suggestions(state)
    vstate.of(state).misses.append(vstate.of(state).suggested[0].model_copy(update={"id": "M009", "source": "manual"}))
    at.run()
    at.button(key="ok:M001").click().run()
    assert any("already listed" in w.value for w in at.warning)
    assert len(vstate.of(state).misses) == 1


def test_remove_miss(syn_report, syn_bytes):
    state, at = _misses_app(syn_report, syn_bytes)
    vstate.of(state).selection = ("Lead", "B63")
    at.run()
    _add_miss_click(at, state.rule_ids[0])
    at.button(key="rm:M001").click().run()
    assert vstate.of(state).misses == []


def _check_app(syn_report, syn_bytes, setup=None):
    from review_app.validate import skill_validation as sv

    state = make_state(syn_report, syn_bytes, start=False)
    start.start_validation(state)
    if setup:
        setup(state, sv)
    state.page = "v_check"
    return state, run_app(state)


def test_check_warns_unlabelled_and_uncommented_false_alarm(syn_report, syn_bytes):
    state, at = _check_app(
        syn_report, syn_bytes, lambda s, sv: sv.set_label(vstate.of(s), "C002", sv.Label.FALSE_ALARM)
    )
    assert not at.exception
    t = texts(at)
    assert "not labelled" in t and "have no comment" in t


def test_check_open_link_returns_to_label(syn_report, syn_bytes):
    state, at = _check_app(syn_report, syn_bytes)
    at.button(key="open:C003").click().run()
    assert state.page == "v_label" and state.current_id == "C003"


def test_check_next_goes_to_results(syn_report, syn_bytes):
    state, at = _check_app(syn_report, syn_bytes)
    at.button(key="v_next").click().run()
    assert state.page == "v_results"


def _results_app(syn_report, syn_bytes, label=True):
    from review_app.validate import skill_validation as sv

    state = make_state(syn_report, syn_bytes, start=False)
    start.start_validation(state)
    if label:
        sv.set_label(vstate.of(state), "C002", sv.Label.REAL)
    state.page = "v_results"
    return state, run_app(state)


def test_results_page_shows_score_and_download(syn_report, syn_bytes):
    state, at = _results_app(syn_report, syn_bytes)
    assert not at.exception
    assert "F2" in [m.label for m in at.metric]
    assert at.get("download_button")
    at.text_input(key="v_validator").set_value("Ann").run()
    assert vstate.of(state).validator == "Ann"
    assert "Recall is measured against" in texts(at)


def test_results_with_nothing_labelled(syn_report, syn_bytes):
    _, at = _results_app(syn_report, syn_bytes, label=False)
    assert not at.exception
    assert any(m.value == "n/a" for m in at.metric)


def test_label_page_shows_the_proposed_change(syn_report, syn_bytes):
    state, at = validator_app(syn_report, syn_bytes)
    at.selectbox(key="v_select").set_value("C002").run()
    t = texts(at)
    assert "Proposed change" in t and "Report: before" in t and "Report: after" in t and "Action:" in t
    codes = [c.value for c in at.code]
    assert "font Carlito 11" in codes and "font Arial 10" in codes
    assert not [b.key for b in at.button if (b.key or "").startswith(("apply:", "reject:", "manual:", "keep:"))]


def test_validator_start_over_returns_to_upload(syn_report, syn_bytes):
    state, at = validator_app(syn_report, syn_bytes)
    assert "The validation lives only in this browser tab. Use Save progress to continue later." in texts(at)
    at.button(key="v_start_over").click().run()
    assert not at.exception
    fresh = at.session_state["rs"]
    assert fresh is not state and fresh.page == "upload" and fresh.mode == "review" and not fresh.findings


def test_results_page_shows_run_details_and_answer_key(syn_report, syn_bytes):
    from review_app.review.ui.state import esc
    from review_app.validate.skill_validation import AnswerKeyInfo

    state, at = _results_app(syn_report, syn_bytes)
    t, meta = texts(at), state.report_meta
    assert esc(state.original_name) in t and esc(meta.run_id) in t and esc(meta.skill_version) in t
    assert esc(meta.reviewed_at) in t and "Answer key:" not in t
    vstate.of(state).answer_key = AnswerKeyInfo(tags=5, matched=3)
    at.run()
    assert "Answer key: 5 tags found, 3 matched" in texts(at)


def test_misses_page_hides_suggestions_without_answer_key(syn_report, syn_bytes):
    from review_app.validate.skill_validation import AnswerKeyInfo

    state, at = _misses_app(syn_report, syn_bytes)
    assert vstate.of(state).answer_key is None
    assert not [e.label for e in at.expander if e.label.startswith("Suggested from the answer key")]
    vstate.of(state).answer_key = AnswerKeyInfo(tags=1, matched=1)
    at.run()
    assert "Suggested from the answer key (0)" in [e.label for e in at.expander]


def test_misses_list_escapes_user_text(syn_report, syn_bytes):
    state, at = _misses_app(syn_report, syn_bytes)
    vstate.of(state).selection = ("Lead", "B63")
    at.run()
    at.text_input(key="v_miss_note").set_value("*bold* [x](y)")
    _add_miss_click(at, "OTHER")
    line = next(m.value for m in at.markdown if m.value.startswith("`M001`"))
    assert "\\*bold\\*" in line and "\\[x\\]\\(y\\)" in line


def test_miss_rule_picker_uses_report_titles(syn_report, syn_bytes):
    state = make_state(syn_report, syn_bytes, start=False)
    start.start_validation(state)
    state.page = "v_misses"
    rule = next(r for r in syn_report["rules"] if r.get("title"))
    state.rule_titles[rule["rule_id"]] = "Title from the rules list"
    at = run_app(state)
    assert f"{rule['rule_id']} - Title from the rules list" in at.selectbox(key="v_miss_rule").options


def _buttons(at):
    return {b.key for b in at.button}


def _downloads(at):
    return {d.key for d in at.get("download_button")}


def test_back_and_next_on_every_step(syn_report, syn_bytes):
    state, at = validator_app(syn_report, syn_bytes)
    expected = {
        "v_label": (False, True),
        "v_misses": (True, True),
        "v_check": (True, True),
        "v_results": (True, False),
    }
    for page, (has_back, has_next) in expected.items():
        state.page = page
        at.run()
        assert not at.exception, page
        assert ("v_back" in _buttons(at)) is has_back, page  # step 1 never goes back to the upload page
        assert ("v_next" in _buttons(at)) is has_next, page
        assert {"v_save", "v_save_menu"} <= _downloads(at), page


def test_walk_to_results_and_back_keeps_the_work(syn_report, syn_bytes):
    state, at = validator_app(syn_report, syn_bytes)
    at.selectbox(key="v_select").set_value("C002").run()
    at.button(key="label:real:C002").click().run()
    at.text_area(key="v_comment:C002").set_value("checked with the ledger").run()
    at.button(key="v_next").click().run()
    assert state.page == "v_misses"
    vstate.of(state).selection = ("Lead", "B63")
    at.run()
    _add_miss_click(at, state.rule_ids[0])
    for page in ("v_check", "v_results"):
        at.button(key="v_next").click().run()
        assert state.page == page
    for page in ("v_check", "v_misses", "v_label"):
        at.button(key="v_back").click().run()
        assert not at.exception and state.page == page
    assert state.current_id == "C002"
    assert vstate.of(state).labels == {"C002": Label.REAL}
    assert at.text_area(key="v_comment:C002").value == "checked with the ledger"
    assert [m.ref for m in vstate.of(state).misses] == ["B63"]


def test_half_filled_miss_form_survives_leaving_the_page(syn_report, syn_bytes):
    state, at = _misses_app(syn_report, syn_bytes)
    rule = state.rule_ids[1]
    at.selectbox(key="v_miss_rule").set_value(rule).run()
    at.text_input(key="v_miss_note").set_value("still typing").run()
    at.button(key="v_back").click().run()
    assert state.page == "v_label"
    at.button(key="v_next").click().run()
    assert at.selectbox(key="v_miss_rule").value == rule
    assert at.text_input(key="v_miss_note").value == "still typing"


def _saved_session(syn_report, syn_bytes):
    from review_app.validate import session_file as vs
    from review_app.validate import skill_validation as sv

    state = make_state(syn_report, syn_bytes, start=False)
    start.start_validation(state)
    sv.set_label(vstate.of(state), "C003", Label.FALSE_ALARM)
    sv.set_comment(vstate.of(state), "C003", "fine")
    sv.add_miss(vstate.of(state), "Lead", "B63", state.rule_ids[0], "")
    state.page, state.current_id = "v_misses", "C003"
    return vs.dump(state)


def _resume_at(syn_report, syn_bytes, saved: bytes):
    state = make_state(syn_report, syn_bytes, start=False)
    at = AppTest.from_function(_render_validator_upload, default_timeout=30)
    at.session_state["rs"] = state
    at.session_state["up_resume"] = saved  # what render() stores from the optional session uploader
    return state, at.run()


def test_resume_a_saved_validation(syn_report, syn_bytes):
    state, at = _resume_at(syn_report, syn_bytes, _saved_session(syn_report, syn_bytes))
    assert at.button(key="start_review").label == "Resume validation"
    at.button(key="start_review").click().run()
    assert not at.exception
    assert state.mode == "validate" and state.page == "v_misses" and state.current_id == "C003"
    assert vstate.of(state).labels == {"C003": Label.FALSE_ALARM} and vstate.of(state).comments == {"C003": "fine"}
    assert [m.ref for m in vstate.of(state).misses] == ["B63"]
    assert at.session_state["flash"][1].startswith("Resumed the saved validation: 1 of")


def test_resume_with_a_session_of_another_workbook_is_refused(syn_report, syn_bytes):
    from conftest import build_workbook

    other = build_workbook(mutate=lambda wb: wb["Lead"].__setitem__("Z1", "changed"))
    state, at = _resume_at(syn_report, syn_bytes, _saved_session(syn_report, other))
    at.button(key="start_review").click().run()
    assert state.page == "upload" and not vstate.of(state).labels
    assert any("different workbook" in e.value for e in at.error)

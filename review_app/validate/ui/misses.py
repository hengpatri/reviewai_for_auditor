"""Validator page 2: record problems the skill missed, and confirm answer-key suggestions."""

from __future__ import annotations

import streamlit as st

from review_app.core import limits
from review_app.core.addresses import format_ref
from review_app.review.ui.state import esc, get_state
from review_app.validate import skill_validation as sv
from review_app.validate import state as vstate
from review_app.validate.skill_validation import OTHER
from review_app.validate.ui.common import nav_row, step_bar


def _rule_label(state, rule_id: str) -> str:
    if rule_id == OTHER:
        return "Other"
    title = state.rule_titles.get(rule_id, "")
    return f"{rule_id} - {title}" if title else rule_id


def _store_draft() -> None:
    v = vstate.of(get_state())
    v.draft_rule = st.session_state.get("v_miss_rule")
    v.draft_note = st.session_state.get("v_miss_note", "")


def _seed_draft(v, rules: list[str]) -> None:
    """Widget values are dropped when the page is not shown; put the saved draft back on return."""
    if "v_miss_rule" not in st.session_state and v.draft_rule in rules:
        st.session_state["v_miss_rule"] = v.draft_rule
    if "v_miss_note" not in st.session_state:
        st.session_state["v_miss_note"] = v.draft_note


def _warn(msg: str | None) -> None:
    st.session_state["v_miss_warning"] = msg


def _add() -> None:
    state = get_state()
    v = vstate.of(state)
    if v.selection is None:
        return
    sheet, ref = v.selection
    res = sv.add_miss(v, sheet, ref, st.session_state["v_miss_rule"], st.session_state.get("v_miss_note", ""))
    if isinstance(res, str):
        _warn(res)
        return
    _warn(None)
    v.selection = None
    v.draft_note = ""
    st.session_state["v_miss_note"] = ""


def _remove(miss_id: str) -> None:
    _warn(None)
    sv.remove_miss(vstate.of(get_state()), miss_id)


def _accept(miss_id: str) -> None:
    _warn(sv.accept_suggestion(vstate.of(get_state()), miss_id))


def _dismiss(miss_id: str) -> None:
    _warn(None)
    sv.dismiss_suggestion(vstate.of(get_state()), miss_id)


def render() -> None:
    state = get_state()
    v = vstate.of(state)
    step_bar("v_misses")
    st.subheader("Record missed problems")
    st.caption("Select the cell or range of a problem the skill did not report, then add it.")
    if v.selection:
        st.markdown(f"Selected: **{format_ref(*v.selection)}**")
    else:
        st.info(
            "Select a cell or range in the workbook "
            f"(up to {limits.MISS_RANGE_MAX_CELLS:,} cells; a larger selection is ignored)."
        )
    rules = [*state.rule_ids, OTHER]
    _seed_draft(v, rules)
    st.selectbox(
        "Rule",
        rules,
        format_func=lambda r: _rule_label(state, r),
        key="v_miss_rule",
        on_change=_store_draft,
    )
    st.text_input("Note (optional)", key="v_miss_note", on_change=_store_draft)
    st.button("Add missed problem", key="v_add_miss", disabled=v.selection is None, on_click=_add)
    warning = st.session_state.get("v_miss_warning")
    if warning:
        st.warning(warning)

    st.markdown(f"**Missed problems ({len(v.misses)})**")
    for m in v.misses:
        c1, c2 = st.columns([8, 2])
        with c1:
            note = f" - {esc(m.note)}" if m.note else ""
            st.markdown(f"`{m.id}` {esc(format_ref(m.sheet, m.ref))} - {esc(_rule_label(state, m.rule_id))}{note}")
        with c2:
            st.button("Remove", key=f"rm:{m.id}", on_click=_remove, args=(m.id,))

    if v.answer_key or v.suggested or v.dismissed:  # suggestions only come from an answer key
        with st.expander(f"Suggested from the answer key ({len(v.suggested)})"):
            for m in v.suggested:
                st.markdown(f"`{m.id}` {esc(format_ref(m.sheet, m.ref))} - {esc(_rule_label(state, m.rule_id))}")
                c1, c2 = st.columns(2)
                c1.button("Confirm", key=f"ok:{m.id}", on_click=_accept, args=(m.id,))
                c2.button("Dismiss", key=f"no:{m.id}", on_click=_dismiss, args=(m.id,))

    nav_row("v_misses")

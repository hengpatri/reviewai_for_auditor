"""Enter validator mode: read-only labelling of the findings. The workbook is never changed."""

from __future__ import annotations

from review_app.core.models import utc_now
from review_app.review import session as rs
from review_app.review.session import SessionState
from review_app.validate import state as vstate
from review_app.validate.skill_validation import load_answer_key


def start_validation(state: SessionState) -> None:
    if not state.can_start:
        return
    v = vstate.of(state)
    state.mode = "validate"
    state.page = "v_label"
    if v.started_at:
        rs.ensure_current(state)
    else:
        v.started_at = utc_now()
        first = next((fid for fid in state.order if rs.matches_filters(state, fid)), None)
        if first is not None:
            rs.jump(state, first)
        else:
            state.current_id = None
    rs.default_sheet(state)
    load_answer_key(
        v,
        state.working_bytes,
        state.profile.sheet_names,
        state.findings,
        state.order,
        set(state.rule_ids),
    )
    state.version += 1

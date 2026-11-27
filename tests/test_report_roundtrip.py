"""The Markdown report written by the validate mode must be read back unchanged by the analytics parser.

This test is the guard between the two folders (they may not import each other): change the report format and the parser
together (docs/reference/validation-report-format.md)."""

import json

from conftest import SYN_NAME

from review_app.analytics import parser
from review_app.core.metrics import metrics
from review_app.review import session as rs
from review_app.validate import skill_validation as sv
from review_app.validate import start
from review_app.validate import state as vstate
from review_app.validate.skill_validation import Label


def _validated_state(syn_report, syn_bytes):
    state = rs.start_session(SYN_NAME, syn_bytes, "r.review.json", json.dumps(syn_report).encode())
    start.start_validation(state)
    v = vstate.of(state)
    v.validator = "Ann"
    ids = state.order
    sv.set_label(v, ids[0], Label.REAL)
    sv.set_label(v, ids[1], Label.FALSE_ALARM)
    sv.set_label(v, ids[2], Label.DUPLICATE)
    sv.set_label(v, ids[3], Label.REAL)
    sv.set_comment(v, ids[1], "pipe | and\nnewline")
    sv.add_miss(v, "Lead", "B63", state.rule_ids[0], "missed | one")
    return state


def test_report_written_by_validate_is_read_back(syn_report, syn_bytes):
    state = _validated_state(syn_report, syn_bytes)
    parsed = parser.parse(sv.report_markdown(state))
    v = vstate.of(state)
    o = sv.outcomes(state.order, v)
    m = metrics(o)

    assert parsed.issues == []
    assert parsed.validator == "Ann"
    assert parsed.run_id == state.report_meta.run_id and parsed.skill_version == state.report_meta.skill_version
    assert (parsed.tp, parsed.fp, parsed.fn, parsed.duplicates, parsed.unlabelled) == tuple(o)
    assert (parsed.recall, parsed.precision, parsed.f2) == tuple(
        None if x is None else round(x, 2) for x in (m.recall, m.precision, m.f2)
    )
    assert [f.id for f in parsed.findings] == state.order
    labels = {f.id: f.label for f in parsed.findings}
    assert labels[state.order[0]] == "Real problem" and labels[state.order[1]] == "False alarm"
    assert labels[state.order[2]] == "Duplicate" and labels[state.order[5]] == "unlabelled"
    assert next(f for f in parsed.findings if f.id == state.order[1]).comment == "pipe | and newline"
    assert [(x.rule, x.tp, x.fp, x.fn) for x in parsed.per_rule] == [
        (r["rule_id"], r["tp"], r["fp"], r["fn"]) for r in sv.per_rule(state.findings, state.order, v)
    ]
    assert [(x.location, x.rule, x.note) for x in parsed.misses] == [("Lead!B63", state.rule_ids[0], "missed | one")]

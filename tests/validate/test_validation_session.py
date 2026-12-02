"""Save and resume a skill validation: the session file (pure logic)."""

import json

import pytest
from conftest import SYN_NAME, build_workbook

from review_app.core import limits
from review_app.review import session as rs
from review_app.validate import session_file as vs
from review_app.validate import skill_validation as sv
from review_app.validate import start
from review_app.validate import state as vstate
from review_app.validate.skill_validation import Label, Miss


def _start(report: dict, data: bytes) -> rs.SessionState:
    state = rs.start_session(SYN_NAME, data, "r.review.json", json.dumps(report).encode())
    start.start_validation(state)
    return state


@pytest.fixture
def worked(syn_report, syn_bytes):
    """A validation with every kind of work in it."""
    state = _start(syn_report, syn_bytes)
    v = vstate.of(state)
    sv.set_label(v, "C002", Label.REAL)
    sv.set_label(v, "C003", Label.FALSE_ALARM)
    sv.set_comment(v, "C003", "not a problem: | pipe and ü")
    sv.add_miss(v, "Lead", "B63", state.rule_ids[0], "note")
    sv.add_miss(v, "Lead", "B64", state.rule_ids[0], "")
    sv.remove_miss(v, "M002")
    v.suggested.append(Miss(id="M003", sheet="Lead", ref="A1", rule_id=state.rule_ids[0], source="answer_key"))
    v.dismissed.add("M004")
    v.last_miss_no = 4
    v.validator = "Ann"
    v.draft_rule, v.draft_note = state.rule_ids[1], "half typed"
    v.selection = ("Lead", "C10")
    state.page, state.current_id = "v_check", "C003"
    return state


def test_round_trip_restores_the_work(worked, syn_report, syn_bytes):
    data = vs.dump(worked)
    fresh = _start(syn_report, syn_bytes)
    restored = vs.parse(fresh, data)
    assert restored.errors == [] and restored.warnings == []
    vs.apply(fresh, restored)
    a, b = vstate.of(worked), vstate.of(fresh)
    assert b.labels == {"C002": Label.REAL, "C003": Label.FALSE_ALARM}
    assert b.comments == a.comments
    assert b.misses == a.misses and b.suggested == a.suggested and b.dismissed == {"M004"}
    assert b.validator == "Ann" and b.started_at == a.started_at and b.last_miss_no == a.last_miss_no
    assert (b.draft_rule, b.draft_note) == (a.draft_rule, "half typed")
    assert b.selection is None  # a cell selection is not saved
    assert fresh.page == "v_check" and fresh.current_id == "C003" and fresh.mode == "validate"
    assert sv.outcomes(fresh.order, b) == sv.outcomes(worked.order, a)


def test_resume_shows_the_saved_finding_sheet(worked, syn_report, syn_bytes):
    rs.jump(worked, "C015")
    fresh = _start(syn_report, syn_bytes)
    assert fresh.active_sheet == "Lead"
    vs.apply(fresh, vs.parse(fresh, vs.dump(worked)))
    assert fresh.current_id == "C015" and fresh.active_sheet == "Hidden Calc"


def test_removed_miss_id_is_not_reused_after_resume(worked, syn_report, syn_bytes):
    fresh = _start(syn_report, syn_bytes)
    vs.apply(fresh, vs.parse(fresh, vs.dump(worked)))
    new = sv.add_miss(vstate.of(fresh), "Lead", "B65", fresh.rule_ids[0], "")
    assert new.id == "M005"


def test_file_holds_no_workbook_content(worked):
    payload = json.loads(vs.dump(worked))
    assert payload["format"] == vs.FORMAT and payload["format_version"] == vs.FORMAT_VERSION
    assert payload["workbook_sha256"] == worked.original_sha256
    assert "selection" not in payload["validation"]
    text = json.dumps(payload)
    assert "The invoices was checked." not in text and "hidden row value" not in text


def test_other_workbook_is_refused(worked, syn_report):
    other = _start(syn_report, build_workbook(mutate=lambda wb: wb["Lead"].__setitem__("Z1", "changed")))
    restored = vs.parse(other, vs.dump(worked))
    assert restored.validation is None and any("different workbook" in e for e in restored.errors)


def test_other_report_is_refused(worked, syn_report, syn_bytes):
    report = dict(syn_report, run_id="another-run")
    other = _start(report, syn_bytes)
    restored = vs.parse(other, vs.dump(worked))
    assert any("different report" in e for e in restored.errors)


@pytest.mark.parametrize(
    ("data", "text"),
    [
        (b"not json", "not valid JSON"),
        (b"[1, 2]", "not a saved validation session"),
        (json.dumps({"format": "something-else"}).encode(), "not a saved validation session"),
        (b" " * (limits.MAX_SESSION_FILE_BYTES + 1), "too large"),
    ],
)
def test_bad_files_are_refused(worked, data, text):
    assert any(text in e for e in vs.parse(worked, data).errors)


def test_unknown_format_version_is_refused(worked):
    payload = json.loads(vs.dump(worked))
    payload["format_version"] = 99
    assert any("format version" in e for e in vs.parse(worked, json.dumps(payload).encode()).errors)


def test_damaged_validation_data_is_refused(worked):
    payload = json.loads(vs.dump(worked))
    payload["validation"]["labels"] = {"C002": "maybe"}
    assert any("damaged" in e for e in vs.parse(worked, json.dumps(payload).encode()).errors)


def test_unknown_finding_ids_are_dropped_with_a_warning(worked):
    payload = json.loads(vs.dump(worked))
    payload["validation"]["labels"]["C999"] = "real"
    payload["current_id"], payload["page"] = "C999", "upload"
    restored = vs.parse(worked, json.dumps(payload).encode())
    assert not restored.errors and "C999" in restored.warnings[0]
    assert "C999" not in restored.validation.labels
    assert restored.current_id is None and restored.page == "v_label"

import pytest
from reports import report

from review_app.analytics import parser


def test_header_score_and_outcomes():
    r = parser.parse(report(validator="Ann"))
    assert (r.workbook, r.run_id, r.skill_version, r.schema) == (
        "Case_A.xlsx",
        "2026-11-20T09-00-00Z__Case_A__aaaaaa",
        "0.9.0",
        "0.3",
    )
    assert (r.reviewed_at, r.validated_at, r.validator) == ("2026-11-20T10:00:00Z", "2026-11-20T12:00:00Z", "Ann")
    assert (r.f2, r.recall, r.precision, r.f1) == (0.76, 0.80, 0.67, 0.73)
    assert (r.tp, r.fp, r.fn, r.duplicates, r.unlabelled) == (2, 1, 1, 1, 0)
    assert (r.answer_key_found, r.answer_key_matched) == (5, 4)
    assert r.issues == []


def test_validator_n_a_means_unknown():
    assert parser.parse(report(validator="n/a")).validator == ""


def test_per_rule_rows_with_na_values():
    rows = parser.parse(report()).per_rule
    assert [x.rule for x in rows] == ["QLT-FMT-01", "WRK-TRL-01"]
    assert (rows[0].tp, rows[0].fp, rows[0].fn, rows[0].recall, rows[0].precision, rows[0].f2) == (
        0,
        1,
        0,
        None,
        0.0,
        None,
    )
    assert (rows[1].tp, rows[1].fn, rows[1].recall) == (2, 1, 0.67)


def test_findings_with_labels_and_comments():
    f = parser.parse(report()).findings
    assert [(x.id, x.rule, x.location, x.label, x.comment) for x in f][:3] == [
        ("C001", "WRK-TRL-01", "Lead!B2", "Real problem", "ok"),
        ("C002", "WRK-TRL-01", "Lead!B3", "Real problem", ""),
        ("C003", "QLT-FMT-01", "Lead!C5", "False alarm", "not a problem"),
    ]


def test_escaped_pipe_in_a_comment_is_unescaped():
    findings = [("C001", "R-1", "Lead!A1", "Real problem", r"use a \| b")]
    assert parser.parse(report(findings=findings)).findings[0].comment == "use a | b"


def test_unescaped_pipe_in_a_comment_is_kept_in_the_comment():
    findings = [("C001", "R-1", "Lead!A1", "False alarm", "a | b | c")]
    r = parser.parse(report(findings=findings))
    assert r.findings[0].comment == "a | b | c" and r.findings[0].label == "False alarm"


def test_unknown_label_is_kept_and_reported():
    findings = [("C001", "R-1", "Lead!A1", "Note", "x")]
    r = parser.parse(report(findings=findings))
    assert r.findings[0].label == "Note"
    assert any("unknown label" in i for i in r.issues)


def test_missed_problems_table():
    misses = (
        "| ID | Location | Rule | Note | Source |\n|---|---|---|---|---|\n"
        "| M001 | Lead!B63 | WRK-TRL-01 | typo | answer key |"
    )
    m = parser.parse(report(misses=misses)).misses
    assert [(x.id, x.location, x.rule, x.note, x.source) for x in m] == [
        ("M001", "Lead!B63", "WRK-TRL-01", "typo", "answer key")
    ]


def test_counts_that_disagree_with_the_findings_are_reported():
    r = parser.parse(report(outcomes=(9, 1, 1, 1, 0)))
    assert any("Real problem" in i and "TP 9" in i for i in r.issues)


def test_no_answer_key_note():
    r = parser.parse(report(answer_key="- Recall is measured against the problems the validator found."))
    assert r.answer_key_found is None


def test_not_a_validation_report_is_refused():
    with pytest.raises(parser.ParseError):
        parser.parse("# Something else\n\ntext\n")
    with pytest.raises(parser.ParseError):
        parser.parse("")


def test_missing_sections_are_reported_not_fatal():
    r = parser.parse("# Skill validation: X.xlsx\n\n- Run ID: r1\n- Skill version: 0.1.0\n")
    assert r.run_id == "r1" and r.findings == [] and any("Findings" in i for i in r.issues)

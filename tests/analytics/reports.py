"""Synthetic validation reports for the analytics tests (fictive data; the real sample reports are not committed)."""

HEADER = """# Skill validation: Case_A.xlsx

- Workbook: Case_A.xlsx
- Run ID: {run_id}
- Skill version: {skill}
- Schema: 0.3
- Reviewed at: 2026-11-20T10:00:00Z
- Validated at: 2026-11-20T12:00:00Z
- Validator: {validator}
"""


def report(
    run_id="2026-11-20T09-00-00Z__Case_A__aaaaaa",
    skill="0.9.0",
    validator="n/a",
    findings=None,
    per_rule=None,
    outcomes=(2, 1, 1, 1, 0),
    score=("0.80", "0.67", "0.76", "0.73"),
    misses="None recorded.",
    answer_key="- Answer key: 5 tags found, 4 matched",
):
    """A report in the format of validate.skill_validation.report_markdown."""
    tp, fp, fn, dup, unl = outcomes
    findings = (
        findings
        if findings is not None
        else [
            ("C001", "WRK-TRL-01", "Lead!B2", "Real problem", "ok"),
            ("C002", "WRK-TRL-01", "Lead!B3", "Real problem", ""),
            ("C003", "QLT-FMT-01", "Lead!C5", "False alarm", "not a problem"),
            ("C004", "QLT-FMT-01", "Lead!C5", "Duplicate", ""),
        ]
    )
    per_rule = (
        per_rule
        if per_rule is not None
        else [
            ("QLT-FMT-01", 0, 1, 0, "n/a", "0.00", "n/a"),
            ("WRK-TRL-01", 2, 0, 1, "0.67", "1.00", "0.71"),
        ]
    )
    f2, rec, prec, f1 = score[2], score[0], score[1], score[3]
    lines = [
        HEADER.format(run_id=run_id, skill=skill, validator=validator),
        "## Score",
        "",
        f"- F2: {f2}",
        f"- Recall: {rec}",
        f"- Precision: {prec}",
        f"- F1 (for reference): {f1}",
        "",
        "## Outcomes",
        "",
        "| | Problem present | No problem |",
        "|---|---|---|",
        f"| Skill reported | TP {tp} | FP {fp} |",
        f"| Skill did not report | FN {fn} | TN: not counted (not needed for F2) |",
        "",
        f"Duplicates: {dup}. Unlabelled: {unl}.",
        "",
        "## Per rule",
        "",
        "| Rule | TP | FP | FN | Recall | Precision | F2 |",
        "|---|---|---|---|---|---|---|",
    ]
    lines += [f"| {' | '.join(str(c) for c in row)} |" for row in per_rule]
    lines += ["", "## Findings", "", "| ID | Rule | Location | Label | Comment |", "|---|---|---|---|---|"]
    lines += [f"| {' | '.join(str(c) for c in row)} |" for row in findings]
    lines += [
        "",
        "## Missed problems",
        "",
        misses,
        "",
        "## Notes",
        "",
        "- Method: docs/reference/validation-methodology.md",
        answer_key,
    ]
    return "\n".join(lines) + "\n"

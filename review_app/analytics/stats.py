"""The numbers behind the analytics screens, as pandas frames. No Streamlit here.

Scores are recomputed from the counts with the same functions the validate mode uses (core.metrics), so a run is judged
by one formula however the file was written."""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

from review_app.analytics.aliases import current
from review_app.analytics.runs import Run, version_key
from review_app.core.metrics import Metrics, Outcomes, metrics

RUN_COLUMNS = [
    "Run", "Skill", "Workbook", "Validator", "Validated", "F2", "Recall", "Precision",
    "TP", "FP", "FN", "Duplicates", "Unlabelled", "Answer key",
]  # fmt: skip
RULE_COLUMNS = ["Run", "Skill", "Rule", "TP", "FP", "FN", "Recall", "Precision", "F2"]
RANKING_COLUMNS = ["Rule", "Runs", "TP", "FP", "FN", "Recall", "Precision", "F2"]
ALL_RULES = "All rules"
COMMENT_COLUMNS = ["Run", "Skill", "Rule", "Location", "Label", "Comment", "ID"]
COMPARE_COLUMNS = ["Rule", "Location", "Change", "A label", "B label", "A comment", "B comment"]


def _sorted(runs: Iterable[Run]) -> list[Run]:
    return sorted(runs, key=lambda r: (version_key(r.report.skill_version), r.report.validated_at, r.label))


def runs_table(runs: Iterable[Run]) -> pd.DataFrame:
    rows = []
    for run in _sorted(runs):
        r = run.report
        known = None not in (r.tp, r.fp, r.fn)
        m = metrics(Outcomes(r.tp, r.fp, r.fn, r.duplicates or 0, r.unlabelled or 0)) if known else None
        rows.append(
            {
                "Run": run.label,
                "Skill": r.skill_version,
                "Workbook": run.workbook_key,
                "Validator": r.validator,
                "Validated": r.validated_at,
                "F2": m.f2 if m else r.f2,
                "Recall": m.recall if m else r.recall,
                "Precision": m.precision if m else r.precision,
                "TP": r.tp,
                "FP": r.fp,
                "FN": r.fn,
                "Duplicates": r.duplicates,
                "Unlabelled": r.unlabelled,
                "Answer key": f"{r.answer_key_matched}/{r.answer_key_found}" if r.answer_key_found is not None else "",
            }
        )
    return pd.DataFrame(rows, columns=RUN_COLUMNS)


def rule_matrix(runs: Iterable[Run], use_current_ids: bool) -> pd.DataFrame:
    """One row per run and rule: counts from the Per rule table, scores recomputed. Merged rules are summed."""
    rows = []
    for run in _sorted(runs):
        counts: dict[str, list[int]] = {}
        for row in run.report.per_rule:
            c = counts.setdefault(current(row.rule, use_current_ids), [0, 0, 0])
            c[0] += row.tp
            c[1] += row.fp
            c[2] += row.fn
        for rule, (tp, fp, fn) in sorted(counts.items()):
            m = metrics(Outcomes(tp, fp, fn, 0, 0))
            rows.append(
                {"Run": run.label, "Skill": run.report.skill_version, "Rule": rule, "TP": tp, "FP": fp, "FN": fn,
                 "Recall": m.recall, "Precision": m.precision, "F2": m.f2}
            )  # fmt: skip
    return pd.DataFrame(rows, columns=RULE_COLUMNS)


def rule_history(runs: Iterable[Run], rule: str, use_current_ids: bool) -> pd.DataFrame:
    """One rule across the runs, oldest skill version first. Runs without a row for the rule are left out."""
    m = rule_matrix(runs, use_current_ids)
    return m[m["Rule"] == rule].reset_index(drop=True)


def rankings(runs: Iterable[Run], use_current_ids: bool) -> pd.DataFrame:
    """Totals per rule over all runs, with scores from the summed counts; sort by FP for the noisiest rules, by FN for
    the ones that miss most."""
    m = rule_matrix(runs, use_current_ids)
    if m.empty:
        return pd.DataFrame(columns=RANKING_COLUMNS)
    g = m.groupby("Rule").agg(TP=("TP", "sum"), FP=("FP", "sum"), FN=("FN", "sum"), Runs=("Run", "nunique"))
    scores = [metrics(Outcomes(int(r.TP), int(r.FP), int(r.FN), 0, 0)) for r in g.itertuples()]
    g["Recall"] = pd.Series([s.recall for s in scores], index=g.index, dtype="float64")
    g["Precision"] = pd.Series([s.precision for s in scores], index=g.index, dtype="float64")
    g["F2"] = pd.Series([s.f2 for s in scores], index=g.index, dtype="float64")
    return g.reset_index()[RANKING_COLUMNS]


def overall(runs: Iterable[Run], use_current_ids: bool) -> tuple[Outcomes, Metrics]:
    """TP / FP / FN summed over every rule and run, with the scores of the sums."""
    m = rule_matrix(runs, use_current_ids)
    o = Outcomes(int(m["TP"].sum()), int(m["FP"].sum()), int(m["FN"].sum()), 0, 0)
    return o, metrics(o)


def totals_table(runs: Iterable[Run], use_current_ids: bool) -> pd.DataFrame:
    """The rankings plus a last row for all rules together."""
    runs = list(runs)
    if not runs:
        return pd.DataFrame(columns=RANKING_COLUMNS)
    o, m = overall(runs, use_current_ids)
    total = pd.DataFrame(
        [{"Rule": ALL_RULES, "Runs": len(runs), "TP": o.tp, "FP": o.fp, "FN": o.fn,
          "Recall": m.recall, "Precision": m.precision, "F2": m.f2}],
        columns=RANKING_COLUMNS,
    )  # fmt: skip
    per_rule = rankings(runs, use_current_ids)
    table = total if per_rule.empty else pd.concat([per_rule, total], ignore_index=True)
    return table.astype({"Recall": "float64", "Precision": "float64", "F2": "float64"})


def _findings(run: Run, use_current_ids: bool) -> dict[tuple[str, str], list]:
    out: dict[tuple[str, str], list] = {}
    for f in run.report.findings:
        out.setdefault((current(f.rule, use_current_ids), f.location), []).append(f)
    return out


def _joined(findings: list, attr: str) -> str:
    return ", ".join(sorted({getattr(f, attr) for f in findings if getattr(f, attr)}))


def compare(a: Run, b: Run, use_current_ids: bool) -> pd.DataFrame:
    """Findings of run B against run A, keyed by (rule, location)."""
    fa, fb = _findings(a, use_current_ids), _findings(b, use_current_ids)
    rows = []
    for key in sorted(set(fa) | set(fb)):
        in_a, in_b = fa.get(key, []), fb.get(key, [])
        la, lb = _joined(in_a, "label"), _joined(in_b, "label")
        if in_a and in_b:
            change = "same" if la == lb else "label changed"
        else:
            change = "appeared" if in_b else "disappeared"
        rows.append(
            {"Rule": key[0], "Location": key[1], "Change": change, "A label": la, "B label": lb,
             "A comment": " / ".join(c for c in (f.comment for f in in_a) if c),
             "B comment": " / ".join(c for c in (f.comment for f in in_b) if c)}
        )  # fmt: skip
    return pd.DataFrame(rows, columns=COMPARE_COLUMNS)


def comments_frame(runs: Iterable[Run], use_current_ids: bool) -> pd.DataFrame:
    rows = []
    for run in _sorted(runs):
        for f in run.report.findings:
            if f.comment:
                rows.append(
                    {"Run": run.label, "Skill": run.report.skill_version, "Rule": current(f.rule, use_current_ids),
                     "Location": f.location, "Label": f.label, "Comment": f.comment, "ID": f.id}
                )  # fmt: skip
    return pd.DataFrame(rows, columns=COMMENT_COLUMNS)


def to_csv(df: pd.DataFrame) -> bytes:
    """CSV for download. Text that a spreadsheet would run as a formula gets a leading apostrophe; UTF-8 with a BOM so
    Excel reads accents correctly."""
    safe = df.copy()
    for col in safe.columns:
        if pd.api.types.is_object_dtype(safe[col]) or pd.api.types.is_string_dtype(safe[col]):
            safe[col] = safe[col].map(lambda v: "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@") else v)
    return safe.to_csv(index=False).encode("utf-8-sig")

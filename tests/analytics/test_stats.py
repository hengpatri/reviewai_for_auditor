import io

import pandas as pd
import pytest
from reports import report

from review_app.analytics import runs as runs_mod
from review_app.analytics import stats


def make(*specs):
    files = [(f"{label}_skill_validation-{label}.md", text.encode()) for label, text in specs]
    result = runs_mod.build_runs(files)
    assert [i for i in result.issues if "Outcomes say" not in i] == []
    return result.runs


@pytest.fixture
def two_runs():
    old = report(
        run_id="r-old__aaaaaa",
        skill="0.9.0",
        findings=[
            ("C001", "QLT-CMP-03", "Lead!B2", "Real problem", "found it"),
            ("C002", "WRK-TRL-01", "Lead!B3", "False alarm", "noise"),
            ("C003", "WRK-TRL-01", "Lead!B9", "Real problem", ""),
        ],
        per_rule=[("QLT-CMP-03", 1, 0, 0, "1.00", "1.00", "1.00"), ("WRK-TRL-01", 1, 1, 2, "0.33", "0.50", "0.36")],
        outcomes=(2, 1, 2, 0, 0),
        score=("0.50", "0.67", "0.52", "0.57"),
    )
    new = report(
        run_id="r-new__aaaaaa",
        skill="0.10.0",
        findings=[
            ("C001", "WRK-PRC-02", "Lead!B2", "Real problem", ""),
            ("C002", "WRK-TRL-01", "Lead!B3", "Real problem", "now fine"),
            ("C004", "QLT-FMT-01", "Lead!C5", "False alarm", "format noise"),
        ],
        per_rule=[
            ("QLT-FMT-01", 0, 1, 0, "n/a", "0.00", "n/a"),
            ("WRK-PRC-02", 1, 0, 0, "1.00", "1.00", "1.00"),
            ("WRK-TRL-01", 1, 0, 1, "0.50", "1.00", "0.56"),
        ],
        outcomes=(2, 1, 1, 0, 0),
        score=("0.67", "0.67", "0.67", "0.67"),
    )
    return make(("Old", old), ("New", new))


def test_runs_table_recomputes_scores_from_counts(two_runs):
    df = stats.runs_table(two_runs)
    assert list(df["Run"]) == ["Old", "New"] and list(df["Skill"]) == ["0.9.0", "0.10.0"]
    old = df.iloc[0]
    assert (old["TP"], old["FP"], old["FN"]) == (2, 1, 2)
    assert round(old["Recall"], 2) == 0.5 and round(old["Precision"], 2) == 0.67
    assert round(old["F2"], 2) == 0.53 and old["Workbook"] == "aaaaaa"


def test_rule_matrix_keeps_original_ids_by_default(two_runs):
    m = stats.rule_matrix(two_runs, use_current_ids=False)
    assert set(m["Rule"]) == {"QLT-CMP-03", "WRK-TRL-01", "QLT-FMT-01", "WRK-PRC-02"}


def test_rule_matrix_merges_renamed_rules_when_asked(two_runs):
    m = stats.rule_matrix(two_runs, use_current_ids=True)
    assert "QLT-CMP-03" not in set(m["Rule"])
    rows = m[m["Rule"] == "WRK-PRC-02"].sort_values("Skill")
    assert list(rows["Run"]) == ["New", "Old"] or list(rows["Run"]) == ["Old", "New"]
    assert list(rows["TP"]) == [1, 1]


def test_rule_history_is_ordered_by_skill_version(two_runs):
    h = stats.rule_history(two_runs, "WRK-TRL-01", use_current_ids=False)
    assert list(h["Skill"]) == ["0.9.0", "0.10.0"]
    assert list(h["FP"]) == [1, 0] and list(h["FN"]) == [2, 1]


def test_rankings_sum_over_runs(two_runs):
    r = stats.rankings(two_runs, use_current_ids=False).set_index("Rule")
    assert r.loc["WRK-TRL-01", "FP"] == 1 and r.loc["WRK-TRL-01", "FN"] == 3 and r.loc["WRK-TRL-01", "Runs"] == 2
    assert r.loc["QLT-FMT-01", "FP"] == 1


def test_compare_by_rule_and_location(two_runs):
    c = stats.compare(two_runs[0], two_runs[1], use_current_ids=True).set_index(["Rule", "Location"])
    assert c.loc[("WRK-PRC-02", "Lead!B2"), "Change"] == "same"  # renamed rule, same label
    assert c.loc[("WRK-TRL-01", "Lead!B3"), "Change"] == "label changed"
    assert (
        c.loc[("WRK-TRL-01", "Lead!B3"), "A comment"] == "noise"
        and c.loc[("WRK-TRL-01", "Lead!B3"), "B comment"] == "now fine"
    )
    assert c.loc[("WRK-TRL-01", "Lead!B9"), "Change"] == "disappeared"
    assert c.loc[("QLT-FMT-01", "Lead!C5"), "Change"] == "appeared"


def test_compare_without_aliases_sees_a_renamed_rule_as_new(two_runs):
    c = stats.compare(two_runs[0], two_runs[1], use_current_ids=False).set_index(["Rule", "Location"])
    assert c.loc[("QLT-CMP-03", "Lead!B2"), "Change"] == "disappeared"
    assert c.loc[("WRK-PRC-02", "Lead!B2"), "Change"] == "appeared"


def test_a_repeated_key_counts_as_a_set_of_labels():
    a = make(
        (
            "A",
            report(
                run_id="a__x",
                findings=[("C1", "R-1", "Lead!A1", "Real problem", ""), ("C2", "R-1", "Lead!A1", "Duplicate", "")],
                outcomes=(1, 0, 0, 1, 0),
            ),
        )
    )[0]
    b = make(
        (
            "B",
            report(
                run_id="b__x",
                findings=[("C1", "R-1", "Lead!A1", "Duplicate", ""), ("C2", "R-1", "Lead!A1", "Real problem", "")],
                outcomes=(1, 0, 0, 1, 0),
            ),
        )
    )[0]
    c = stats.compare(a, b, False)
    assert list(c["Change"]) == ["same"] and c.iloc[0]["A label"] == "Duplicate, Real problem"


def test_comments_frame_has_only_non_empty_comments(two_runs):
    df = stats.comments_frame(two_runs, use_current_ids=True)
    assert sorted(df["Comment"]) == ["format noise", "found it", "noise", "now fine"]
    assert set(df.columns) >= {"Run", "Skill", "Rule", "Location", "Label", "Comment"}
    assert "WRK-PRC-02" in set(df["Rule"])


def test_csv_neutralises_spreadsheet_formulas_and_keeps_unicode():
    df = pd.DataFrame({"Comment": ["=SUM(A1:A2)", "+1", "-1", "@x", "plain Ünï"], "N": [1, 2, 3, 4, 5]})
    text = stats.to_csv(df).decode("utf-8-sig")
    back = pd.read_csv(io.StringIO(text))
    assert list(back["Comment"]) == ["'=SUM(A1:A2)", "'+1", "'-1", "'@x", "plain Ünï"] and list(back["N"]) == [
        1,
        2,
        3,
        4,
        5,
    ]


def test_empty_input_gives_empty_frames():
    assert stats.runs_table([]).empty and stats.rule_matrix([], False).empty and stats.comments_frame([], False).empty


def test_rankings_have_scores_from_summed_counts(two_runs):
    r = stats.rankings(two_runs, use_current_ids=False).set_index("Rule")
    assert list(stats.rankings(two_runs, False).columns) == stats.RANKING_COLUMNS
    t = r.loc["WRK-TRL-01"]
    assert round(t["Recall"], 2) == 0.40 and round(t["Precision"], 2) == 0.67 and round(t["F2"], 2) == 0.43
    f = r.loc["QLT-FMT-01"]
    assert pd.isna(f["Recall"]) and f["Precision"] == 0 and pd.isna(f["F2"])


def test_overall_sums_all_rules_and_runs(two_runs):
    o, m = stats.overall(two_runs, use_current_ids=False)
    assert (o.tp, o.fp, o.fn) == (4, 2, 3)
    assert round(m.recall, 2) == 0.57 and round(m.precision, 2) == 0.67 and round(m.f2, 2) == 0.59


def test_overall_is_the_same_with_current_ids(two_runs):
    assert stats.overall(two_runs, True)[0] == stats.overall(two_runs, False)[0]


def test_totals_table_merges_renamed_rules_when_asked(two_runs):
    t = stats.totals_table(two_runs, use_current_ids=True).set_index("Rule")
    assert "QLT-CMP-03" not in t.index
    assert t.loc["WRK-PRC-02", "TP"] == 2 and t.loc["WRK-PRC-02", "Runs"] == 2


def test_totals_table_ends_with_all_rules_row(two_runs):
    t = stats.totals_table(two_runs, use_current_ids=False)
    last = t.iloc[-1]
    rules = t.iloc[:-1]
    assert last["Rule"] == stats.ALL_RULES and last["Runs"] == 2
    assert (last["TP"], last["FP"], last["FN"]) == (rules["TP"].sum(), rules["FP"].sum(), rules["FN"].sum())
    assert round(last["F2"], 2) == 0.59


def test_totals_of_no_runs_are_empty():
    assert list(stats.totals_table([], False).columns) == stats.RANKING_COLUMNS
    assert stats.totals_table([], False).empty
    o, m = stats.overall([], False)
    assert (o.tp, o.fp, o.fn) == (0, 0, 0) and m.recall is None and m.f2 is None


def test_totals_of_a_run_without_per_rule_rows():
    runs = make(("Empty", report(per_rule=[], findings=[], outcomes=(0, 0, 0, 0, 0))))
    t = stats.totals_table(runs, False)
    assert list(t["Rule"]) == [stats.ALL_RULES] and t.iloc[0]["TP"] == 0 and pd.isna(t.iloc[0]["F2"])


def test_totals_table_scores_stay_float_when_overall_scores_are_none():
    runs = make(
        (
            "OnlyFp",
            report(
                per_rule=[("WRK-TRL-01", 0, 2, 0, "n/a", "0.00", "n/a")],
                findings=[],
                outcomes=(0, 2, 0, 0, 0),
            ),
        )
    )
    t = stats.totals_table(runs, False)
    assert all(t[c].dtype == "float64" for c in ("Recall", "Precision", "F2"))

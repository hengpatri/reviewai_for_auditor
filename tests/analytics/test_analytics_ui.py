"""Analytics screens (AppTest). File uploads are not supported by AppTest, so the tabs are rendered from runs built in
the test, the same data the upload step produces."""

from streamlit.testing.v1 import AppTest


def _tabs():
    from reports import report

    from review_app.analytics import runs
    from review_app.analytics.ui import page

    old = report(
        run_id="r-old__aaaaaa",
        skill="0.9.0",
        findings=[
            ("C001", "QLT-CMP-03", "Lead!B2", "Real problem", "found it"),
            ("C002", "WRK-TRL-01", "Lead!B3", "False alarm", "noise = bad"),
        ],
        per_rule=[("QLT-CMP-03", 1, 0, 0, "1.00", "1.00", "1.00"), ("WRK-TRL-01", 0, 1, 1, "0.00", "0.00", "0.00")],
        outcomes=(1, 1, 1, 0, 0),
    )
    new = report(
        run_id="r-new__aaaaaa",
        skill="0.10.0",
        findings=[
            ("C001", "WRK-PRC-02", "Lead!B2", "Real problem", ""),
            ("C002", "WRK-TRL-01", "Lead!B3", "Real problem", "now fine"),
        ],
        per_rule=[("WRK-PRC-02", 1, 0, 0, "1.00", "1.00", "1.00"), ("WRK-TRL-01", 1, 0, 0, "1.00", "1.00", "1.00")],
        outcomes=(2, 0, 0, 0, 0),
    )
    built = runs.build_runs(
        [("a_skill_validation-Old.md", old.encode()), ("b_skill_validation-New.md", new.encode())]
    ).runs
    page.render_tabs(built, False)


def run():
    return AppTest.from_function(_tabs, default_timeout=30).run()


def test_tabs_render_without_errors():
    at = run()
    assert not at.exception
    assert [t.label for t in at.tabs] == ["Overview", "Totals", "Rule", "Compare", "Comments"]


def _frame_with(at, column):
    return next(d.value for d in at.dataframe if column in d.value.columns)


def test_totals_tab_shows_matrix_scores_and_all_rules_row():
    at = run()
    matrix = _frame_with(at, "Flagged")
    assert list(matrix["Actual"]) == ["Real problem", "No problem"]
    assert list(matrix["Flagged"]) == ["TP 3", "FP 1"] and list(matrix["Not flagged"]) == ["FN 1", "TN: not counted"]
    values = {m.label: m.value for m in at.metric}
    assert values["Recall"] == "0.75" and values["Precision"] == "0.75" and values["F2"] == "0.75"
    table = _frame_with(at, "Runs")
    assert table.iloc[-1]["Rule"] == "All rules" and table.iloc[-1]["TP"] == 3 and table.iloc[-1]["FN"] == 1


def test_overview_table_lists_the_runs_in_version_order():
    at = run()
    df = at.dataframe[0].value
    assert list(df["Run"]) == ["Old", "New"] and list(df["Skill"]) == ["0.9.0", "0.10.0"]


def test_rule_tab_shows_one_rule_across_versions():
    at = run()
    at.selectbox(key="an_rule").set_value("WRK-TRL-01").run()
    assert not at.exception
    history = next(d.value for d in at.dataframe if "Skill" in d.value.columns and "Workbook" not in d.value.columns)
    assert list(history["Skill"]) == ["0.9.0", "0.10.0"] and list(history["FP"]) == [1, 0]


def test_compare_tab_counts_changes():
    at = run()
    values = {m.label: m.value for m in at.metric}
    assert {"Appeared", "Disappeared", "Label changed", "Same"} <= set(values)
    # Rule IDs are not merged here, so the renamed rule shows as disappeared + appeared; C002 changed its label.
    assert values["Appeared"] == "1" and values["Disappeared"] == "1" and values["Label changed"] == "1"


def test_comments_tab_filters_by_text():
    at = run()
    at.text_input(key="an_c_text").set_value("now").run()
    shown = at.dataframe[-1].value
    assert list(shown["Comment"]) == ["now fine"]


def _one_run():
    from reports import report

    from review_app.analytics import runs
    from review_app.analytics.ui import page

    page.render_tabs(runs.build_runs([("only.md", report().encode())]).runs, False)


def test_compare_needs_two_runs():
    at = AppTest.from_function(_one_run, default_timeout=30).run()
    assert not at.exception
    assert any("at least two runs" in i.value for i in at.info)


def _empty_page():
    from review_app.analytics.ui import page

    page.render()


def test_page_without_files_asks_for_them():
    at = AppTest.from_function(_empty_page, default_timeout=30).run()
    assert not at.exception
    assert at.title[0].value == "Analyse validations"
    assert any("Load one or more" in i.value for i in at.info)


def _empty_run():
    from reports import report

    from review_app.analytics import runs
    from review_app.analytics.ui import page

    empty = report(per_rule=[], findings=[], outcomes=(0, 0, 0, 0, 0))
    page.render_tabs(runs.build_runs([("empty.md", empty.encode())]).runs, False)


def test_totals_tab_says_when_there_are_no_per_rule_rows():
    at = AppTest.from_function(_empty_run, default_timeout=30).run()
    assert not at.exception
    assert any("no Per rule rows" in i.value for i in at.info)

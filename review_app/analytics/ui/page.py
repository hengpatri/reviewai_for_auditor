"""The analytics mode: load validation reports, filter, and read them in five views."""

from __future__ import annotations

import streamlit as st

from review_app.analytics.runs import Run
from review_app.analytics.ui import comments, compare, overview, rule, totals, upload


def filter_runs(runs: list[Run]) -> list[Run]:
    c1, c2 = st.columns(2)
    workbooks = sorted({r.workbook_key for r in runs})
    skills = overview.version_order(r.report.skill_version for r in runs)
    chosen_wb = c1.multiselect("Workbook", workbooks, default=workbooks, key="an_f_workbook")
    chosen_skill = c2.multiselect("Skill version", skills, default=skills, key="an_f_skill")
    return [r for r in runs if r.workbook_key in chosen_wb and r.report.skill_version in chosen_skill]


def render_tabs(runs: list[Run], use_current_ids: bool) -> None:
    tab_overview, tab_totals, tab_rule, tab_compare, tab_comments = st.tabs(
        ["Overview", "Totals", "Rule", "Compare", "Comments"]
    )
    with tab_overview:
        overview.render(runs)
    with tab_totals:
        totals.render(runs, use_current_ids)
    with tab_rule:
        rule.render(runs, use_current_ids)
    with tab_compare:
        compare.render(runs, use_current_ids)
    with tab_comments:
        comments.render(runs, use_current_ids)


def render() -> None:
    st.title("Analyse validations")
    st.write(
        "Load the Markdown reports written by *Validate the skill* to see how the skill does by version, "
        "totals over all reports, for each rule, "
        "between two runs, and what the validators wrote. Nothing is stored: load the files again next time."
    )
    runs = upload.render()
    if not runs:
        st.info("Load one or more validation reports (.md) to start.")
        return
    use_current_ids = st.toggle(
        "Show rules under their current ID",
        key="an_current_ids",
        help="Rules renamed or merged on 25 Nov (for example QLT-CMP-03 is now WRK-PRC-02) "
        "are counted under the new ID.",
    )
    runs = filter_runs(runs)
    if not runs:
        st.warning("The filters leave no runs.")
        return
    render_tabs(runs, use_current_ids)

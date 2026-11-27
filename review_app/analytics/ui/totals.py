"""Totals: TP / FP / FN and the scores over all selected runs, overall and for each rule."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from review_app.analytics import stats
from review_app.analytics.runs import Run
from review_app.analytics.ui.overview import SCORE_FORMAT
from review_app.core.metrics import fmt


def render(runs: list[Run], use_current_ids: bool) -> None:
    table = stats.totals_table(runs, use_current_ids)
    outcomes, scores = stats.overall(runs, use_current_ids)
    if len(table) <= 1 and outcomes.tp + outcomes.fp + outcomes.fn == 0:
        st.info("The selected runs have no Per rule rows.")
        return
    left, right = st.columns(2)
    matrix = pd.DataFrame(
        {
            "Actual": ["Real problem", "No problem"],
            "Flagged": [f"TP {outcomes.tp}", f"FP {outcomes.fp}"],
            "Not flagged": [f"FN {outcomes.fn}", "TN: not counted"],
        }
    )
    left.dataframe(matrix, hide_index=True)
    right.metric("Recall", fmt(scores.recall))
    right.metric("Precision", fmt(scores.precision))
    right.metric("F2", fmt(scores.f2))
    st.dataframe(table.style.format(SCORE_FORMAT, na_rep="n/a"), hide_index=True, width="stretch")
    st.download_button(
        "Download table (CSV)", stats.to_csv(table), "validation_totals.csv", "text/csv", key="an_dl_totals"
    )
    st.caption(
        "Counts are summed over the selected reports (filters above apply), then scored. Duplicates and unlabelled "
        "findings are not counted; the reports do not count TN. Reports of different workbooks are added together: "
        "filter by workbook to score one workbook. Counts come from each report's Per rule table; a rule's Runs is the "
        "number of reports with a row for it, the All rules row counts every selected report."
    )

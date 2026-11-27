"""Overview: one row per run and the scores by skill version."""

from __future__ import annotations

import streamlit as st

from review_app.analytics import stats
from review_app.analytics.runs import Run, version_key
from review_app.analytics.ui import charts

SCORE_FORMAT = {"F2": "{:.2f}", "Recall": "{:.2f}", "Precision": "{:.2f}"}


def version_order(skills) -> list[str]:
    return sorted({s for s in skills if s}, key=version_key)


def render(runs: list[Run]) -> None:
    table = stats.runs_table(runs)
    st.dataframe(
        table.style.format(SCORE_FORMAT, na_rep="n/a"),
        hide_index=True,
        width="stretch",
    )
    st.download_button("Download table (CSV)", stats.to_csv(table), "validation_runs.csv", "text/csv", key="an_dl_runs")
    metric = st.segmented_control("Score", ["F2", "Recall", "Precision"], default="F2", key="an_metric")
    charts.score_points(table, metric or "F2", version_order(table["Skill"]))
    st.caption(
        "One point per run. Scores are recomputed from the counts in each report. Runs of different workbooks are not "
        "directly comparable: filter by workbook above."
    )

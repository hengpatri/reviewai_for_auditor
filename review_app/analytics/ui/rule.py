"""One rule across the runs, and the rules that give the most false alarms or miss the most."""

from __future__ import annotations

import streamlit as st

from review_app.analytics import stats
from review_app.analytics.runs import Run
from review_app.analytics.ui import charts
from review_app.analytics.ui.overview import SCORE_FORMAT

TOP = 10


def render(runs: list[Run], use_current_ids: bool) -> None:
    matrix = stats.rule_matrix(runs, use_current_ids)
    if matrix.empty:
        st.info("The selected runs have no Per rule rows.")
        return
    rule = st.selectbox("Rule", sorted(matrix["Rule"].unique()), key="an_rule")
    history = stats.rule_history(runs, rule, use_current_ids)
    st.dataframe(
        history.drop(columns=["Rule"]).style.format(SCORE_FORMAT, na_rep="n/a"),
        hide_index=True,
        width="stretch",
    )
    charts.count_bars(history, list(history["Run"]))
    st.caption(
        "Runs without a row had no TP, FP or FN for this rule. Recall is n/a when the rule has no real problems."
    )

    totals = stats.rankings(runs, use_current_ids)
    left, right = st.columns(2)
    left.markdown("**Most false alarms (FP)**")
    left.dataframe(
        totals.sort_values(["FP", "Rule"], ascending=[False, True]).head(TOP).style.format(SCORE_FORMAT, na_rep="n/a"),
        hide_index=True,
        width="stretch",
    )
    right.markdown("**Most missed problems (FN)**")
    right.dataframe(
        totals.sort_values(["FN", "Rule"], ascending=[False, True]).head(TOP).style.format(SCORE_FORMAT, na_rep="n/a"),
        hide_index=True,
        width="stretch",
    )

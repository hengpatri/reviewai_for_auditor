"""Compare two runs: what appeared, disappeared or changed its label, keyed by rule and location."""

from __future__ import annotations

import streamlit as st

from review_app.analytics import stats
from review_app.analytics.runs import Run

CHANGES = ["appeared", "disappeared", "label changed", "same"]


def render(runs: list[Run], use_current_ids: bool) -> None:
    if len(runs) < 2:
        st.info("Load at least two runs to compare them.")
        return
    by_label = {r.label: r for r in runs}
    labels = list(by_label)
    c1, c2 = st.columns(2)
    a = by_label[c1.selectbox("Run A (before)", labels, index=0, key="an_cmp_a")]
    b = by_label[c2.selectbox("Run B (after)", labels, index=1, key="an_cmp_b")]
    if a.workbook_key != b.workbook_key:
        st.warning("These runs are for different workbooks, so most findings will show as appeared or disappeared.")
    df = stats.compare(a, b, use_current_ids)
    counts = df["Change"].value_counts()
    cols = st.columns(4)
    for col, change in zip(cols, CHANGES, strict=True):
        col.metric(change.capitalize(), int(counts.get(change, 0)))
    show = st.multiselect("Show", CHANGES, default=CHANGES[:3], key="an_cmp_show")
    shown = df[df["Change"].isin(show)]
    st.dataframe(shown, hide_index=True, width="stretch")
    st.download_button("Download (CSV)", stats.to_csv(shown), "validation_compare.csv", "text/csv", key="an_dl_cmp")

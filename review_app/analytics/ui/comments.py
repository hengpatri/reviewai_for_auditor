"""Every validator comment, with filters and a CSV download."""

from __future__ import annotations

import streamlit as st

from review_app.analytics import stats
from review_app.analytics.runs import Run


def render(runs: list[Run], use_current_ids: bool) -> None:
    df = stats.comments_frame(runs, use_current_ids)
    if df.empty:
        st.info("The selected runs have no comments.")
        return
    c1, c2, c3 = st.columns(3)
    rules = c1.multiselect("Rule", sorted(df["Rule"].unique()), key="an_c_rule")
    labels = c2.multiselect("Label", sorted(df["Label"].unique()), key="an_c_label")
    which = c3.multiselect("Run", list(dict.fromkeys(df["Run"])), key="an_c_run")
    text = st.text_input("Search in comments", key="an_c_text")
    if rules:
        df = df[df["Rule"].isin(rules)]
    if labels:
        df = df[df["Label"].isin(labels)]
    if which:
        df = df[df["Run"].isin(which)]
    if text.strip():
        df = df[df["Comment"].str.contains(text.strip(), case=False, regex=False)]
    st.caption(f"{len(df)} comments")
    st.dataframe(df, hide_index=True, width="stretch")
    st.download_button("Download (CSV)", stats.to_csv(df), "validation_comments.csv", "text/csv", key="an_dl_comments")

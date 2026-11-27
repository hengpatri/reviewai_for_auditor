"""Small Vega-Lite charts that keep the skill versions in version order (0.9.3 before 0.10.0)."""

from __future__ import annotations

import pandas as pd
import streamlit as st


def _spec(mark: dict, encoding: dict, rows: list[dict]) -> dict:
    return {"data": {"values": rows}, "mark": mark, "encoding": encoding, "height": 260}


def score_points(df: pd.DataFrame, metric: str, order: list[str]) -> None:
    """One point per run: skill version across, the chosen metric up, one colour per run."""
    data = df[["Run", "Skill", metric]].dropna()
    if data.empty:
        st.caption("Nothing to draw: this metric is not defined for the selected runs.")
        return
    rows = [{"Run": r.Run, "Skill": r.Skill, "Value": float(getattr(r, metric))} for r in data.itertuples()]
    encoding = {
        "x": {"field": "Skill", "type": "ordinal", "sort": order, "title": "Skill version"},
        "y": {"field": "Value", "type": "quantitative", "scale": {"domain": [0, 1]}, "title": metric},
        "color": {"field": "Run", "type": "nominal"},
        "tooltip": [{"field": "Run"}, {"field": "Skill"}, {"field": "Value", "format": ".2f"}],
    }
    st.vega_lite_chart(_spec({"type": "point", "filled": True, "size": 90}, encoding, rows), width="stretch")


def count_bars(df: pd.DataFrame, order: list[str]) -> None:
    """TP, FP and FN per run, side by side, runs in version order."""
    rows = [
        {"Run": r.Run, "Skill": r.Skill, "Count": int(getattr(r, kind)), "Kind": kind}
        for r in df.itertuples()
        for kind in ("TP", "FP", "FN")
    ]
    encoding = {
        "x": {"field": "Run", "type": "nominal", "sort": order, "title": None},
        "xOffset": {"field": "Kind"},
        "y": {"field": "Count", "type": "quantitative"},
        "color": {"field": "Kind", "type": "nominal", "sort": ["TP", "FP", "FN"]},
        "tooltip": [{"field": "Run"}, {"field": "Skill"}, {"field": "Kind"}, {"field": "Count"}],
    }
    st.vega_lite_chart(_spec({"type": "bar"}, encoding, rows), width="stretch")

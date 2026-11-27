"""Upload the validation reports, show what could not be read, and let the user rename or leave out runs."""

from __future__ import annotations

import hashlib

import pandas as pd
import streamlit as st

from review_app.analytics import runs as runs_mod
from review_app.analytics.runs import Run


def _show_issues(issues: list[str]) -> None:
    if not issues:
        return
    with st.expander(
        f"Notes on the files ({len(issues)})", expanded=any("is not" in i or "too large" in i for i in issues)
    ):
        for issue in issues:
            st.text(issue)  # file names and report text are untrusted: plain text, never Markdown


def _unique(labels: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    out = []
    for label in labels:
        label = label.strip() or "run"
        seen[label] = seen.get(label, 0) + 1
        out.append(label if seen[label] == 1 else f"{label} ({seen[label]})")
    return out


def edit_runs(built: list[Run]) -> list[Run]:
    """The runs the user keeps, with the labels the user typed. The editor keeps its edits per set of files."""
    if not built:
        return []
    digest = hashlib.sha256("|".join(r.run_id for r in built).encode()).hexdigest()[:12]
    table = pd.DataFrame(
        {
            "Use": [True] * len(built),
            "Label": [r.label for r in built],
            "File": [r.filename for r in built],
            "Skill": [r.report.skill_version for r in built],
            "Workbook": [r.workbook_key for r in built],
            "Validator": [r.report.validator for r in built],
        }
    )
    edited = st.data_editor(
        table,
        key=f"an_runs_{digest}",
        hide_index=True,
        disabled=["File", "Skill", "Workbook", "Validator"],
        column_config={
            "Use": st.column_config.CheckboxColumn(help="Leave a run out of every screen"),
            "Label": st.column_config.TextColumn(help="Model or runner; taken from the file name, edit as needed"),
        },
        width="stretch",
    )
    keep = [i for i in range(len(built)) if bool(edited["Use"].iloc[i])]
    labels = _unique([str(edited["Label"].iloc[i]) for i in keep])
    return [Run(built[i].filename, label, built[i].report) for i, label in zip(keep, labels, strict=True)]


def render() -> list[Run]:
    files = st.file_uploader(
        "Validation reports (.md)",
        type=["md"],
        accept_multiple_files=True,
        key="an_files",
        help="The Markdown files written by Validate the skill. Nothing is stored: they are read again each session.",
    )
    result = runs_mod.build_runs([(f.name, f.getvalue()) for f in files or []])
    _show_issues(result.issues)
    return edit_runs(result.runs)

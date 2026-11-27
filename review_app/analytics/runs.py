"""Turn uploaded files into runs: parse, label, drop duplicates, and say what went wrong. No Streamlit here."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from review_app.analytics import limits, parser

_MARKER = "_skill_validation"


@dataclass
class Run:
    filename: str
    label: str
    report: parser.ParsedReport

    @property
    def run_id(self) -> str:
        return self.report.run_id

    @property
    def workbook_key(self) -> str:
        return workbook_key(self.report.run_id)


@dataclass
class BuildResult:
    runs: list[Run] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)


def label_from_filename(name: str) -> str:
    """'Case_skill_validation-Qwen-omp.md' becomes 'Qwen-omp'; without that marker the whole name is the label."""
    stem = re.sub(r"\.md$", "", name, flags=re.IGNORECASE)
    if _MARKER in stem:
        tail = stem.split(_MARKER, 1)[1].lstrip("-_ ")
        if tail:
            return tail
    return stem


def workbook_key(run_id: str) -> str:
    """The workbook part at the end of a Run ID (…__58602e); the file name of the workbook can differ between runs."""
    return run_id.rsplit("__", 1)[-1] if "__" in run_id else run_id


def version_key(version: str) -> tuple[int, ...]:
    """Sort key for a skill version: 0.9.3 comes before 0.10.0. Anything unreadable sorts first."""
    parts = re.findall(r"\d+", version)
    return tuple(int(p) for p in parts) if re.fullmatch(r"\d+(\.\d+)*", version.strip()) else (-1,)


def build_runs(files: list[tuple[str, bytes]]) -> BuildResult:
    result = BuildResult()
    seen: dict[str, str] = {}
    labels: dict[str, int] = {}
    for index, (name, data) in enumerate(files):
        if index >= limits.MAX_FILES:
            result.issues.append(
                f"Only the first {limits.MAX_FILES} files are read; load at most {limits.MAX_FILES} at a time."
            )
            break
        if len(data) > limits.MAX_FILE_BYTES:
            result.issues.append(f"{name}: the file is too large ({len(data) // 1024} kB).")
            continue
        try:
            report = parser.parse(data.decode("utf-8"))
        except UnicodeDecodeError:
            result.issues.append(f"{name}: the file is not UTF-8 text.")
            continue
        except parser.ParseError as e:
            result.issues.append(f"{name}: {e}")
            continue
        if not report.run_id:
            result.issues.append(f"{name}: the report has no Run ID, so it cannot be told apart from others.")
            continue
        if report.run_id in seen:
            result.issues.append(f"{name}: the same Run ID as {seen[report.run_id]}; it is kept once.")
            continue
        seen[report.run_id] = name
        result.issues += [f"{name}: {i}" for i in report.issues]
        label = label_from_filename(name)
        labels[label] = labels.get(label, 0) + 1
        result.runs.append(Run(name, label if labels[label] == 1 else f"{label} ({labels[label]})", report))
    return result

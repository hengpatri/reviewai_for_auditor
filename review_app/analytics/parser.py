"""Read a validation report (the Markdown file the validate mode writes) back into data.

The format is documented in docs/reference/validation-report-format.md. The parser is tolerant: a file that is not a
validation report raises ParseError; anything else that looks wrong (a missing section, an unknown label, counts that
disagree with the Findings table) is kept in `issues` and the rest of the file is still read."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

TITLE = "# Skill validation"
SECTIONS = ("Score", "Outcomes", "Per rule", "Findings", "Missed problems")
LABELS = ("Real problem", "False alarm", "Duplicate", "unlabelled")
REAL, FALSE_ALARM, DUPLICATE, UNLABELLED = LABELS

_PIPE = re.compile(r"(?<!\\)\|")


class ParseError(ValueError):
    """The text is not a validation report."""


@dataclass
class Finding:
    id: str
    rule: str
    location: str
    label: str
    comment: str


@dataclass
class RuleRow:
    rule: str
    tp: int
    fp: int
    fn: int
    recall: float | None
    precision: float | None
    f2: float | None


@dataclass
class Miss:
    id: str
    location: str
    rule: str
    note: str
    source: str


@dataclass
class ParsedReport:
    workbook: str = ""
    run_id: str = ""
    skill_version: str = ""
    schema: str = ""
    reviewed_at: str = ""
    validated_at: str = ""
    validator: str = ""
    f2: float | None = None
    recall: float | None = None
    precision: float | None = None
    f1: float | None = None
    tp: int | None = None
    fp: int | None = None
    fn: int | None = None
    duplicates: int | None = None
    unlabelled: int | None = None
    answer_key_found: int | None = None
    answer_key_matched: int | None = None
    per_rule: list[RuleRow] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    misses: list[Miss] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)


def _cells(line: str) -> list[str]:
    parts = _PIPE.split(line.strip())
    if parts and parts[0].strip() == "":
        parts = parts[1:]
    if parts and parts[-1].strip() == "":
        parts = parts[:-1]
    return [p.strip().replace("\\|", "|") for p in parts]


def _table_rows(lines: list[str]) -> list[list[str]]:
    """Body rows of the first table: no header, no separator."""
    rows = [_cells(line) for line in lines if line.lstrip().startswith("|")]
    return [r for r in rows[1:] if not all(set(c) <= set("-: ") for c in r)]


def _num(text: str) -> float | None:
    try:
        return float(text.strip())
    except ValueError:
        return None


def _int(text: str) -> int | None:
    try:
        return int(text.strip())
    except ValueError:
        return None


def _sections(lines: list[str]) -> tuple[list[str], dict[str, list[str]]]:
    head: list[str] = []
    sections: dict[str, list[str]] = {}
    current: list[str] = head
    for line in lines:
        if line.startswith("## "):
            current = sections.setdefault(line[3:].strip(), [])
        else:
            current.append(line)
    return head, sections


def _bullets(lines: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in lines:
        m = re.match(r"^\s*-\s+([^:]+):\s*(.*)$", line)
        if m:
            out.setdefault(m.group(1).strip(), m.group(2).strip())
    return out


def parse(text: str) -> ParsedReport:
    lines = text.splitlines()
    first = next((x for x in lines if x.strip()), "")
    if not first.startswith(TITLE):
        raise ParseError("The file is not a validation report (it does not start with '# Skill validation').")
    head, sections = _sections(lines)
    r = ParsedReport()
    meta = _bullets(head)
    r.workbook = meta.get("Workbook", "")
    r.run_id = meta.get("Run ID", "")
    r.skill_version = meta.get("Skill version", "")
    r.schema = meta.get("Schema", "")
    r.reviewed_at = meta.get("Reviewed at", "")
    r.validated_at = meta.get("Validated at", "")
    r.validator = "" if meta.get("Validator", "n/a") == "n/a" else meta["Validator"]
    for name in SECTIONS:
        if name not in sections:
            r.issues.append(f"The section '{name}' is missing.")

    score = _bullets(sections.get("Score", []))
    r.f2, r.recall, r.precision = (
        _num(score.get("F2", "")),
        _num(score.get("Recall", "")),
        _num(score.get("Precision", "")),
    )
    r.f1 = _num(score.get("F1 (for reference)", ""))

    outcomes = "\n".join(sections.get("Outcomes", []))
    for attr, key in (("tp", "TP"), ("fp", "FP"), ("fn", "FN")):
        m = re.search(rf"\b{key} (\d+)", outcomes)
        setattr(r, attr, int(m.group(1)) if m else None)
    m = re.search(r"Duplicates: (\d+)\. Unlabelled: (\d+)", outcomes)
    if m:
        r.duplicates, r.unlabelled = int(m.group(1)), int(m.group(2))

    for cells in _table_rows(sections.get("Per rule", [])):
        if len(cells) >= 7 and None not in (_int(cells[1]), _int(cells[2]), _int(cells[3])):
            r.per_rule.append(
                RuleRow(
                    cells[0],
                    int(cells[1]),
                    int(cells[2]),
                    int(cells[3]),
                    _num(cells[4]),
                    _num(cells[5]),
                    _num(cells[6]),
                )
            )
        else:
            r.issues.append(f"Per rule: row not understood: {' | '.join(cells)[:80]}")

    for cells in _table_rows(sections.get("Findings", [])):
        if len(cells) < 4:
            r.issues.append(f"Findings: row not understood: {' | '.join(cells)[:80]}")
            continue
        # A comment that contains an unescaped pipe spreads over several cells; it is put back together.
        finding = Finding(cells[0], cells[1], cells[2], cells[3], " | ".join(cells[4:]))
        if finding.label not in LABELS:
            r.issues.append(f"Finding {finding.id}: unknown label '{finding.label[:40]}'.")
        r.findings.append(finding)

    for cells in _table_rows(sections.get("Missed problems", [])):
        if len(cells) >= 5:
            r.misses.append(Miss(*cells[:4], " | ".join(cells[4:])))

    notes = "\n".join(sections.get("Notes", []))
    m = re.search(r"Answer key: (\d+) tags found, (\d+) matched", notes)
    if m:
        r.answer_key_found, r.answer_key_matched = int(m.group(1)), int(m.group(2))

    _check_counts(r)
    return r


def _check_counts(r: ParsedReport) -> None:
    if not r.findings:
        return
    for label, attr, name in ((REAL, "tp", "TP"), (FALSE_ALARM, "fp", "FP"), (DUPLICATE, "duplicates", "Duplicates")):
        stated = getattr(r, attr)
        seen = sum(1 for f in r.findings if f.label == label)
        if stated is not None and stated != seen:
            r.issues.append(f"Outcomes say {name} {stated}, but the Findings table has {seen} '{label}'.")

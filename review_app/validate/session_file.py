"""Save and resume a skill validation: the session file (plain Python, no Streamlit).

The file holds only the validator's own work (labels, comments, missed problems, answer-key decisions, the step) and
the SHA-256 of the workbook and the report it belongs to. It never holds workbook bytes or cell values, so resuming
needs the same two files uploaded again."""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from pydantic import ValidationError

from review_app import __version__
from review_app.core import limits
from review_app.core.models import utc_now
from review_app.review import session as rs
from review_app.review.session import SessionState
from review_app.validate import state as vstate
from review_app.validate.skill_validation import ValidationState

FORMAT = "reviewai-validation-session"
FORMAT_VERSION = 1
PAGES = ("v_label", "v_misses", "v_check", "v_results")


def dump(state: SessionState) -> bytes:
    """The session file for the current validation."""
    v = vstate.of(state).model_dump(mode="json", exclude={"selection"})
    payload = {
        "format": FORMAT,
        "format_version": FORMAT_VERSION,
        "app_version": __version__,
        "saved_at": utc_now(),
        "workbook_name": state.original_name,
        "workbook_sha256": state.original_sha256,
        "report_name": state.report_name,
        "report_sha256": state.report_sha256,
        "report_run_id": state.report_meta.run_id if state.report_meta else None,
        "page": state.page if state.page in PAGES else "v_label",
        "current_id": state.current_id,
        "validation": v,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")


@dataclass
class Restored:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    validation: ValidationState | None = None
    page: str = "v_label"
    current_id: str | None = None


def _fail(msg: str) -> Restored:
    return Restored(errors=[msg])


def parse(state: SessionState, data: bytes) -> Restored:
    """Read a session file and check it belongs to the uploaded workbook and report. Changes nothing."""
    if len(data) > limits.MAX_SESSION_FILE_BYTES:
        return _fail("The saved session file is too large.")
    try:
        payload = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return _fail("The saved session file is not valid JSON.")
    if not isinstance(payload, dict) or payload.get("format") != FORMAT:
        return _fail("This file is not a saved validation session.")
    if payload.get("format_version") != FORMAT_VERSION:
        return _fail(
            f"The saved session has format version {payload.get('format_version')!r}; "
            f"this app reads version {FORMAT_VERSION}."
        )
    errors = []
    if payload.get("workbook_sha256") != state.original_sha256:
        errors.append(
            f"The saved session belongs to a different workbook ({payload.get('workbook_name', 'unknown')!s}). "
            "Upload the exact workbook that was validated."
        )
    if payload.get("report_sha256") != state.report_sha256:
        errors.append(
            f"The saved session belongs to a different report ({payload.get('report_name', 'unknown')!s}). "
            "Upload the exact report that was validated."
        )
    if errors:
        return Restored(errors=errors)
    try:
        v = ValidationState.model_validate(payload.get("validation") or {})
    except ValidationError:
        return _fail("The saved session file is damaged: its validation data cannot be read.")

    out = Restored(validation=v)
    unknown = sorted((set(v.labels) | set(v.comments)) - set(state.findings))
    if unknown:  # cannot happen with the same report; kept as a guard against a hand-edited file
        for fid in unknown:
            v.labels.pop(fid, None)
            v.comments.pop(fid, None)
        out.warnings.append(f"Ignored labels for findings not in the report: {', '.join(unknown)}.")
    page = payload.get("page")
    out.page = page if page in PAGES else "v_label"
    cur = payload.get("current_id")
    out.current_id = cur if cur in state.findings else None
    return out


def apply(state: SessionState, restored: Restored) -> None:
    """Replace the current validation with the restored one. Call after rs.start_validation."""
    assert restored.validation is not None and not restored.errors
    state.ext[vstate.KEY] = restored.validation
    state.page = restored.page
    if restored.current_id is not None:
        rs.jump(state, restored.current_id)
    state.version += 1


def summary(state: SessionState) -> str:
    v = vstate.of(state)
    labelled = f"{len(v.labels)} of {len(state.order)} labelled"
    return f"Resumed the saved validation: {labelled}, {len(v.misses)} missed problems."

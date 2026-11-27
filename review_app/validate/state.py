"""Where the validate mode keeps its state: one ValidationState inside SessionState.ext, under one key.

The review session knows nothing about validation; it only carries the `ext` dictionary."""

from __future__ import annotations

from review_app.review.session import SessionState
from review_app.validate.skill_validation import ValidationState

KEY = "validate"


def of(state: SessionState) -> ValidationState:
    """The validation state of this session, created on first use."""
    if KEY not in state.ext:
        state.ext[KEY] = ValidationState()
    return state.ext[KEY]


def reset(state: SessionState) -> None:
    state.ext[KEY] = ValidationState()

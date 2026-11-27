"""How a mode other than review plugs into the review session.

The review session carries `mode` and `ext` but knows no other mode. A mode registers its hooks here when its package
is imported; without that package the registry stays empty and review works on its own."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from review_app.review.session import SessionState


@dataclass(frozen=True)
class ModeHooks:
    has_work: Callable[[SessionState], bool]  # work that switching mode would throw away
    discard_work: Callable[[SessionState], None]
    is_reviewed: Callable[[SessionState, str], bool]  # whether a finding counts as done in this mode


MODE_HOOKS: dict[str, ModeHooks] = {}


def register(mode: str, hooks: ModeHooks) -> None:
    MODE_HOOKS[mode] = hooks

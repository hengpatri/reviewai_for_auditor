"""What a mode is to the app: a key, a label and a function that draws its page.

`modes.py` lists the modes; `app.py` turns the list into the navigation. A mode may import `core`; it never has to
know the other modes."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Mode:
    key: str  # also the URL path and the value of SessionState.mode
    label: str
    render: Callable[[], None]

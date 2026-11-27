"""Recall, precision and F2 from counts (docs/reference/validation-methodology.md).

Pure functions on counts, used by the validate mode when it scores a run and by any mode that reads scores back."""

from __future__ import annotations

from typing import NamedTuple


class Outcomes(NamedTuple):
    tp: int
    fp: int
    fn: int
    duplicates: int
    unlabelled: int


class Metrics(NamedTuple):
    recall: float | None
    precision: float | None
    f2: float | None
    f1: float | None


def metrics(o: Outcomes) -> Metrics:
    r = o.tp / (o.tp + o.fn) if o.tp + o.fn else None
    p = o.tp / (o.tp + o.fp) if o.tp + o.fp else None
    f2 = f1 = None
    if r is not None and p is not None:
        f2 = 5 * p * r / (4 * p + r) if 4 * p + r else 0.0
        f1 = 2 * p * r / (p + r) if p + r else 0.0
    return Metrics(r, p, f2, f1)


def fmt(x: float | None) -> str:
    return "n/a" if x is None else f"{x:.2f}"

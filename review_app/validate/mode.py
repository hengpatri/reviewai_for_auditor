"""The validate mode, as the app registers it. Importing this module plugs the mode into the review session."""

from review_app.core.mode import Mode
from review_app.review import hooks
from review_app.review.ui import workbook_pane
from review_app.validate import state as vstate
from review_app.validate.ui import page


def _has_work(state) -> bool:
    v = vstate.of(state)
    return bool(v.labels or v.misses)


def _discard(state) -> None:
    vstate.reset(state)


def _is_reviewed(state, fid: str) -> bool:
    return fid in vstate.of(state).labels


def _places(state):
    return ((m.id, m.sheet, m.ref) for m in vstate.of(state).misses)


def _selection(state):
    return vstate.of(state).selection


def _select(state, sheet: str, ref: str) -> None:
    vstate.of(state).selection = (sheet, ref)


hooks.register("validate", hooks.ModeHooks(has_work=_has_work, discard_work=_discard, is_reviewed=_is_reviewed))
workbook_pane.set_overlay(workbook_pane.Overlay(places=_places, selection=_selection, select=_select))

MODE = Mode(key="validate", label="Validate the skill", render=page.render)

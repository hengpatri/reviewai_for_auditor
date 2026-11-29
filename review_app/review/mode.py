"""The review mode, as the app registers it."""

from review_app.core.mode import Mode
from review_app.review.ui import page

MODE = Mode(key="review", label="Review", render=page.render)

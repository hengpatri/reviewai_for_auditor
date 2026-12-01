"""The analytics mode, as the app registers it."""

from review_app.analytics.ui import page
from review_app.core.mode import Mode

MODE = Mode(key="analytics", label="Analyse validations", render=page.render)

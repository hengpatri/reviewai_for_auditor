"""The modes of the app, in the order of the navigation. The only place that names more than one mode.

To remove a mode: delete its folder and its line here. To add one: create the folder with a `mode.py` that defines
`MODE`, and add a line here."""

from review_app.analytics.mode import MODE as ANALYTICS
from review_app.core.mode import Mode
from review_app.review.mode import MODE as REVIEW
from review_app.validate.mode import MODE as VALIDATE

MODES: list[Mode] = [REVIEW, VALIDATE, ANALYTICS]

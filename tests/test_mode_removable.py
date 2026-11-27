"""Deleting a mode folder (and its line in modes.py) must leave the other modes working.

Copies the app to a temporary folder, removes the mode, then runs the tests of the remaining packages and starts app.py
there. Review cannot be removed: validate is built on it (docs/reference/web-app-modules.md)."""

import shutil
import subprocess
import sys

import pytest
from conftest import APP, REPO

IMPORTS = {
    "review": "from review_app.review.mode import MODE as REVIEW",
    "validate": "from review_app.validate.mode import MODE as VALIDATE",
    "analytics": "from review_app.analytics.mode import MODE as ANALYTICS",
}
CASES = {
    "validate": ({"validate"}, ["tests/core", "tests/review", "tests/analytics"]),
    "analytics": ({"analytics"}, ["tests/core", "tests/review", "tests/validate"]),
    "both": ({"validate", "analytics"}, ["tests/core", "tests/review"]),
}


@pytest.mark.parametrize("case", CASES)
def test_the_other_modes_work_without_the_removed_one(tmp_path, case):
    removed, test_dirs = CASES[case]
    copy = tmp_path / "src" / "review-web-app"  # conftest finds shared/ two levels up
    (tmp_path / "shared").symlink_to(REPO / "shared")
    shutil.copytree(
        APP,
        copy,
        ignore=shutil.ignore_patterns("__pycache__", ".venv", ".pytest_cache", ".ruff_cache", *removed),
    )
    for name in removed:
        assert not (copy / "review_app" / name).exists() and not (copy / "tests" / name).exists()
    # tests that need every mode, and this test itself, are not part of the copy
    for name in ("test_report_roundtrip.py", "test_mode_removable.py"):
        (copy / "tests" / name).unlink(missing_ok=True)

    kept = [m for m in IMPORTS if m not in removed]
    names = ", ".join(m.upper() for m in kept)
    (copy / "review_app" / "modes.py").write_text(
        "from review_app.core.mode import Mode\n"
        + "\n".join(IMPORTS[m] for m in kept)
        + f"\n\nMODES: list[Mode] = [{names}]\n"
    )

    probe = (
        "from streamlit.testing.v1 import AppTest\n"
        "at = AppTest.from_file('app.py', default_timeout=30).run()\n"
        "assert not at.exception, at.exception\n"
        "assert at.title[0].value == 'Review AI'\n"
    )
    for command in (
        [sys.executable, "-m", "pytest", *test_dirs, "-q", "-p", "no:cacheprovider"],
        [sys.executable, "-c", probe],
    ):
        result = subprocess.run(command, cwd=copy, capture_output=True, text=True, timeout=600)
        assert result.returncode == 0, result.stdout[-3000:] + result.stderr[-3000:]

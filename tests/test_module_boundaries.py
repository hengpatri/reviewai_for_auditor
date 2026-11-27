"""The module rule (docs/reference/web-app-modules.md): a mode is a folder that can be removed on its own.

core imports no mode; review imports only core; validate imports core and review; analytics (when added) imports only
core. Only modes.py and app.py name more than one mode."""

import ast
from pathlib import Path

from conftest import APP

PKG = APP / "review_app"
ALLOWED = {
    "core": set(),
    "review": {"core"},
    "validate": {"core", "review"},
    "analytics": {"core"},
}
MODES = set(ALLOWED)


def _imports(path: Path) -> set[str]:
    """Top-level review_app subpackages (or modules) a file imports."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("review_app"):
            parts = node.module.split(".")
            if len(parts) > 1:
                found.add(parts[1])
            else:  # from review_app import core, __version__
                found.update(a.name for a in node.names)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                parts = alias.name.split(".")
                if parts[0] == "review_app" and len(parts) > 1:
                    found.add(parts[1])
    return found


def test_packages_only_import_what_the_rule_allows():
    problems = []
    for package, allowed in ALLOWED.items():
        folder = PKG / package
        if not folder.is_dir():
            continue
        for path in folder.rglob("*.py"):
            used = _imports(path) & (MODES | {"modes"})
            bad = used - allowed - {package}
            if bad:
                problems.append(f"{path.relative_to(PKG)} imports {sorted(bad)}")
    assert not problems, "\n".join(problems)


def test_nothing_imports_review_app_flat_modules():
    """After the move every module lives in a package; no file at the top of review_app except modes.py."""
    top = {p.name for p in PKG.glob("*.py")}
    assert top == {"__init__.py", "modes.py"}

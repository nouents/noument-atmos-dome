"""The framework's declared version must be single-sourced and true (T3168).

Until 2026-09-03 the framework had NO version at all while 98 domes declared
`# requires: dome>=2.0`. The version now exists in exactly one place --
dome/__init__.py:__version__ -- and pyproject.toml reads it dynamically.

These tests exist because a version is a CLAIM, and the failure mode of a claim
is that it drifts from what it describes while still reading plausibly. A second
literal in pyproject.toml would let the package report one number and ship
another, which is precisely the duplication this whole change was about.
"""
from __future__ import annotations

import tomllib
from pathlib import Path

import dome


def _pkg_root() -> Path:
    """The import root (parent of the dome package), by structure not by depth."""
    return Path(dome.__file__).resolve().parent.parent


def test_version_is_declared_and_nonempty() -> None:
    assert getattr(dome, "__version__", ""), "dome.__version__ missing or empty"


def test_pyproject_does_not_restate_the_version() -> None:
    """The number must live in ONE place; pyproject may only point at it."""
    data = tomllib.loads((_pkg_root() / "pyproject.toml").read_text(encoding="utf-8"))
    project = data["project"]
    assert "version" not in project, (
        "pyproject.toml states a literal version; it must stay dynamic so the "
        "number cannot drift from dome.__version__"
    )
    assert "version" in project.get("dynamic", []), project.get("dynamic")
    assert data["tool"]["setuptools"]["dynamic"]["version"] == {"attr": "dome.__version__"}


def test_declared_version_satisfies_what_domes_require() -> None:
    """98 domes declare `# requires: dome>=2.0`; the package must actually meet it.

    Asserted against the CONSUMERS' constraint rather than a hardcoded expected
    string: the version exists to answer their requirement, so their requirement
    is what it must be checked against.
    """
    major = int(dome.__version__.split(".")[0])
    assert major >= 2, f"domes require dome>=2.0 but package declares {dome.__version__}"


def test_tests_and_scratch_are_excluded_from_the_distribution() -> None:
    data = tomllib.loads((_pkg_root() / "pyproject.toml").read_text(encoding="utf-8"))
    exclude = data["tool"]["setuptools"]["packages"]["find"]["exclude"]
    assert any(e.startswith("dome.tests") for e in exclude), exclude
    assert any(e.startswith("dome._tmp") for e in exclude), exclude

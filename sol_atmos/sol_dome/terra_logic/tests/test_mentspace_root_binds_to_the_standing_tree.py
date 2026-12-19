"""A dome invoked from a mentspace root must answer about THAT mentspace.

RED-FIRST, from clawent's measurement (msg-20260916-231732-clawent-5936,
2026-09-16). Standing in clawent's mentspace root she ran a posts dome
directly and got 17 records -- noument's count -- with success and no warning.
The first symptom was "no post matching POST113", which reads as a missing
record and is actually a lookup in another ment's tree.

MECHANISM, measured: `sol_atmos` is a symlink to the custodian's shared sol_atmos in every
sharing mentspace, so the framework file is literally noument's file (same inode).
mentspace_root()'s fallback was Path(__file__).resolve().parents[5], and
.resolve() follows that symlink OUT of the standing tree -- so every sharing
mentspace anchored to noument whenever DOME_MENTSPACE_ROOT was unset.

The anchor must come from the dome that was INVOKED, never from where the
framework happens to live, and it must be computed lexically: resolving
symlinks is the very step that loses the standing tree.
"""
import os
import sys
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parents[1] / "pkg"
if str(PKG) not in sys.path:
    sys.path.insert(0, str(PKG))

from dome import transitional_j179 as t  # noqa: E402


def _make_mentspace(tmp_path: Path, name: str) -> Path:
    ms = tmp_path / name
    (ms / "sol_work" / "sol_posts" / "terra_logic").mkdir(parents=True)
    (ms / "sol_work" / "sol_posts" / "terra_logic" / "do.py").write_text("", encoding="utf-8")
    return ms


def test_env_var_still_wins(tmp_path, monkeypatch):
    """The launcher's explicit anchor is unchanged and still authoritative."""
    ms = _make_mentspace(tmp_path, "explicit")
    monkeypatch.setenv("DOME_MENTSPACE_ROOT", str(ms))
    assert t.mentspace_root() == ms


def test_env_var_ignored_when_it_is_not_a_mentspace(tmp_path, monkeypatch):
    """A pointed-at directory with no sol_work is not an anchor (pre-existing rule)."""
    monkeypatch.setenv("DOME_MENTSPACE_ROOT", str(tmp_path / "nothing"))
    assert t.mentspace_root() != tmp_path / "nothing"


def test_binds_to_the_standing_tree_through_a_symlinked_framework(tmp_path, monkeypatch):
    """THE DEFECT. A dome reached through a symlinked framework must still
    answer about the tree the caller is standing in."""
    home = _make_mentspace(tmp_path, "home")          # stands in for clawent
    other = _make_mentspace(tmp_path, "other")        # stands in for noument
    (home / "sol_atmos").symlink_to(other / "sol_atmos", target_is_directory=True) \
        if (other / "sol_atmos").exists() else (other / "sol_atmos").mkdir()

    monkeypatch.delenv("DOME_MENTSPACE_ROOT", raising=False)
    monkeypatch.chdir(home)
    entry = home / "sol_work" / "sol_posts" / "terra_logic" / "do.py"
    monkeypatch.setattr(sys.modules["__main__"], "__file__", str(entry), raising=False)

    assert t.mentspace_root() == home, (
        "a dome invoked from a mentspace root bound to the framework's tree "
        "instead of the standing one"
    )


def test_falls_back_to_cwd_when_there_is_no_script(tmp_path, monkeypatch):
    """python -c / REPL: __main__ has no __file__, so the standing directory decides."""
    home = _make_mentspace(tmp_path, "cwdcase")
    monkeypatch.delenv("DOME_MENTSPACE_ROOT", raising=False)
    monkeypatch.chdir(home)
    monkeypatch.delattr(sys.modules["__main__"], "__file__", raising=False)
    assert t.mentspace_root() == home


def test_dome_root_invocation_finds_the_same_mentspace(tmp_path, monkeypatch):
    """D163 allows the dome root as a working directory; it must not change the answer."""
    home = _make_mentspace(tmp_path, "domeroot")
    dome_dir = home / "sol_work" / "sol_posts" / "terra_logic"
    monkeypatch.delenv("DOME_MENTSPACE_ROOT", raising=False)
    monkeypatch.chdir(dome_dir)
    monkeypatch.setattr(sys.modules["__main__"], "__file__", str(dome_dir / "do.py"), raising=False)
    assert t.mentspace_root() == home

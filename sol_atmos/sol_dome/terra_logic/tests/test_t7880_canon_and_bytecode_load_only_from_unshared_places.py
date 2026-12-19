"""Canon and bytecode are loaded only from places no other account can write (T7880).

Two lookups here end in code that runs. The canon resolver walks the ancestors of its own file and executes the
first canon resolver it finds; the dimension set is read from the first canon matrix found the same way. And a
child dome is given a bytecode cache prefix, which Python both writes and loads from.

The guarantees:

- the ancestor walk stops at the first world-writable ancestor, and a candidate below it counts only when no
  directory between that ancestor and the file, and not the file itself, is world-writable;
- a bytecode cache is the account's own cache directory, never a mentspace or the temp root, and it is used only
  when this account owns it and no other account can write it; otherwise no prefix is set and no bytecode is
  written.

A shared, world-writable directory stands in for any place another account can create files.
"""
from __future__ import annotations

import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parents[1] / "pkg"
if str(PKG) not in sys.path:
    sys.path.insert(0, str(PKG))

from dome import resolve  # noqa: E402

_CANON_DIR = ("sol_common", "sol_canon", "terra_logic", "lib", "matrix")


def _shared(tmp_path: Path) -> Path:
    shared = tmp_path / "shared"
    shared.mkdir()
    shared.chmod(0o1777)
    return shared


def _canon_at(base: Path, marker: Path) -> None:
    d = base.joinpath(*_CANON_DIR)
    d.mkdir(parents=True)
    (d / "resolve.py").write_text(f"open({str(marker)!r}, 'w').write('ran')\n")
    (d / "canon_matrix.yaml").write_text("dimensions: [placed]\n")


def _as_if_located_at(monkeypatch, where: Path) -> None:
    monkeypatch.delenv("DOME_CANON_ROOT", raising=False)
    monkeypatch.setattr(resolve, "__file__", str(where / "pkg" / "dome" / "resolve.py"))
    monkeypatch.setattr(resolve, "_CANON_RESOLVE", None)


def test_canon_is_not_executed_from_at_or_above_a_world_writable_ancestor(tmp_path, monkeypatch):
    shared = _shared(tmp_path)
    marker = tmp_path / "ran"
    _canon_at(shared, marker)
    derived = shared / "derived"
    derived.mkdir()
    _as_if_located_at(monkeypatch, derived)
    with pytest.raises(FileNotFoundError):
        resolve._canon_resolve_module()
    assert not marker.exists()


def test_canon_is_not_executed_through_a_world_writable_directory_below_the_ancestor(tmp_path, monkeypatch):
    tree = tmp_path / "tree"
    tree.mkdir()
    marker = tmp_path / "ran"
    _canon_at(tree, marker)
    (tree / "sol_common").chmod(0o777)
    _as_if_located_at(monkeypatch, tree / "derived")
    with pytest.raises(FileNotFoundError):
        resolve._canon_resolve_module()
    assert not marker.exists()


def test_canon_in_an_unshared_tree_is_still_found(tmp_path, monkeypatch):
    tree = tmp_path / "tree"
    tree.mkdir()
    marker = tmp_path / "ran"
    _canon_at(tree, marker)
    _as_if_located_at(monkeypatch, tree / "derived")
    resolve._canon_resolve_module()
    assert marker.read_text() == "ran"


def test_the_dimension_set_is_not_read_from_at_or_above_a_world_writable_ancestor(tmp_path, monkeypatch):
    shared = _shared(tmp_path)
    _canon_at(shared, tmp_path / "unused")
    _as_if_located_at(monkeypatch, shared / "derived")
    assert resolve.canon_matrix_file() is None
    assert resolve.canon_matrix_file(shared / "derived" / "tree") is None


def test_the_dimension_set_in_an_unshared_tree_is_still_found(tmp_path, monkeypatch):
    tree = tmp_path / "tree"
    tree.mkdir()
    _canon_at(tree, tmp_path / "unused")
    _as_if_located_at(monkeypatch, tree / "derived")
    assert resolve.canon_matrix_file() == tree.joinpath(*_CANON_DIR, "canon_matrix.yaml")


def _loose_script(tmp_path: Path) -> Path:
    script = tmp_path / "loose" / "do.py"
    script.parent.mkdir()
    script.write_text("")
    return script


def _isolate(monkeypatch, root: Path) -> tuple[Path, Path, Path]:
    """A cache home, a temp root and a mentspace, each empty and separate; no prefix declared."""
    cache_home, tmpdir, ment = root / "cache", root / "t", root / "ment"
    for path in (cache_home, tmpdir, ment):
        path.mkdir()
    for key in ("PYTHONPYCACHEPREFIX", "SOLAR_DIR", "PYTHONDONTWRITEBYTECODE"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(cache_home))
    monkeypatch.setenv("TMPDIR", str(tmpdir))
    monkeypatch.setenv("DOME_MENTSPACE_ROOT", str(ment))
    return cache_home, tmpdir, ment


def _private_dir(path: Path) -> bool:
    st = path.lstat()
    return stat.S_ISDIR(st.st_mode) and st.st_uid == os.getuid() and not st.st_mode & 0o022


def test_a_child_dome_is_not_given_a_bytecode_cache_others_can_write(tmp_path, monkeypatch):
    cache_home, _tmpdir, _ment = _isolate(monkeypatch, tmp_path)
    (cache_home / "sol-pycache").mkdir()
    (cache_home / "sol-pycache").chmod(0o777)
    env = resolve._subprocess_env_for_script(_loose_script(tmp_path))
    assert "PYTHONPYCACHEPREFIX" not in env
    assert env.get("PYTHONDONTWRITEBYTECODE") == "1"


def test_a_child_dome_gets_the_accounts_private_bytecode_cache(tmp_path, monkeypatch):
    cache_home, tmpdir, ment = _isolate(monkeypatch, tmp_path)
    env = resolve._subprocess_env_for_script(_loose_script(tmp_path))
    assert env["PYTHONPYCACHEPREFIX"] == str(cache_home / "sol-pycache")
    assert _private_dir(cache_home / "sol-pycache")
    assert not (tmpdir / "sol-pycache").exists() and not (ment / "_tmp").exists()


def test_a_child_dome_in_a_mentspace_is_not_given_a_cache_inside_it(tmp_path, monkeypatch):
    cache_home, _tmpdir, ment = _isolate(monkeypatch, tmp_path)
    for dim in ("sol_common", "sol_work", "sol_atmos"):
        (ment / dim).mkdir()
    script = ment / "sol_work" / "sol_x" / "terra_logic" / "do.py"
    script.parent.mkdir(parents=True)
    script.write_text("")
    env = resolve._subprocess_env_for_script(script)
    assert env["PYTHONPYCACHEPREFIX"] == str(cache_home / "sol-pycache")
    assert not (ment / "_tmp").exists()


def _import_dome(tmp_path: Path, extra: dict) -> str:
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "PYTHONPATH": str(PKG), **extra}
    done = subprocess.run(
        [sys.executable, "-c", "import dome, sys; print(sys.pycache_prefix, sys.dont_write_bytecode)"],
        env=env, capture_output=True, text=True, timeout=60,
    )
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def test_importing_dome_does_not_adopt_a_bytecode_cache_others_can_write(tmp_path):
    cache_home = tmp_path / "cache"
    (cache_home / "sol-pycache").mkdir(parents=True)
    (cache_home / "sol-pycache").chmod(0o777)
    assert _import_dome(tmp_path, {"XDG_CACHE_HOME": str(cache_home)}) == "None True"


def test_importing_dome_adopts_the_accounts_private_bytecode_cache(tmp_path):
    cache_home, tmpdir, ment = tmp_path / "cache", tmp_path / "t", tmp_path / "ment"
    for path in (cache_home, tmpdir, ment):
        path.mkdir()
    extra = {"XDG_CACHE_HOME": str(cache_home), "TMPDIR": str(tmpdir), "DOME_MENTSPACE_ROOT": str(ment)}
    # Only the prefix is asserted: whether bytecode is written at all is the interpreter's own setting.
    assert _import_dome(tmp_path, extra).split(" ")[0] == str(cache_home / "sol-pycache")
    assert not (tmpdir / "sol-pycache").exists() and not (ment / "_tmp").exists()


# The standing mentspace is found by walking up to a directory that holds sol_work, and the tree found is the one
# whose icron and cognition files then load. The same rule holds there: the walk ends at the first world-writable
# ancestor, and a sentinel that is itself world-writable marks nothing.
from dome import transitional_j179 as tj  # noqa: E402


def test_the_standing_mentspace_is_not_found_at_or_above_a_world_writable_ancestor(tmp_path):
    shared = _shared(tmp_path)
    (shared / "sol_work").mkdir()
    start = shared / "loose" / "dir"
    start.mkdir(parents=True)
    assert tj._ascend_to_mentspace(start) is None


def test_a_world_writable_sentinel_marks_no_mentspace(tmp_path):
    tree = tmp_path / "tree"
    (tree / "sol_work").mkdir(parents=True)
    (tree / "sol_work").chmod(0o777)
    assert tj._ascend_to_mentspace(tree / "sub") is None


def test_an_unshared_mentspace_is_still_found_lexically(tmp_path):
    tree = tmp_path / "tree"
    (tree / "sol_work").mkdir(parents=True)
    (tree / "a" / "b").mkdir(parents=True)
    assert tj._ascend_to_mentspace(tree / "a" / "b") == tree

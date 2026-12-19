"""`import dome` must work in a bare environment (J218).

Measured 2026-09-23: with no DOME_PYCACHE_DIR, no DOME_MENTSPACE_ROOT and no
TMPDIR -- any caller whose environment does not set TMPDIR -- the
package died on import with NameError: name 'tempfile' is not defined, because
os.environ.setdefault evaluates its default eagerly and the fallback branch
called a module that was never imported. launchd happens to set TMPDIR, which
is why Aula ran; every caller without it could not import the framework at all.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1] / "pkg"


def _import_dome(env: dict) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-c", "import dome, sys; print(sys.pycache_prefix)"],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_import_dome_with_no_tmpdir_and_no_mentspace(tmp_path):
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "PYTHONPATH": str(PKG)}
    done = _import_dome(env)
    assert done.returncode == 0, done.stderr
    # The cache is the account's own cache directory, adopted only when this account alone can write it (T7880);
    # otherwise no prefix is set. Either way the import works, which is what J218 measured.
    prefix = done.stdout.strip()
    if prefix != "None":
        st = os.lstat(prefix)
        assert prefix.endswith("sol-pycache") and st.st_uid == os.getuid() and not st.st_mode & 0o022


def test_the_mentspace_anchor_does_not_place_bytecode(tmp_path):
    # A named mentspace is not a bytecode cache (T7880, G3-7): the prefix is the account's cache directory.
    env = {
        "PATH": "/usr/bin:/bin",
        "HOME": str(tmp_path),
        "PYTHONPATH": str(PKG),
        "DOME_MENTSPACE_ROOT": str(tmp_path / "ment"),
        "XDG_CACHE_HOME": str(tmp_path / "cache"),
    }
    done = _import_dome(env)
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == str(tmp_path / "cache" / "sol-pycache")
    assert not (tmp_path / "ment" / "_tmp").exists()

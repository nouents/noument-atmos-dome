"""T12278: every dome process runs its git reads with GIT_OPTIONAL_LOCKS=0.

A `git status` takes the shared .git/index.lock to refresh the index unless that variable is 0 (T12177). T12177 set
it for cgit's process and for imprints' status only. Measured 2026-11-21 with git.reads.unguarded: 25 of 30 git status
calls in noument's dome logic ran without it, 15 of them in files that import this package. Every dome imports
`dome`, so the package sets the variable once, at import, for the process and every child it starts. An explicit
value from the caller is kept. Written before the package set it and watched red.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1] / "pkg"


def _import_and_read(env_value):
    env = {k: v for k, v in os.environ.items() if k != "GIT_OPTIONAL_LOCKS"}
    env["PYTHONPATH"] = str(PKG)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if env_value is not None:
        env["GIT_OPTIONAL_LOCKS"] = env_value
    out = subprocess.run([sys.executable, "-B", "-c", "import os, dome; print(os.environ.get('GIT_OPTIONAL_LOCKS'))"],
                         capture_output=True, text=True, env=env, timeout=60)
    assert out.returncode == 0, out.stderr[-400:]
    return out.stdout.strip().splitlines()[-1]


def test_importing_the_package_sets_the_guard_for_the_process():
    assert _import_and_read(None) == "0"


def test_a_value_the_caller_set_is_kept():
    assert _import_and_read("1") == "1"


def test_a_child_git_started_by_the_process_inherits_it():
    env = {k: v for k, v in os.environ.items() if k != "GIT_OPTIONAL_LOCKS"}
    env["PYTHONPATH"] = str(PKG)
    code = ("import dome, subprocess, sys; "
            "print(subprocess.run([sys.executable, '-c', \"import os; print(os.environ.get('GIT_OPTIONAL_LOCKS'))\"], "
            "capture_output=True, text=True).stdout.strip())")
    out = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, env=env, timeout=60)
    assert out.stdout.strip().splitlines()[-1] == "0", out.stderr[-300:]

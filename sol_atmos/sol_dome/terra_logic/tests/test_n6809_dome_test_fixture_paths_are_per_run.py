"""N6809: a scope's declared fixture paths must not be shared across OS accounts or runs.

Measured 2026-09-26: `dome.test --scope=domain/aula` collected 413 with 28 collection errors, all PermissionError,
while the same collection by hand collected 608 with 1. Aula declares AULA_AUTH_DIR and AULA_OPERATOR_STATE_PATH as
"./_runtime/testenv/domain-aula/{auth,state}", mentspace-relative and therefore shared. A run under the other OS
account had created both as mode 700, so under the invoking account every test module that touched them at import raised
"Operation not permitted". The suite reported 28 per-file symptoms and never the cause.

Pinned against the REAL handler (do.py on a scratch mentspace, driven the way the launcher drives it):
  - `run:<path>` resolves inside a fresh per-run directory under the invoking user's temp, outside the mentspace,
    created and writable, and removed when the run ends. A fixture is per run, like env_random_hex's secret.
  - a "./" path this user cannot write is REFUSED by name (key, path, owner), not handed to the suite.
Both cases are red on the code before the change.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

TERRA = Path(__file__).resolve().parents[1]
DO = TERRA / "do.py"
PKG = TERRA / "pkg"

_PROBE = ("import os\n"
          "from pathlib import Path\n"
          "def test_the_fixture_paths_are_fresh_and_writable():\n"
          "    d = Path(os.environ['FIX_DIR']); db = Path(os.environ['FIX_DB'])\n"
          "    Path(os.environ['FIX_REPORT']).write_text(str(d))\n"
          "    assert d.is_dir() and os.access(d, os.W_OK)\n"
          "    assert db.parent.is_dir() and os.access(db.parent, os.W_OK)\n"
          "    assert not str(d).startswith(os.environ['FIX_MENT'])\n"
          "    (d / 'probe').write_text('x')\n")


def _mentspace(tmp_path: Path, env: dict) -> Path:
    d = tmp_path / "sol_work" / "sol_demo"
    (d / "terra_logic" / "tests").mkdir(parents=True)
    (d / "terra_logic" / "meta.json").write_text(json.dumps({"test_runtime": {"env": env}}))
    (d / "terra_logic" / "tests" / "test_fixture.py").write_text(_PROBE)
    return tmp_path


def _dome_test(ment: Path) -> dict:
    env = {**os.environ, "PYTHONPATH": str(PKG), "DOME_MENTSPACE_ROOT": str(ment)}
    r = subprocess.run([sys.executable, "-B", str(DO), "-x", "dome.test", "--scope", "work/demo", "--format", "json"],
                       capture_output=True, text=True, env=env, timeout=300)
    out = r.stdout
    return json.loads(out[out.find("{"):]) if "{" in out else {"success": None, "raw": out[-500:] + r.stderr[-500:]}


def test_a_run_fixture_path_is_fresh_writable_outside_the_mentspace_and_removed(tmp_path):
    report = tmp_path / "fixture-dir.txt"
    ment = _mentspace(tmp_path, {"FIX_DIR": "run:auth", "FIX_DB": "run:state/operator-state.db",
                                 "FIX_REPORT": str(report), "FIX_MENT": str(tmp_path)})
    res = _dome_test(ment)
    assert res.get("success") is True, res.get("data", {}).get("summary") or res
    used = Path(report.read_text())
    assert used.name == "auth"
    assert not used.exists(), f"the per-run fixture directory outlived its run: {used}"


def test_a_mentspace_path_this_user_cannot_write_is_refused_by_name(tmp_path):
    locked = tmp_path / "_runtime" / "locked" / "auth"
    locked.mkdir(parents=True)
    report = tmp_path / "fixture-dir.txt"
    ment = _mentspace(tmp_path, {"FIX_DIR": "./_runtime/locked/auth", "FIX_DB": "run:state/x.db",
                                 "FIX_REPORT": str(report), "FIX_MENT": "/nonexistent-so-the-probe-does-not-decide"})
    locked.chmod(0o500)  # exists, readable, NOT writable: the other account's mode-700 directory, as seen by this one
    try:
        res = _dome_test(ment)
    finally:
        locked.chmod(0o700)
    assert res.get("success") is False, res
    msg = res.get("message", "")
    # T9944 step 5: every "./" path is now refused by name, writable or not, and the refusal names run: (below).
    assert "FIX_DIR" in msg and "run:" in msg, msg
    assert not report.exists(), "the suite ran against a fixture path it could not write"


def test_t9944_a_writable_mentspace_path_is_refused_too_and_nothing_is_created(tmp_path):
    """T9944 step 5: "./" was dome.test's one write -- it created a SHARED mentspace directory for the suite. DEC177
    makes dome.test read-only, so a "./" path is refused whether or not it is writable, the refusal names its run:
    form, and nothing is created in the mentspace (0 of 52 fleet scopes used "./", measured 2026-10-28)."""
    report = tmp_path / "fixture-dir.txt"
    ment = _mentspace(tmp_path, {"FIX_DIR": "./_runtime/testenv/demo/auth", "FIX_DB": "run:state/x.db",
                                 "FIX_REPORT": str(report), "FIX_MENT": str(tmp_path)})
    res = _dome_test(ment)
    assert res.get("success") is False, res
    assert "FIX_DIR" in res.get("message", "") and res["data"].get("use") == "run:_runtime/testenv/demo/auth", res
    assert not (tmp_path / "_runtime").exists(), "dome.test created a shared path in the mentspace"
    assert not report.exists(), "the suite ran"


def test_t9944_dome_test_declares_read_only_and_stays_heavy():
    """DEC177 line 75: a done check is read-only. dome.test is DEC177's own check (and 677 of 1699 stored ones)."""
    env = {**os.environ, "PYTHONPATH": str(PKG)}
    r = subprocess.run([sys.executable, "-B", str(DO), "-x", "do.scenarios", "--format", "json"],
                       capture_output=True, text=True, env=env, timeout=300)
    found = []

    def walk(x):
        if isinstance(x, dict):
            if x.get("name") == "dome.test" and "read_only" in x:
                found.append(x)
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(json.loads(r.stdout[r.stdout.find("{"):]))
    assert found and found[0]["read_only"] is True, found[:1] or r.stdout[-400:]
    assert found[0].get("heavy") in (True, None), found[0]   # heavy keeps the load gate; absent if not projected

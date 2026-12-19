"""N6631: dome.test must not hand the launcher's anchor to the suite it runs.

Measured 2026-09-24: work/messages read 7 red under dome.test and 0 under plain pytest. dome.test copied its own
environment, DOME_MENTSPACE_ROOT included, into pytest, and that dome's transport paths ignore a fixture's tree
whenever the anchor is set (T713), so its fixture tests read the LIVE records. A fixture that writes would have
written live state.

Pinned against the REAL handler (do.py on a scratch mentspace, driven the way the launcher drives it, with
DOME_MENTSPACE_ROOT set): the suite sees no DOME_MENTSPACE_ROOT, DOME_CALLER or SOL_CALLER_CWD; a scope that
declares one in test_runtime.env still gets it. The first case is red on the code before the change.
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
          "def test_no_launcher_anchor_reaches_the_suite():\n"
          "    leaked = [k for k in ('DOME_MENTSPACE_ROOT', 'DOME_CALLER', 'SOL_CALLER_CWD') if os.environ.get(k)]\n"
          "    assert not leaked, leaked\n")


def _mentspace(tmp_path: Path, declared_env=None) -> Path:
    d = tmp_path / "sol_work" / "sol_demo"
    (d / "terra_logic" / "tests").mkdir(parents=True)
    body = _PROBE
    if declared_env:
        body = ("import os\n"
                "def test_the_declared_anchor_is_honoured():\n"
                f"    assert os.environ.get('DOME_MENTSPACE_ROOT') == {declared_env!r}\n")
        (d / "terra_logic" / "meta.json").write_text(json.dumps({"test_runtime": {"env": {
            "DOME_MENTSPACE_ROOT": declared_env}}}))
    (d / "terra_logic" / "tests" / "test_anchor.py").write_text(body)
    return tmp_path


def _dome_test(ment: Path) -> dict:
    env = {**os.environ, "PYTHONPATH": str(PKG), "DOME_MENTSPACE_ROOT": str(ment),
           "DOME_CALLER": "noument/some_dome", "SOL_CALLER_CWD": str(ment)}
    r = subprocess.run([sys.executable, "-B", str(DO), "-x", "dome.test", "--scope", "work/demo", "--format", "json"],
                       capture_output=True, text=True, env=env, timeout=300)
    out = r.stdout
    return json.loads(out[out.find("{"):]) if "{" in out else {"success": None, "raw": out[-500:] + r.stderr[-500:]}


def test_the_suite_does_not_inherit_the_launcher_anchor(tmp_path):
    res = _dome_test(_mentspace(tmp_path))
    assert res.get("success") is True, res.get("data", {}).get("summary") or res


def test_a_scope_that_declares_the_anchor_still_gets_it(tmp_path):
    res = _dome_test(_mentspace(tmp_path, declared_env="/declared/root"))
    assert res.get("success") is True, res.get("data", {}).get("summary") or res

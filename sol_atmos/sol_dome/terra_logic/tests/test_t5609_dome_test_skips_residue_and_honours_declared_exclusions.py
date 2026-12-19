"""T5609: dome.test could not run work/projects at all.

Measured 2026-09-23: pytest, handed the whole concept directory, recursed into
terra_data/records/J162-.../_tmp/.../step5-sandbox/tests/conftest.py and stopped on an
ImportPathMismatch ("collected ZERO"). Past that, 17 of 79 legacy record-local test files
could not be collected and four killed pytest with no output at all (rc=2, silent) -- so
no project test could run through this surface, and no task could name it as a done-check.

Pinned, against the REAL handler (atmos do.py run on a scratch mentspace):
- transient/retired trees (_tmp, _state, _runtime, _archive, _logs) are never recursed;
- a scope may DECLARE, in terra_logic/meta.json test_runtime.exclude, what is not its
  tests; the exclusion is echoed with its reason, never silent;
- an exclusion that points outside the scope is refused.
The same fixture collects ZERO (rc=2) on the code before this change.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
TERRA = HERE.parents[1]
DO = TERRA / "do.py"
PKG = TERRA / "pkg"


def _mentspace(tmp_path: Path, exclude=("terra_data/records",)) -> Path:
    d = tmp_path / "sol_work" / "sol_demo"
    (d / "terra_logic" / "tests").mkdir(parents=True)
    (d / "terra_logic" / "tests" / "test_ok.py").write_text("def test_ok():\n    assert True\n")
    (d / "terra_logic" / "tests" / "conftest.py").write_text("x = 2\n")
    killer = d / "terra_data" / "records" / "R1-legacy" / "tests"
    killer.mkdir(parents=True)
    (killer / "test_killer.py").write_text("import os\nos._exit(2)\n")   # the J162 shape: dies silently
    clash = d / "terra_data" / "records" / "R2-sandbox" / "_tmp" / "box" / "tests"
    clash.mkdir(parents=True)
    (clash / "conftest.py").write_text("x = 1\n")                        # the ImportPathMismatch shape
    (d / "terra_logic" / "meta.json").write_text(json.dumps(
        {"test_runtime": {"exclude": list(exclude), "exclude_reason": "fixture: legacy record tests"}}))
    return tmp_path


def _dome_test(ment: Path, scope="work/demo") -> dict:
    env = {**os.environ, "PYTHONPATH": str(PKG), "DOME_MENTSPACE_ROOT": str(ment)}
    # T11351: the inner run is a scratch mentspace with one test file; the host's load gate is for real
    # suites, and under load it deferred this fixture and read the deferral as the handler's failure.
    r = subprocess.run([sys.executable, "-B", str(DO), "-x", "dome.test", "--scope", scope, "--format", "json",
                        "--load_override", "fixture: a scratch mentspace with one test file (T5609)"],
                       capture_output=True, text=True, env=env, timeout=300)
    out = r.stdout
    i = out.find('{\n  "success"')
    i = i if i >= 0 else out.find("{")
    return json.JSONDecoder().raw_decode(out[i:])[0]


def test_the_scope_runs_past_residue_and_a_declared_legacy_tree(tmp_path):
    res = _dome_test(_mentspace(tmp_path))
    assert res["success"], res.get("message")
    assert "collected 1, 1 passed" in res["message"], res["message"]
    assert res["data"]["excluded"] == ["terra_data/records"]
    assert res["data"]["exclude_reason"] == "fixture: legacy record tests"


def test_an_exclusion_outside_the_scope_is_refused(tmp_path):
    res = _dome_test(_mentspace(tmp_path, exclude=("../../sol_other",)))
    assert not res["success"] and "outside" in res["message"], res.get("message")

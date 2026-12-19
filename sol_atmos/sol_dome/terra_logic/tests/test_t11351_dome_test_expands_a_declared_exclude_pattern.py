"""T11351 (N9676 W6): a test_runtime.exclude entry may be a glob pattern, expanded against the scope.

The work umbrella declared its thirteen concept domes by name; two domes landed after the list and
the umbrella's scope collected their tests again. The declaration is now "sol_*", which dome.test
expands at run time. Pinned against the REAL handler on a scratch mentspace, as T5609 is:
- a pattern excludes every folder it matches, and each match is echoed by its own path;
- a pattern that matches nothing is echoed in exclude_unmatched, not dropped in silence;
- a pattern that climbs out of the scope is refused.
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


def _mentspace(tmp_path: Path, exclude) -> Path:
    d = tmp_path / "sol_work" / "sol_demo"
    (d / "terra_logic" / "tests").mkdir(parents=True)
    (d / "terra_logic" / "tests" / "test_ok.py").write_text("def test_ok():\n    assert True\n")
    for name in ("sol_alpha", "sol_beta"):
        bad = d / name / "tests"
        bad.mkdir(parents=True)
        (bad / f"test_{name}.py").write_text("def test_concept():\n    assert False, 'a concept test was collected'\n")
    (d / "terra_logic" / "meta.json").write_text(json.dumps(
        {"test_runtime": {"exclude": list(exclude), "exclude_reason": "fixture: concept folders"}}))
    return tmp_path


def _dome_test(ment: Path, scope="work/demo") -> dict:
    env = {**os.environ, "PYTHONPATH": str(PKG), "DOME_MENTSPACE_ROOT": str(ment)}
    # The inner run is a scratch mentspace with one test file; the host's load gate is for real suites.
    r = subprocess.run([sys.executable, "-B", str(DO), "-x", "dome.test", "--scope", scope, "--format", "json",
                        "--load_override", "fixture: a scratch mentspace with one test file (T11351)"],
                       capture_output=True, text=True, env=env, timeout=300)
    out = r.stdout
    i = out.find('{\n  "success"')
    i = i if i >= 0 else out.find("{")
    return json.JSONDecoder().raw_decode(out[i:])[0]


def test_a_pattern_excludes_every_folder_it_matches_and_names_each(tmp_path):
    res = _dome_test(_mentspace(tmp_path, ["sol_*"]))
    assert res["success"], res.get("message")
    assert "collected 1, 1 passed" in res["message"], res["message"]
    assert res["data"]["excluded"] == ["sol_alpha", "sol_beta"]
    assert res["data"]["exclude_unmatched"] == []


def test_a_pattern_that_matches_nothing_is_reported(tmp_path):
    res = _dome_test(_mentspace(tmp_path, ["sol_*", "zz_*"]))
    assert res["success"], res.get("message")
    assert res["data"]["exclude_unmatched"] == ["zz_*"]


def test_a_pattern_outside_the_scope_is_refused(tmp_path):
    res = _dome_test(_mentspace(tmp_path, ["../*"]))
    assert not res["success"] and "outside" in res["message"], res.get("message")


def test_without_the_exclusion_the_concept_tests_are_collected(tmp_path):
    """The other direction (L166): the fixture's concept tests are red when nothing excludes them."""
    res = _dome_test(_mentspace(tmp_path, []))
    assert not res["success"], res.get("message")

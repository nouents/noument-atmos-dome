"""T11376 (N9676 W6 step 2): dome.test reads a whole dimension -- --scope=<dim>/*.

A dimension had no test reading of its own: each fix to work wanted one as its last check, and it was assembled by hand
from fifteen scope runs. --scope=<dim>/* runs the umbrella's scope and then each concept dome's, one at a time, each
with its own declared runtime and exclusions, keeps one row per scope and adds the pytest counts into one total. Any
red row makes the reading red and is named; a dome that cannot run (here, one with no tests) is a red row, not a skip.

Pinned against the REAL handler on a scratch mentspace, as T5609 and T11351 are.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
DO = HERE.parents[1] / "do.py"
PKG = next(p / "sol_atmos" / "sol_dome" / "terra_logic" / "pkg" for p in HERE.parents
           if (p / "sol_atmos" / "sol_dome" / "terra_logic" / "pkg" / "dome").is_dir())


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _dimension(tmp_path: Path, *, red: bool) -> Path:
    dim = tmp_path / "sol_demo"
    _write(dim / "terra_logic" / "tests" / "test_umbrella.py", "def test_umbrella():\n    assert True\n")
    _write(dim / "terra_logic" / "meta.json", json.dumps(
        {"test_runtime": {"exclude": ["sol_*"], "exclude_reason": "fixture: the concept domes are their own scopes"}}))
    _write(dim / "sol_alpha" / "terra_logic" / "tests" / "test_alpha.py",
           "def test_one():\n    assert True\n\n\ndef test_two():\n    assert True\n")
    if red:
        _write(dim / "sol_beta" / "terra_logic" / "tests" / "test_beta.py",
               "def test_good():\n    assert True\n\n\ndef test_bad():\n    assert False, 'beta is red'\n")
        (dim / "sol_gamma" / "terra_logic").mkdir(parents=True)          # a concept dome with no tests at all
    return tmp_path


def _dome_test(ment: Path, scope: str) -> dict:
    env = {**os.environ, "PYTHONPATH": str(PKG), "DOME_MENTSPACE_ROOT": str(ment)}
    r = subprocess.run([sys.executable, "-B", str(DO), "-x", "dome.test", "--scope", scope, "--format", "json",
                        "--load_override", "fixture: a scratch dimension of four tiny scopes (T11376)"],
                       capture_output=True, text=True, env=env, timeout=600)
    out = r.stdout
    i = out.find('{\n  "success"')
    i = i if i >= 0 else out.find("{")
    return json.JSONDecoder().raw_decode(out[i:])[0]


def test_dome_test_reads_a_whole_dimension_one_row_per_scope_and_one_total(tmp_path):
    res = _dome_test(_dimension(tmp_path, red=True), "demo/*")
    data = res["data"]
    assert data["scopes"] == ["demo", "demo/alpha", "demo/beta", "demo/gamma"], data["scopes"]
    assert [r["scope"] for r in data["rows"]] == data["scopes"]
    assert data["totals"] == {"passed": 4, "failed": 1, "errors": 0, "skipped": 0}, data["totals"]
    assert res["success"] is False, res["message"]
    red = {item["id"] for item in data["judgement"]["failing"]}
    assert red == {"demo/beta", "demo/gamma"}, red
    beta = next(r for r in data["rows"] if r["scope"] == "demo/beta")
    assert any("test_bad" in t for t in beta["failed_tests"]), beta
    gamma = next(r for r in data["rows"] if r["scope"] == "demo/gamma")
    assert "ZERO" in gamma["message"], gamma["message"]


def test_dome_test_reads_a_whole_dimension_green_when_every_scope_is(tmp_path):
    res = _dome_test(_dimension(tmp_path, red=False), "demo/*")
    assert res["success"] is True, res["message"]
    assert "2 scopes, 2 green, 0 red -- 3 passed, 0 failed" in res["message"], res["message"]


def test_dome_test_reads_a_whole_dimension_only_when_it_exists(tmp_path):
    res = _dome_test(tmp_path, "nosuch/*")
    assert res["success"] is False and "resolves to no directory" in res["message"], res["message"]

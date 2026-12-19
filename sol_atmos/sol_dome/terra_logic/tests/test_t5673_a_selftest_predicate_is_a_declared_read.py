"""T5673 (POL041): a self-test predicate is a sol read the framework bounds, not arbitrary imported code.

dome.selftest.classify had an escape hatch: expected_shape.predicate = "module.func" was imported (importlib) and called
with the evidence. No reader can prove that a read, so every dome's self-test verb (t.self_test among them) audited
UNRESOLVED. Measured 2026-10-06 (s024): the only two predicates fleet-wide (noument's do-self-questions.yaml) name
sol_common.sol_proving.selftest_predicates, a module that no longer exists (ModuleNotFoundError) -- the hatch already
answered "partial: predicate raised" for both.
THE RULE these pin: a "module.func" predicate is not imported -- it answers ("partial", ...) saying the form is retired
and what replaces it (the same class it answered before); a predicate written "sol <address> [args]" runs as
[sol, <address>, args..., --format=json, --read_only_call] -- the framework lets it reach only a declared read -- and
its success decides: matches on success, diverges on a failure.
Red first: on the pre-change engine the module form is imported and the sol form is not understood.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

PKG = Path(__file__).resolve().parents[1] / "pkg"
if str(PKG) not in sys.path:
    sys.path.insert(0, str(PKG))

from dome import selftest  # noqa: E402

EVIDENCE = {"rc": 0, "output": "ok"}


def test_a_module_func_predicate_is_not_imported_and_says_why():
    verdict, reason = selftest.classify(EVIDENCE, {"predicate": "os.remove"})
    assert verdict == "partial" and "retired" in reason and "sol " in reason, reason


def test_a_sol_predicate_runs_as_a_read_only_call(monkeypatch):
    seen = {}

    def fake_run(argv, **kw):
        seen["argv"] = list(argv)
        return SimpleNamespace(returncode=0, stdout=json.dumps({"success": True, "message": "fine"}), stderr="")
    monkeypatch.setattr(selftest.subprocess, "run", fake_run)
    verdict, reason = selftest.classify(EVIDENCE, {"predicate": "sol noument/common/directives/directives.count --x=1"})
    assert verdict == "matches", reason
    assert seen["argv"][1:] == ["noument/common/directives/directives.count", "--x=1", "--format=json",
                                "--read_only_call"], seen["argv"]


def test_a_failing_sol_predicate_diverges(monkeypatch):
    monkeypatch.setattr(selftest.subprocess, "run", lambda argv, **kw: SimpleNamespace(
        returncode=1, stdout=json.dumps({"success": False, "message": "not declared read-only"}), stderr=""))
    verdict, reason = selftest.classify(EVIDENCE, {"predicate": "sol noument/work/tasks/t.update --task_id=T1"})
    assert verdict == "diverges" and "not declared read-only" in reason, reason


def test_the_engine_imports_nothing_by_name_from_data():
    src = (PKG / "dome" / "selftest.py").read_text(encoding="utf-8")
    assert "import_module(" not in src

"""T8233 (N8198): a scenario declared heavy runs only while the host is below the load gate -- in the framework, not in a
seat's memory.

MEASURED 2026-10-12 (s050): host load at noument's own beats was 186 (12:08Z), 243 (13:07Z) and 310 (16:05Z) on 16
cores. At 13:07Z and again at 16:05Z noument launched cron.beat.run in the same parallel call as its own load check and
had to stop it by hand: "check load first" was a habit, and a habit is skipped exactly when it matters. The guard is now
a property of the scenario: add_scenario(..., heavy=True). At or above SOL_HEAVY_LOAD_PER_CORE (default 4, sysent's
figure) the handler is NOT called and the answer says deferred_load -- a deferral, never a pass, so a done-check that
defers cannot close a task. --load_override=<reason> runs it anyway, on purpose. Undeclared scenarios are untouched.
"""
from __future__ import annotations

import ast
import asyncio
import sys
from pathlib import Path

import pytest

_PKG = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_PKG))
import dome  # noqa: E402
from dome import Kernel  # noqa: E402


def _kernel(calls):
    k = Kernel(name="t8233")
    k.add_scenario("x.heavy", lambda app: calls.append("heavy") or {"success": True, "message": "ran"},
                   "a heavy job", heavy=True)
    k.add_scenario("x.light", lambda app: calls.append("light") or {"success": True, "message": "ran"},
                   "a light read", read_only=True)
    return k


@pytest.fixture
def load(monkeypatch):
    def set_(load1, cores=16):
        monkeypatch.setattr(dome, "_host_load_reader", lambda: (float(load1), int(cores)))
        # T10154: the CPU leg pinned saturated, so these tests read the load leg alone and never run top;
        # the CPU leg is pinned in test_t10154_heavy_gate_reads_cpu_pressure.py.
        monkeypatch.setattr(dome, "_host_cpu_idle_reader", lambda: 0.0)
    monkeypatch.delenv("SOL_HEAVY_LOAD_PER_CORE", raising=False)
    return set_


def test_heavy_load_gate_at_19_per_core_the_handler_never_runs(load):
    load(304)
    calls = []
    res = asyncio.run(_kernel(calls).execute("x.heavy"))
    assert calls == [] and res["success"] is False
    d = res["data"]
    assert d["failure_kind"] == "deferred_load" and d["outcome"] == "deferred_load" and d["applied"] is False
    assert d["per_core"] == 19.0 and d["threshold"] == 4.0
    assert "deferral" in res["message"] and "--load_override" in res["message"]


def test_heavy_load_gate_at_1_per_core_it_runs(load):
    load(16)
    calls = []
    assert asyncio.run(_kernel(calls).execute("x.heavy"))["success"] and calls == ["heavy"]


def test_heavy_load_gate_the_threshold_is_inclusive(load):
    load(64)
    calls = []
    assert asyncio.run(_kernel(calls).execute("x.heavy"))["data"]["failure_kind"] == "deferred_load"
    load(63.9)
    assert asyncio.run(_kernel(calls).execute("x.heavy"))["success"] and calls == ["heavy"]


def test_heavy_load_gate_an_undeclared_scenario_is_never_gated(load):
    load(304)
    calls = []
    assert asyncio.run(_kernel(calls).execute("x.light"))["success"] and calls == ["light"]


def test_heavy_load_gate_an_override_with_a_reason_runs_it(load):
    load(304)
    calls = []
    res = asyncio.run(_kernel(calls).execute("x.heavy", load_override="the operator asked for this run now"))
    assert res["success"] and calls == ["heavy"]


def test_heavy_load_gate_the_threshold_can_be_set_for_a_host(load, monkeypatch):
    monkeypatch.setenv("SOL_HEAVY_LOAD_PER_CORE", "2")
    load(48)
    calls = []
    assert asyncio.run(_kernel(calls).execute("x.heavy"))["data"]["threshold"] == 2.0 and calls == []


def test_heavy_load_gate_an_unreadable_load_runs_and_says_so(monkeypatch):
    monkeypatch.setattr(dome, "_host_load_reader", lambda: None)
    calls = []
    assert asyncio.run(_kernel(calls).execute("x.heavy"))["success"] and calls == ["heavy"]


def test_heavy_load_gate_declaring_heavy_registers_the_override_argument():
    k = _kernel([])
    assert "load_override" in k._args
    assert k._scenes["x.heavy"].heavy is True and k._scenes["x.light"].heavy is False


def _declares_heavy(do_py: Path, scenario: str) -> bool:
    tree = ast.parse(do_py.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "add_scenario" and node.args
                and isinstance(node.args[0], ast.Constant) and node.args[0].value == scenario):
            return any(kw.arg == "heavy" and isinstance(kw.value, ast.Constant) and kw.value.value is True
                       for kw in node.keywords)
    raise AssertionError(f"{scenario} is not registered in {do_py}")


_MS = next(p for p in Path(__file__).resolve().parents if (p / "sol_common").is_dir() and (p / "sol_mind").is_dir())


@pytest.mark.parametrize("do_py,scenario", [
    ("sol_common/sol_ccron/terra_logic/do.py", "cron.beat.run"),
    ("sol_atmos/sol_dome/terra_logic/do.py", "dome.test"),
])
def test_heavy_load_gate_the_first_two_heavy_scenarios_are_declared(do_py, scenario):
    assert _declares_heavy(_MS / do_py, scenario)


def test_heavy_load_gate_every_add_scenario_override_accepts_every_kernel_parameter():
    """L170, measured while building this: Dome(Kernel).add_scenario restates Kernel's parameter list instead of
    forwarding it, so heavy=True passed every Kernel test above and would have raised TypeError in every real dome
    that declared it (cron.beat.run, dome.test). The class, not the instance: any override must accept them all."""
    import inspect
    want = set(inspect.signature(Kernel.add_scenario).parameters)
    for cls in [c for c in vars(dome).values() if isinstance(c, type) and issubclass(c, Kernel) and c is not Kernel]:
        if "add_scenario" in vars(cls):
            have = set(inspect.signature(cls.add_scenario).parameters)
            assert want <= have, f"{cls.__name__}.add_scenario drops {sorted(want - have)}"


# T9046 s4 (W1045 N8618; POL045): a deferral is RECORDED, so heartbeats the gate deferred can be counted per day.
# The gate returned deferred_load and wrote nothing, so 20 receipts of a week named the deferral as friction and no
# instrument counted it. Each deferral now appends one row to <mentspace>/_logs/load_deferrals/<day>.jsonl; a run
# below the gate, and a light scenario, write nothing. The write can never change the answer.

def test_t9046_load_deferral_is_recorded_one_row(load, tmp_path, monkeypatch):
    import json
    monkeypatch.setenv("DOME_MENTSPACE_ROOT", str(tmp_path))
    load(304)
    res = asyncio.run(_kernel([]).execute("x.heavy"))
    assert res["data"]["failure_kind"] == "deferred_load"
    files = list((tmp_path / "_logs" / "load_deferrals").glob("*.jsonl"))
    assert len(files) == 1, files
    rows = [json.loads(line) for line in files[0].read_text().splitlines() if line.strip()]
    assert len(rows) == 1 and rows[0]["scenario"] == "x.heavy" and rows[0]["per_core"] == 19.0, rows


def test_t9046_load_a_run_below_the_gate_records_nothing(load, tmp_path, monkeypatch):
    monkeypatch.setenv("DOME_MENTSPACE_ROOT", str(tmp_path))
    load(16)
    assert asyncio.run(_kernel([]).execute("x.heavy"))["success"]
    load(304)
    assert asyncio.run(_kernel([]).execute("x.light"))["success"]
    assert not (tmp_path / "_logs" / "load_deferrals").exists()

"""T10154: the heavy-load gate defers on real CPU pressure, not on the load average alone.

MEASURED 2026-10-29 (sysent's proc.newproc history): at 15:57-15:58Z runnable threads stepped from ~16 to ~275 --
Google Chrome, Brave, distnoted, CMExtensionBroker, Siri, Spotlight, on both accounts -- and load1 rose from ~19 to
490, while the fleet used 4.5-8 of 16 cores all day and top read ~50% idle. The gate read only the load average, so
every declared-heavy scenario of the collective deferred for hours while half the CPU sat idle.

The gate still reads load first. Only when load says defer does it measure CPU idle over about a second. At or above
SOL_HEAVY_CPU_IDLE_MIN idle (default 0.25) the scenario runs and says why; below it, it defers as before. An idle the
host cannot measure keeps the load verdict (defer). Red first: the idle-CPU test deferred on the old gate.
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import pytest

_PKG = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_PKG))
import dome  # noqa: E402
from dome import Kernel  # noqa: E402


def _kernel(calls):
    k = Kernel(name="t10154")
    k.add_scenario("x.heavy", lambda app: calls.append("heavy") or {"success": True, "message": "ran"},
                   "a heavy job", heavy=True)
    return k


@pytest.fixture
def host(monkeypatch):
    def set_(load1, idle, cores=16):
        monkeypatch.setattr(dome, "_host_load_reader", lambda: (float(load1), int(cores)))
        monkeypatch.setattr(dome, "_host_cpu_idle_reader", lambda: idle, raising=False)
    monkeypatch.delenv("SOL_HEAVY_LOAD_PER_CORE", raising=False)
    monkeypatch.delenv("SOL_HEAVY_CPU_IDLE_MIN", raising=False)
    return set_


def test_heavy_gate_reads_cpu_pressure_a_gui_inflated_load_at_an_idle_cpu_runs(host):
    host(400, 0.50)                                   # 25 per core, half the CPU idle: the 2026-10-29 afternoon
    calls = []
    res = asyncio.run(_kernel(calls).execute("x.heavy"))
    assert calls == ["heavy"] and res["success"], res


def test_heavy_gate_reads_cpu_pressure_a_saturated_cpu_defers(host):
    host(400, 0.05)
    calls = []
    res = asyncio.run(_kernel(calls).execute("x.heavy"))
    assert calls == [] and res["success"] is False
    assert res["data"]["failure_kind"] == "deferred_load" and res["data"]["cpu_idle"] == 0.05


def test_heavy_gate_reads_cpu_pressure_an_unmeasured_cpu_keeps_the_load_verdict(host):
    host(400, None)
    calls = []
    res = asyncio.run(_kernel(calls).execute("x.heavy"))
    assert calls == [] and res["data"]["failure_kind"] == "deferred_load"


def test_heavy_gate_reads_cpu_pressure_the_idle_bound_is_the_hosts_to_set(host, monkeypatch):
    host(400, 0.50)
    monkeypatch.setenv("SOL_HEAVY_CPU_IDLE_MIN", "0.6")
    calls = []
    assert asyncio.run(_kernel(calls).execute("x.heavy"))["data"]["failure_kind"] == "deferred_load"


def test_heavy_gate_reads_cpu_pressure_below_the_load_gate_the_cpu_is_not_measured(host, monkeypatch):
    def boom():
        raise AssertionError("CPU idle measured below the load gate")
    monkeypatch.setattr(dome, "_host_load_reader", lambda: (16.0, 16))
    monkeypatch.setattr(dome, "_host_cpu_idle_reader", boom, raising=False)
    calls = []
    assert asyncio.run(_kernel(calls).execute("x.heavy"))["success"] and calls == ["heavy"]


def test_heavy_gate_reads_cpu_pressure_parses_the_macos_top_sample():
    text = ("Load Avg: 432.10, 413.00, 382.15\nCPU usage: 30.78% user, 33.56% sys, 35.65% idle\n"
            "Load Avg: 415.02, 412.25, 383.86\nCPU usage: 23.35% user, 25.71% sys, 50.92% idle\n")
    assert dome._parse_top_idle(text) == pytest.approx(0.5092)       # the LAST sample: the measured interval
    assert dome._parse_top_idle("no cpu line here") is None

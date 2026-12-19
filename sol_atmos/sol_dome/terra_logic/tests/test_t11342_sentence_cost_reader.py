"""T11342 step 5: sentence.cost reads a ment's sentence ledger per belt, session, route and kind.

The framework writes one row per sentence a dome answers (pkg/dome/tests/test_t11342_sentence_cost.py pins the row).
This pins the reader: its tables, its filters, and that a day with no ledger is a failure, never zero cost.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve().parent
PKG = HERE.parents[0] / "pkg"
if str(PKG) not in sys.path:
    sys.path.insert(0, str(PKG))


def _dome_cls():
    spec = importlib.util.spec_from_file_location("atmos_dome_t11342", HERE.parents[0] / "do.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)            # a dome that does not load fails this test; it never skips
    return mod.DomePackDome


def _app(**kw):
    base = {"day": "20261113", "belt": "", "verb": "", "session_id": "", "route": "", "sentence_kind": "", "top": 15}
    base.update(kw)
    return SimpleNamespace(config=SimpleNamespace(**base))


def _row(belt, session, route, kind, cpu, secs, true=True):
    return {"belt": belt, "verb": belt.rsplit("/", 1)[-1], "session_id": session, "route": route, "kind": kind,
            "true": true, "framework_s": secs, "process_cpu_user_s": cpu, "process_cpu_sys_s": 0.0,
            "process_max_rss_mb": 50.0, "at": "2026-11-13T01:00:00.000000Z"}


@pytest.fixture
def ment(tmp_path, monkeypatch):
    d = tmp_path / "_logs" / "sol" / "sentences"
    d.mkdir(parents=True)
    rows = [_row("noument/work/tasks/t.focus", "aaaa-1", "sol_tool", "act", 2.0, 20.0),
            _row("noument/work/tasks/t.focus", "aaaa-1", "sol_tool", "act", 2.5, 24.0),
            _row("noument/common/hooks/do.list", "bbbb-2", "sol", "statement", 0.2, 0.01),
            _row("sysent/domain/signature/sig.show", "aaaa-1", "dome", "statement", 0.2, 0.01, true=False)]
    (d / "20261113.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n{broken\n", encoding="utf-8")
    monkeypatch.setenv("DOME_MENTSPACE_ROOT", str(tmp_path))
    return tmp_path


def test_sentence_cost_reader_sums_per_belt_session_route_and_kind(ment):
    res = _dome_cls()().handle_sentence_cost(_app())
    assert res["success"] is True, res
    d = res["data"]
    assert d["rows_read"] == 5 and d["unreadable"] == 1 and d["rows_matched"] == 4
    assert d["by_belt"][0]["belt"] == "noument/work/tasks/t.focus"
    assert d["by_belt"][0]["count"] == 2 and d["by_belt"][0]["cpu_s_total"] == 4.5
    ses = {s["session_id"]: s for s in d["by_session"]}
    assert ses["aaaa-1"]["count"] == 3 and ses["aaaa-1"]["false"] == 1
    assert {r["route"] for r in d["by_route"]} == {"sol_tool", "sol", "dome"}
    assert {k["kind"]: k["count"] for k in d["by_kind"]} == {"act": 2, "statement": 2}


def test_sentence_cost_reader_filters(ment):
    h = _dome_cls()()
    assert h.handle_sentence_cost(_app(belt="noument/"))["data"]["rows_matched"] == 3
    assert h.handle_sentence_cost(_app(route="dome"))["data"]["rows_matched"] == 1
    assert h.handle_sentence_cost(_app(sentence_kind="act", session_id="aaaa"))["data"]["rows_matched"] == 2
    assert h.handle_sentence_cost(_app(verb="nope"))["success"] is False


def test_sentence_cost_reader_without_a_ledger_is_a_failure_not_zero_cost(ment):
    res = _dome_cls()().handle_sentence_cost(_app(day="20200101"))
    assert res["success"] is False and "nothing was measured" in res["message"]

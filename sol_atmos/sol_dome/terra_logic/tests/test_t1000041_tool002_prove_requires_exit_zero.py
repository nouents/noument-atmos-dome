"""T1000041 (ada, now adament, 7056, 2026-09-04): TOOL002's prove judged a child by its success envelope and ignored
its exit code -- CHILD, INPROC and the outer run_child all accepted a run that printed a success JSON and exited 23.

Held here: each of the three boundaries reads ok only when the envelope succeeds AND the exit is zero; a planted exit
23 under a success envelope reads not ok at each; the green path stays green."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

_TOOL = Path(__file__).resolve().parents[1] / "scripts" / "formulation" / "TOOL002-minfoot-prove.py"


def _tool():
    spec = importlib.util.spec_from_file_location("tool002_t1000041", _TOOL)
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m


def test_t1000041_tool002_prove_requires_exit_zero_outer_runner():
    m = _tool()
    bad = m.run_child("import json, sys; print(json.dumps({'ok': True})); sys.exit(23)")
    assert bad["ok"] is False and bad["child_rc"] == 23, bad
    good = m.run_child("import json; print(json.dumps({'ok': True}))")
    assert good["ok"] is True and good["child_rc"] == 0, good


def test_t1000041_tool002_prove_requires_exit_zero_child(tmp_path):
    m = _tool()
    for code, want in ((23, False), (0, True)):
        target = tmp_path / f"dome_{code}.py"
        target.write_text("import json, sys\nprint(json.dumps({'success': True, 'message': 'planted'}))\n"
                          f"raise SystemExit({code})\n", encoding="utf-8")
        out = m.run_child(m.CHILD, str(m.LIVE), str(target), "planted.scenario")
        assert out["ok"] is want, (code, out)


def test_t1000041_tool002_prove_requires_exit_zero_inproc():
    m = _tool()
    assert m.run_child(m.INPROC, str(m.LIVE))["ok"] is True
    planted = m.INPROC.replace('rc = asyncio.run(d.create_and_run("probe"))',
                               'rc = asyncio.run(d.create_and_run("probe")); rc = 23')
    assert planted != m.INPROC
    assert m.run_child(planted, str(m.LIVE))["ok"] is False

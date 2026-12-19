"""T5673 (POL041): --read_only_call -- a call that can reach only a scenario declared read-only.

A verb that runs commands taken from records (t.queue pre-reads each task's done_check; DEC177 admits a done check by its
flags and its verb name, not by what the target declares) cannot be proved a read by any reader of its code. The
framework can bound it instead: a call carrying --read_only_call is refused before the handler unless the scenario is
declared read_only -- and every read_only declaration is itself checked by the mutation audit (declared_ro_but_writes).
So a marked call is as safe as the declarations, which the audit verifies, and the caller is a read compositionally.
THE RULE these pin: with --read_only_call, a scenario not declared read_only is refused (failure_kind
read_only_call_refused) -- consent words do not unlock it; a declared read passes; without the flag nothing changes;
every parser the framework builds accepts the flag.
Red first: on the pre-change framework a marked call to a writer passes the gate.
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

PKG = Path(__file__).resolve().parents[1] / "pkg"
if str(PKG) not in sys.path:
    sys.path.insert(0, str(PKG))

from dome import Dome  # noqa: E402


def _h(app):
    return {"success": True}


def _dome():
    d = Dome("t5673roc")
    d.add_scenario("x.read", _h, "a declared read", read_only=True)
    d.add_scenario("x.write", _h, "a gated writer", mutating=True)
    d.add_scenario("x.undeclared", _h, "declares nothing")
    return d


def _gate(d, scene, **cfg):
    base = {"yapply": False, "run_mode": "", "read_only_call": False}
    base.update(cfg)
    return d._mutation_gate(d._scenes[scene], SimpleNamespace(config=SimpleNamespace(**base)))


def test_a_marked_call_reaches_a_declared_read():
    assert _gate(_dome(), "x.read", read_only_call=True) is None


def test_a_marked_call_is_refused_by_anything_not_declared_read_only_even_with_consent():
    d = _dome()
    for scene in ("x.write", "x.undeclared"):
        for consent in ({}, {"yapply": True}, {"run_mode": "oprun"}):
            res = _gate(d, scene, read_only_call=True, **consent)
            assert res and res["success"] is False, (scene, consent, res)
            assert res["data"]["failure_kind"] == "read_only_call_refused", res


def test_without_the_mark_nothing_changes():
    d = _dome()
    assert _gate(d, "x.undeclared") is None
    assert _gate(d, "x.write", yapply=True) is None
    assert _gate(d, "x.write")["data"]["failure_kind"] == "needs_yapply"


def test_every_parser_the_framework_builds_accepts_the_flag():
    src = (PKG / "dome" / "__init__.py").read_text(encoding="utf-8")
    assert src.count('parser.add_argument("--read_only_call"') == src.count('parser.add_argument("--run_mode"') == 2

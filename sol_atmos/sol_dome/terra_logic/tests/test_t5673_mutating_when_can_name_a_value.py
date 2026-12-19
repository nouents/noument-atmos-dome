"""T5673 s008 (POL041 R3, J222): a verb whose WRITING is a value of one argument is gated on that value.

j.run writes only at --mode=tmprun|oprun: dryrun (the default) evaluates and executes nothing. mutating_when named
only ARGUMENTS -- gated whenever the argument is given -- so `mutating_when=("mode",)` would refuse the free
dryrun evaluation, and preview=True would make the help say "without it: refused" of a call that is not. An entry
`arg=v1|v2` now gates when the argument's value is one of those, before the handler, declared where do.list and the
audit read it. A plain `arg` entry keeps its meaning (the control).
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

PKG = Path(__file__).resolve().parents[1] / "pkg"
if str(PKG) not in sys.path:
    sys.path.insert(0, str(PKG))

from dome import Dome  # noqa: E402


def _h(app):
    return {"success": True}


def _dome():
    d = Dome("t5673mw")
    d.add_scenario("x.run", _h, "writes at mode=tmprun|oprun", mutating_when=("mode=tmprun|oprun",))
    d.add_scenario("x.auth", _h, "writes when --authority is given", mutating_when=("authority",))
    return d


def _gate(d, scene, **cfg):
    return d._mutation_gate(d._scenes[scene], SimpleNamespace(config=SimpleNamespace(**cfg)))


@pytest.mark.parametrize("mode", ["oprun", "tmprun", " oprun "])
def test_a_writing_value_without_consent_is_refused(mode):
    res = _gate(_dome(), "x.run", mode=mode)
    assert res is not None and res["data"]["failure_kind"] == "needs_yapply", res


@pytest.mark.parametrize("cfg", [{"mode": "dryrun"}, {"mode": ""}, {}])
def test_any_other_value_is_a_free_read(cfg):
    assert _gate(_dome(), "x.run", **cfg) is None


def test_a_writing_value_with_consent_passes():
    assert _gate(_dome(), "x.run", mode="oprun", yapply=True) is None


def test_a_plain_argument_entry_keeps_its_meaning():
    d = _dome()
    assert _gate(d, "x.auth", authority="a@b")["data"]["failure_kind"] == "needs_yapply"
    assert _gate(d, "x.auth") is None


@pytest.mark.parametrize("entry", ["mode=", "=oprun", "mode=|"])
def test_an_unreadable_entry_refuses_to_register(entry):
    with pytest.raises(ValueError):
        Dome("t5673bad").add_scenario("x.bad", _h, "bad", mutating_when=(entry,))


def test_the_help_names_the_writing_values():
    text = _dome().consent_help(["-x", "x.run"])
    assert "gated (only with --mode=tmprun|oprun)" in text, text

"""T5673 (POL041, L172): an alias is the same verb under another name, so it carries its target's consent gate.

MEASURED 2026-10-06 (s024): add_scenario_alias built the alias as its own scene and copied only read_only, so none of
the target's consent declarations came across -- mutating, preview_via, mutating_when, run_mode_consent,
consent_exempt, effect -- and the alias handler calls the target's handler directly. A gate is indexed by the scene it
is given, so the alias NAME was unguarded: `task.update` (alias of the gated t.update), `task.cancel`, `note.create`,
`inbox.seen` wrote with no consent word while their canonical names refused. The mutation audit could not see it either:
aliases are registered inside the framework, not by a literal add_scenario.

THE RULE these pin: the alias scene carries the target's consent attributes, so _mutation_gate decides an alias call
exactly as it decides the target call; the handler is not wrapped twice (a preview_via target's registered handler is
already the wrapper).
Red first: on the pre-change framework the alias of a mutating=True target passes the gate without consent.
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

PKG = Path(__file__).resolve().parents[1] / "pkg"
if str(PKG) not in sys.path:
    sys.path.insert(0, str(PKG))

from dome import Dome  # noqa: E402

CALLS = []


def _h(app):
    CALLS.append(bool(getattr(app.config, "dry_run", False)))
    return {"success": True, "message": "ran"}


def _dome():
    d = Dome("t5673alias")
    d.add_scenario("x.write", _h, "always writes", mutating=True)
    d.add_scenario("x.preview", _h, "writes unless --dry_run", preview_via="dry_run")
    d.add_scenario("x.when", _h, "writes when --set is given", mutating_when=("set",))
    d.add_scenario("x.mode", _h, "complex verb", run_mode_consent=True)
    d.add_scenario("x.exempt", _h, "its call is its consent", consent_exempt="POL041-Q7")
    d.add_scenario("x.read", _h, "reads", read_only=True)
    for target in ("x.write", "x.preview", "x.when", "x.mode", "x.exempt", "x.read"):
        d.add_scenario_alias("old." + target, target, read_only=d._scenes[target].read_only)
    return d


def _gate(d, scene, **cfg):
    return d._mutation_gate(d._scenes[scene], SimpleNamespace(config=SimpleNamespace(**cfg)))


@pytest.mark.parametrize("attr", ["mutating", "preview", "preview_via", "mutating_when", "run_mode_consent",
                                  "consent_exempt", "effect"])
def test_the_alias_scene_carries_each_consent_attribute(attr):
    d = _dome()
    for target in ("x.write", "x.preview", "x.when", "x.mode", "x.exempt", "x.read"):
        assert getattr(d._scenes["old." + target], attr) == getattr(d._scenes[target], attr), (target, attr)


def test_the_alias_of_a_mutating_verb_is_refused_without_consent_like_its_target():
    d = _dome()
    for name in ("x.write", "old.x.write"):
        res = _gate(d, name, yapply=False, run_mode="")
        assert res and res["success"] is False and res["data"]["failure_kind"] == "needs_yapply", (name, res)
        assert _gate(d, name, yapply=True, run_mode="") is None, name
        assert _gate(d, name, yapply=False, run_mode="oprun") is None, name


def test_the_alias_of_a_conditional_writer_is_free_on_a_plain_read_and_gated_on_the_writing_argument():
    d = _dome()
    assert _gate(d, "old.x.when", yapply=False, run_mode="", set="") is None
    res = _gate(d, "old.x.when", yapply=False, run_mode="", set="v")
    assert res and res["data"]["failure_kind"] == "needs_yapply", res


def test_the_alias_of_a_preview_via_verb_previews_once_without_consent():
    d = _dome()
    CALLS.clear()
    assert _gate(d, "old.x.preview", yapply=False, run_mode="") is None
    res = asyncio.run(d._scenes["old.x.preview"].handler(SimpleNamespace(config=SimpleNamespace(
        yapply=False, run_mode="", dry_run=False))))
    assert CALLS == [True], CALLS                         # the target's wrapper set its preview flag, once
    assert "PREVIEW" in str(res.get("message")), res


def test_the_alias_of_an_exempt_verb_and_of_a_read_stay_ungated():
    d = _dome()
    assert _gate(d, "old.x.exempt", yapply=False, run_mode="") is None
    assert _gate(d, "old.x.read", yapply=False, run_mode="") is None

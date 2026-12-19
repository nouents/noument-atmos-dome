"""T6323 (knowent 216a): --yapply's help states THIS verb's consent, from the same source do.list reads.

WHY (measured 2026-09-29). `sol knowent/work/tasks/t.ensure --help` printed "a scenario that changes state acts ONLY
with --yapply; without it, it previews and changes nothing (T5625)". knowent read that as t.ensure's contract and
reasoned that a bare call only previews. t.ensure is undeclared (do.list consent = undeclared) and writes on a bare
call. The line is registered ONCE per dome -- when the first gated scenario is added -- so every scenario of the dome
printed it, gated or not: a help surface stating a convention as if it were the verb's behaviour (L173).

Now the Dome resolves the scenario named on the command line and renders the help from scene_consent(), which feeds
do.list. Where no scenario resolves, the text says only what holds for every verb.
"""
from __future__ import annotations

import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1] / "pkg"
if str(PKG) not in sys.path:
    sys.path.insert(0, str(PKG))

from dome import Dome  # noqa: E402


def _h(app):
    return {"success": True}


def _dome():
    d = Dome("t6323")
    d.add_scenario("x.write", _h, "a gated write", mutating=True)
    d.add_scenario("x.plain", _h, "neither read-only nor gated")
    d.add_scenario("x.read", _h, "a read", read_only=True)
    d.add_scenario("x.prev", _h, "previews without consent", preview_via="dry_run")
    return d


def test_an_undeclared_verb_says_a_bare_call_may_write():
    text = _dome().consent_help(["-x", "x.plain", "--help"])
    assert "undeclared" in text and "may WRITE" in text, text
    assert "acts ONLY with --yapply" not in text, text


def test_a_gated_verb_says_it_is_gated():
    text = _dome().consent_help(["--scene", "x.write", "--help"])
    assert "gated" in text and "x.write" in text, text


def test_a_preview_verb_says_what_it_does_without_consent():
    text = _dome().consent_help(["--scene=x.prev", "--help"])
    assert "PREVIEW" in text, text


def test_a_read_only_verb_says_consent_changes_nothing():
    text = _dome().consent_help(["-x", "x.read"])
    assert "read-only" in text, text


def test_no_resolvable_verb_gets_only_what_is_true_of_every_verb():
    for argv in ([], ["--help"], ["-x", "x.unknown"]):
        text = _dome().consent_help(argv)
        assert "acts ONLY with --yapply" not in text and "do.list" in text, (argv, text)


def test_the_registered_default_no_longer_claims_every_verb_is_gated():
    d = _dome()
    assert "acts ONLY with --yapply; without it, it previews" not in d._args["yapply"]["help"], d._args["yapply"]

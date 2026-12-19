"""T9595 (2026-10-28): a gated verb that computes its own preview says so in its consent detail.

scene_consent reported every mutating verb without preview_via as "refused: needs_yapply, nothing done". A verb
declared preview=True is not refused: _mutation_gate calls its handler on a bare call, and the handler holds back.
The contract stated a refusal that never happens -- for every such verb (raeschent's 31, ccred's 18).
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
    d = Dome("t9595")
    d.add_scenario("x.write", _h, "a gated write that cannot preview", mutating=True)
    d.add_scenario("x.preview", _h, "a gated write whose handler previews a bare call", mutating=True, preview=True)
    d.add_scenario("x.via", _h, "a gated write that previews through its own flag", preview_via="dry_run")
    return d


def _detail(name):
    d = _dome()
    return d.scene_execution_contract(d._scenes[name])


def test_a_preview_verb_reads_yapply():
    assert _detail("x.preview")["consent"] == "yapply"


def test_a_preview_verb_names_its_preview_not_a_refusal():
    without = _detail("x.preview")["consent_detail"]["without"]
    assert "refused" not in without, without
    assert "PREVIEW" in without and "nothing written" in without, without


def test_a_verb_that_cannot_preview_is_still_refused():
    assert _detail("x.write")["consent_detail"]["without"] == "refused: needs_yapply, nothing done"


def test_preview_via_keeps_its_own_flag():
    assert _detail("x.via")["consent_detail"]["without"] == "PREVIEW through --dry_run, nothing written"

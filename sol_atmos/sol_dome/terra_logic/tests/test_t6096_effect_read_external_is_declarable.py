"""T6096 (POL041 Q6): the dome framework accepts effect='read_external' as a verb's declaration.

WHY. The mutation audit (canon) now reads effect='read_external' as ok for a verb POL041 Q6 names and that reaches no
write. The declaration has to be REGISTRABLE first: add_scenario had an explicit signature, so effect= raised a
TypeError and no owner could declare an effect-free external read at all. consent_exempt is the retired form (R3).

The framework only accepts and reports the declaration. It never gates on it, and it refuses the two meaningless
shapes: an unknown effect, and a verb that declares itself both a read and a writer.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parents[1] / "pkg"
if str(PKG) not in sys.path:
    sys.path.insert(0, str(PKG))

from dome import Dome  # noqa: E402


def _h(app):
    return {"success": True}


def test_effect_read_external_is_accepted_and_reported_as_a_read():
    d = Dome("t6096")
    d.add_scenario("x.status", _h, "an effect-free external read", effect="read_external")
    consent, detail = d.scene_consent(d._scenes["x.status"])
    assert consent == "none", (consent, detail)
    assert detail.get("effect") == "read_external", detail
    text = d.consent_help(["-x", "x.status", "--help"])
    assert "external read" in text and "--yapply changes nothing" in text, text


def test_an_unknown_effect_is_refused():
    d = Dome("t6096")
    with pytest.raises(ValueError):
        d.add_scenario("x.bad", _h, "", effect="read_internal")


def test_a_read_that_also_declares_itself_a_writer_is_refused():
    d = Dome("t6096")
    with pytest.raises(ValueError):
        d.add_scenario("x.both", _h, "", effect="read_external", mutating=True)


def test_no_effect_changes_nothing_for_existing_verbs():
    d = Dome("t6096")
    d.add_scenario("x.plain", _h, "neither read-only nor gated")
    assert d.scene_consent(d._scenes["x.plain"])[0] == "undeclared"

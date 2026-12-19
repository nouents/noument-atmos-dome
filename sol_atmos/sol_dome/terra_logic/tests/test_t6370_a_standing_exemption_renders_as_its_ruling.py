"""T6370 (raeschent 95cd): an exemption the operator has ruled STANDING is presented as that ruling.

The operator, 2026-09-29T21:38:23Z (AskUserQuestion in raeschent's session 6bba8bd6, read from the log): "no need of
yapply for comm". Recorded as POL041 Q7-comm-needs-no-yapply; ccomm say/send/ask/prove and the send's transport steps
declare consent_exempt="POL041-Q7". Before this, every consent_exempt rendered as "a retired form" -- true of Q2 and
Q5 (SE038, 2026-09-25), false of a ruling the operator has just made standing. Q5 (the commit lane) stays retired.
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
    d = Dome("t6370")
    d.add_scenario("x.send", _h, "comm", consent_exempt="POL041-Q7")
    d.add_scenario("x.commit", _h, "commit lane", consent_exempt="POL041-Q5")
    d.add_scenario("x.legacy", _h, "legacy messaging form", consent_exempt="POL041-Q2")
    return d


def test_a_standing_exemption_names_the_operators_ruling():
    text = _dome().consent_help(["-x", "x.send"])
    assert "standing ruling" in text and "no need of yapply for comm" in text, text
    assert "retired form" not in text, text


def test_its_consent_detail_says_standing():
    d = _dome()
    consent, detail = d.scene_consent(d._scenes["x.send"])
    assert consent == "exempt" and detail.get("standing") is True and "retired_form" not in detail, detail


def test_the_retired_rulings_stay_retired():
    d = _dome()
    for verb in ("x.commit", "x.legacy"):
        text = d.consent_help(["-x", verb])
        assert "retired form" in text and "standing" not in text, (verb, text)


def test_q8_the_schedule_binding_is_a_standing_ruling():
    """DEC229 r2 (the operator, 2026-09-29T22:34:29Z): a bound schedule is its fires' standing consent."""
    d = Dome("t6370q8")
    d.add_scenario("x.fire", _h, "fire lane", consent_exempt="POL041-Q8")
    text = d.consent_help(["-x", "x.fire"])
    assert "standing ruling" in text and "fires' consent" in text and "retired form" not in text, text

"""T6359 (raeschent 089d): every parser path that adds --yapply states THIS verb's consent.

WHY (measured 2026-09-29 21:20Z). `sol raeschent/common/ccomm/icomm.say --help` printed "POL041 consent: act, not preview
(framework-level)". raeschent ran say without --yapply expecting a preview; it delivered msg-20260929-212019-
raeschent-10bf, because say is consent_exempt (POL041-Q2) and acts on every call. T6323 rendered the help from
scene_consent only where the dome registers --yapply itself (a gated verb exists); a dome with no gated verb got the
flag from the framework's two parser fallbacks (Kernel.run, Argumenter.parse_arguments) with the fixed string -- the
case beside the one T6323 fixed (L170). Here: a dome with an exempt and an undeclared verb, NO gated one, --help
through both paths.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parents[1] / "pkg"
if str(PKG) not in sys.path:
    sys.path.insert(0, str(PKG))

from dome import Dome, Kernel  # noqa: E402


def _h(app):
    return {"success": True}


def _dome():
    d = Dome("t6359")
    d.add_scenario("x.say", _h, "messaging, exempt", consent_exempt="POL041-Q2")
    d.add_scenario("x.plain", _h, "undeclared")
    assert "yapply" not in d._args        # the fallback path is the one under test
    return d


def _help(monkeypatch, capsys, argv, via):
    monkeypatch.setattr(sys, "argv", ["prog", *argv, "--help"])
    d = _dome()
    try:                                   # argparse exits on --help; the Dome entry prints it and returns 0
        if via == "kernel_run":
            Kernel.run(d)                  # the Kernel parser (fallback site 1)
        else:
            d.run()                        # create_and_run -> Argumenter.parse_arguments (fallback site 2)
    except SystemExit:
        pass
    out = " ".join(capsys.readouterr().out.split())
    assert "--yapply" in out, out          # the help was actually rendered, not an empty capture
    return out


@pytest.mark.parametrize("via", ["kernel_run", "dome_run"])
def test_an_exempt_verb_says_it_acts_without_consent(monkeypatch, capsys, via):
    out = _help(monkeypatch, capsys, ["-x", "x.say"], via)
    assert "ACTS WITHOUT consent" in out, out
    assert "act, not preview" not in out, out


@pytest.mark.parametrize("via", ["kernel_run", "dome_run"])
def test_an_undeclared_verb_says_a_bare_call_may_write(monkeypatch, capsys, via):
    out = _help(monkeypatch, capsys, ["-x", "x.plain"], via)
    assert "may WRITE" in out and "act, not preview" not in out, out

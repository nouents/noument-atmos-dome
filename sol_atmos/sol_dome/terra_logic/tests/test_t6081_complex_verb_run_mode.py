"""T6081 (grazient 8710 row 3; POL041 R2, R3, Q4, Q9): a procedurally complex verb declares that its consent is its run mode.

POL041 R2: a complex verb takes --run_mode=dryrun|tmprun|oprun. dryrun reports only; tmprun writes only under _tmp/
(Q9: consent for writes confined to the run's own storage root); oprun is the operational run and the consent to act
live; no mode means a preview; --yapply on a complex verb means oprun. Q4: an authorized opmode run IS an oprun.

No declaration said so. mutating=True demanded --yapply even for a dryrun; mutating_when (value form since T5673)
gates tmprun too; so canon's own W executors (w.steps.run, w.application.run) and grazient's produce.workflow.run sat
ungated in the audit's eyes. run_mode_consent declares it, and the framework does the R2 normalization once:
  - the mode words are the ontoterms; the W layer's drymode|tmpmode|opmode map onto them (DoD 4), and the verb gets its
    OWN spelling ('ontoterm' -> dryrun|tmprun|oprun, 'wmode' -> drymode|tmpmode|opmode);
  - no mode and no --yapply is dryrun (the preview); --yapply with no mode is oprun; an explicit mode wins;
  - a word that is neither is refused before the handler ('uprun' was a misspelling, never consent).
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
    d = Dome("t6081rm")
    d.add_scenario("x.onto", _h, "a complex verb in the ontoterms", run_mode_consent=True)
    d.add_scenario("x.w", _h, "a W executor in the W words", run_mode_consent="wmode")
    return d


def _gate(d, scene, **cfg):
    conf = SimpleNamespace(**cfg)
    res = d._mutation_gate(d._scenes[scene], SimpleNamespace(config=conf))
    return res, conf


def test_complex_verb_run_mode_the_contract_names_the_run_mode():
    d = _dome()
    for name in ("x.onto", "x.w"):
        c = d.scene_execution_contract(d._scenes[name])
        assert c["consent"] == "run_mode", c
        det = c["consent_detail"]
        assert "--run_mode=oprun" in det["forms"] and "--yapply" in det["forms"], det
        assert det["without"].startswith("dryrun"), det


@pytest.mark.parametrize("scene,expect", [("x.onto", "dryrun"), ("x.w", "drymode")])
def test_complex_verb_run_mode_no_mode_is_the_preview(scene, expect):
    res, conf = _gate(_dome(), scene)
    assert res is None and conf.run_mode == expect


@pytest.mark.parametrize("scene,expect", [("x.onto", "oprun"), ("x.w", "opmode")])
@pytest.mark.parametrize("yapply", [True, "true"])
def test_complex_verb_run_mode_yapply_without_a_mode_is_oprun(scene, expect, yapply):
    res, conf = _gate(_dome(), scene, yapply=yapply)
    assert res is None and conf.run_mode == expect


@pytest.mark.parametrize("given,onto,wmode", [
    ("dryrun", "dryrun", "drymode"), ("tmprun", "tmprun", "tmpmode"), ("oprun", "oprun", "opmode"),
    ("drymode", "dryrun", "drymode"), ("tmpmode", "tmprun", "tmpmode"), ("opmode", "oprun", "opmode"),
    (" OpRun ", "oprun", "opmode"),
])
def test_complex_verb_run_mode_words_map_to_the_verbs_own_spelling(given, onto, wmode):
    d = _dome()
    assert _gate(d, "x.onto", run_mode=given)[1].run_mode == onto
    assert _gate(d, "x.w", run_mode=given)[1].run_mode == wmode


def test_complex_verb_run_mode_an_explicit_mode_wins_over_yapply():
    res, conf = _gate(_dome(), "x.w", run_mode="tmprun", yapply=True)
    assert res is None and conf.run_mode == "tmpmode"


@pytest.mark.parametrize("word", ["uprun", "live", "apply"])
def test_complex_verb_run_mode_an_unknown_word_is_refused(word):
    res, _ = _gate(_dome(), "x.onto", run_mode=word)
    assert res is not None and res["success"] is False
    assert res["data"]["failure_kind"] == "run_mode_unknown", res


@pytest.mark.parametrize("extra", [{"mutating": True}, {"preview": True}, {"mutating_when": ("mode",)},
                                   {"read_only": True}, {"effect": "read_external"}])
def test_complex_verb_run_mode_does_not_combine_with_another_consent(extra):
    with pytest.raises(ValueError):
        Dome("t6081bad").add_scenario("x.bad", _h, "bad", run_mode_consent=True, **extra)


def test_complex_verb_run_mode_an_unknown_spelling_refuses_to_register():
    with pytest.raises(ValueError):
        Dome("t6081bad2").add_scenario("x.bad", _h, "bad", run_mode_consent="wmodes")


def test_complex_verb_run_mode_the_help_says_the_run_mode_is_the_consent():
    text = _dome().consent_help(["-x", "x.onto"])
    assert "run mode" in text and "oprun" in text, text


def test_complex_verb_run_mode_a_plain_verb_is_untouched():
    d = _dome()
    d.add_scenario("x.write", _h, "a gated write", mutating=True)
    res, conf = _gate(d, "x.write")
    assert res is not None and res["data"]["failure_kind"] == "needs_yapply"
    assert not hasattr(conf, "run_mode")


@pytest.mark.parametrize("cfg,source", [({}, "default"), ({"yapply": True}, "yapply"),
                                        ({"run_mode": "tmpmode"}, "given"), ({"run_mode": "oprun", "yapply": True}, "given")])
def test_complex_verb_run_mode_the_verb_is_told_where_its_mode_came_from(cfg, source):
    # WE001 spawns a step-shaped W's command (w.steps.run) with NO --run_mode and exports the engine's mode in its
    # environment; the verb must be able to tell a mode the caller chose from one the framework filled in.
    res, conf = _gate(_dome(), "x.w", **cfg)
    assert res is None and conf.run_mode_source == source

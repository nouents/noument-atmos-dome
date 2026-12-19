"""T5960 (2026-09-27): --run_mode=oprun is consent, so a handler that reads cfg.yapply must see it.

2509798b0 made every dome ACCEPT --run_mode=oprun, and the consent gate honours it. But 3693 handler
reads of cfg.yapply across the fleet (sysent's wall.relayout and wall.nonce.prove among them) saw False,
PREVIEWED, and returned success. An opmode W step whose act was such a scenario passed with nothing done:
the flows engine gives opmode acts --run_mode=oprun.

Failing directions: oprun reaching a handler as a preview; anything but oprun becoming consent
('uprun' is the known misspelling); a dome's own W-mode run_mode rewritten; a string-typed yapply
turned into a bool its handler does not compare against."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import dome  # noqa: E402
from dome import Kernel  # noqa: E402


def _ns(**kw):
    return argparse.Namespace(**kw)


def test_oprun_sets_yapply_where_the_framework_owns_run_mode():
    args = dome._oprun_sets_yapply(_ns(run_mode="oprun", yapply=False), framework_run_mode=True)
    assert args.yapply is True


def test_nothing_but_oprun_is_consent():
    for mode in ("", "uprun", "opmode", "tmprun", "drymode"):
        args = dome._oprun_sets_yapply(_ns(run_mode=mode, yapply=False), framework_run_mode=True)
        assert args.yapply is False, mode


def test_a_domes_own_run_mode_keeps_its_meaning():
    args = dome._oprun_sets_yapply(_ns(run_mode="oprun", yapply=False), framework_run_mode=False)
    assert args.yapply is False


def test_a_string_typed_yapply_stays_a_string():
    args = dome._oprun_sets_yapply(_ns(run_mode="oprun", yapply="false"), framework_run_mode=True)
    assert args.yapply == "true"


def test_the_cli_hands_oprun_to_the_handler_as_consent(monkeypatch):
    seen = []
    k = Kernel(name="t5960")

    def act(app):
        seen.append(getattr(app.config, "yapply", None))
        return {"success": True, "message": "acted" if getattr(app.config, "yapply", False) else "preview"}

    k.add_scenario("x.act", act, "acts only with consent")
    monkeypatch.setattr(sys, "argv", ["t5960", "-x", "x.act", "--run_mode=oprun"])
    k.run()
    assert seen == [True], f"the handler saw {seen!r}: oprun reached it as a preview"

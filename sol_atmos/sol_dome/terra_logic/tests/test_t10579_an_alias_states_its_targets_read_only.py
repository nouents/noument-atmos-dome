"""T10579: an alias states its target's read_only, unless its caller says otherwise.

MEASURED 2026-11-04 ~02:00Z by raeschent (msg-20261104-015748-raeschent-14cb), confirmed by noument in the code:
add_scenario_alias declared `read_only: bool = True` and passed that default to add_scenario, never reading the
target's read_only; T5673 then copied the target's consent attributes. So every alias of a writer was served
read_only=True together with consent 'yapply' -- in Papyrus, docscan.deploy, docscan.serve, docscan.stats and
docscan.verify.usecase, whose targets serve read_only=False. A reader that routes by read_only (sol_read against
sol_act) is told a writer reads.

THE RULE these pin: with no read_only passed, the alias scene's read_only is its target's; a caller that passes one
explicitly keeps it. Red first: on the pre-change framework the alias of a writer reads read_only=True.
"""
from __future__ import annotations

import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1] / "pkg"
if str(PKG) not in sys.path:
    sys.path.insert(0, str(PKG))

from dome import Dome  # noqa: E402


def _h(app):
    return {"success": True, "message": "ran"}


def _dome():
    d = Dome("t10579alias")
    d.add_scenario("x.write", _h, "writes", read_only=False, mutating=True)
    d.add_scenario("x.read", _h, "reads", read_only=True)
    return d


def test_an_alias_of_a_writer_is_not_served_read_only():
    d = _dome()
    d.add_scenario_alias("old.write", "x.write")
    assert d._scenes["old.write"].read_only is False


def test_an_alias_of_a_reader_stays_read_only():
    d = _dome()
    d.add_scenario_alias("old.read", "x.read")
    assert d._scenes["old.read"].read_only is True


def test_an_explicit_read_only_from_the_caller_is_kept():
    d = _dome()
    d.add_scenario_alias("old.write.ro", "x.write", read_only=True)
    d.add_scenario_alias("old.read.rw", "x.read", read_only=False)
    assert d._scenes["old.write.ro"].read_only is True
    assert d._scenes["old.read.rw"].read_only is False

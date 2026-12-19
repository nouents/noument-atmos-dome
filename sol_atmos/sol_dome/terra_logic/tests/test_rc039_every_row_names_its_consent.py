"""Every scenario row names its consent gate before the call (RC039 check 3; knowent e518 X3; N6718).

RED-FIRST, 2026-09-26. N6718 measured the cause of a double send: ccomm send was consent_exempt (POL041-Q2) and no
surface a caller reads BEFORE calling showed it -- the generic --yapply help said "act, not preview" for every dome,
do.list rows carried no gate, and the only preview was an environment variable absent from --help. The operator's
direction (SE038): consent is the ontoterms only, --yapply for a simple verb and --run_mode for a complex one.
scene_execution_contract() feeds every do.list, do.scenarios and describe row, so the gate is derived there, once,
from what the Scene declares -- never typed by hand beside it.
  yapply     the framework gate: acts only with --yapply (or --run_mode=oprun); `only_when` for mutating_when
  none       declared read-only
  exempt     a POL041 ruling exempts it -- a retired form under the operator's 2026-09-25 ruling; shown so it is seen
  undeclared neither read-only nor gated: whether it writes is the mutation audit's to read, and the row says so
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
    d = Dome("rc039")
    d.add_scenario("x.read", _h, "a read", read_only=True)
    d.add_scenario("x.write", _h, "a gated write", mutating=True)
    d.add_scenario("x.set", _h, "writes only with --set", mutating_when=("set",))
    d.add_scenario("x.exempt", _h, "an exempt send", consent_exempt="POL041-Q2")
    d.add_scenario("x.plain", _h, "neither")
    return d


def test_the_contract_names_each_gate():
    d = _dome()
    c = {n: d.scene_execution_contract(s)["consent"] for n, s in d._scenes.items() if n.startswith("x.")}
    assert c == {"x.read": "none", "x.write": "yapply", "x.set": "yapply", "x.exempt": "exempt",
                 "x.plain": "undeclared"}, c


def test_the_detail_says_when_and_why():
    d = _dome()
    det = {n: d.scene_execution_contract(s)["consent_detail"] for n, s in d._scenes.items() if n.startswith("x.")}
    assert det["x.set"]["only_when"] == ["set"]
    assert "--yapply" in det["x.write"]["forms"] and "--run_mode=oprun" in det["x.write"]["forms"]
    assert det["x.exempt"]["ruling"] == "POL041-Q2" and det["x.exempt"]["acts_without_consent"] is True


def test_every_described_row_carries_it():
    rows = {r["name"]: r for r in _dome().self_describe()["scenarios"]}
    for name in ("x.read", "x.write", "x.set", "x.exempt", "x.plain"):
        assert "consent" in rows[name]["execution_contract"], name

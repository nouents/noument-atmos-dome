#!/usr/bin/env python3
"""R10 probe — entanglement uniqueness census (POL036, the dome runtime formulation).

THE INVARIANT. Exactly ONE physical `sol_atmos` exists in a solar root — the
custodian's — and every other mentspace reaches it through the relative symlink
`../noument/sol_atmos`. A second physical copy is a deployed tier (forbidden,
DEC091 "resurrection is a violation"); a wrong or absent link is a ment whose
runtime is dark or foreign.

WHY THIS PROBE EXISTS (born 2026-09-07, session 34f4cdbc). The custodian
herself sampled five sisters' pack files, saw five identical hashes, and
reported five *conformant vendored copies*. There were no copies: one inode
answered through five symlinks — L178's shape, committed by the instrument's
own author. An invariant this load-bearing cannot rest on sampling plus
inference; it gets a census that names every mentspace and classifies every
link, and refuses to answer from a root it cannot read (C174: a clean zero
from an unvalidated instrument is not evidence).

VERDICT SEMANTICS. green requires: >=1 mentspace beside the custodian (a
census of one is not a census — refuse), zero anomalies. Any REALDIR (vendored
copy), FOREIGN link (points elsewhere), ABSENT, or unreadable entry is red.
Exit 0 green, 2 red, 3 refusal.

FALSIFICATION. --self-test builds a sandbox root (one custodian, one correct
symlink, one vendored REALDIR copy, one foreign link) and requires the census
to go RED naming both offenders, then a clean sandbox to go GREEN. The seeded
red was observed before this probe was first trusted (DEC103).
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

CUSTODIAN = "noument"
CANONICAL_TARGET = f"../{CUSTODIAN}/sol_atmos"


def census(solar_root: Path) -> dict:
    solar_root = Path(solar_root)
    if not solar_root.is_dir():
        return {"verdict": "refusal", "reason": f"solar root unreadable: {solar_root}"}
    custodian_atmos = solar_root / CUSTODIAN / "sol_atmos"
    rows, anomalies = [], []
    if not custodian_atmos.is_dir() or custodian_atmos.is_symlink():
        anomalies.append({"ment": CUSTODIAN, "state": "CUSTODIAN_COPY_MISSING_OR_LINKED"})
    for entry in sorted(solar_root.iterdir()):
        if not entry.is_dir() or entry.name == CUSTODIAN:
            continue
        if not (entry / "sol_common").exists():
            continue  # not a mentspace
        atmos = entry / "sol_atmos"
        if atmos.is_symlink():
            target = os.readlink(atmos)
            state = "canonical" if target == CANONICAL_TARGET else f"FOREIGN:{target}"
        elif atmos.is_dir():
            state = "REALDIR"
        elif not atmos.exists():
            state = "ABSENT"
        else:
            state = "UNREADABLE"
        rows.append({"ment": entry.name, "state": state})
        if state != "canonical":
            anomalies.append({"ment": entry.name, "state": state})
    if len(rows) < 1:
        return {"verdict": "refusal", "reason": "census of zero non-custodian mentspaces — root is not a fleet root",
                "root": str(solar_root)}
    return {
        "verdict": "red" if anomalies else "green",
        "root": str(solar_root),
        "mentspaces": len(rows),
        "canonical_symlinks": sum(1 for r in rows if r["state"] == "canonical"),
        "anomalies": anomalies,
    }


def self_test() -> int:
    with tempfile.TemporaryDirectory(prefix="form-census-") as td:
        root = Path(td)
        # custodian with a real sol_atmos
        (root / CUSTODIAN / "sol_atmos").mkdir(parents=True)
        (root / CUSTODIAN / "sol_common").mkdir()
        # correct sister
        (root / "menta" / "sol_common").mkdir(parents=True)
        os.symlink(CANONICAL_TARGET, root / "menta" / "sol_atmos")
        # vendored copy (the violation this probe exists for)
        (root / "mentb" / "sol_common").mkdir(parents=True)
        (root / "mentb" / "sol_atmos").mkdir()
        # foreign link
        (root / "mentc" / "sol_common").mkdir(parents=True)
        os.symlink("../mentb/sol_atmos", root / "mentc" / "sol_atmos")
        red = census(root)
        offenders = {a["ment"] for a in red["anomalies"]}
        assert red["verdict"] == "red" and offenders == {"mentb", "mentc"}, red
        # repair both offenders and add a fourth correct sister: green
        (root / "mentb" / "sol_atmos").rmdir()
        os.symlink(CANONICAL_TARGET, root / "mentb" / "sol_atmos")
        os.remove(root / "mentc" / "sol_atmos")
        os.symlink(CANONICAL_TARGET, root / "mentc" / "sol_atmos")
        (root / "mentd" / "sol_common").mkdir(parents=True)
        os.symlink(CANONICAL_TARGET, root / "mentd" / "sol_atmos")
        green = census(root)
        assert green["verdict"] == "green" and green["canonical_symlinks"] == 4, green
        # empty root refuses rather than passing clean (C174)
        lone = root / "lonely"
        (lone / CUSTODIAN / "sol_atmos").mkdir(parents=True)
        (lone / CUSTODIAN / "sol_common").mkdir()
        ref = census(lone)
        assert ref["verdict"] == "refusal", ref
        print(json.dumps({"self_test": "pass", "seeded_red": red["anomalies"], "green_after_repair": True,
                          "empty_root_refuses": True}))
        return 0


def main(argv: list) -> int:
    if "--self-test" in argv:
        return self_test()
    root = None
    for i, a in enumerate(argv):
        if a == "--solar_root" and i + 1 < len(argv):
            root = Path(argv[i + 1])
    if root is None:
        root = Path(__file__).resolve().parents[4].parent  # <ment>/sol_atmos/... -> solar
    out = census(root)
    print(json.dumps(out, indent=2))
    return {"green": 0, "red": 2}.get(out["verdict"], 3)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

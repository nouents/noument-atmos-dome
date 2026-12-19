#!/usr/bin/env python3
"""POL036 board runner — `pkg.verify --board=formulation` (T3690).

THE CONTRACT (POL036 method laws, executed not described):
  law 1  the record is the manifest: rows are read from POL036 and executed by
         their `probe_exec` bindings; a row without one reports UNRUN.
  law 2  observed red before trusted green: a row whose red_demonstration is
         not instance-observed reports its measurement under UNFALSIFIED,
         listed apart — never folded into green.
  law 3  bonded verdicts: every receipt stamps the record sha256, repo commit,
         and seat identity.
  law 4  UNRUN is never green; an unreadable subject refuses (C174).
  law 7  bond drift refuses: if the latest receipt's record sha differs from
         the record on disk, the run refuses unless --rebond re-bonds it —
         so the board cannot drift out from under its own verdicts.

Rows red on the board are graded: red_declared when the record's
current_deltas_owned names the row (the board admitting its own reds is the
point), red_breach otherwise — and any breach makes the overall verdict
"breached".

Seams for falsification (C177 — never test a guard on live substrate):
record_path and receipts_dir are injectable; the self-test drives a scratch
record through bond, drift-refusal, rebond, red-detection and green paths.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import yaml

_HERE = Path(os.path.abspath(__file__))
_DOME_ROOT = _HERE.parents[2]              # sol_atmos/sol_domepack
_MENTSPACE = _HERE.parents[4]              # the custodian mentspace root
DEFAULT_RECORD = _MENTSPACE / ("sol_common/sol_policies/terra_data/records/"
    "POL036-dome-runtime-formulation-the-invariant-board-and-its-standing-verification-20260907.yaml")
DEFAULT_RECEIPTS = _DOME_ROOT / "terra_data/records/package/formulation-runs"
# T5665 (DEC191): the condition audit and the tools it runs are this dome's own (scripts/formulation), moved from J179's
# tools/; the contract they audit is package/formulation-contract/J179-contract.yaml. _TOOL014 (TOOL014-seal) was
# declared here and never used -- removed.
_TOOL019 = _DOME_ROOT / "terra_logic" / "scripts" / "formulation" / "TOOL019-condition-audit.py"
_CENSUS = _HERE.parent / "formulation_census.py"
_PY = sys.executable or "/opt/homebrew/bin/python3"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _seat() -> dict:
    """The seat a receipt names, without a login name, a host name or an interpreter path (T7880): the mentspace, the
    numeric uid that distinguishes seats, and the Python version."""
    return {"ment": _MENTSPACE.name, "uid": os.getuid(), "python": sys.version.split()[0]}


def _repo_commit() -> str:
    try:
        out = subprocess.run(["git", "-C", str(_MENTSPACE), "rev-parse", "HEAD"],
                             capture_output=True, text=True, timeout=20)
        return out.stdout.strip()[:40] if out.returncode == 0 else "unknown"
    except Exception:
        return "unknown"


# ------------------------------------------------------------------ probe kinds

def _run_tool019(fast: bool, cache: dict) -> dict:
    """One TOOL019 run serves every row bound to it. Returns {cond_id: verdict}."""
    if "tool019" in cache:
        return cache["tool019"]
    if fast:
        cache["tool019"] = {"__unrun__": "fast mode: TOOL019 skipped"}
        return cache["tool019"]
    if not _TOOL019.is_file():
        cache["tool019"] = {"__unrun__": f"TOOL019 absent at {_TOOL019.relative_to(_MENTSPACE) if _TOOL019.is_relative_to(_MENTSPACE) else _TOOL019.name}"}
        return cache["tool019"]
    p = subprocess.run([_PY, "-B", str(_TOOL019)], capture_output=True, text=True,
                       cwd=str(_MENTSPACE), timeout=900)
    m = re.search(r"receipt:\s*(\S+)", p.stdout)
    if not m:
        cache["tool019"] = {"__unrun__": f"no receipt line (rc={p.returncode})"}
        return cache["tool019"]
    receipt = json.loads(Path(m.group(1)).read_text())
    conds = {r["id"]: r.get("verdict") for r in receipt.get("conditions", [])}
    conds["__receipt__"] = m.group(1)
    cache["tool019"] = conds
    return conds


def _exec_probe(px: dict, fast: bool, cache: dict) -> dict:
    kind = px.get("kind")
    try:
        if kind == "tool019":
            conds = _run_tool019(fast, cache)
            if "__unrun__" in conds:
                return {"state": "unrun", "detail": conds["__unrun__"]}
            wanted = {c: conds.get(c) for c in px.get("conditions", [])}
            missing = [c for c, v in wanted.items() if v is None]
            if missing:
                return {"state": "unrun", "detail": f"conditions absent from receipt: {missing}"}
            bad = {c: v for c, v in wanted.items() if v != "pass"}
            return ({"state": "red", "detail": f"failing: {bad}", "receipt": Path(conds["__receipt__"]).name if conds.get("__receipt__") else None}
                    if bad else {"state": "green", "detail": wanted, "receipt": Path(conds["__receipt__"]).name if conds.get("__receipt__") else None})
        if kind == "pytest":
            path = _MENTSPACE / px["path"]
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
                       PYTHONPATH=str(_DOME_ROOT / "terra_logic/pkg"))
            p = subprocess.run([_PY, "-B", "-m", "pytest", str(path), "-q"],
                               capture_output=True, text=True, cwd=str(_MENTSPACE),
                               env=env, timeout=600)
            tail = (p.stdout or p.stderr).strip().splitlines()[-1:] or ["no output"]
            return {"state": "green" if p.returncode == 0 else "red", "detail": tail[0]}
        if kind == "census":
            p = subprocess.run([_PY, "-B", str(_CENSUS), "--solar_root", str(_MENTSPACE.parent)],
                               capture_output=True, text=True, timeout=120)
            try:
                out = json.loads(p.stdout)
            except ValueError:
                return {"state": "unrun", "detail": f"census unparseable (rc={p.returncode})"}
            if out.get("verdict") == "refusal":
                return {"state": "refusal", "detail": out.get("reason")}
            return {"state": "green" if out["verdict"] == "green" else "red",
                    "detail": {"canonical": out.get("canonical_symlinks"),
                               "anomalies": out.get("anomalies")}}
        if kind == "meta_declared":
            meta = json.loads((_DOME_ROOT / "terra_logic/meta.json").read_text())
            need = ("shape_version", "folder", "concept", "dimension")
            missing = [k for k in need if not meta.get(k)]
            scen = meta.get("scenarios") or []
            if missing or not scen:
                return {"state": "red", "detail": f"meta missing {missing}; scenarios={len(scen)}"}
            return {"state": "green", "detail": f"meta launcher-readable; {len(scen)} scenarios"}
        if kind == "catalog_diff":
            meta = json.loads((_DOME_ROOT / "terra_logic/meta.json").read_text())
            # entries are launcher address strings; the custody verb is the tail.
            # builtins (do.*) are the runtime's, not the custodian's catalog.
            tails = [str(s).rsplit("/", 1)[-1] for s in (meta.get("scenarios") or [])]
            live = sorted(t for t in tails if not t.startswith("do.") and t != "help")
            ruled = sorted(px.get("ruled", []))
            return ({"state": "green", "detail": {"catalog": live}} if live == ruled
                    else {"state": "red", "detail": {"catalog": live, "ruled": ruled}})
        if kind == "seal_refusal":
            # the dome's own verb, via the frozen `python do.py -x` grammar —
            # address-independent (survives W5's rename and J179's archive).
            do_py = _DOME_ROOT / "terra_logic" / "do.py"
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
            p = subprocess.run([_PY, "-B", str(do_py), "-x", "pkg.seal", "--format=json"],
                               capture_output=True, text=True, cwd=str(_MENTSPACE),
                               env=env, timeout=120)
            out = p.stdout + p.stderr
            refused = '"success": false' in out and "pkg_id" in out
            return {"state": "green" if refused else "red",
                    "detail": f"bare pkg.seal refused={refused}; " + out.strip()[-140:]}
        return {"state": "unrun", "detail": f"unknown probe kind: {kind!r}"}
    except subprocess.TimeoutExpired:
        return {"state": "unrun", "detail": f"{kind}: timeout"}
    except Exception as exc:
        return {"state": "unrun", "detail": f"{kind}: {type(exc).__name__}: " + str(exc).replace(str(_MENTSPACE) + "/", "")}


# ------------------------------------------------------------------- the board

def run_board(record_path: Path = DEFAULT_RECORD, receipts_dir: Path = DEFAULT_RECEIPTS,
              fast: bool = False, rebond: bool = False, write: bool = True) -> dict:
    """write=False is an OBSERVATION (T6356 s005): the same measurement against the same bond, and no receipt.

    A standing check runs the board on a cadence. The receipts directory is tracked and holds the bond (law 7 reads
    the newest receipt's record sha), so a scheduled run that wrote one would leave a file a day in the tree that no
    seat commits. An observation reads the bond and writes nothing; the watch that asked keeps its own receipt. It
    cannot rebond: a bond nobody wrote down is not a bond."""
    record_path, receipts_dir = Path(record_path), Path(receipts_dir)
    if not record_path.is_file():
        return {"verdict": "refusal", "reason": f"record unreadable: {record_path}"}
    if rebond and not write:
        return {"verdict": "refusal", "reason": "an observation cannot rebond: --rebond writes the new bond's "
                                                "receipt, and an observation writes none (law 7)"}
    record_sha = _sha256(record_path)
    if write:
        receipts_dir.mkdir(parents=True, exist_ok=True)
    prior = sorted(receipts_dir.glob("*-board.json"))
    if prior and not rebond:
        last = json.loads(prior[-1].read_text())
        if last.get("record_sha256") != record_sha:
            return {"verdict": "refusal", "reason": (
                "record sha drift: the board on disk is not the board the last verdict bonded "
                f"({record_sha[:16]} != {str(last.get('record_sha256'))[:16]}). Amend deliberately, "
                "then re-run with --rebond (POL036 method law 7)."),
                "last_receipt": prior[-1].name}
    rec = yaml.safe_load(record_path.read_text())
    declared_reds = {d.get("row") for d in rec.get("current_deltas_owned", [])}
    cache: dict = {}
    rows_out, breaches, unfalsified, unrun, refused = [], [], [], [], []
    for row in rec.get("invariants", []):
        rid = row["id"]
        pxs = row.get("probe_exec")
        if not pxs:
            res = [{"state": "unrun", "detail": "no probe_exec binding in the record (law 1)"}]
        else:
            res = [_exec_probe(px, fast, cache) for px in (pxs if isinstance(pxs, list) else [pxs])]
        states = {r["state"] for r in res}
        if "refusal" in states:
            # T6356: a row whose probe refused was counted nowhere, so a board with an unreadable subject could
            # still read board_current. It measured nothing for that row, which is law 4's case: never green.
            state = "refusal"; refused.append(rid)
        elif "unrun" in states:
            state = "unrun"; unrun.append(rid)
        elif "red" in states:
            state = "red_declared" if rid in declared_reds else "red_breach"
            if state == "red_breach":
                breaches.append(rid)
        else:
            state = "green"
        red_status = str((row.get("red_demonstration") or {}).get("status", ""))
        if state == "green" and not red_status.startswith("observed"):
            state = "green_unfalsified"
        if state == "green_unfalsified" or (state == "green" and red_status == "observed_class_not_instance"):
            unfalsified.append(rid)
        rows_out.append({"id": rid, "state": state, "red_grade": red_status, "results": res})
    overall = ("breached" if breaches else
               "board_current" if not (unrun or refused) else "board_partial")
    receipt = {
        "schema": "domepack.formulation-board.v1",
        "verdict": overall,
        "rows": rows_out,
        "red_breaches": breaches,
        "declared_reds_standing": sorted(r["id"] for r in rows_out if r["state"] == "red_declared"),
        "unfalsified_rows": sorted(set(unfalsified)),
        "unrun_rows": unrun,
        "refused_rows": refused,
        # numbers a watch's count rules can read (the flows engine compares numbers, not lists); absent on a
        # refusal, so a board that could not measure reads unknown there and never pass
        "red_breach_count": len(breaches),
        "unmeasured_row_count": len(unrun) + len(refused),
        "record": record_path.name,
        "record_sha256": record_sha,
        "repo_commit": _repo_commit(),
        "seat": _seat(),
        "fast": fast,
        "ts": time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()),
    }
    if not write:
        receipt["observed_only"] = True
        receipt["receipt_path"] = None
        return receipt
    out = receipts_dir / f"{receipt['ts']}-board.json"
    out.write_text(json.dumps(receipt, indent=2))
    receipt["receipt_path"] = str(out)
    return receipt


# ---------------------------------------------------------------- falsification

def self_test() -> int:
    """Drive a scratch record through the guard paths (C177: never the live one)."""
    import tempfile, shutil
    with tempfile.TemporaryDirectory(prefix="board-falsify-") as td:
        td = Path(td)
        rec = {
            "id": "POL036-SCRATCH",
            "invariants": [
                {"id": "S1", "statement": "meta declares", "red_demonstration": {"status": "observed"},
                 "probe_exec": {"kind": "meta_declared"}},
                {"id": "S2", "statement": "catalog exact", "red_demonstration": {"status": "observed"},
                 "probe_exec": {"kind": "catalog_diff", "ruled": ["definitely.not.the.catalog"]}},
                {"id": "S3", "statement": "no binding", "red_demonstration": {"status": "observed"}},
            ],
            "current_deltas_owned": [],
        }
        rp, rd = td / "rec.yaml", td / "receipts"
        rp.write_text(yaml.safe_dump(rec))
        r1 = run_board(rp, rd, fast=True)
        s = {row["id"]: row["state"] for row in r1["rows"]}
        assert s["S2"] == "red_breach" and r1["verdict"] == "breached", r1  # undeclared red breaches
        assert s["S3"] == "unrun", s                                       # law 1: no binding -> unrun
        # declared red is admitted, not a breach
        rec["current_deltas_owned"] = [{"row": "S2", "owner": "T-scratch"}]
        rp.write_text(yaml.safe_dump(rec))
        r2 = run_board(rp, rd, fast=True, rebond=True)
        s2 = {row["id"]: row["state"] for row in r2["rows"]}
        assert s2["S2"] == "red_declared" and not r2["red_breaches"], r2
        # law 7: silent record drift refuses without --rebond
        rec["invariants"][0]["statement"] = "meta declares (drifted)"
        rp.write_text(yaml.safe_dump(rec))
        r3 = run_board(rp, rd, fast=True)
        assert r3["verdict"] == "refusal" and "drift" in r3["reason"], r3
        r4 = run_board(rp, rd, fast=True, rebond=True)
        assert r4["verdict"] != "refusal", r4
        # law 4: unreadable record refuses
        r5 = run_board(td / "absent.yaml", rd, fast=True)
        assert r5["verdict"] == "refusal", r5
        print(json.dumps({"self_test": "pass",
                          "observed": ["red_breach", "unrun_on_missing_binding",
                                       "red_declared", "drift_refusal", "rebond", "unreadable_refusal"]}))
    return 0


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.exit(self_test())
    fast = "--fast" in sys.argv
    rebond = "--rebond" in sys.argv
    r = run_board(fast=fast, rebond=rebond)
    print(json.dumps(r, indent=2))
    sys.exit(0 if r.get("verdict") in ("board_current", "board_partial") else 2)

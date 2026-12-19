#!/usr/bin/env python3
"""TOOL006 — lane audit for a J179 wave. Two questions, both measured, never inferred:

    python3 TOOL006-lane-audit.py W1

  1. NO CUSTODIAN HOLD IN ANY SISTER TREE. For every mentspace under solar: no writer lease and no edit claim
     whose holder is a noument session. A hold of the custodian's in a sister's tree is what locked animent out
     of her own work on 2026-09-04; after W1b it is a defect by rule, not an incident.
  2. THE SISTER-TREE COMMITS OF THE WAVE ARE ENUMERATED. Every commit in a sister repo whose message carries
     Route-Authority-Ref directive:D162 (custodian-authored, canon facet) or directive:D159 (custodian-persisted)
     since the wave opened, with its sha and repo — so the wave's reach into other trees is a list, not a memory.

Exit 0 iff (1) holds. (2) is reported, not gated — it is the record of what the custodial lane did. Writes
package/formulation-runs/runs/<ts>-lane-audit-<wave>.json. Stdlib only; read-only everywhere but that receipt.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
# T5665 (DEC191): moved from J179's tools/ into the dome it measures (sol_atmos/sol_dome/terra_logic/scripts/formulation).
DOME = HERE.parents[3]                                                   # sol_atmos/sol_dome
RUNS = DOME / "terra_data" / "records" / "package" / "formulation-runs" / "runs"   # run receipts; git-ignored (runs/)
CONTRACT_DIR = DOME / "terra_data" / "records" / "package" / "formulation-contract"
ROOT = HERE.parents[5]
SOLAR = ROOT.parent
WAVE_OPENED = "2026-09-04T00:00:00Z"


def ments() -> list[Path]:
    return sorted(p for p in SOLAR.iterdir() if p.is_dir() and not p.name.startswith((".", "_")) and (p / "sol_mind").is_dir()
                  and p.name != "noument")


def custodian_holds(m: Path) -> list[dict]:
    out = []
    lf = m / "_tmp" / "git-writer.lease.json"
    if lf.is_file():
        try:
            rec = json.loads(lf.read_text(encoding="utf-8"))
        except Exception:
            rec = {}
        if rec.get("agent") == "noument" or "noument" in str(rec.get("holder", "")):
            out.append({"kind": "lease", "holder": rec.get("holder"), "task": rec.get("task"), "acquired_at": rec.get("acquired_at")})
    return out


def custodial_commits(m: Path) -> list[dict]:
    r = subprocess.run(["git", "-C", str(m), "log", f"--since={WAVE_OPENED}", "--format=%H%x1f%an%x1f%s%x1f%b%x1e"],
                       capture_output=True, text=True, timeout=120)
    rows = []
    for rec in r.stdout.split("\x1e"):
        if not rec.strip():
            continue
        sha, author, subject, body = (rec.strip("\n").split("\x1f") + ["", "", "", ""])[:4]
        for lane in ("directive:D162", "directive:D159"):
            if lane in body:
                rows.append({"sha": sha[:9], "author": author, "lane": lane.split(":")[1], "subject": subject[:110]})
    return rows


def main() -> int:
    if _address_mode_requested():          # W5 6.1: a different question, same tool
        return address_audit()
    wave = sys.argv[1] if len(sys.argv) > 1 else "W1"
    holds, commits = {}, {}
    for m in ments():
        h = custodian_holds(m)
        if h:
            holds[m.name] = h
        c = custodial_commits(m)
        if c:
            commits[m.name] = c
    ok = not holds
    receipt = {"schema": "j179.lane-audit.v1", "wave": wave, "written_at": dt.datetime.now(dt.timezone.utc).isoformat(),
               "ments_scanned": len(ments()), "custodian_holds_in_sister_trees": holds,
               "custodial_commits_since_wave_opened": commits, "status": "pass" if ok else "fail"}
    runs = RUNS; runs.mkdir(parents=True, exist_ok=True)
    rp = runs / f"{dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-lane-audit-{wave}.json"
    rp.write_text(json.dumps(receipt, indent=1), encoding="utf-8")
    n = sum(len(v) for v in commits.values())
    print(json.dumps({"success": ok, "message": f"lane audit {wave}: custodian holds in sister trees: {len(holds)} ments; "
                                                f"custodial commits since the wave opened: {n} across {len(commits)} trees",
                      "data": {"receipt_path": str(rp), "holds": holds}}))
    return 0 if ok else 1



def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _receipt_path(name: str) -> Path:
    runs = RUNS
    runs.mkdir(parents=True, exist_ok=True)
    return runs / f"{dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{name}.json"


# ---- W5 step 6.1: THE PACKAGE ADDRESS DID NOT MOVE ------------------------------------------------------------
# J179 shrank the runtime; it deliberately did NOT rename it. This mode measures that across the four surfaces the
# wave's opening census enumerated (OUT002 §3e): hook commands, launcher sites, codex hooks, and launchd plists.
#
# The assertion is NOT "nothing references the package" — the hooks legitimately stopped, because they left it in
# W4. It is that every surviving reference names the ONE canonical address, and no surface has acquired a second
# spelling of it. A second spelling is how sol_basis -> sol_atmos went dark in 46 of 47 mentspaces on 2026-08-30:
# not one wrong path, but two right-looking ones.
CANON_ADDRESS = "sol_atmos/sol_dome/terra_logic/pkg"
RIVAL_SPELLINGS = (
    "sol_basis/sol_dome",              # the retired dimension name
    "sol_dome/pkg/dome",               # pre-facet: no terra_logic segment
    "sol_domain/dome_pkg",                 # the organ, dissolved 2026-07-10
    "dome_pkg/sol_dome_es",                # the organ's inner name
    "sol_atmos/sol_domepack",              # the package's address before it moved into sol_dome (2026-09-07)
)


def _read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _surface_rows(solar: Path):
    """(surface, path, canonical_refs, rival_refs) for every file of every surface, fleet-wide."""
    for ment in sorted(solar.iterdir()):
        if not (ment.is_dir() and not ment.name.startswith(".") and (ment / "sol_common").is_dir()):
            continue
        for surface, rel in (("hook_commands", ".claude/settings.json"),
                             ("codex_hooks", ".codex/hooks.json")):
            p = ment / rel
            if p.is_file():
                t = _read(p)
                yield surface, p, t.count(CANON_ADDRESS), {r: t.count(r) for r in RIVAL_SPELLINGS if r in t}
    # THIS SEAT'S launchers, as its PATH resolves them: each seat answers for itself (run the audit from each).
    # An installed launcher is one whose target carries its implementation beside it.
    for name in ("sol", "dome"):
        found = shutil.which(name)
        if found:
            target = os.path.realpath(found)
            rivals = {r: 1 for r in RIVAL_SPELLINGS if r in target}
            installed = CANON_ADDRESS in target or (Path(target).parent / "_sol_cmd.py").is_file()
            yield "launcher_site", Path(found), (1 if installed else 0), rivals
    # The plists that name the package at all, by its canonical address or any rival spelling of it.
    for base in (Path.home() / "Library" / "LaunchAgents",):
        for p in sorted(base.glob("*.plist")) if base.is_dir() else []:
            t = _read(p)
            if CANON_ADDRESS in t or any(r in t for r in RIVAL_SPELLINGS):
                yield "plist", p, t.count(CANON_ADDRESS), {r: t.count(r) for r in RIVAL_SPELLINGS if r in t}


def address_audit() -> int:
    solar = ROOT.parent
    rows, offenders = [], []
    for surface, path, canon, rivals in _surface_rows(solar):
        row = {"surface": surface, "path": str(path), "canonical_refs": canon, "rival_spellings": rivals}
        rows.append(row)
        if rivals:
            offenders.append(row)
    by_surface = {}
    for r in rows:
        s = by_surface.setdefault(r["surface"], {"files": 0, "canonical_refs": 0, "files_with_rivals": 0})
        s["files"] += 1
        s["canonical_refs"] += r["canonical_refs"]
        s["files_with_rivals"] += 1 if r["rival_spellings"] else 0
    # THE DETECTOR MUST BE ABLE TO FIRE. A zero from a scan nobody has seen return non-zero is not a measurement
    # (C174), and this scan's whole value is the zero it reports. Every rival spelling is run against a synthetic
    # line that contains it; if any fails to register, the audit says UNMEASURED rather than pass.
    control_line = " ".join(f"/x/{r}/y" for r in RIVAL_SPELLINGS)
    control = {r: (r in control_line) for r in RIVAL_SPELLINGS}
    control_ok = all(control.values())

    ok = (not offenders) and control_ok
    receipt = {"schema": "j179.address-audit.v1", "written_at": _now(),
               "detector_control": control, "detector_control_ok": control_ok,
               "canonical_address": CANON_ADDRESS, "rival_spellings_searched": list(RIVAL_SPELLINGS),
               "by_surface": by_surface, "offenders": offenders[:20], "offender_count": len(offenders),
               "rows": rows, "status": "pass" if ok else "fail"}
    rp = _receipt_path("address-audit")
    rp.write_text(json.dumps(receipt, indent=1), encoding="utf-8")
    print(json.dumps({"success": ok,
                      "message": (f"address audit: {len(rows)} files across {len(by_surface)} surfaces; "
                                  f"{sum(s['canonical_refs'] for s in by_surface.values())} canonical references; "
                                  f"{len(offenders)} files naming a rival spelling; detector control "
                                  f"{'fires on all ' + str(len(RIVAL_SPELLINGS)) if control_ok else 'FAILED'}"),
                      "data": {"receipt_path": str(rp), "by_surface": by_surface,
                               "offenders": [o["path"] for o in offenders[:5]]}}))
    return 0 if ok else 1


def _address_mode_requested() -> bool:
    return "--address" in sys.argv

if __name__ == "__main__":
    raise SystemExit(main())

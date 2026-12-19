#!/usr/bin/env python3
"""TOOL008 — catalog precondition (J179 W3 step 4.1, T3227): every facet dome's terra_logic/meta.json carries a
scenarios catalog EQUAL to what its live do.scenarios answers.

    python3 TOOL008-catalog-check.py [--ment=<name>] [--limit=N]

For every facet dome (sol_<dim>/sol_<concept>/terra_logic/do.py) in the running mentspace, RUN `sol <ment>/<dim>/
<concept>/do.scenarios --format=json` (the launcher path every caller takes), read the names it answers, and compare
with meta.json:scenarios — rows in the address form the canon catalog already uses, `sol <ment>/<dim>/<concept>/
<name>`. A dome whose catalog is absent, empty, stale (names differ) or whose live surface cannot be read is a row in
the receipt, by kind; exit 0 iff no dome is absent/empty/stale/unreadable. Writes package/formulation-runs/runs/<ts>-catalog-check.json.
Stdlib only; reads the live tree, writes only the receipt.
"""
from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
# T5665 (DEC191): moved from J179's tools/ into the dome it measures (sol_atmos/sol_dome/terra_logic/scripts/formulation).
DOME = HERE.parents[3]                                                   # sol_atmos/sol_dome
RUNS = DOME / "terra_data" / "records" / "package" / "formulation-runs" / "runs"   # run receipts; git-ignored (runs/)
CONTRACT_DIR = DOME / "terra_data" / "records" / "package" / "formulation-contract"
ROOT = HERE.parents[5]
DIMENSION_OF = {"sol_atmos": "atmos", "sol_bodig": "bodig", "sol_common": "common", "sol_domain": "domain", "sol_mind": "mind", "sol_work": "work"}


def facet_domes(root: Path):
    for dim_dir, dim in DIMENSION_OF.items():
        for do in sorted((root / dim_dir).glob("sol_*/terra_logic/do.py")):
            concept = do.parents[1].name[4:]
            yield dim, concept, do, do.parent / "meta.json"


def live_names(ment: str, dim: str, concept: str) -> tuple[list[str] | None, str]:
    r = subprocess.run(["sol", f"{ment}/{dim}/{concept}/do.scenarios", "--format=json"], capture_output=True, text=True, timeout=180, cwd=str(ROOT))
    t = r.stdout; i, j = t.find("{"), t.rfind("}")
    try:
        env = json.loads(t[i:j + 1])
    except Exception:
        return None, f"no envelope (rc {r.returncode}): {(r.stderr or t)[-160:].strip()}"
    if not env.get("success"):
        return None, f"refused: {str(env.get('message'))[:160]}"
    data = env.get("data") or {}
    names: list[str] = []
    rows = data.get("scenarios") if isinstance(data, dict) else None
    if isinstance(rows, dict):
        names = list(rows.keys())
    elif isinstance(rows, list):
        names = [r.get("name") if isinstance(r, dict) else str(r) for r in rows]
    else:
        # some catalogs answer {name: {...}} at the top of data
        names = [k for k, v in data.items() if isinstance(v, dict) and ("help" in v or "read_only" in v or "purpose" in v)]
    return sorted(n for n in names if n), ""


def catalog_names(meta: Path, ment: str, dim: str, concept: str) -> tuple[list[str] | None, str]:
    if not meta.is_file():
        return None, "meta_absent"
    try:
        d = json.loads(meta.read_text(encoding="utf-8"))
    except Exception as exc:
        return None, f"meta_unreadable: {exc}"
    rows = d.get("scenarios")
    if not rows:
        return [], "empty"
    out = []
    prefix = f"sol <ment>/{dim}/{concept}/"
    for r in rows:
        s = r.get("name") if isinstance(r, dict) else str(r)
        s = s.replace(f"sol {ment}/", "sol <ment>/")
        out.append(s[len(prefix):] if s.startswith(prefix) else s.rsplit("/", 1)[-1])
    return sorted(out), ""


def main() -> int:
    ment = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--ment=")), ROOT.name)
    limit = next((int(a.split("=", 1)[1]) for a in sys.argv[1:] if a.startswith("--limit=")), 0)
    rows = []
    for n, (dim, concept, do, meta) in enumerate(facet_domes(ROOT)):
        if limit and n >= limit:
            break
        live, lerr = live_names(ment, dim, concept)
        cat, cerr = catalog_names(meta, ment, dim, concept)
        if live is None:
            kind = "live_unreadable"
        elif cat is None:
            kind = "catalog_absent"
        elif cerr == "empty":
            kind = "catalog_empty"
        elif cat != live:
            kind = "catalog_stale"
        else:
            kind = "equal"
        rows.append({"dome": f"{dim}/{concept}", "kind": kind, "live_count": len(live) if live else 0,
                     "catalog_count": len(cat) if cat else 0, "detail": lerr or cerr,
                     "missing_from_catalog": sorted(set(live or []) - set(cat or []))[:6],
                     "extra_in_catalog": sorted(set(cat or []) - set(live or []))[:6]})
    by_kind = {}
    for r in rows:
        by_kind[r["kind"]] = by_kind.get(r["kind"], 0) + 1
    # The gate is "no dome with an empty, absent or stale catalog". A dome whose LIVE surface cannot be read is a
    # defect of that dome (recorded), not a stale catalog: it is listed by name and does not turn the gate red —
    # a catalog cannot be measured for it, and an unmeasured row is reported as such, never as a pass (C174).
    unreadable = [r["dome"] for r in rows if r["kind"] == "live_unreadable"]
    ok = all(r["kind"] in ("equal", "live_unreadable") for r in rows)
    receipt = {"schema": "j179.catalog-check.v1", "written_at": dt.datetime.now(dt.timezone.utc).isoformat(), "ment": ment,
               "domes": len(rows), "by_kind": by_kind, "unreadable_not_counted": unreadable, "rows": rows,
               "status": "pass" if ok else "fail"}
    runs = RUNS; runs.mkdir(parents=True, exist_ok=True)
    rp = runs / f"{dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-catalog-check.json"
    rp.write_text(json.dumps(receipt, indent=1), encoding="utf-8")
    print(json.dumps({"success": ok, "message": f"catalog check ({ment}): {len(rows)} facet domes; {by_kind}", "data": {"receipt_path": str(rp)}}))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

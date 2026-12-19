#!/usr/bin/env python3
"""TOOL009 — hook probes against the LIVE runner (J179 W4 step 5.1, T3207).

    python3 TOOL009-hook-probes.py --discovery

DISCOVERY asks two things of the real runner, for THREE mentspaces, across every event it declares:

  1. Does collective-hook discovery read the H records where they live — sol_common/sol_hooks/terra_data/records/H*/
     — resolving each hook's runner-event from its def.yaml `family:` and running its declared `entrypoint:`?
     A reader at the wrong address returns a clean empty for every ment and event, and that empty is
     indistinguishable from "she declares no collective hooks". The probe
     therefore requires a NON-EMPTY result — a zero here is the defect, not a pass (C174).

  2. Does discover_all_hooks return any script from INSIDE the runtime package? It must not: the runner and the
     shared guard/stop scripts left pkg/dome for common/hooks in W4 5.2, and the whole point of the minimum runtime
     is that no ment's enforcement lives in the shared dependency.

Every count is reported per ment and per event, so the receipt says what was measured rather than pass/fail alone.
Writes package/formulation-runs/runs/<ts>-hook-discovery.json. Stdlib plus yaml (the runner's own dependency); reads only.
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
# T5665 (DEC191): moved from J179's tools/ into the dome it measures (sol_atmos/sol_dome/terra_logic/scripts/formulation).
DOME = HERE.parents[3]                                                   # sol_atmos/sol_dome
RUNS = DOME / "terra_data" / "records" / "package" / "formulation-runs" / "runs"   # run receipts; git-ignored (runs/)
CONTRACT_DIR = DOME / "terra_data" / "records" / "package" / "formulation-contract"
ROOT = HERE.parents[5]
SOLAR = ROOT.parent
RUNNER = ROOT / "sol_common" / "sol_hooks" / "terra_logic" / "lib" / "runtime" / "runner.py"
PKG_MARK = ("pkg", "dome")


def load_runner():
    spec = importlib.util.spec_from_file_location("_j179_hook_runner", str(RUNNER))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["_j179_hook_runner"] = mod
    spec.loader.exec_module(mod)
    return mod


def three_ments() -> list[Path]:
    """This ment plus the next two mentspaces on disk — three trees, not three names picked to agree."""
    out = [ROOT]
    for d in sorted(SOLAR.iterdir()):
        if len(out) >= 3:
            break
        # a HIDDEN directory is not a mentspace: the first run of this probe picked .j054-2985-review.fbz6Oc, a
        # review worktree that carries the dimension folders but no hook records, and reported a fail that was
        # about my selection rather than about discovery
        if (d.is_dir() and d != ROOT and not d.name.startswith(".")
                and (d / "sol_common").is_dir() and (d / "sol_mind").is_dir()):
            out.append(d)
    return out


def package_internal(p: Path) -> bool:
    parts = p.resolve().parts
    return all(m in parts for m in PKG_MARK) and "sol_dome" in parts


def main() -> int:
    if "--seat-bindings" in sys.argv:
        return seat_bindings()
    if "--discovery" not in sys.argv:
        print(__doc__)
        return 2
    m = load_runner()
    os.environ[m.SOL_COMMON_DISCOVERY_ENV] = "1"   # the probe measures the reader (read at call time)
    events = sorted(getattr(m, "EVENTS", {}) or {})
    rows, offenders, empty_events = [], [], []
    for ment in three_ments():
        for event in events:
            collective = m._discover_sol_common(event, str(ment))
            everything = m.discover_all_hooks(event, str(ment))
            inside = [str(p) for p in everything if package_internal(Path(p))]
            offenders.extend(inside)
            rows.append({"ment": ment.name, "event": event,
                         "collective_from_records": len(collective),
                         "all_hooks": len(everything),
                         "package_internal": len(inside)})
        if not any(r["collective_from_records"] for r in rows if r["ment"] == ment.name):
            empty_events.append(ment.name)

    facet = ROOT / "sol_common" / "sol_hooks" / "terra_data" / "records"
    records_present = len([d for d in facet.iterdir() if d.is_dir() and d.name[0] == "H"]) if facet.is_dir() else 0
    ok = (not offenders) and (not empty_events) and records_present > 0
    receipt = {
        "schema": "j179.hook-discovery.v1",
        "written_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "runner": str(RUNNER),
        "records_address": str(facet),
        "records_present": records_present,
        "ments_probed": [p.name for p in three_ments()],
        "events": events,
        "package_internal_scripts": sorted(set(offenders)),
        "ments_with_no_collective_hooks": empty_events,
        "rows": rows,
        "status": "pass" if ok else "fail",
    }
    runs = RUNS
    runs.mkdir(parents=True, exist_ok=True)
    rp = runs / f"{dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-hook-discovery.json"
    rp.write_text(json.dumps(receipt, indent=1), encoding="utf-8")
    total = sum(r["collective_from_records"] for r in rows)
    print(json.dumps({"success": ok,
                      "message": (f"hook discovery: {len(three_ments())} ments x {len(events)} events; "
                                  f"{records_present} H records at the facet address; {total} collective hooks "
                                  f"resolved; {len(set(offenders))} package-internal scripts"),
                      "data": {"receipt_path": str(rp), "status": receipt["status"],
                               "package_internal": sorted(set(offenders))[:5],
                               "ments_with_no_collective_hooks": empty_events}}))
    return 0 if ok else 1



def _now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _runs_path(name: str) -> Path:
    runs = RUNS
    runs.mkdir(parents=True, exist_ok=True)
    return runs / f"{dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{name}.json"


# ---- W6 step 7.3: ONE IMPORT ROUTE -----------------------------------------------------------------------------
# The launcher puts the runtime on sys.path for the process it spawns. Anything ELSE that can `import dome` — a .pth,
# an editable-install finder, a venv with the package installed — is a second route with its own version, and the
# fleet then has two runtimes that look like one. T3204.
#
# Two questions, and they are NOT the same question:
#   1. Can each seat python import dome from a neutral cwd, with no PYTHONPATH? It must not.
#   2. Does any .pth or editable finder NAME dome? A finder whose target no longer exists answers None to (1) while
#      still being a route — it starts resolving again the moment something recreates its target. For example, a
#      stale editable-install .pth whose source path was removed: (1) passes; (2) does not.
# Reporting only (1) would call that clean.
_SITE_HINTS = (
    "/opt/homebrew/lib/python3.14/site-packages",
    "/Library/Python/3.14/lib/python/site-packages",
)


def _runs_as_this_seat_safely(py: Path) -> bool:
    """True when this seat may execute `py`: the interpreter it resolves to, the directory holding it and, for a venv,
    the venv's own tree are owned by this account or by the system and writable by no one else. The probe RUNS each interpreter, so one another
    account controls is never run (T7880)."""
    try:
        real = Path(os.path.realpath(py))
        nodes = [real, real.parent]
        venv = Path(py).parent.parent                 # a venv loads its own site-packages: its tree counts too
        if (venv / "pyvenv.cfg").is_file():
            nodes += [venv, venv / "lib"]
        for node in nodes:
            st = node.stat()
            if st.st_uid not in (os.getuid(), 0) or st.st_mode & 0o022:
                return False
    except OSError:
        return False
    return real.is_file()


def _seat_pythons() -> list:
    """THIS seat's interpreters: the system ones, its own, and each mentspace venv -- each only when this seat may
    run it. Another seat's interpreters are that seat's to probe."""
    out = []
    candidates = ["/opt/homebrew/bin/python3", "/usr/bin/python3", sys.executable, str(Path.home() / ".venv" / "bin" / "python3")]
    for ment in sorted(SOLAR.iterdir()):
        if ment.is_dir() and not ment.name.startswith("."):
            candidates.append(str(ment / ".venv" / "bin" / "python3"))
    for p in candidates:
        if p not in out and Path(p).is_file() and _runs_as_this_seat_safely(Path(p)):
            out.append(p)
    return out


def seat_bindings() -> int:
    import subprocess
    probes, finders = [], []
    for py in _seat_pythons():
        env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
        try:
            r = subprocess.run(
                [py, "-c", "import importlib.util; s=importlib.util.find_spec('dome'); print(s.origin if s else None)"],
                capture_output=True, text=True, env=env, cwd="/", timeout=60)
            origin = (r.stdout or "").strip() or (r.stderr or "").strip()[-80:]
        except Exception as exc:
            origin = f"probe failed: {exc}"[:80]
        probes.append({"python": py, "find_spec_dome": origin, "importable": origin not in ("None", "")})

    seen = set()
    for site in _SITE_HINTS:
        seen.add(site)
    for py in _seat_pythons():
        try:
            import subprocess as _sp
            r = _sp.run([py, "-c", "import site,sys; print('\n'.join(site.getsitepackages()+[site.getusersitepackages()]))"],
                        capture_output=True, text=True, timeout=60)
            seen.update(x.strip() for x in (r.stdout or "").splitlines() if x.strip())
        except Exception:
            pass
    for site in sorted(seen):
        d = Path(site)
        if not d.is_dir():
            continue
        for f in sorted(d.iterdir()):
            n = f.name.lower()
            if "dome" in n and (n.endswith(".pth") or "finder" in n or n.endswith(".dist-info")):
                target = ""
                if f.suffix == ".py":
                    try:
                        target = next((ln.strip() for ln in f.read_text(errors="replace").splitlines()
                                       if "MAPPING" in ln), "")[:160]
                    except OSError:
                        target = ""
                finders.append({"path": str(f), "target": target, "target_exists": None})

    importable = [p for p in probes if p["importable"]]
    ok = not importable and not finders
    receipt = {"schema": "j179.seat-bindings.v1", "written_at": _now_iso(),
               "pythons_probed": len(probes), "probes": probes,
               "finders_naming_dome": finders, "finder_count": len(finders),
               "status": "pass" if ok else "fail"}
    rp = _runs_path("seat-bindings")
    rp.write_text(json.dumps(receipt, indent=1), encoding="utf-8")
    print(json.dumps({"success": ok,
                      "message": (f"seat bindings: {len(probes)} pythons probed, {len(importable)} can import dome "
                                  f"without the launcher; {len(finders)} .pth/finder artifacts name dome"),
                      "data": {"receipt_path": str(rp),
                               "importable": [p["python"] for p in importable],
                               "finders": [f["path"] for f in finders]}}))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

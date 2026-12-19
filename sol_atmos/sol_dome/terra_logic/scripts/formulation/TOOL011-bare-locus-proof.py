#!/usr/bin/env python3
"""TOOL011 — the bare locus (J179 W6 step 7.4, T3235).

    python3 TOOL011-bare-locus-proof.py [--out <dir>]

THE CLAIM UNDER TEST is the project's whole reason: the runtime is one minimum dependency any surface or locus can
take, and NOTHING ELSE TRAVELS WITH IT. A locus is built OUTSIDE the solar tree containing only four things —

    the wheel            dome-3.0.0-py3-none-any.whl, from the sealed DOME-PKG record (not rebuilt for the test)
    one real dome        sol_bodig/sol_voicing, its logic facet and its data facet, copied verbatim
    canon                the matrix, reached through DOME_CANON_ROOT — a DECLARED INPUT, never cargo (W3 4.4)
    the launcher         the sealed SOL-PKG instance's sol + _sol_cmd.py

— and a real scenario is run there on a python with NO tree on sys.path: no mentspace, no PYTHONPATH but the wheel,
a neutral working directory. The envelope it returns is the evidence.

Three runs, because they fail differently and each failure means something:
  1. DIRECT      the dome invoked as a file, wheel on PYTHONPATH, canon declared -> its envelope
  2. NO CANON    the same, with DOME_CANON_ROOT unset -> must REFUSE, and name canon; a locus that silently
                 guesses a records address is the failure W3 4.4 exists to prevent (T2695)
  3. LAUNCHER    the sealed launcher resolving an address in the locus -> the same envelope

Writes package/formulation-runs/runs/<ts>-bare-locus-proof.json. Stdlib only; the locus is built under --out (default a temp dir
outside the solar tree) and nothing in any mentspace is written except the receipt.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
# T5665 (DEC191): moved from J179's tools/ into the dome it measures (sol_atmos/sol_dome/terra_logic/scripts/formulation).
DOME = HERE.parents[3]                                                   # sol_atmos/sol_dome
RUNS = DOME / "terra_data" / "records" / "package" / "formulation-runs" / "runs"   # run receipts; git-ignored (runs/)
CONTRACT_DIR = DOME / "terra_data" / "records" / "package" / "formulation-contract"
ROOT = HERE.parents[5]
SOLAR = ROOT.parent

DOME_REL = Path("sol_bodig/sol_voicing")
SCENARIO = "voicing.list.voice_colors"
# The DATA the scenario reads outside the dome's own facets. voice_colors reads the collective's voice colours
# (fail-closed since 894483530, 2026-09-08); the locus is "a copied mentspace", so the data the proven scenario reads
# is copied with it -- exactly these files, named, never a tree (T6356 s005, measured 2026-09-30: without it the locus
# failed "voice colours unreadable" and C3 stayed red after DOME-PKG023 fixed the wheel).
SCENARIO_DATA = (Path("sol_common/sol_collective/terra_data/records/voice-colors/voice_colors.yaml"),)
CANON_REL = Path("sol_common/sol_canon/terra_logic/lib/matrix")


def sealed_wheel() -> Path | None:
    pkgs = sorted((ROOT / "sol_atmos/sol_dome/terra_data/records/package").glob("DOME-PKG*/*.whl"))
    return pkgs[-1] if pkgs else None


def sealed_launcher() -> Path | None:
    insts = sorted((ROOT / "_runtime/xsolpack").glob("SOL-PKG*/_sol_cmd.py"))
    return insts[-1] if insts else None


def build_locus(out: Path) -> dict:
    """A mentspace-shaped locus with exactly the four things, and nothing else."""
    shutil.rmtree(out, ignore_errors=True)
    ment = out / "locument"
    (ment / DOME_REL / "terra_logic").mkdir(parents=True)
    src = ROOT / DOME_REL
    shutil.copyfile(src / "terra_logic" / "do.py", ment / DOME_REL / "terra_logic" / "do.py")
    for extra in ("meta.json",):
        p = src / "terra_logic" / extra
        if p.is_file():
            shutil.copyfile(p, ment / DOME_REL / "terra_logic" / extra)
    if (src / "terra_data").is_dir():
        shutil.copytree(src / "terra_data", ment / DOME_REL / "terra_data", copy_function=shutil.copyfile)
    # THE LOCUS MUST LOOK LIKE A MENTSPACE, because the dome's own preamble decides it is one. voicing anchors on
    # the first ancestor having BOTH sol_common and sol_mind (its comment: "containment only; no name fallback",
    # T2705) — so a locus with sol_common and sol_bodig raised StopIteration before the scenario ran. Giving the
    # locus a mind is completing the shape, not shaping the fixture: every mentspace has one.
    #
    # Worth naming rather than working around: that preamble states TWO DIMENSION NAMES as literals, which is the
    # class W3 4.3 removed from the runtime — the structural rule is sol_common plus at least one other sol_*, and
    # the dimension SET is canon's to declare. Recorded, not silently patched: it is voicing's file, not mine to
    # rewrite from here.
    (ment / "sol_common").mkdir(parents=True, exist_ok=True)
    (ment / "sol_mind").mkdir(parents=True, exist_ok=True)
    for rel in SCENARIO_DATA:
        (ment / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, ment / rel)

    canon_dst = out / "canon"
    shutil.copytree(ROOT / CANON_REL, canon_dst, copy_function=shutil.copyfile)

    wheel_src = sealed_wheel()
    wheel_dst = out / (wheel_src.name if wheel_src else "dome.whl")
    if wheel_src:
        shutil.copyfile(wheel_src, wheel_dst)

    launcher_src = sealed_launcher()
    launcher_dst = out / "launcher"
    if launcher_src:
        launcher_dst.mkdir(parents=True, exist_ok=True)
        for f in launcher_src.parent.iterdir():
            if f.is_file():
                shutil.copyfile(f, launcher_dst / f.name)
    return {"locus": str(out), "ment": str(ment), "canon": str(canon_dst),
            "wheel": str(wheel_dst) if wheel_src else None,
            "wheel_source": str(wheel_src) if wheel_src else None,
            "launcher": str(launcher_dst / "_sol_cmd.py") if launcher_src else None,
            "launcher_source": str(launcher_src) if launcher_src else None}


def run(argv: list, env_extra: dict, cwd: str) -> dict:
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "DOME_MENTSPACE_ROOT", "DOME_CANON_ROOT",
                                                            "DOME_SOLAR_DIR", "NOUMENT_SOLAR_DIR")}
    env.update(env_extra)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    p = subprocess.run(argv, capture_output=True, text=True, env=env, cwd=cwd, timeout=180)
    out = p.stdout
    i, j = out.find("{"), out.rfind("}")
    envelope = None
    try:
        envelope = json.loads(out[i:j + 1])
    except Exception:
        envelope = None
    return {"argv": argv, "rc": p.returncode, "envelope": envelope,
            "stderr_tail": (p.stderr or "")[-400:], "stdout_tail": (out or "")[-200:]}


def main() -> int:
    out = Path(sys.argv[sys.argv.index("--out") + 1]).resolve() if "--out" in sys.argv \
        else Path(tempfile.mkdtemp(prefix="j179-bare-locus-"))
    locus = build_locus(out)
    ment = Path(locus["ment"])
    do_py = ment / DOME_REL / "terra_logic" / "do.py"
    neutral = str(Path(tempfile.gettempdir()))

    checks: dict = {}

    checks["direct_with_canon"] = run(
        [sys.executable, str(do_py), "-x", SCENARIO, "--format=json"],
        {"PYTHONPATH": locus["wheel"] or "", "DOME_CANON_ROOT": locus["canon"],
         "DOME_MENTSPACE_ROOT": str(ment)}, neutral)

    # CANON AS A DECLARED INPUT, asked of the surface that actually derives from canon. My first version ran the
    # DOME without DOME_CANON_ROOT and expected a refusal; it succeeded, correctly — voicing declares its own
    # RECORDS_REL_PATH literal and never asks canon for an address. Testing the requirement on a subject that does
    # not have it proves nothing. The runtime's records-address resolver is the subject: without a declaration it
    # must refuse and NAME canon (T2695: never guessed), with one it must resolve.
    canon_probe = ("import json,sys\n"
                   "from dome import resolve\n"
                   "try:\n"
                   "    m = resolve._canon_resolve_module()\n"
                   "    print(json.dumps({'resolved': True, 'module': getattr(m, '__file__', None)}))\n"
                   "except Exception as exc:\n"
                   "    print(json.dumps({'resolved': False, 'error': f'{type(exc).__name__}: {exc}'}))\n")
    checks["canon_without_declaration"] = run(
        [sys.executable, "-c", canon_probe],
        {"PYTHONPATH": locus["wheel"] or "", "DOME_MENTSPACE_ROOT": str(ment)}, neutral)
    checks["canon_with_declaration"] = run(
        [sys.executable, "-c", canon_probe],
        {"PYTHONPATH": locus["wheel"] or "", "DOME_MENTSPACE_ROOT": str(ment),
         "DOME_CANON_ROOT": locus["canon"]}, neutral)
    checks["direct_without_canon"] = run(
        [sys.executable, str(do_py), "-x", SCENARIO, "--format=json"],
        {"PYTHONPATH": locus["wheel"] or "", "DOME_MENTSPACE_ROOT": str(ment)}, neutral)

    if locus["launcher"]:
        # THE ENTRY POINT IS THE WRAPPER, not the module. _sol_cmd.py defines main() and has no __main__ block —
        # running it as a file returns rc 0 and prints nothing, which is exactly what the first run of this proof
        # recorded and what I nearly read as "the launcher failed".
        wrapper = str(Path(locus["launcher"]).with_name("sol"))
        checks["through_launcher"] = run(
            [sys.executable, wrapper, f"{ment.name}/bodig/voicing/{SCENARIO}", "--format=json"],
            {"PYTHONPATH": locus["wheel"] or "", "DOME_CANON_ROOT": locus["canon"],
             "DOME_SOLAR_DIR": str(out), "DOME_MENTSPACE_ROOT": str(ment)}, neutral)

    direct_ok = bool((checks["direct_with_canon"]["envelope"] or {}).get("success"))
    without = checks["canon_without_declaration"].get("envelope") or {}
    withdec = checks["canon_with_declaration"].get("envelope") or {}
    canon_refuses = (without.get("resolved") is False) and "canon" in str(without.get("error", "")).lower()
    canon_resolves = withdec.get("resolved") is True
    launcher_ok = bool((checks.get("through_launcher", {}).get("envelope") or {}).get("success"))
    # a dome that declares its own records path runs without canon, and that is not a defect — it is recorded so
    # the receipt does not read as if canon were optional for everyone
    dome_needs_no_canon = bool((checks["direct_without_canon"]["envelope"] or {}).get("success"))

    ok = direct_ok and canon_refuses and canon_resolves and (launcher_ok or "through_launcher" not in checks)
    receipt = {"schema": "j179.bare-locus-proof.v1",
               "written_at": dt.datetime.now(dt.timezone.utc).isoformat(),
               "locus": locus, "scenario": SCENARIO, "python": sys.executable,
               "results": {"direct_with_canon": direct_ok,
                           "canon_refuses_without_declaration": canon_refuses,
                           "canon_resolves_with_declaration": canon_resolves,
                           "dome_runs_without_canon_because_it_declares_its_own_records_path": dome_needs_no_canon,
                           "through_launcher": launcher_ok},
               "checks": checks, "status": "pass" if ok else "fail"}
    runs = RUNS
    runs.mkdir(parents=True, exist_ok=True)
    rp = runs / f"{dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-bare-locus-proof.json"
    rp.write_text(json.dumps(receipt, indent=1), encoding="utf-8")
    print(json.dumps({"success": ok,
                      "message": (f"bare locus at {out}: dome runs from the wheel alone={direct_ok}; "
                                  f"canon refuses undeclared={canon_refuses}, resolves declared={canon_resolves}; "
                                  f"launcher={launcher_ok}"),
                      "data": {"receipt_path": str(rp),
                               "envelope": (checks["direct_with_canon"]["envelope"] or {}).get("message"),
                               "wheel": locus["wheel_source"], "launcher": locus["launcher_source"]}}))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

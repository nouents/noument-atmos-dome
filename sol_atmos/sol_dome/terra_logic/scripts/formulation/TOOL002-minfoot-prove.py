#!/usr/bin/env python3
"""minfoot/prove.py — run REAL domes against a derived minimum runtime, with the live package unreachable.

    python3 sol_atmos/_tmp/minfoot/prove.py --tier a0|a1|b [--out sol_atmos/_tmp/minfoot/<tier>]

Method: a child python whose sys.path[0] is the derived package dir pre-imports `dome` BEFORE running the
dome file with runpy, so the consumer's own J010 prologue (which pushes the live pkg onto sys.path) cannot
win — `dome` is already bound in sys.modules. Every check reports what it measured, never only pass/fail.
Stdlib only. Writes nothing except <out>/prove-report.json.
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
import sys
from pathlib import Path

def _mentspace_root(start: Path) -> Path:
    """First ancestor that is a mentspace (has sol_mind and sol_atmos) — the tool may live under _tmp or under a project."""
    for p in [start] + list(start.parents):
        if (p / "sol_mind").is_dir() and (p / "sol_atmos").exists():
            return p
    raise RuntimeError(f"no mentspace root above {start}")


ROOT = _mentspace_root(Path(__file__).resolve().parent)
LIVE = ROOT / "sol_atmos/sol_dome/terra_logic/pkg"

CHILD = r'''
import sys, json, runpy, importlib.util, io, contextlib
minfoot = sys.argv[1]; target = sys.argv[2]; scenario = sys.argv[3]
sys.path.insert(0, minfoot)
spec = importlib.util.find_spec("dome")
origin = spec.origin if spec else None
try:
    import dome
    imported = dome.__file__
except Exception as exc:
    print(json.dumps({"stage": "import", "ok": False, "origin": origin, "error": repr(exc)[:400]})); sys.exit(0)
if not imported.startswith(minfoot):
    print(json.dumps({"stage": "import", "ok": False, "origin": origin, "error": "dome resolved outside minfoot: " + imported})); sys.exit(0)
names = [n for n in ("Dome", "Dome", "Argumenter", "Results", "Colorian", "Kernel") if hasattr(dome, n)]
sys.argv = [target, "-x", scenario, "--format=json"]
buf = io.StringIO(); err = io.StringIO(); rc = None
try:
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
        runpy.run_path(target, run_name="__main__")
except SystemExit as e:
    rc = e.code
except Exception as exc:
    print(json.dumps({"stage": "run", "ok": False, "imported": imported, "names": names, "error": repr(exc)[:600], "stderr_tail": err.getvalue()[-600:]})); sys.exit(0)
out = buf.getvalue()
i = out.find("{"); j = out.rfind("}")
env = None
try:
    env = json.loads(out[i:j+1]) if i >= 0 else None
except Exception:
    env = None
print(json.dumps({"stage": "run", "ok": bool(env and env.get("success") and rc in (0, None)), "rc": rc,  # T1000041: and exit zero "imported": imported, "names": names,
                  "envelope_keys": sorted(env.keys()) if isinstance(env, dict) else None,
                  "message": (env or {}).get("message") if isinstance(env, dict) else None,
                  "stdout_head": out[:200], "stderr_tail": err.getvalue()[-800:]}))
'''

INPROC = r'''
import sys, json, asyncio
minfoot = sys.argv[1]; sys.path.insert(0, minfoot)
import dome
class Probe(dome.Dome):
    DOMAIN = "minfoot"
    def register_scenarios(self, argx):
        self.add_scenario("probe.ping", self._ping, "answers", read_only=True)
    def _ping(self, app):
        return dome.Results.ok("pong", {"answer": 42})
sys.argv = ["probe", "-x", "probe.ping", "--format=json"]
import io, contextlib
buf = io.StringIO(); err = io.StringIO()
rc = None
try:
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
        d = Probe(logger=dome.Colorian("minfoot-probe"))
        rc = asyncio.run(d.create_and_run("probe"))
except SystemExit as e:
    rc = e.code
except Exception as exc:
    print(json.dumps({"stage": "inproc", "ok": False, "error": repr(exc)[:600], "stderr_tail": err.getvalue()[-600:]})); sys.exit(0)
out = buf.getvalue(); i = out.find("{"); j = out.rfind("}")
try: env = json.loads(out[i:j+1])
except Exception: env = None
print(json.dumps({"stage": "inproc", "ok": bool(env and env.get("success") and env.get("data", {}).get("answer") == 42 and rc in (0, None)), "rc": rc,  # T1000041
                  "envelope": env, "stderr_tail": err.getvalue()[-400:]}))
'''

TIERB = r'''
import sys, json
minfoot = sys.argv[1]; sys.path.insert(0, minfoot)
res = {"stage": "tier-b"}
try:
    from dome import paths
    res["messages_records_dir"] = str(paths.messages_records_dir("noument")) if hasattr(paths, "messages_records_dir") else "absent"
except Exception as exc:
    res["paths_error"] = repr(exc)[:300]
try:
    from dome import call as dcall
    res["call_module"] = dcall.__file__
except Exception as exc:
    res["call_error"] = repr(exc)[:300]
try:
    from dome import entrypoints
    sel = entrypoints.select_executable_entrypoint(sys.argv[2], "notes", dimension="work")
    res["select"] = {"selected": str(getattr(sel, "selected_path", None)), "reason": getattr(sel, "reason", None)}
except Exception as exc:
    res["select_error"] = repr(exc)[:300]
res["ok"] = "paths_error" not in res and "select_error" not in res
print(json.dumps(res))
'''


def run_child(code: str, *args: str, env_extra: dict | None = None) -> dict:
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "DOME_CANON_ROOT")}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.update(env_extra or {})
    r = subprocess.run([sys.executable, "-c", code, *args], capture_output=True, text=True, env=env, cwd=tempfile.mkdtemp(prefix="sol-child-"), timeout=120)
    line = r.stdout.strip().split("\n")[-1] if r.stdout.strip() else ""
    try:
        out = json.loads(line)
    except Exception:
        return {"ok": False, "raw_stdout": r.stdout[-500:], "raw_stderr": r.stderr[-800:], "rc": r.returncode,
                "child_rc": r.returncode}
    # T1000041 (ada 7056): a child is ok only when its own report says ok AND it exited zero -- a success JSON
    # followed by exit 23 used to read ok.
    if not isinstance(out, dict):
        return {"ok": False, "raw_stdout": r.stdout[-500:], "child_rc": r.returncode}
    out["child_rc"] = r.returncode
    if r.returncode != 0 and out.get("ok"):
        out["ok"] = False
        out["why_not_ok"] = f"the child reported ok but exited {r.returncode}"
    return out


def main() -> int:
    tier = sys.argv[sys.argv.index("--tier") + 1] if "--tier" in sys.argv else "a0"
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else ROOT / "_tmp" / "minfoot" / tier   # T5665: its designed home, not beside this script in the dome
    out = out.resolve()   # the child runs from a NEUTRAL cwd: a relative --out pointed its sys.path entry nowhere (measured 2026-09-05)
    minfoot = str(out)
    report = {"tier": tier, "minfoot": minfoot, "live_pkg_on_path": False, "checks": {}}
    # sanity: the live package must not be importable from the child's cwd
    live = run_child("import importlib.util, json, sys; print(json.dumps({'ok': importlib.util.find_spec('dome') is None}))")
    report["checks"]["live_unreachable_from_neutral_cwd"] = live
    report["checks"]["inproc_minimal_dome"] = run_child(INPROC, minfoot)
    voicing = str(ROOT / "sol_bodig/sol_voicing/terra_logic/do.py")
    report["checks"]["voicing_list_voice_colors"] = run_child(CHILD, minfoot, voicing, "voicing.list.voice_colors")
    if tier == "b":
        # CANON IS A DECLARED INPUT (J179 W3 step 4.4). From outside any mentspace the runtime has no ancestor
        # carrying canon, and BOTH halves are the evidence: without a declaration it REFUSES to derive a records
        # address (T2695 — never guessed), and with DOME_CANON_ROOT it resolves. Recording only the second would
        # prove a capability; recording only the first would prove a limit. The pair proves the contract.
        report["checks"]["tier_b_raises_without_canon"] = run_child(TIERB, minfoot, str(ROOT))
        canon_root = str(ROOT / "sol_common" / "sol_canon" / "terra_logic" / "lib" / "matrix")
        report["checks"]["tier_b_resolves_with_declared_canon"] = run_child(
            TIERB, minfoot, str(ROOT), env_extra={"DOME_CANON_ROOT": canon_root})
        report["declared_canon_root"] = canon_root
        notes = str(ROOT / "sol_work/sol_notes/terra_logic/do.py")
        report["checks"]["notes_do_scenarios"] = run_child(CHILD, minfoot, notes, "do.scenarios")
    (out / "prove-report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    summary = {k: v.get("ok") for k, v in report["checks"].items()}
    if tier == "b":
        # the refusal half PASSES when it refuses: ok=False with a canon error is the contract holding
        raised = report["checks"]["tier_b_raises_without_canon"]
        summary["tier_b_raises_without_canon"] = (
            raised.get("ok") is False and "canon" in str(raised.get("paths_error", "")).lower())
        report["checks"]["tier_b_raises_without_canon"]["expected_refusal"] = summary["tier_b_raises_without_canon"]
    (out / "prove-report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({"tier": tier, "summary": summary}, indent=1))
    return 0 if all(summary.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())

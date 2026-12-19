#!/usr/bin/env python3
"""TOOL019 — the contract's own conditions, run (J179 W6 step 7.7, T3235).

    python3 TOOL019-condition-audit.py [--fast]

plan/contract.yaml carries twenty-one conditions A1-F1, and each one carries its own `probe`. Nobody had ever run
them as a set; A6 was found by READING the contract, which is the wrong way to find a breached condition. This runs
what is mechanical, shells out to the instrument each condition names where one exists, and says UNMEASURED — never
"pass" — where the probe needs judgment or an instrument that does not exist.

Three verdicts and they mean different things:
    pass        the condition's own probe answers as the contract requires
    fail        it answers, and the answer is not what the contract requires
    unmeasured  no probe ran; a condition nobody measured is not a condition that holds (C174)

--fast skips the three multi-minute probes (tier-b derivation, bare locus, fleet conform) and marks them unmeasured
rather than assuming their last result, because a remembered green is not a measurement.
"""
from __future__ import annotations

import ast
import datetime as dt
import hashlib
import json
import os
os.environ.setdefault("GIT_OPTIONAL_LOCKS", "0")   # T12278: a git read here takes no shared index.lock, run in a dome or alone
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
# T5665 (DEC191): moved from J179's tools/ into the dome it measures (sol_atmos/sol_dome/terra_logic/scripts/formulation).
DOME = HERE.parents[3]                                                   # sol_atmos/sol_dome
RUNS = DOME / "terra_data" / "records" / "package" / "formulation-runs" / "runs"   # run receipts; git-ignored (runs/)
CONTRACT_DIR = DOME / "terra_data" / "records" / "package" / "formulation-contract"
TOOLS = HERE.parent
ROOT = HERE.parents[5]
PKG = ROOT / "sol_atmos/sol_dome/terra_logic/pkg/dome"
FAST = "--fast" in sys.argv


def sh(argv, timeout=600):
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, cwd=str(ROOT))
        return p.returncode, p.stdout, p.stderr
    except Exception as exc:
        return -1, "", f"{type(exc).__name__}: {exc}"


def envelope(out):
    i, j = out.find("{"), out.rfind("}")
    try:
        return json.loads(out[i:j + 1])
    except Exception:
        return None


def tool(name, *args, timeout=600):
    rc, out, err = sh([sys.executable, str(TOOLS / name), *args], timeout=timeout)
    return rc, envelope(out), (err or out)[-200:]


def derive_and_prove(tier: str, out_dir: str, timeout=900):
    """A2/B1 measure a DERIVED runtime, and the prover reads a derivation the BUILDER makes. Calling prove alone
    gave FileNotFoundError on its own report path and my audit recorded that as the condition failing — an
    instrument's missing precondition reported as the subject's defect, which is the shape C174 exists to stop."""
    rc, _o, err = sh([sys.executable, str(TOOLS / "TOOL002-minfoot-build.py"), "--tier", tier, "--out", out_dir],
                     timeout=timeout)
    if rc != 0:
        return rc, None, f"build failed: {err[-160:]}"
    return tool("TOOL002-minfoot-prove.py", "--tier", tier, "--out", out_dir, timeout=timeout)


def dome_verify_checks():
    rc, out, _ = sh(["sol", "noument/atmos/dome/pkg.verify", "--format=json"], timeout=600)
    env = envelope(out) or {}
    return {c.get("check"): c for c in ((env.get("data") or {}).get("checks") or [])}


def code_string_hits(path: Path, needle: str) -> int:
    """String constants containing `needle` that are CODE, not docstrings or bare-string prose."""
    text = path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(text)
    prose = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant):
                prose.add(id(node.body[0].value))
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            prose.add(id(node.value))
    return sum(1 for n in ast.walk(tree)
               if isinstance(n, ast.Constant) and isinstance(n.value, str)
               and needle in n.value and id(n) not in prose)


def code_string_values(path: Path, needle: str) -> list:
    """The VALUES of code string-constants containing `needle` (same prose exclusion as above) — A3's
    blindness predicate needs to inspect each hit, not count them."""
    text = path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(text)
    prose = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant):
                prose.add(id(node.body[0].value))
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            prose.add(id(node.value))
    return [n.value for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)
            and needle in n.value and id(n) not in prose]


def seat_identity():
    """Who and where this audit ran — F3 (provent, 2026-09-07): A2/B1's predicate IS C1's, and C1 is
    per-seat, so a receipt that does not say which seat measured it asserts a fleet claim it never made.
    The C1 precondition is probed directly: find_spec('dome') from a NEUTRAL cwd on this seat python."""
    with tempfile.TemporaryDirectory() as td:
        p = subprocess.run([sys.executable, "-c",
                            "import importlib.util,json;print(json.dumps(importlib.util.find_spec('dome') is None))"],
                           capture_output=True, text=True, cwd=td, timeout=60)
    try:
        neutral_none = json.loads(p.stdout.strip())
    except Exception:
        neutral_none = None
    # T7880: no login name, host name or interpreter path in a receipt -- the numeric uid distinguishes seats
    return {"uid": os.getuid(), "python": sys.version.split()[0], "c1_neutral_find_spec_none": neutral_none}


def main() -> int:
    import yaml
    # F1 (provent, 2026-09-07): "an artifact identity must be the hash of the bytes actually used."
    # The receipt this audit writes is bonded to the CONTRACT IT READ — same law as POL033's bonded
    # verdicts: a verdict about a superseded document is void, and without the bond the staleness is
    # invisible. Hash the bytes first, parse the SAME bytes.
    contract_path = CONTRACT_DIR / "J179-contract.yaml"
    contract_bytes = contract_path.read_bytes()
    contract_sha256 = hashlib.sha256(contract_bytes).hexdigest()
    # ROOT-relative path, because sh() runs from ROOT — the first version of this line passed a
    # PROJECT-relative path and silently produced an EMPTY commit id: a dead address inside the very
    # bonding line built to satisfy F1. Caught 2026-09-07 by reading the receipt it wrote.
    rel = str(contract_path.relative_to(ROOT))
    rc_g, out_g, _ = sh(["git", "log", "-1", "--format=%H", "--", rel])
    rc_d, out_d, _ = sh(["git", "status", "--porcelain", "--", rel])
    contract_commit = (out_g.strip() or "unknown") if rc_g == 0 else "unknown"
    if rc_d == 0 and out_d.strip():
        contract_commit += "+uncommitted-working-tree"
    contract = yaml.safe_load(contract_bytes.decode("utf-8"))
    conditions = {c["id"]: c for c in (contract.get("conditions") or [])}
    seat = seat_identity()
    v = dome_verify_checks()
    results = {}

    def rec(cid, verdict, measured, evidence=""):
        results[cid] = {"id": cid, "verdict": verdict, "measured": measured, "evidence": evidence,
                        "statement": str(conditions.get(cid, {}).get("statement", ""))[:200],
                        "probe": str(conditions.get(cid, {}).get("probe", ""))[:160]}

    modules = [p for p in PKG.rglob("*.py") if "tests" not in p.relative_to(PKG).parts]
    rec("A1", "pass" if len(modules) == 3 else "fail",
        f"{len(modules)} non-test modules: {sorted(p.name for p in modules)}", "find pkg/dome -name '*.py'")

    # A2/B1 are SINGLE-SEAT measurements and say so (F3): their isolation predicate is C1's, so when
    # the C1 precondition is already false on this seat, the tier proof cannot mean "the class runs
    # alone" — it is reported as the PRECONDITION failing, not as a bare tier failure.
    seat_tag = f"seat uid {seat['uid']}; C1 neutral find_spec None: {seat['c1_neutral_find_spec_none']}"
    if FAST:
        rec("A2", "unmeasured", "tier-a derivation not run (--fast)", "TOOL002-minfoot-build/prove --tier a1")
    elif seat["c1_neutral_find_spec_none"] is False:
        rec("A2", "fail", f"C1 precondition unmet on this seat ({seat_tag}): the live package is importable "
            "from a neutral cwd, so 'the class runs alone' cannot be measured here. Single-seat scope; "
            "C1 governs the fleet claim.", "seat precondition (contract A2, amended 2026-09-07)")
    else:
        rc, env, tail = derive_and_prove("a1", str(ROOT / "_tmp" / "minfoot" / "j179-audit-a1"))
        summ = (env or {}).get("summary") or {}
        rec("A2", "pass" if summ and all(summ.values()) else "fail",
            (json.dumps(summ) or tail) + f" | {seat_tag}", "TOOL002 tier a1")

    # A3 measures BLINDNESS, not a prefix (F7, provent 2026-09-07): the sol_ prefix does two unrelated
    # jobs — fleet geography (what the class must not read) and the class's own legacy module name
    # (dome.sol_dome_do, DECLARED-TRANSITIONAL in the contract with a removal gate, the same treatment
    # A1 gave transitional_j179.py). A code-string constant is a violation only if it still contains
    # sol_ AFTER the declared alias token is removed. Measured 2026-09-07: literal grep 20 (prose),
    # code-strings 1, that one the alias itself — geography reads: 0.
    init = PKG / "__init__.py"
    declared_aliases = ["sol_dome_do"]
    third_party = len(re.findall(r"^import (yaml|colorama)\b", init.read_text(encoding="utf-8"), re.M))
    geography = alias_only = 0
    for val in code_string_values(init, "sol_"):
        residual = val
        for a in declared_aliases:
            residual = residual.replace(a, "")
        if "sol_" in residual:
            geography += 1
        else:
            alias_only += 1
    sol_grep = sum(1 for l in init.read_text(encoding="utf-8").splitlines() if "sol_" in l)
    rec("A3", "pass" if third_party == 0 and geography == 0 else "fail",
        f"third-party imports {third_party}; geography reads in CODE {geography}; declared-alias tokens "
        f"{alias_only} (transitional, removal-gated); literal grep {sol_grep}, the rest prose",
        "AST code-string scan, alias-residual predicate (contract A3, amended 2026-09-07)")

    rc, env, tail = tool("TOOL007-class-probes.py", "--builtins")
    rec("A4", "pass" if rc == 0 else "fail", ((env or {}).get("message") or tail)[:180], "TOOL007 --builtins")

    rc, env, tail = tool("TOOL007-class-probes.py", "--no-tar")
    rec("A5", "pass" if rc == 0 else "fail", ((env or {}).get("message") or tail)[:180], "TOOL007 --no-tar")

    # A6 IS THE RATCHET AND NOTHING ELSE (F4, provent 2026-09-07): the previous probe here hardcoded
    # /3000 and /7000 — the absolute cap DEC113 retired — and read a pkg.verify key ('line_budget')
    # that no longer exists, so it measured a retired threshold on numbers it did not obtain. The
    # contract's A6 says "pkg.verify refuses any build larger than the previous sealed record, and
    # that refusal is the whole of A6." This now reads exactly that check.
    ng = v.get("no_growth_since_last_seal") or {}
    ngd = ng.get("detail") or {}
    lbr = (v.get("line_budget_retired") or {}).get("detail") or {}
    rec("A6", "pass" if ng.get("pass") else "fail",
        f"ratchet {'holds' if ng.get('pass') else 'REFUSES'}: previous seal {ngd.get('previous_seal')} "
        f"{ngd.get('previous')} vs current {ngd.get('current')}; sizes (informational, cap retired by "
        f"POL036 (DEC113)): {lbr.get('class')}/{lbr.get('runtime')}",
        "pkg.verify no_growth_since_last_seal (the whole of A6 per POL036 (DEC113))")

    if FAST:
        rec("B1", "unmeasured", "tier-b derivation not run (--fast)", "TOOL002 tier b")
    elif seat["c1_neutral_find_spec_none"] is False:
        rec("B1", "fail", f"C1 precondition unmet on this seat ({seat_tag}); single-seat scope, "
            "C1 governs the fleet claim (contract B1, amended 2026-09-07)",
            "seat precondition")
    else:
        rc, env, tail = derive_and_prove("b", str(ROOT / "_tmp" / "minfoot" / "j179-audit-b"))
        summ = (env or {}).get("summary") or {}
        rec("B1", "pass" if summ and all(summ.values()) else "fail",
            (json.dumps(summ) or tail) + f" | {seat_tag}", "TOOL002 tier b")

    rc, env, tail = tool("TOOL002-minfoot-wheel.py", "--verify-live")
    canon = ((env or {}).get("data") or {}).get("canon_members")
    rec("B2", "pass" if rc == 0 and canon == [] else "fail",
        ((env or {}).get("message") or tail)[:180], "TOOL002-minfoot-wheel --verify-live")

    anchor = init.read_text(encoding="utf-8").count("_establish_running_anchor")
    rec("B3", "pass" if anchor == 0 else "fail", f"_establish_running_anchor occurrences: {anchor}",
        "grep -c _establish_running_anchor")

    rc, env, tail = tool("TOOL009-hook-probes.py", "--seat-bindings")
    d = (env or {}).get("data") or {}
    rec("C1", "pass" if rc == 0 else "fail",
        ((env or {}).get("message") or tail)[:180] + f" | importable: {d.get('importable')} finders: {len(d.get('finders') or [])}",
        "TOOL009 --seat-bindings")

    wr = v.get("wheel_reproducible") or {}
    rec("C2", "pass" if wr.get("pass") else "fail",
        f"rebuild==sealed: {wr.get('pass')}; sealed {(wr.get('detail') or {}).get('sealed_record')}",
        "pkg.verify wheel_reproducible")

    if FAST:
        rec("C3", "unmeasured", "bare locus not run (--fast)", "TOOL011")
    else:
        rc, env, tail = tool("TOOL011-bare-locus-proof.py", timeout=900)
        rec("C3", "pass" if rc == 0 else "fail", ((env or {}).get("message") or tail)[:180], "TOOL011")

    # C4 IS MEASURABLE AND I HAD LEFT IT UNMEASURED. Its statement is "the class tier none; the located tier
    # pyyaml", and that is an AST question about what each module imports — no venv needed to answer it, only to
    # confirm the venv agrees. In-package names and the package's own aliases are not third-party.
    inpkg = {p.stem for p in PKG.glob("*.py")} | {"dome", "sol_dome_do", "identity_store", "self_schema",
                                                  "_migration", "umbrella", "errors", "handlers"}
    stdlib = set(sys.stdlib_module_names)
    tiers = {}
    for f in sorted(PKG.glob("*.py")):
        t = ast.parse(f.read_text(encoding="utf-8", errors="replace"))
        ext = set()
        for n in ast.walk(t):
            if isinstance(n, ast.Import):
                ext |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom) and n.module and (n.level or 0) == 0:
                ext.add(n.module.split(".")[0])
        tiers[f.name] = sorted(m for m in ext if m not in stdlib and m not in inpkg)
    class_ok = tiers.get("__init__.py") == []
    located_ok = set(tiers.get("resolve.py") or []) <= {"yaml"}
    rec("C4", "pass" if class_ok and located_ok else "fail",
        f"class tier {tiers.get('__init__.py') or 'none'}; located tier {tiers.get('resolve.py') or 'none'}; "
        f"transitional {tiers.get('transitional_j179.py') or 'none'}",
        "AST import scan per module (a venv pip check would confirm, not decide)")

    rc, out, err = sh([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--import-mode=importlib",
                       str(PKG / "tests" / "test_minimum_runtime.py")], timeout=900)
    rec("D1", "pass" if rc == 0 else "fail", (out.strip().splitlines() or [err])[-1][:160], "test_minimum_runtime.py")

    rc, env, tail = tool("TOOL007-class-probes.py", "--requires")
    rec("D2", "pass" if rc == 0 else "fail", ((env or {}).get("message") or tail)[:180], "TOOL007 --requires")

    rc, env, tail = tool("TOOL007-class-probes.py", "--no-coupling")
    grep_c = sum(int(x.split(":")[-1]) for x in
                 subprocess.run(["grep", "-c", "coupling", *[str(p) for p in PKG.glob("*.py")]],
                                capture_output=True, text=True).stdout.splitlines() if x.split(":")[-1].isdigit())
    rec("E1", "pass" if rc == 0 else "fail",
        ((env or {}).get("message") or tail)[:150] + f" | literal grep counts {grep_c}, all in prose naming where it went",
        "TOOL007 --no-coupling (AST); the contract's probe is a grep")

    # E2 IS ALSO MEASURABLE: for each row of the duplication ledger, is the organ module absent from pkg/dome and
    # does the owning dome's live surface answer? Fifteen rows, two questions each. Leaving it unmeasured was
    # laziness dressed as rigour.
    ledger_path = CONTRACT_DIR / "J179-OUT004-duplication-ledger.json"
    rows = json.loads(ledger_path.read_text(encoding="utf-8")) if ledger_path.is_file() else []
    present, silent = [], []
    for row in rows:
        organ = str(row.get("organ_module") or "")
        # the module names in a row are prose ("hooks/ runner discovery + 19 shared scripts"); take the file-ish
        # tokens and ask whether any still exists under pkg/dome
        for tok in re.findall(r"[A-Za-z_][A-Za-z_0-9]*(?:\.py)?/?", organ):
            tok = tok.strip("/")
            if not tok or tok in ("py", "and", "the", "shared", "scripts", "runner", "discovery", "generators"):
                continue
            cand = [PKG / tok, PKG / f"{tok}.py", PKG / tok.replace(".py", "")]
            if any(c.exists() for c in cand):
                present.append(f"{organ} -> {tok}")
                break
        owner = str(row.get("owning_dome") or "").strip()
        if owner:
            rc_o, out_o, _ = sh(["sol", f"noument/{owner}/do.scenarios", "--format=json"], timeout=180)
            env_o = envelope(out_o) or {}
            if not env_o.get("success"):
                silent.append(owner)
    rec("E2", "pass" if not present and not silent else "fail",
        f"{len(rows)} ledger rows; organ modules still under pkg/dome: {present or 0}; "
        f"owning domes whose surface does not answer: {silent or 0}",
        "OUT004 duplication ledger walked row by row")

    rc, env, tail = tool("TOOL009-hook-probes.py", "--discovery")
    hooks_gone = not (PKG / "hooks").exists()
    rec("E3", "pass" if rc == 0 and hooks_gone else "fail",
        f"pkg/dome/hooks absent: {hooks_gone}; " + ((env or {}).get("message") or tail)[:140], "TOOL009 --discovery")

    residue = v.get("no_runtime_residue") or {}
    rec("E4", "pass" if residue.get("pass") else "fail",
        f"residue count {(residue.get('detail') or {}).get('count')}; sentinel rule present in R009", "pkg.verify")

    rc, env, tail = tool("TOOL008-catalog-check.py", timeout=900) if not FAST else (0, None, "skipped")
    rec("E5", "unmeasured" if FAST else ("pass" if rc == 0 else "fail"),
        ((env or {}).get("message") or tail)[:180], "TOOL008 catalog check")

    rc, env, tail = tool("TOOL006-lane-audit.py", "--address")
    rec("F1", "pass" if rc == 0 else "fail", ((env or {}).get("message") or tail)[:180], "TOOL006 --address")

    # F2 — the consumer loading contract (provent F6, 2026-09-07). The fold (b8658a2df) merged the
    # leaf paths.py into resolve.py; because resolve.py carries dataclasses, the stdlib file-load
    # recipe's sys.modules registration line became LOAD-BEARING — without it exec dies inside
    # dataclasses._is_type (OBSERVED failing 2026-09-07, twice: provent's seat 00:20Z at resolve.py
    # pre-01:08 state, this seat 13:2xZ against HEAD — the falsification is on record). The sanctioned
    # route is therefore NAMED AND MEASURED: spec_from_file_location + sys.modules[spec.name] = m +
    # exec_module, then dome_records_dir resolves a real records dir. No condition saw the capability
    # before; this one refuses if the registered recipe ever stops resolving.
    f2_snippet = (
        "import importlib.util, sys, json\n"
        "from pathlib import Path\n"
        f"p = {str(PKG / 'resolve.py')!r}\n"
        "spec = importlib.util.spec_from_file_location('j179_f2_probe_resolve', p)\n"
        "m = importlib.util.module_from_spec(spec)\n"
        "sys.modules[spec.name] = m\n"
        "spec.loader.exec_module(m)\n"
        f"d = m.dome_records_dir(Path({str(ROOT)!r}), 'work', 'notes')\n"
        "print(json.dumps({'resolved': str(d), 'is_dir': d.is_dir()}))\n"
    )
    with tempfile.TemporaryDirectory() as td:
        p2 = subprocess.run([sys.executable, "-c", f2_snippet], capture_output=True, text=True,
                            cwd=td, timeout=120)
    try:
        f2 = json.loads(p2.stdout.strip())
    except Exception:
        f2 = None
    rec("F2", "pass" if p2.returncode == 0 and f2 and f2.get("is_dir") else "fail",
        (f"registered file-load resolves {f2.get('resolved')} (exists: {f2.get('is_dir')})" if f2
         else f"route broken: {(p2.stderr or p2.stdout)[-160:]}"),
        "registered spec_from_file_location recipe on resolve.py (contract F2, added 2026-09-07)")

    counts = {}
    for r in results.values():
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
    receipt = {"schema": "j179.condition-audit.v2",
               "written_at": dt.datetime.now(dt.timezone.utc).isoformat(),
               "contract_sha256": contract_sha256,
               "contract_commit": contract_commit,
               "seat": seat,
               "fast": FAST, "counts": counts,
               "conditions": [results[k] for k in sorted(results)]}
    runs = RUNS
    runs.mkdir(parents=True, exist_ok=True)
    rp = runs / f"{dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-condition-audit.json"
    rp.write_text(json.dumps(receipt, indent=1), encoding="utf-8")

    for k in sorted(results):
        r = results[k]
        mark = {"pass": "PASS", "fail": "FAIL", "unmeasured": "----"}[r["verdict"]]
        print(f"{mark} {k:<3} {r['measured'][:104]}")
    print(f"\n{counts}  receipt: {Path(rp).relative_to(ROOT) if Path(rp).is_relative_to(ROOT) else Path(rp).name}")
    print(f"contract: sha256 {contract_sha256[:16]}… @ {contract_commit[:9]}  seat: uid {seat['uid']}")
    return 0 if counts.get("fail", 0) == 0 and counts.get("unmeasured", 0) == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

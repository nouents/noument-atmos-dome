#!/usr/bin/env python3
"""TOOL001 — J179 phase-1 recorded probe for sections 2 (logical graph) and 4 (structure).

Read-only. Run from the noument mentspace root:
    python3 sol_atmos/sol_dome/terra_logic/scripts/formulation/TOOL001-graph-probe.py [--out runs/<file>.json]

Measures, over sol_atmos/sol_dome/terra_logic/pkg/dome (tests, _tmp, __pycache__ excluded):
  shape      files / LOC / importable modules
  graph      internal import edges (top-level vs lazy), fan-in/fan-out, SCC cycles
  bare       bare self-imports (`from paths import …`) that resolve only with pkg/dome itself on sys.path
  upward     imports into mentspace code (sol_*), and whether each target resolves anywhere under solar
  thirdparty non-stdlib, non-dome imports (yaml, …)
  accretion  functions > 150 lines; SelfDome/Dome builtin scenario names by prefix; ment-name literals;
             retired vocabulary; 180-day git churn per module and first-appearance date
  cost       wall time of one read-only scenario through `sol` vs the dome invoked directly

Every number in OUT002 that cites TOOL001 reproduces from this file. Stdlib only; never imports `dome`.
"""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]  # formulation/ scripts/ terra_logic/ sol_dome/ sol_atmos/ -> mentspace root (T5665: moved from J179 tools/)
SOLAR = ROOT.parent
PKG = ROOT / "sol_atmos" / "sol_dome" / "terra_logic" / "pkg"
DOME = PKG / "dome"
EXCLUDE_DIRS = {"tests", "_tmp", "__pycache__", "_examples"}
LONG_FUNC = 150

STDLIB = set(sys.stdlib_module_names) if hasattr(sys, "stdlib_module_names") else set()
RETIRED = {
    "basis": r"\bbasis\b",
    "presol": r"\bpresol\b",
    "sol_self": r"\bsol_self\b",
    "dome_pkg": r"\bdome_pkg\b",
    "sol_dome_es": r"\bsol_dome_es\b",
    "legacy_flat_do": r"sol_domain/sol_\w+_do\.py",
    "legacy_home_dome": r"/c/dome\b",
    "_runtime/domepack": r"_runtime/domepack",
}


def modules() -> dict[str, Path]:
    out = {}
    for p in sorted(DOME.rglob("*.py")):
        rel = p.relative_to(DOME)
        if any(part in EXCLUDE_DIRS for part in rel.parts):
            continue
        name = "dome." + ".".join(rel.with_suffix("").parts)
        if name.endswith(".__init__"):
            name = name[: -len(".__init__")]
        out[name] = p
    return out


def ment_names() -> list[str]:
    names = []
    for d in SOLAR.iterdir():
        if d.is_dir() and not d.name.startswith((".", "_")) and (d / "sol_mind").exists():
            names.append(d.name)
    return sorted(names)


def resolve_import(node: ast.AST, cur: str, known: set[str], is_pkg: bool = False) -> list[dict]:
    """Return one record per imported name: target module, kind.

    A package `__init__` resolves relative imports against ITSELF; a plain module against its parent.
    """
    recs = []
    cur_pkg = cur if is_pkg else (cur.rsplit(".", 1)[0] if "." in cur else cur)
    if isinstance(node, ast.Import):
        for a in node.names:
            recs.append({"target": a.name, "level": 0})
    elif isinstance(node, ast.ImportFrom):
        mod = node.module or ""
        if node.level:
            base = cur_pkg.split(".")
            base = base[: len(base) - (node.level - 1)] if node.level > 1 else base
            full = ".".join(base + ([mod] if mod else []))
            for a in node.names:
                sub = full + "." + a.name
                recs.append({"target": sub if sub in known else full, "level": node.level})
        else:
            for a in node.names:
                sub = mod + "." + a.name
                recs.append({"target": sub if sub in known else mod, "level": 0})
    return recs


def classify(target: str, known: set[str], bare_names: set[str]) -> str:
    top = target.split(".")[0]
    if target in known or (target.startswith("dome.") and any(k.startswith(target) for k in known)) or target == "dome":
        return "internal"
    if top in bare_names:
        return "bare_self"
    if top.startswith("sol_"):
        return "upward"
    if top in STDLIB:
        return "stdlib"
    return "thirdparty"


def tarjan(edges: dict[str, set[str]]) -> list[list[str]]:
    index = {}; low = {}; stack = []; on = set(); out = []; counter = [0]

    def strong(v):
        index[v] = low[v] = counter[0]; counter[0] += 1
        stack.append(v); on.add(v)
        for w in edges.get(v, ()):
            if w not in index:
                strong(w); low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop(); on.discard(w); comp.append(w)
                if w == v:
                    break
            if len(comp) > 1:
                out.append(sorted(comp))

    sys.setrecursionlimit(10000)
    for v in list(edges):
        if v not in index:
            strong(v)
    return sorted(out)


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True).stdout.strip()


def upward_resolves(top: str) -> list[str]:
    """Does a `sol_*` import target exist anywhere under solar (excluding archives)?"""
    hits = []
    pat = top.split(".")[0]
    try:
        res = subprocess.run(
            ["find", str(SOLAR), "-maxdepth", "5", "(", "-name", pat, "-o", "-name", pat + ".py", ")",
             "-not", "-path", "*/_archive/*", "-not", "-path", "*/.j054*", "-not", "-path", "*/__pycache__/*"],
            capture_output=True, text=True, timeout=120)
        hits = [h for h in res.stdout.split("\n") if h]
    except Exception as exc:  # noqa: BLE001
        hits = [f"probe-error: {exc}"]
    return hits[:5]


def timed(cmd: list[str], env: dict, runs: int = 3) -> dict:
    samples = []
    rc = None
    for _ in range(runs):
        t0 = time.perf_counter()
        r = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=str(ROOT))
        samples.append(round(time.perf_counter() - t0, 3))
        rc = r.returncode
    return {"cmd": " ".join(cmd), "rc": rc, "samples_s": samples, "min_s": min(samples)}


def main() -> int:
    out_path = None
    if "--out" in sys.argv:
        out_path = Path(sys.argv[sys.argv.index("--out") + 1])
    mods = modules()
    known = set(mods)
    bare_names = {m.split(".")[-1] for m in mods}  # any module basename: a bare import of a sibling at any depth
    pkgs = {m for m, p in mods.items() if p.name == "__init__.py"}
    ments = ment_names()
    ment_re = re.compile(r"\b(" + "|".join(map(re.escape, ments)) + r")\b") if ments else None

    shape = {"files": len(mods), "loc": 0, "modules": sorted(mods)}
    edges_top: dict[str, set[str]] = defaultdict(set)
    edges_all: dict[str, set[str]] = defaultdict(set)
    bare, upward, third = [], [], defaultdict(list)
    long_funcs, literals, retired = [], defaultdict(list), defaultdict(lambda: defaultdict(int))
    per_module = {}

    for name, path in mods.items():
        src = path.read_text(encoding="utf-8", errors="replace")
        lines = src.count("\n") + 1
        shape["loc"] += lines
        try:
            tree = ast.parse(src)
        except SyntaxError as exc:
            per_module[name] = {"loc": lines, "parse_error": str(exc)}
            continue
        # function nesting map so lazy imports are recognized
        func_ranges = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                length = (node.end_lineno or node.lineno) - node.lineno + 1
                func_ranges.append((node.lineno, node.end_lineno or node.lineno))
                if length > LONG_FUNC:
                    long_funcs.append({"module": name, "func": node.name, "line": node.lineno, "lines": length})
        n_top = n_lazy = 0
        for node in ast.walk(tree):
            if not isinstance(node, (ast.Import, ast.ImportFrom)):
                continue
            lazy = any(a <= node.lineno <= b for a, b in func_ranges)
            for rec in resolve_import(node, name, known, is_pkg=name in pkgs):
                kind = classify(rec["target"], known, bare_names)
                entry = {"module": name, "line": node.lineno, "target": rec["target"], "lazy": lazy}
                if kind == "internal":
                    tgt = rec["target"]
                    if tgt not in known:  # collapse `dome.x.Symbol` to its module
                        cands = [k for k in known if tgt.startswith(k + ".")] or ["dome"]
                        tgt = max(cands, key=len)
                    if tgt != name:
                        edges_all[name].add(tgt)
                        if not lazy:
                            edges_top[name].add(tgt)
                            n_top += 1
                        else:
                            n_lazy += 1
                elif kind == "bare_self":
                    bare.append(entry)
                elif kind == "upward":
                    upward.append(entry)
                elif kind == "thirdparty":
                    third[rec["target"].split(".")[0]].append(f"{name}:{node.lineno}")
        # literals + retired vocabulary
        for i, line in enumerate(src.split("\n"), 1):
            if ment_re:
                for m in ment_re.finditer(line):
                    literals[m.group(1)].append(f"{name}:{i}")
            for key, pat in RETIRED.items():
                if re.search(pat, line):
                    retired[name][key] += 1
        per_module[name] = {"loc": lines, "imports_top": n_top, "imports_lazy": n_lazy}

    fan_out = {m: len(edges_top.get(m, ())) for m in mods}
    fan_in = defaultdict(int)
    for src_m, tg in edges_top.items():
        for t in tg:
            fan_in[t] += 1
    fan_in_all = defaultdict(int)
    for src_m, tg in edges_all.items():
        for t in tg:
            fan_in_all[t] += 1

    # upward targets: resolve
    up_targets = sorted({e["target"].split(".")[0] if not e["target"].startswith("sol_common") else ".".join(e["target"].split(".")[:2]) for e in upward})
    up_resolution = {t: upward_resolves(t.split(".")[-1] if "." in t else t) for t in up_targets}

    # builtin scenario names by prefix (sol_dome_do.py), attributed to enclosing class
    sdd = DOME / "sol_dome_do.py"
    builtins = defaultdict(lambda: defaultdict(int))
    if sdd.exists():
        src = sdd.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(src)
        classes = [(c.name, c.lineno, c.end_lineno or c.lineno) for c in tree.body if isinstance(c, ast.ClassDef)]

        def cls_at(ln):
            for cname, a, b in classes:
                if a <= ln <= b:
                    return cname
            return "<module>"
        for i, line in enumerate(src.split("\n"), 1):
            m = re.search(r'(?:add_scenario|add_scenario_alias)\(\s*["\']([a-z_][\w.]*)["\']', line) or re.search(r'_name\s*=\s*["\']([a-z_][\w.]*\.[\w.]+)["\']', line)
            if m:
                builtins[cls_at(i)][m.group(1).split(".")[0]] += 1

    # churn per module (180 days) + first appearance in this tree
    churn = {}
    for name, path in mods.items():
        rel = str(path.relative_to(ROOT))
        n180 = git("log", "--since=180.days", "--format=%h", "--follow", "--", rel)
        first = git("log", "--diff-filter=A", "--format=%ad", "--date=short", "--follow", "--", rel)
        authors = git("log", "--since=180.days", "--format=%an", "--follow", "--", rel)
        churn[name] = {
            "commits_180d": len([x for x in n180.split("\n") if x]),
            "first_seen": first.split("\n")[-1] if first else None,
            "authors_180d": sorted(set(a for a in authors.split("\n") if a)),
        }

    # per-call cost
    env = dict(os.environ)
    sol_bin = subprocess.run(["which", "sol"], capture_output=True, text=True).stdout.strip()
    sol_real = os.path.realpath(sol_bin) if sol_bin else None
    env_direct = dict(env); env_direct["PYTHONPATH"] = str(PKG)
    cost = {
        "sol_bin": sol_bin, "sol_realpath": sol_real,
        "via_sol": timed(["sol", "noument/atmos/dome/pkg.status", "--format=json"], env),
        "direct": timed([sys.executable, str(ROOT / "sol_atmos/sol_dome/terra_logic/do.py"), "-x", "pkg.status", "--format=json"], env_direct),
        "import_dome_only": timed([sys.executable, "-c", "import dome"], env_direct),
        "python": sys.executable,
    }

    result = {
        "schema": "j179.tool001.graph_probe.v1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "root": str(ROOT), "package": str(DOME),
        "shape": {"files": shape["files"], "loc": shape["loc"], "modules": shape["modules"]},
        "graph": {
            "edges_top_level": {k: sorted(v) for k, v in sorted(edges_top.items())},
            "edges_lazy_only": {k: sorted(v - edges_top.get(k, set())) for k, v in sorted(edges_all.items()) if v - edges_top.get(k, set())},
            "fan_in_top": dict(sorted(fan_in.items(), key=lambda kv: -kv[1])),
            "fan_in_all": dict(sorted(fan_in_all.items(), key=lambda kv: -kv[1])),
            "fan_out_top": dict(sorted(fan_out.items(), key=lambda kv: -kv[1])),
            "cycles_top_level": tarjan(edges_top),
            "cycles_including_lazy": tarjan(edges_all),
        },
        "bare_self_imports": bare,
        "upward_imports": upward,
        "upward_resolution": up_resolution,
        "thirdparty_imports": {k: v for k, v in sorted(third.items())},
        "accretion": {
            "long_functions": sorted(long_funcs, key=lambda x: -x["lines"]),
            "long_function_count": len(long_funcs),
            "builtin_scenarios_by_class_and_prefix": {c: dict(sorted(p.items(), key=lambda kv: -kv[1])) for c, p in builtins.items()},
            "ment_literals": {k: {"count": len(v), "sample": v[:8]} for k, v in sorted(literals.items(), key=lambda kv: -len(kv[1]))},
            "retired_vocabulary": {m: dict(d) for m, d in sorted(retired.items())},
            "churn_180d": churn,
        },
        "per_module": per_module,
        "cost": cost,
    }
    text = json.dumps(result, indent=1, sort_keys=False)
    if out_path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text)
        print(f"wrote {out_path} ({len(text)} bytes)")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

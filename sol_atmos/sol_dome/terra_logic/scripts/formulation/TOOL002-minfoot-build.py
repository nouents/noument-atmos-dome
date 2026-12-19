#!/usr/bin/env python3
"""minfoot/build.py — derive the minimum dome runtime from the LIVE package by AST. Never a hand copy.

Run from the noument mentspace root:
    python3 sol_atmos/_tmp/minfoot/build.py --tier a0|a1|b [--out sol_atmos/_tmp/minfoot/<tier>]

Tiers
  a0  the class as it is: Kernel, Scene, Operation, Argumenter, Dome, DomainDome + Results/errors/Colorian,
      plus the transitive closure of module-level names those bodies reference. One file: dome/__init__.py.
  a1  a0 with the bolted-on Dome methods removed (PRUNE below); the proof says whether it still runs.
  b   a1 plus the located runtime: paths.py (canon delegation) and resolve.py (entrypoints + shape_contracts
      + call + coupling) as sibling modules with their in-package imports rewritten.

Every build writes <out>/build-report.json: kept nodes, dropped imports, unresolved names (free names the
output does not define — the measurement of what the class cannot run without), pruned methods, line counts.
Stdlib only. Reads the live source; writes only under its --out.
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

def _mentspace_root(start: Path) -> Path:
    """First ancestor that is a mentspace (has sol_mind and sol_atmos) — the tool may live under _tmp or under a project."""
    for p in [start] + list(start.parents):
        if (p / "sol_mind").is_dir() and (p / "sol_atmos").exists():
            return p
    raise RuntimeError(f"no mentspace root above {start}")


ROOT = _mentspace_root(Path(__file__).resolve().parent)
SRC = ROOT / "sol_atmos/sol_dome/terra_logic/pkg/dome"
STDLIB = set(sys.stdlib_module_names)

KEEP_CLASSES = ["Scene", "Operation", "Kernel", "StatusCode", "ErrorInfo", "ScenarioResult",
                "Argumenter", "Dome", "DomainDome"]
# J179 W3 4.2: errors.py, results.py and colorian.py ARE the class file now — folded in, no separate files to
# inline. The list stays as the mechanism (a later leaf module could use it) and is empty because the measurement
# says so; the builder reads the live package, so an entry naming a file that does not exist is a hard error.
INLINE_MODULES = []
# Dome methods that are features bolted onto the class, not the class (OUT002 §4c). Removed in a1/b.
PRUNE = {
    "ensure_tar_endpoints", "make_tar_daemon", "get_tar_specs", "get_tar_schedule_specs",
    "plugin_manifest", "plugin_skill_markdown", "add_composed_scenario", "_dimension_collect_domes",
    "_surface_entrypoint_contract", "_surface_data", "_first_meaningful_doc_paragraph",
    # measured 2026-09-04: _handle_builtin_scenarios / _handle_builtin_list are reached by create_and_run
    # for EVERY dome (do.scenarios / do.list) — they are runtime, not bolt-ons; pruning them fails the proof.
}
# Names in the class body that belong to organ/tier-B modules. In tier a they stay unresolved on purpose:
# the proof tells us which of them a running dome actually reaches.
TIER_B_FILES = ["resolve.py"]   # J179 W3: paths.py, entrypoints.py, shape_contracts.py, call.py and
                                # coupling.py folded into resolve.py (4.2) and the ledger left the package
                                # entirely (4.5) — the located runtime is ONE module now


def parse(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def module_defs(tree: ast.Module) -> dict[str, ast.AST]:
    """Top-level name -> defining node (functions, classes, simple assignments)."""
    out: dict[str, ast.AST] = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out[node.name] = node
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    out[t.id] = node
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            out[node.target.id] = node
    return out


def import_bindings(tree: ast.Module) -> dict[str, tuple[str, str]]:
    """Top-level import alias -> (kind, source). kind: stdlib | package | upward | thirdparty."""
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Import):
            for a in node.names:
                top = a.name.split(".")[0]
                kind = "stdlib" if top in STDLIB else "package" if top == "dome" else "upward" if top.startswith("sol_") else "thirdparty"
                out[(a.asname or a.name).split(".")[0]] = (kind, a.name)
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            top = mod.split(".")[0]
            if node.level or top == "dome" or (top and top in {p[:-3] for p in TIER_B_FILES + INLINE_MODULES} | {"introspection", "self_schema", "identity_store", "umbrella", "_migration", "knowledge", "results", "errors", "colorian"}):
                kind = "package"
            elif top in STDLIB or mod == "__future__":
                kind = "stdlib"
            elif top.startswith("sol_"):
                kind = "upward"
            else:
                kind = "thirdparty"
            for a in node.names:
                out[a.asname or a.name] = (kind, f"{'.' * node.level}{mod}:{a.name}")
    return out


def free_names(node: ast.AST) -> set[str]:
    names = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name):
            names.add(n.id)
        elif isinstance(n, ast.Attribute):
            base = n
            while isinstance(base, ast.Attribute):
                base = base.value
            if isinstance(base, ast.Name):
                names.add(base.id)
    return names


def prune_class(cls: ast.ClassDef, prune: set[str]) -> tuple[list[str], list[tuple[int, int]]]:
    """Remove named methods from the class AST and return (names, source line ranges) so the writer can
    cut the same lines from the emitted text — the AST and the emitted source must agree."""
    removed, ranges = [], []
    body = []
    for n in cls.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name in prune:
            start = min([n.lineno] + [d.lineno for d in n.decorator_list])
            removed.append(n.name)
            ranges.append((start, n.end_lineno))
            continue
        body.append(n)
    cls.body = body or [ast.Pass()]
    return removed, ranges


def src_of(node: ast.AST, text_lines: list[str], cut: list[tuple[int, int]] | None = None) -> str:
    """Source segment of a top-level node including its decorators, minus any cut line ranges."""
    start = node.lineno
    if getattr(node, "decorator_list", None):
        start = min(d.lineno for d in node.decorator_list)
    cut = cut or []
    keep = [ln for i, ln in enumerate(text_lines[start - 1: node.end_lineno], start=start)
            if not any(a <= i <= b for a, b in cut)]
    return "\n".join(keep)


def build(tier: str, out: Path) -> dict:
    out_pkg = out / "dome"
    out_pkg.mkdir(parents=True, exist_ok=True)
    report = {"tier": tier, "source": str(SRC), "kept": [], "dropped_imports": [], "unresolved": {},
              "pruned_methods": [], "files": {}, "upward_imports_inside_kept": []}

    main_path = SRC / "sol_dome_do.py"
    if not main_path.is_file():
        # J179 W2 3.4 — one file, one spelling: the class IS the package init, and results/colorian are two-line
        # re-exports of it (inlining them would import the package into a single file); errors.py is still a leaf.
        main_path = SRC / "__init__.py"
        INLINE_MODULES[:] = [f for f in INLINE_MODULES if f not in ("results.py", "colorian.py")]
    main_text = main_path.read_text(encoding="utf-8")
    main_lines = main_text.split("\n")
    tree = parse(main_path)
    defs = module_defs(tree)
    binds = import_bindings(tree)

    # 1. closure of module-level names from the kept classes
    kept: dict[str, ast.AST] = {}
    todo = [n for n in KEEP_CLASSES if n in defs]
    missing_classes = [n for n in KEEP_CLASSES if n not in defs]
    while todo:
        name = todo.pop()
        if name in kept:
            continue
        node = defs[name]
        kept[name] = node
        for ref in free_names(node):
            if ref in defs and ref not in kept:
                todo.append(ref)
    # keep source order
    order = {id(n): i for i, n in enumerate(tree.body)}
    kept_nodes = sorted({id(n): n for n in kept.values()}.values(), key=lambda n: order[id(n)])

    # 2. prune (a1 / b): the AST and the emitted source are cut by the same line ranges
    cut_ranges: list[tuple[int, int]] = []
    if tier in ("a1", "b"):
        for n in kept_nodes:
            if isinstance(n, ast.ClassDef) and n.name == "Dome":
                report["pruned_methods"], cut_ranges = prune_class(n, PRUNE)
    report["pruned_line_ranges"] = cut_ranges
    report["pruned_lines"] = sum(b - a + 1 for a, b in cut_ranges)

    # 3. imports: keep stdlib, drop package/upward (recorded), keep thirdparty (recorded)
    header = ["# derived by sol_atmos/_tmp/minfoot/build.py — DO NOT EDIT; rebuild from the live source",
              f"# tier {tier}; source {SRC.relative_to(ROOT)}", ""]
    stdlib_imports, third = [], []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            seg = "\n".join(main_lines[node.lineno - 1: node.end_lineno])
            kinds = set()
            if isinstance(node, ast.Import):
                kinds = {binds[(a.asname or a.name).split(".")[0]][0] for a in node.names}
            else:
                kinds = {binds[a.asname or a.name][0] for a in node.names}
            if kinds <= {"stdlib"}:
                stdlib_imports.append(seg)
            elif "thirdparty" in kinds:
                third.append(seg)
            else:
                report["dropped_imports"].append(seg.strip().replace("\n", " ")[:120])
    # __future__ first
    fut = [s for s in stdlib_imports if "__future__" in s]
    rest = [s for s in stdlib_imports if "__future__" not in s]

    # 4. inline leaf modules (errors, results, colorian): their stdlib imports + all top-level defs
    inlined = []
    inlined_names = set()
    for fname in INLINE_MODULES:
        p = SRC / fname
        t = parse(p)
        lines = p.read_text(encoding="utf-8").split("\n")
        inlined.append(f"\n# ---- inlined from {fname} ----")
        for node in t.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                seg = "\n".join(lines[node.lineno - 1: node.end_lineno])
                b = import_bindings(t)
                names = [a.asname or a.name for a in node.names] if isinstance(node, ast.ImportFrom) else [(a.asname or a.name).split(".")[0] for a in node.names]
                if all(b.get(n, ("stdlib",))[0] == "stdlib" for n in names) and "__future__" not in seg:
                    rest.append(seg)
                elif "__future__" not in seg:
                    report["dropped_imports"].append(f"{fname}: " + seg.strip()[:100])
                continue
            inlined.append(src_of(node, lines))
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                inlined_names.add(node.name)
            elif isinstance(node, ast.Assign):
                inlined_names |= {tg.id for tg in node.targets if isinstance(tg, ast.Name)}

    # 5. body
    body = [src_of(n, main_lines, cut_ranges if isinstance(n, ast.ClassDef) and n.name == "Dome" else None) for n in kept_nodes]
    text = "\n".join(header + fut + sorted(set(rest)) + third + inlined + [""] + [b + "\n" for b in body])
    # a module alias for results (sol_dome_do may reference `results.X`)
    if "results" in binds and binds["results"][0] == "package":
        text += "\nimport types as _types\nresults = _types.SimpleNamespace(**{k: v for k, v in globals().items() if k in ('Results','StatusCode','ErrorInfo','ScenarioResult')})\n"
    (out_pkg / "__init__.py").write_text(text, encoding="utf-8")

    # 6. unresolved names: free names of the output that the output does not define and stdlib/builtins do not provide
    out_tree = ast.parse(text)
    defined = set(module_defs(out_tree)) | inlined_names | set(dir(__builtins__))
    for node in out_tree.body:
        if isinstance(node, ast.Import):
            defined |= {(a.asname or a.name).split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            defined |= {a.asname or a.name for a in node.names}
    for n in ast.walk(out_tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            defined.add(n.name)
    # local names (args, assignments) are not free; approximate: collect all Store names as defined
    for n in ast.walk(out_tree):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            defined.add(n.id)
        elif isinstance(n, ast.arg):
            defined.add(n.arg)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            for a in n.args.args + n.args.kwonlyargs + ([n.args.vararg] if n.args.vararg else []) + ([n.args.kwarg] if n.args.kwarg else []):
                defined.add(a.arg)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            defined.add(n.name)
        elif isinstance(n, ast.Global):
            defined |= set(n.names)
    unresolved = {}
    for n in ast.walk(out_tree):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id not in defined:
            unresolved.setdefault(n.id, []).append(n.lineno)
    report["unresolved"] = {k: v[:5] for k, v in sorted(unresolved.items())}
    # upward imports that survived inside kept bodies (lazy imports)
    for n in ast.walk(out_tree):
        if isinstance(n, (ast.Import, ast.ImportFrom)) and getattr(n, "col_offset", 0) > 0:
            mod = n.module if isinstance(n, ast.ImportFrom) else ",".join(a.name for a in n.names)
            if mod and (mod.startswith("sol_") or mod.startswith("dome") or n.level if isinstance(n, ast.ImportFrom) else False):
                report["upward_imports_inside_kept"].append({"line": n.lineno, "import": mod, "level": getattr(n, "level", 0)})
    # THE TRANSITIONAL ALIAS TAIL IS PART OF WHAT THE RUNTIME IS RIGHT NOW. The derived package kept the class and
    # its closure and dropped the tail, so `from dome import paths` — which real domes across the fleet still write —
    # failed in every derived build, and tier b read as "the minimum runtime cannot run a real dome" when what it
    # could not do was answer a spelling the live package answers (measured 2026-09-05, J179 W3 4.4). Lifted from the
    # live file by its own anchor, so when the window closes and the tail goes, the derived build loses it too.
    # ONLY WHERE THE TAIL CAN RESOLVE. It binds `from . import resolve`, which exists in tier b and not in a0/a1;
    # carrying it into a1 made the derived package fail on a circular import and turned test_class_runs_alone red
    # (measured 2026-09-05, minutes after the tail was added — the suite caught what I did not).
    live_init = (SRC / "__init__.py").read_text(encoding="utf-8")
    marker = "# ---- J179 W2 3.4, transitional:"
    if tier == "b" and marker in live_init:
        tail = live_init[live_init.index(marker):]
        text = text.rstrip("\n") + "\n\n" + tail
        (out_pkg / "__init__.py").write_text(text, encoding="utf-8")
        report["transitional_alias_tail_lines"] = tail.count("\n") + 1

    report["kept"] = [n.name if hasattr(n, "name") else "assign:" + ",".join(getattr(t, "id", "?") for t in getattr(n, "targets", [])) for n in kept_nodes]
    report["missing_classes"] = missing_classes
    report["files"]["dome/__init__.py"] = text.count("\n") + 1

    # 7. tier b: located runtime modules with in-package imports rewritten to relative
    if tier == "b":
        for fname in TIER_B_FILES:
            p = SRC / fname
            t = p.read_text(encoding="utf-8")
            lines = t.split("\n")
            outl = []
            for ln in lines:
                s = ln.lstrip()
                # bare or absolute in-package imports -> relative
                for mod in [f[:-3] for f in TIER_B_FILES + INLINE_MODULES] + ["sol_dome_do"]:
                    if s.startswith(f"from {mod} import") or s.startswith(f"from dome.{mod} import"):
                        target = "." if mod in ("sol_dome_do", "results", "errors", "colorian") else f".{mod}"
                        ln = ln[: len(ln) - len(s)] + s.replace(f"from dome.{mod} import", f"from {target} import").replace(f"from {mod} import", f"from {target} import")
                    elif s.startswith(f"import {mod}") and " as " not in s:
                        ln = ln[: len(ln) - len(s)] + f"from . import {mod}"
                outl.append(ln)
            (out_pkg / fname).write_text("\n".join(outl), encoding="utf-8")
            report["files"][f"dome/{fname}"] = len(outl)
        # minimal pyproject so the derived package is wheel-buildable
        (out / "pyproject.toml").write_text('[build-system]\nrequires = ["setuptools>=68"]\nbuild-backend = "setuptools.build_meta"\n\n[project]\nname = "dome"\nversion = "0.0.0+minfoot"\nrequires-python = ">=3.9"\ndependencies = ["pyyaml"]\n\n[tool.setuptools]\npackages = ["dome"]\n', encoding="utf-8")
    (out / "build-report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    return report


if __name__ == "__main__":
    tier = "a0"
    if "--tier" in sys.argv:
        tier = sys.argv[sys.argv.index("--tier") + 1]
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else ROOT / "_tmp" / "minfoot" / tier   # T5665: its designed home, not beside this script in the dome
    r = build(tier, out)
    print(json.dumps({"tier": tier, "out": str(out), "files": r["files"], "kept": len(r["kept"]), "pruned": len(r["pruned_methods"]),
                      "dropped_imports": len(r["dropped_imports"]), "unresolved": len(r["unresolved"]), "missing_classes": r["missing_classes"]}, indent=1))

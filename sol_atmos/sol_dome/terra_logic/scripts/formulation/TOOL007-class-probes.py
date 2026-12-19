#!/usr/bin/env python3
"""TOOL007 — class probes against the LIVE runtime package. One flag per gate; exit 0 iff the probe holds.

    python3 TOOL007-class-probes.py --requires   # D2: an unsatisfied `# requires:` pin is refused loud and typed
    python3 TOOL007-class-probes.py --builtins   # W2 3.1 / A4: a bare dome's builtins are do.scenarios, do.list, do.help;
                                                 #             common/projection catalogues the reader surfaces
    python3 TOOL007-class-probes.py --no-tar     # W2 3.2 / A5: tar_specs, ensure_tar_endpoints, make_tar_daemon, TarDaemon gone
    python3 TOOL007-class-probes.py --blind      # W2 3.3 / A3+B3: no _establish_running_anchor, no `sol_`, no yaml/colorama import
    python3 TOOL007-class-probes.py --file       # W2 3.4: one file, one spelling — the class lives in dome/__init__.py
    python3 TOOL007-class-probes.py --no-coupling          # W3 4.5 / E1: the edge ledger is not in the runtime; the
                                                           #              launcher writes call edges with no dome import
    python3 TOOL007-class-probes.py --no-dimension-literals # W3 4.3: dimension names come from the canon matrix, not
                                                           #         from tables in the runtime

Every probe runs the real thing (a throwaway dome through the same path a sister's dome takes, or the real
projection dome) or reads the real file by AST — never a summary of it (L167, L173). Controls make a refusal a
measurement rather than a coincidence (C174). Each run writes package/formulation-runs/runs/<ts>-<probe>-probe.json. Stdlib only.
"""
from __future__ import annotations

import ast
import datetime as dt
import json
import os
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
ROOT = HERE.parents[5]
PKG = ROOT / "sol_atmos/sol_dome/terra_logic/pkg"
INIT = PKG / "dome/__init__.py"
CLASS_FILES = [INIT, PKG / "dome/sol_dome_do.py"]        # until 3.4 the class spans both; the probes read what exists

SRC = '''#!/usr/bin/env python3
# dome:meta
# owner: probe
# domain: probe
{req}
# dome:endmeta
from dome import Dome, Results


class ProbeDome(Dome):
    dome_owner = "probe"
    dome_domain = "probe"

    def register_scenarios(self, argx=None):
        self.add_scenario("probe.hello", self._hello, "answers")

    async def _hello(self, app):
        return Results.ok("hello", {{}})


if __name__ == "__main__":
    import asyncio
    raise SystemExit(asyncio.run(ProbeDome().create_and_run()))
'''


def _probe_dome(req: str, scenario: str = "do.scenarios") -> tuple[int, str, dict]:
    """Write a throwaway dome and run one scenario through the launcher-equivalent path. (rc, stdout, envelope)."""
    with tempfile.TemporaryDirectory(dir=str(ROOT / "_tmp")) as d:
        do = Path(d) / "do.py"; do.write_text(SRC.format(req=req), encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
        env["PYTHONPATH"] = str(PKG); env["PYTHONDONTWRITEBYTECODE"] = "1"
        r = subprocess.run([sys.executable, str(do), "-x", scenario, "--format=json"], env=env, cwd=d,
                           capture_output=True, text=True, timeout=120)
        out = r.stdout; i, j = out.find("{"), out.rfind("}")
        try:
            body = json.loads(out[i:j + 1])
        except Exception:
            body = {"raw": out[-300:], "stderr": r.stderr[-300:]}
        return r.returncode, out, body


def run(req: str) -> dict:
    rc, _out, body = _probe_dome(req)
    return {"requires": req, "rc": rc, "success": body.get("success"),
            "failure_kind": (body.get("data") or {}).get("failure_kind"), "message": str(body.get("message", ""))[:200]}


def _receipt(name: str, rows: dict, ok: bool, message: str) -> int:
    sys.path.insert(0, str(PKG))
    import importlib
    version = getattr(importlib.import_module("dome"), "__version__", None)
    status = "pass" if ok and version == "3.0.0" else "fail"
    receipt = {"schema": f"j179.{name}-probe.v1", "written_at": dt.datetime.now(dt.timezone.utc).isoformat(),
               "running_version": version, "rows": rows, "status": status}
    runs = RUNS; runs.mkdir(parents=True, exist_ok=True)
    rp = runs / f"{dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{name}-probe.json"
    rp.write_text(json.dumps(receipt, indent=1), encoding="utf-8")
    print(json.dumps({"success": status == "pass", "message": f"{name} probe: version {version}; {message}",
                      "data": {"receipt_path": str(rp), "status": status}}))
    return 0 if status == "pass" else 1


# ---- D2 ---------------------------------------------------------------------------------------------------------
def probe_requires() -> int:
    rows = {"unsatisfied": run("# requires: dome>=99"), "control_satisfied": run("# requires: dome>=2.0"),
            "control_unpinned": run("# shareable: true")}
    ok = (rows["unsatisfied"]["rc"] == 2 and rows["unsatisfied"]["failure_kind"] == "runtime_requires_unsatisfied"
          and rows["control_satisfied"]["rc"] == 0 and rows["control_satisfied"]["success"] is True
          and rows["control_unpinned"]["rc"] == 0 and rows["control_unpinned"]["success"] is True)
    return _receipt("requires", rows, ok,
                    f"unsatisfied pin rc={rows['unsatisfied']['rc']} kind={rows['unsatisfied']['failure_kind']}; "
                    f"controls satisfied={rows['control_satisfied']['success']} unpinned={rows['control_unpinned']['success']}")


# ---- W2 3.1 / A4 ------------------------------------------------------------------------------------------------
RETIRED_FROM_CLASS = ("doc", "line", "lines", "hello", "map", "try", "gaps", "skill", "plugin", "plugin.write", "ontology", "callers", "readers", "writers")
KEPT_BUILTINS = {"do.scenarios", "do.list", "do.help"}


def probe_builtins() -> int:
    rc, out, body = _probe_dome("# shareable: true")
    catalogued = sorted(set(re.findall(r'"(do\.[a-z_.]+)"', out)))
    extra = sorted(set(catalogued) - KEPT_BUILTINS); missing = sorted(KEPT_BUILTINS - set(catalogued))
    # control: a retired name answers typed, not with a bare unknown-scenario
    rc_ret, _o, body_ret = _probe_dome("# shareable: true", "do.line")
    kind = (body_ret.get("data") or {}).get("failure_kind")
    # projection catalogues the surfaces (the real dome, through the launcher)
    pr = subprocess.run(["sol", "noument/common/projection/do.scenarios", "--format=json"], capture_output=True,
                        text=True, timeout=180, cwd=str(ROOT))
    listed = sorted(set(re.findall(r'"(project\.dome\.[a-z_.]+)"', pr.stdout)))
    wanted = {f"project.dome.{s}" for s in RETIRED_FROM_CLASS}
    not_listed = sorted(wanted - set(listed))
    rows = {"bare_dome_rc": rc, "bare_dome_success": body.get("success"), "bare_dome_do_builtins": catalogued,
            "extra_builtins": extra, "missing_builtins": missing,
            "retired_name_control": {"scenario": "do.line", "rc": rc_ret, "failure_kind": kind},
            "projection_rc": pr.returncode, "projection_surfaces": listed, "projection_not_listed": not_listed}
    ok = (rc == 0 and body.get("success") is True and not extra and not missing
          and rc_ret == 2 and kind == "scenario_retired" and pr.returncode == 0 and not not_listed)
    return _receipt("builtins", rows, ok,
                    f"bare dome builtins={catalogued} extra={extra} missing={missing}; do.line -> rc={rc_ret} kind={kind}; "
                    f"projection lists {len(listed)} project.dome.* not_listed={not_listed}")


# ---- W2 3.2 / A5 ------------------------------------------------------------------------------------------------
TAR_NAMES = ("tar_specs", "ensure_tar_endpoints", "make_tar_daemon", "TarDaemon")


def _count(names, files) -> dict:
    out = {}
    for f in files:
        if not f.exists():
            continue
        text = f.read_text(encoding="utf-8")
        out[f.name] = {n: len(re.findall(rf"\b{re.escape(n)}\b", text)) for n in names}
    return out


def probe_no_tar() -> int:
    rows = {"counts": _count(TAR_NAMES, CLASS_FILES)}
    total = sum(sum(v.values()) for v in rows["counts"].values())
    return _receipt("no-tar", rows, total == 0, f"tar names in class files: {total}")


# ---- W2 3.3 / A3 + B3 -------------------------------------------------------------------------------------------
def _imports(path: Path) -> set:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods.update(a.name.split(".")[0] for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.module:
            mods.add(n.module.split(".")[0])
    return mods


def probe_blind() -> int:
    counts = _count(("_establish_running_anchor", "sol_"), CLASS_FILES)
    third = {f.name: sorted(_imports(f) & {"yaml", "colorama"}) for f in CLASS_FILES if f.exists()}
    rows = {"counts": counts, "third_party_imports": third}
    total = sum(sum(v.values()) for v in counts.values())
    ok = total == 0 and not any(third.values())
    return _receipt("blind", rows, ok, f"anchor+sol_ refs: {total}; third-party: {third}")


# ---- W2 3.4 -----------------------------------------------------------------------------------------------------
CLASS_NAMES = ("Kernel", "Scene", "Operation", "Argumenter", "Dome", "Dome", "Results", "Colorian")
ALIASES = ("StatusCode", "ErrorInfo", "ScenarioResult")


def probe_file() -> int:
    tree = ast.parse(INIT.read_text(encoding="utf-8"))
    defined = {n.name for n in tree.body if isinstance(n, ast.ClassDef)}
    assigned = {t.id for n in tree.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
    main_blocks = [n for n in tree.body if isinstance(n, ast.If) and "__main__" in ast.dump(n.test)]
    rows = {"classes_defined_in_init": sorted(defined & set(CLASS_NAMES)),
            "classes_missing_from_init": sorted(set(CLASS_NAMES) - defined),
            "aliases_present": sorted((defined | assigned) & set(ALIASES)),
            "sol_dome_do_exists": (PKG / "dome/sol_dome_do.py").exists(), "main_blocks_in_init": len(main_blocks)}
    ok = (not rows["classes_missing_from_init"] and len(rows["aliases_present"]) == 3
          and not rows["sol_dome_do_exists"] and not main_blocks)
    return _receipt("file", rows, ok, f"missing={rows['classes_missing_from_init']} aliases={rows['aliases_present']} "
                                       f"sol_dome_do.py={rows['sol_dome_do_exists']} main_blocks={len(main_blocks)}")


# ---- W3 4.5 / E1 --------------------------------------------------------------------------------------------------
# The ledger's vocabulary, by NAME rather than by the word "coupling": a grep over a file counts spellings, including
# the comments that say where something went, while what the gate means is that no coupling CODE runs here (L167).
LEDGER_NAMES = ("record_edge", "read_edges", "qualify_es", "qualify_running", "qualify_path", "_ledger_path",
                "_shard_for", "set_current_dome", "current_dome", "dome_scope", "_aggregate")
RUNTIME_FILES = lambda: sorted(PKG.glob("dome/*.py"))


def _defined_or_called(path: Path, names) -> dict:
    """Definitions and CALLS of `names` in one file, by AST — a mention inside a string or comment is not code."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name in names:
            found.setdefault(node.name, []).append(f"def:{node.lineno}")
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id in names:
                    found.setdefault(t.id, []).append(f"assign:{t.lineno}")
        elif isinstance(node, ast.Call):
            fn = node.func
            name = getattr(fn, "id", None) or getattr(fn, "attr", None)
            if name in names:
                found.setdefault(name, []).append(f"call:{node.lineno}")
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for a in node.names:
                if a.name.split(".")[-1] == "coupling":
                    found.setdefault("import coupling", []).append(f"import:{node.lineno}")
    return found


def probe_no_coupling() -> int:
    runtime = {f.name: _defined_or_called(f, LEDGER_NAMES) for f in RUNTIME_FILES()}
    runtime = {k: v for k, v in runtime.items() if v}
    launcher = ROOT / "sol_atmos/sol_xsolpack/terra_logic/scripts/_sol_cmd.py"
    tree = ast.parse(launcher.read_text(encoding="utf-8"))
    edge_fn = next((n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_record_call_edge"), None)
    dome_imports = []
    writes_ledger = False
    if edge_fn is not None:
        for node in ast.walk(edge_fn):
            if isinstance(node, ast.Import):
                dome_imports += [a.name for a in node.names if a.name.split(".")[0] in ("dome", "dome_pkg")]
            elif isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] in ("dome", "dome_pkg"):
                dome_imports.append(node.module)
            elif isinstance(node, ast.Call) and getattr(node.func, "attr", None) == "import_module":
                dome_imports += [a.value for a in node.args if isinstance(a, ast.Constant) and "coupling" in str(a.value)]
        writes_ledger = "by_target" in ast.unparse(edge_fn)
    # the OWNER must hold the vocabulary, or it was deleted rather than moved
    owner = ROOT / "sol_common/sol_projection/terra_logic/lib/dome_coupling.py"
    owner_has = sorted(_defined_or_called(owner, LEDGER_NAMES)) if owner.is_file() else []
    rows = {"runtime_ledger_code": runtime, "launcher_has_record_call_edge": edge_fn is not None,
            "launcher_dome_imports_in_that_function": dome_imports, "launcher_writes_the_shard": writes_ledger,
            "owner_module": str(owner.relative_to(ROOT)) if owner.is_file() else None,
            "owner_defines": owner_has}
    ok = (not runtime) and edge_fn is not None and not dome_imports and writes_ledger and len(owner_has) >= 10
    return _receipt("no-coupling", rows, ok,
                    f"runtime files with ledger code: {len(runtime)}; launcher dome-imports: {dome_imports}; "
                    f"owner defines {len(owner_has)} names")


# ---- W3 4.3 -------------------------------------------------------------------------------------------------------
# A dimension SET written into the runtime is a second authority beside the canon matrix, and the sol_basis->sol_atmos
# rename proved what that costs: the removal that proves the references are gone also removes the marker (46 of 47
# mentspaces dark, 2026-08-30). The probe looks for LITERAL dimension collections and for `doment` as a hardcoded ment.
DIMENSION_WORDS = {"atmos", "bodig", "common", "domain", "mind", "work", "self"}


def _dimension_literals(path: Path) -> list:
    """Collections (set/list/tuple/dict) of string constants that are mostly dimension names — a dimension TABLE."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    hits = []
    for node in ast.walk(tree):
        elts = None
        if isinstance(node, (ast.Set, ast.List, ast.Tuple)):
            elts = node.elts
        elif isinstance(node, ast.Dict):
            elts = node.keys
        if not elts:
            continue
        values = [e.value for e in elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
        if len(values) >= 3 and len(set(values) & DIMENSION_WORDS) >= 3 and len(set(values) - DIMENSION_WORDS) <= 1:
            hits.append({"line": node.lineno, "values": sorted(set(values))})
    return hits


def _names_a_ment(value: str, ment: str) -> bool:
    """True when the string USES the ment as an identifier, not when it MENTIONS it in a sentence.

    A migration note that records what doment decided in April is history and must survive; a value of "doment", a
    path segment, or an address prefix is a dependency of shared code on one sister's tree, which J178 forbids. The
    rule is a heuristic and says so: exact match, path/address use, or a short bare token — never a sentence.
    """
    v = value.strip()
    if v == ment or v.startswith(f"{ment}/") or f"/{ment}/" in v or v.endswith(f"/{ment}"):
        return True
    return ment in v and len(v) <= 40 and " " not in v


def probe_no_dimension_literals() -> int:
    tables = {f.name: _dimension_literals(f) for f in RUNTIME_FILES()}
    tables = {k: v for k, v in tables.items() if v}
    # A MENT NAMED IN PROSE IS HISTORY; A MENT NAMED IN CODE IS A DEPENDENCY. The first pass counted docstrings —
    # migration notes, a module header recording where J040 landed — and would have made the gate green only by
    # deleting the record of what happened. Docstrings and bare string expressions are skipped; a ment name used as
    # a VALUE is what J178 forbids in shared code (L167: patterns classify spellings, not references).
    doment = {}
    for f in RUNTIME_FILES():
        tree = ast.parse(f.read_text(encoding="utf-8"))
        prose = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                doc = ast.get_docstring(node, clean=False)
                if doc is not None and node.body and isinstance(node.body[0], ast.Expr):
                    prose.add(id(node.body[0].value))
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                prose.add(id(node.value))       # a bare string statement is a comment with quotes
        lines = sorted({n.lineno for n in ast.walk(tree)
                        if isinstance(n, ast.Constant) and isinstance(n.value, str)
                        and _names_a_ment(n.value, "doment") and id(n) not in prose})
        if lines:
            doment[f.name] = lines
    rows = {"dimension_tables": tables, "doment_string_constants": doment}
    ok = not tables and not doment
    return _receipt("no-dimension-literals", rows, ok,
                    f"files with a dimension table: {sorted(tables)}; files naming doment: {sorted(doment)}")


PROBES = {"--requires": probe_requires, "--builtins": probe_builtins, "--no-tar": probe_no_tar,
          "--blind": probe_blind, "--file": probe_file, "--no-coupling": probe_no_coupling,
          "--no-dimension-literals": probe_no_dimension_literals}


def main() -> int:
    chosen = [f for f in sys.argv[1:] if f in PROBES]
    if not chosen:
        print(__doc__); return 2
    (ROOT / "_tmp").mkdir(exist_ok=True)
    rc = 0
    for flag in chosen:
        rc = max(rc, PROBES[flag]())
    return rc


if __name__ == "__main__":
    raise SystemExit(main())

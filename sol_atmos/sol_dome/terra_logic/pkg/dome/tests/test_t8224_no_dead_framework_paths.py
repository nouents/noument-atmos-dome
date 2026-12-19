"""T8224 (the operator, 2026-10-12: "you are responsible for atmos and the dome parent classes"): no canon code builds an
import path into a framework home that is gone. Since DEC107 the framework lives at sol_atmos/sol_dome; doment's
sol_domain holds no importable module, and sol_atmos/sol_domepack was renamed to sol_atmos/sol_dome. A path into either
does nothing at best and, as a bootstrap fallback or a subprocess PYTHONPATH, silently never fires. Comments that record
the history are not code and are allowed.
"""
from __future__ import annotations

import re
from pathlib import Path

_MS = next(p for p in Path(__file__).resolve().parents if (p / "sol_common").is_dir() and (p / "sol_mind").is_dir())
DIMS = ("sol_atmos", "sol_common", "sol_work", "sol_mind", "sol_domain", "sol_bodig")
SKIP = ("/_archive/", "/_tmp/", "/terra_data/records/", "/__pycache__/")
DEAD = re.compile(r'"doment"\s*/\s*"sol_domain"|doment/sol_domain|"sol_domepack"\s*/|sol_atmos/sol_domepack/')


def _code_hits():
    hits = []
    for dim in DIMS:
        for f in (_MS / dim).rglob("*.py"):
            rel = str(f.relative_to(_MS))
            if any(s in "/" + rel for s in SKIP) or f.name == Path(__file__).name:
                continue
            try:
                lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            in_doc = False
            for n, line in enumerate(lines, 1):
                s = line.strip()
                if s.count('"""') % 2 == 1 or s.count("'''") % 2 == 1:
                    in_doc = not in_doc
                    continue
                if in_doc or s.startswith("#") or not DEAD.search(line):
                    continue
                code = line.split("#", 1)[0]
                if DEAD.search(code):
                    hits.append(f"{rel}:{n}: {s[:120]}")
    return hits


def test_t8224_no_canon_code_builds_a_path_into_a_gone_framework_home():
    hits = _code_hits()
    assert hits == [], "\n".join(hits[:20])

"""The launcher's address resolution runs on this package's entrypoint discovery — and the suite never exercised it.

Measured 2026-09-05 (J179 W3 4.2, the third live outage of the day): a fold of the resolver modules let one module's
private `_source_registers` shadow another's; the package suite stayed green while every `sol <address>` in every
mentspace answered "dome not found". This test runs discovery over the running tree through THIS package and
asserts the four umbrella domes resolve, so that class of failure turns red in place, before a swap.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PKG))
ROOT = Path(os.environ.get("DOME_MENTSPACE_ROOT") or PKG.parents[3])


def _rows(inv):
    if isinstance(inv, list):
        return inv
    for attr in ("entrypoints", "rows", "items"):
        v = getattr(inv, attr, None)
        if v is not None:
            return list(v() if callable(v) else v)
    return list(inv)


@pytest.mark.skipif(not (ROOT / "sol_mind" / "terra_logic" / "do.py").is_file(), reason="not a mentspace")
def test_discovery_over_the_running_tree_finds_the_umbrellas():
    from dome import entrypoints
    rows = _rows(entrypoints.discover_dome_entrypoints(ROOT))
    assert len(rows) >= 80, f"discovery found only {len(rows)} entrypoints"
    text = " ".join(str(getattr(r, "source_path", None) or getattr(r, "path", None) or r) for r in rows)
    for umbrella in ("sol_mind/terra_logic/do.py", "sol_common/terra_logic/do.py", "sol_work/terra_logic/do.py",
                     "sol_atmos/sol_dome/terra_logic/do.py"):
        assert umbrella in text, f"{umbrella} not discovered"


@pytest.mark.skipif(not (ROOT / "sol_mind" / "terra_logic" / "do.py").is_file(), reason="not a mentspace")
def test_select_executable_entrypoint_resolves_a_dimension_umbrella():
    from dome import entrypoints
    sel = entrypoints.select_executable_entrypoint(ROOT / "sol_mind", "mind")
    text = str(getattr(sel, "entrypoint", None) or getattr(sel, "path", None) or getattr(sel, "selected", None) or sel)
    assert "sol_mind" in text

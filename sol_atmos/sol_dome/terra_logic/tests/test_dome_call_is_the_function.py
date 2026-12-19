"""`from dome import call` must give the FUNCTION, not the resolve module.

resolve.py's own header documents the cross-sister entry as
`from dome import call; result = call("pkg.health", ...)`. dome/__init__.py
bound it that way at line ~250 and then, in the J179 W3 4.2 alias block, rebound
`call` to the resolve MODULE together with paths/entrypoints/shape_contracts —
so every documented consumer got "'module' object is not callable" (gwent,
2026-09-11, nine failed Telegram sends). Watched red before the fix.
"""
from __future__ import annotations

import importlib
import inspect
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1] / "pkg"


def _fresh_dome():
    if str(PKG) not in sys.path:
        sys.path.insert(0, str(PKG))
    for name in [n for n in sys.modules if n == "dome" or n.startswith("dome.")]:
        del sys.modules[name]
    return importlib.import_module("dome")


def test_dome_call_is_callable_and_is_resolve_call():
    dome = _fresh_dome()
    assert callable(dome.call), f"dome.call is {type(dome.call).__name__}"
    assert inspect.isfunction(dome.call)
    assert dome.call is dome.resolve.call


def test_the_module_spelling_still_resolves_for_old_consumers():
    _fresh_dome()
    mod = importlib.import_module("dome.call")
    assert callable(mod.call)
    # the sys.modules alias does not clobber the package attribute
    import dome  # noqa: WPS433
    assert inspect.isfunction(dome.call)


def test_the_other_three_aliases_are_still_the_resolve_module():
    dome = _fresh_dome()
    for name in ("paths", "entrypoints", "shape_contracts"):
        assert getattr(dome, name) is dome.resolve, name

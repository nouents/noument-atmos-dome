"""T11357 (N9676 W1 step 2): no dome's logic defines one name twice in one scope.

On 2026-11-11 a second module-level `_sol_json` was added to the tasks dome. Python binds the last definition, so the
seven callers of the first reached the second with the wrong arguments, and the engagement readings failed for two days
(N9671 finding 1, fixed in caf801e6e). Nothing said so: the first definition was dead and still read as live.

The scan of 2026-11-13 found four more across 786 files, each a dead first copy: ccred `_write_json_atomic`, collective
registry `AvatarStatus`, and canon matrix resolve `declared_domes_by_dimension` and `declaration_tree_delta`. They are
removed in the same change.

The rule is one function, `_defined_twice` in common/cgit's lib/parent_gate.py, which the commit route also runs on what a
commit adds. This test reads every dimension's dome logic with it: do.py, lib and scripts, never tests or runtime folders.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next(p for p in HERE.parents if (p / "sol_atmos").is_dir() and (p / "sol_common").is_dir())
GATE = ROOT / "sol_common" / "sol_cgit" / "terra_logic" / "lib" / "parent_gate.py"
DIMENSIONS = ("sol_atmos", "sol_common", "sol_mind", "sol_work", "sol_domain", "sol_bodig")
NOT_LOGIC = {"tests", "__pycache__", "_tmp", "_state", "_archive", "_logs", "_runtime", "terra_data", "node_modules"}


def _gate():
    spec = importlib.util.spec_from_file_location("t11357_parent_gate", GATE)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["t11357_parent_gate"] = mod
    spec.loader.exec_module(mod)
    return mod


def _logic_files():
    for dim in DIMENSIONS:
        base = ROOT / dim
        if not base.is_dir():
            continue
        for path in base.rglob("*.py"):
            parts = set(path.relative_to(base).parts)
            if "terra_logic" in parts and not parts & NOT_LOGIC:
                yield path


def test_a_name_defined_twice_is_found_and_the_meant_repeats_are_not():
    g = _gate()
    twice = "def f():\n    return 1\n\n\ndef g():\n    return f()\n\n\ndef f(x):\n    return x\n"
    assert g._defined_twice(twice) == ["f in the module at lines 1 and 9"]
    nested = "class A:\n    def m(self):\n        pass\n\n    def m(self):\n        pass\n"
    assert g._defined_twice(nested) == ["m in A at lines 2 and 5"]
    meant = (
        "import typing\n"
        "class P:\n"
        "    @property\n    def x(self):\n        return 1\n"
        "    @x.setter\n    def x(self, v):\n        pass\n"
        "    @typing.overload\n    def y(self, a: int) -> int: ...\n"
        "    @typing.overload\n    def y(self, a: str) -> str: ...\n"
        "    def y(self, a):\n        return a\n"
        "try:\n    def h():\n        return 1\nexcept ImportError:\n    def h():\n        return 2\n"
        "if True:\n    class C:\n        pass\nelse:\n    class C:\n        pass\n"
        "def outer():\n    def inner():\n        pass\n    return inner\n"
        "def other():\n    def inner():\n        pass\n    return inner\n"
    )
    assert g._defined_twice(meant) == []


def test_no_dome_logic_in_any_dimension_defines_a_name_twice():
    g = _gate()
    files = list(_logic_files())
    assert len(files) > 500, f"only {len(files)} logic files under {ROOT} -- the scan would pass blind"
    found = []
    for path in files:
        for finding in g._defined_twice(path.read_text(encoding="utf-8", errors="surrogateescape")):
            found.append(f"{path.relative_to(ROOT)}: {finding}")
    assert found == [], "a name defined twice in one scope (the first copy is dead):\n" + "\n".join(found)

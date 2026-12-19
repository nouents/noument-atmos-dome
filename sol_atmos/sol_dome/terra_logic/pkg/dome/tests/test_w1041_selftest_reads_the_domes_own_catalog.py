"""W1041 step 01 (T6264): the validity-question engine lives in the dome framework and reads the dome's OWN catalog.

The ontology (canon) imported its selftest engine from work/proving, and the engine imported mind/learnings for a
find_k_file it never called. Now the engine is dome.selftest, it imports only the standard library and yaml, and it
resolves <dome>/terra_data/records/catalogs/selftest/<file>. `sol` runs a dome as __main__, so the dome is located
from a method's compiled filename, not the class's module file (measured: inspect.getfile gave <mentspace>/do.py).
"""
from __future__ import annotations

import ast
import importlib
import sys
from pathlib import Path

_PKG = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_PKG))
selftest = importlib.import_module("dome.selftest")

DOME_SRC = '''
class FakeDome:
    def handler(self):
        return None
'''


def _dome_as_sol_loads_it(tmp_path: Path):
    """Compile the dome's source under its real path but define the class in a module named __main__."""
    do_py = tmp_path / "sol_common" / "sol_fake" / "terra_logic" / "do.py"
    do_py.parent.mkdir(parents=True)
    do_py.write_text(DOME_SRC, encoding="utf-8")
    ns = {"__name__": "__main__"}
    exec(compile(DOME_SRC, str(do_py), "exec"), ns)
    return ns["FakeDome"](), do_py.parents[1]


def test_the_engine_finds_the_dome_own_catalog_when_sol_runs_the_dome_as_main(tmp_path):
    dome, dome_dir = _dome_as_sol_loads_it(tmp_path)
    cat = dome_dir / "terra_data" / "records" / "catalogs" / "selftest" / "do-fake-questions.yaml"
    cat.parent.mkdir(parents=True)
    cat.write_text("questions: []\n", encoding="utf-8")
    assert selftest._resolve_questions_path(dome, "do-fake-questions.yaml") == cat


def test_a_missing_catalog_is_named_where_the_dome_should_hold_it(tmp_path):
    dome, dome_dir = _dome_as_sol_loads_it(tmp_path)
    got = selftest._resolve_questions_path(dome, "do-fake-questions.yaml")
    assert got == dome_dir / "terra_data" / "records" / "catalogs" / "selftest" / "do-fake-questions.yaml"


def test_the_engine_imports_nothing_outside_the_canon():
    tree = ast.parse(Path(selftest.__file__).read_text(encoding="utf-8"))
    mods = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    mods |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    assert not [m for m in mods if m.startswith(("sol_work", "sol_mind", "sol_domain", "sol_bodig"))], mods


def test_the_ontology_catalog_lives_in_the_ontology_dome():
    root = next(p for p in Path(__file__).resolve().parents if (p / "sol_common").is_dir() and (p / "sol_work").is_dir())
    assert (root / "sol_common/sol_ontology/terra_data/records/catalogs/selftest/do-iont-questions.yaml").is_file()
    assert not (root / "sol_work/sol_proving/terra_data/records/catalogs/selftest/do-iont-questions.yaml").exists()

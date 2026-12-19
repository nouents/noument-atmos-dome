"""T13324: dome discovery walks each search root ONCE, not once per entrypoint pattern.

Measured 2026-11-26 while landing office.show (T13311): `sol noument/work/work/do.scenarios` took 35 s, and a
describe of any verb of the work umbrella 64 s, against 1 s for a concept dome. The umbrella's concept discovery
asks the resolver for every dome of the mentspace, and the resolver walked the whole tree four times, once for each
pattern (sol_*_do.py, _do.py, do.py, sol_*_es): 24,636 directories x 4 = 98,548 scandirs, 24 of the 25 seconds. The
aulas contract check describes each phrase's verb within 60 s, so an aula with an umbrella phrase read red on P2.

Pinned here:
  * one discovery makes one os.walk per recursive search root;
  * that one walk answers each pattern with exactly the candidates the four walks found -- on a tree that holds every
    shape the walk knows (a flat stem, a nested _do.py, a facet do.py, a facet reached through a symlink, an _es
    folder) and every prune (a pruned name, a dot folder, a pruned suffix).

RED FIRST: against the four-walk code the first test counts 4 walks.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
PKG = HERE.parents[1] / "pkg"
if str(PKG) not in sys.path:
    sys.path.insert(0, str(PKG))

from dome import resolve as R  # noqa: E402


def _tree(root: Path) -> None:
    def put(rel: str, text: str = "# a dome\n") -> None:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    put("sol_alpha_do.py")                                   # a flat stem
    put("sol_work/sol_tasks/terra_logic/do.py")              # a facet dome
    put("sol_work/sol_tasks/terra_logic/meta.json", "{}")
    put("sol_work/sol_tasks/terra_data/records/T1.yaml", "id: T1\n")
    put("sol_work/sol_notes/domes/nested/_do.py")            # a nested dome
    put("sol_old_es/_meta.yaml", "concept: old\n")           # a legacy _es folder
    put("canon_src/terra_logic/do.py")                       # the facet a sister links to
    (root / "sol_work" / "sol_linked").mkdir(parents=True)
    os.symlink(root / "canon_src" / "terra_logic", root / "sol_work" / "sol_linked" / "terra_logic")
    put("_tmp/scratch/do.py")                                # pruned by name
    put("sol_work/.hidden/do.py")                            # pruned: a dot folder
    put("build/sol_beta_do.py")                              # pruned by name
    put("Some.app/Contents/do.py")                           # pruned by suffix


def _rel(root: Path, paths) -> list:
    return sorted(str(Path(p).relative_to(root)) for p in paths)


def test_t13324_resolver_discovery_walks_each_root_once(tmp_path, monkeypatch):
    _tree(tmp_path)
    walks = []
    real_walk = os.walk

    def counting(top, *a, **kw):
        walks.append(str(top))
        return real_walk(top, *a, **kw)
    monkeypatch.setattr(R.os, "walk", counting)
    R._discover_dome_entrypoints_cached.cache_clear()
    entries = R.discover_dome_entrypoints(tmp_path)
    R._discover_dome_entrypoints_cached.cache_clear()
    assert entries, "the tree holds domes; discovery found none, so a walk count would prove nothing"
    assert len(walks) == len(set(walks)), f"a root was walked more than once: {walks}"


def test_t13324_resolver_one_walk_answers_every_pattern_as_the_four_walks_did(tmp_path):
    _tree(tmp_path)
    expected = {
        "sol_*_do.py": ["sol_alpha_do.py"],
        "_do.py": ["sol_work/sol_notes/domes/nested/_do.py"],
        "do.py": ["canon_src/terra_logic/do.py", "sol_work/sol_linked/terra_logic/do.py",
                  "sol_work/sol_tasks/terra_logic/do.py"],
        "sol_*_es": ["sol_old_es"],
    }
    for pattern, want in expected.items():
        got = _rel(tmp_path, R._iter_recursive_search_paths(tmp_path, pattern))
        assert got == want, (pattern, got)
        listed = _rel(tmp_path, R._iter_search_paths([(tmp_path, True)], pattern))
        # the facet reached through the symlink and its source are one file: the sorted list keeps one of them
        assert set(listed) <= set(want) and len(listed) >= len(want) - 1, (pattern, listed)
    walked = {}
    for pattern, want in expected.items():                    # with the discovery's memo: the same answers, one walk
        assert _rel(tmp_path, R._iter_search_paths([(tmp_path, True)], pattern, walked)) == _rel(
            tmp_path, R._iter_search_paths([(tmp_path, True)], pattern)), pattern
    assert list(walked) == [os.fspath(tmp_path)]

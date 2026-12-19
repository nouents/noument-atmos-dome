"""T13428 (adament's T13424, N10517): the discovery walk does not descend into a facet's data tree.

terra_data holds records. A dome's entrypoint is under terra_logic. Measured on noument's tree on 2026-11-28: with the
data trees pruned the same 1,969 real entrypoints are found, and the one candidate lost was an archived artifact that
read as a dome. Pinned: a do.py or an _es folder under terra_data is not a candidate; the facet's own dome still is."""
from __future__ import annotations

import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1] / "pkg"
if str(PKG) not in sys.path:
    sys.path.insert(0, str(PKG))

from dome import resolve as R  # noqa: E402


def _put(root: Path, rel: str, text: str = "# a dome\n") -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def test_a_candidate_under_a_data_tree_is_not_found_and_the_facets_dome_still_is(tmp_path):
    _put(tmp_path, "sol_work/sol_tasks/terra_logic/do.py")
    _put(tmp_path, "sol_work/sol_tasks/terra_data/records/PKG001/payload/do.py")
    _put(tmp_path, "sol_work/sol_notes/terra_data/records/_archive/old/sol_ontology_es/_meta.yaml", "concept: old\n")
    found = R._walk_search_paths(tmp_path)
    every = sorted(str(p.relative_to(tmp_path)) for paths in found.values() for p in paths)
    assert every == ["sol_work/sol_tasks/terra_logic/do.py"]


def test_the_data_tree_is_never_entered(tmp_path, monkeypatch):
    _put(tmp_path, "sol_work/sol_tasks/terra_logic/do.py")
    _put(tmp_path, "sol_work/sol_tasks/terra_data/records/N1/note.md", "x\n")
    entered = []
    real = R.os.walk

    def walk(base, **kw):
        for cur, dirs, files in real(base, **kw):
            entered.append(Path(cur).name)
            yield cur, dirs, files
    monkeypatch.setattr(R.os, "walk", walk)
    R._walk_search_paths(tmp_path)
    assert "terra_data" not in entered and "records" not in entered and "terra_logic" in entered

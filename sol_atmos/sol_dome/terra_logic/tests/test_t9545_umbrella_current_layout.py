"""T9545 s2 (doment 02b0, her T076): dome.umbrella resolves the CURRENT substrate layout before it becomes the one
umbrella implementation.

Measured 2026-10-25 ~21:05Z on noument's tree: dome.umbrella.resolve_concept_path (sol_atmos/sol_dome/terra_logic/
lib/umbrella.py) returned None for 82 of 83 domes, because it knew only sol_<concept>_es/ and the bare <concept>/
folder, while every dome now keeps its records at sol_<concept>/terra_data/records. The common/collective copy returns
that path, and sol_directives reads axioms, basemarks, commitments and directives through it. So collective could
not delegate to dome.umbrella without breaking them. Pinned here:
- dome.umbrella.resolve_concept_path prefers sol_<concept>/terra_data/records, then the _es and bare shapes;
- on the real tree it answers what the collective copy answers, for every dome of every dimension;
- is_concept_substrate_path recognises the current layout and every marker the collective copy recognises, so the
  delegation (s3) narrows nothing.
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1] / "pkg"
ROOT = Path(__file__).resolve().parents[4]
for p in (str(ROOT), str(PKG)):
    if p not in sys.path:
        sys.path.insert(0, p)

umbrella = importlib.import_module("dome.umbrella")
DIMENSIONS = ("sol_atmos", "sol_bodig", "sol_common", "sol_domain", "sol_mind", "sol_work")


def test_t9545_resolve_concept_path_prefers_the_current_layout(tmp_path):
    ws = tmp_path / "ment"
    current = ws / "sol_work" / "sol_notes" / "terra_data" / "records"
    current.mkdir(parents=True)
    (ws / "sol_work" / "sol_notes_es").mkdir()
    (ws / "sol_work" / "notes").mkdir()
    assert umbrella.resolve_concept_path(ws, "sol_work", "notes") == current


def test_t9545_resolve_concept_path_keeps_the_older_shapes(tmp_path):
    ws = tmp_path / "ment"
    (ws / "sol_mind" / "sol_axioms_es").mkdir(parents=True)
    (ws / "sol_mind" / "basemarks").mkdir(parents=True)
    assert umbrella.resolve_concept_path(ws, "sol_mind", "axioms") == ws / "sol_mind" / "sol_axioms_es"
    assert umbrella.resolve_concept_path(ws, "sol_mind", "basemarks") == ws / "sol_mind" / "basemarks"
    assert umbrella.resolve_concept_path(ws, "sol_mind", "absent") is None


def test_t9545_resolve_concept_path_finds_the_real_records():
    got = umbrella.resolve_concept_path(ROOT, "sol_common", "axioms")
    assert got == ROOT / "sol_common" / "sol_axioms" / "terra_data" / "records"


def test_t9545_the_two_copies_agree_on_every_dome_of_the_real_tree():
    collective = importlib.import_module("sol_common.sol_collective.terra_logic.lib.umbrella")
    differ = []
    for layer in DIMENSIONS:
        for d in sorted((ROOT / layer).glob("sol_*")):
            concept = d.name[len("sol_"):]
            a = umbrella.resolve_concept_path(ROOT, layer, concept)
            c = collective.resolve_concept_path(ROOT, layer, concept)
            if a != c:
                differ.append((layer, concept, a, c))
    assert differ == []


def test_t9545_is_concept_substrate_path_recognises_the_current_layout():
    p = "/x/ment/sol_work/sol_notes/terra_data/records/N1/note.md"
    assert umbrella.is_concept_substrate_path(p, "sol_work", "notes")
    assert not umbrella.is_concept_substrate_path(p, "sol_work", "tasks")


def test_t9545_is_concept_substrate_path_keeps_every_collective_marker():
    for p in ("/x/sol_work/notes/N1.md", "/x/sol_work/sol_notes_es/N1.md", "/x/sol_work/sol_notes/records/N1.md"):
        assert umbrella.is_concept_substrate_path(p, "sol_work", "notes"), p


def test_t9545_resolve_workspace_root_keeps_the_symlinked_path(tmp_path):
    """s3 (a): canon logic reaches each ment through symlinks, so the workspace root a subclass resolves must be the
    path it was LOADED through, never the custodian's tree it resolves to. The common/collective copy used
    os.path.abspath; dome.umbrella used resolve(), which named the custodian's tree for every invoker."""
    import importlib.util as _ilu
    real = tmp_path / "custodian" / "lib"
    real.mkdir(parents=True)
    (real / "sub_dome.py").write_text(
        "from dome.umbrella import UmbrellaDomeMixin\n"
        "class SubDome(UmbrellaDomeMixin):\n"
        "    pass\n")
    linked = tmp_path / "sister" / "lib"
    linked.parent.mkdir(parents=True)
    linked.symlink_to(real, target_is_directory=True)
    spec = _ilu.spec_from_file_location("t9545_sub_dome", str(linked / "sub_dome.py"))
    mod = _ilu.module_from_spec(spec)
    sys.modules["t9545_sub_dome"] = mod
    try:
        spec.loader.exec_module(mod)
        assert mod.SubDome._resolve_workspace_root() == linked
    finally:
        sys.modules.pop("t9545_sub_dome", None)

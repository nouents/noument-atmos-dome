"""Contract tests for the bounded source-v3/facet-v4 resolver window."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dome.entrypoints import (
    DOME_ENTRYPOINT_JSON_SCHEMA,
    SHAPE_FACET_FOLDER_V4,
    SHAPE_SOURCE_FOLDER_V3,
    discover_dome_entrypoints,
    execution_cwd_for_source,
    inventory_summary,
    select_executable_entrypoint,
)


def _source(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "from dome import Dome\n"
        "class ExampleDome(Dome):\n"
        "    def register_scenarios(self, argx):\n"
        "        self.add_scenario('r.prove', lambda app: {})\n",
        encoding="utf-8",
    )


def _write_binding(
    root: Path,
    *,
    concept: str = "axioms",
    logic: str = "terra_logic",
    data: str = "terra_data",
) -> Path:
    matrix = root / "sol_common" / "sol_canon" / "matrix" / "canon_matrix.yaml"
    matrix.parent.mkdir(parents=True, exist_ok=True)
    matrix.write_text(json.dumps({
        "canon_control_terms": {
            "domes": {
                "bindings": {
                    f"common/sol_{concept}": {
                        "shape_version": SHAPE_FACET_FOLDER_V4,
                        "status": "canary",
                        "entrypoint": f"{logic}/do.py",
                        "manifest": f"{logic}/meta.json",
                        "facets": {"logic": logic, "data": data},
                    }
                }
            }
        }
    }), encoding="utf-8")
    return matrix


def _facet_dome(
    root: Path,
    *,
    concept: str = "axioms",
    logic: str = "terra_logic",
    data: str = "terra_data",
    bind: bool = True,
) -> Path:
    dome = root / "sol_common" / f"sol_{concept}"
    source = dome / logic / "do.py"
    _source(source)
    (dome / data).mkdir(parents=True)
    (dome / logic / "meta.json").write_text(json.dumps({
        "shape_version": SHAPE_FACET_FOLDER_V4,
        "dimension": "common",
        "folder": f"sol_{concept}",
        "concept": concept,
        "entrypoint": f"{logic}/do.py",
        "facets": {"logic": logic, "data": data},
    }), encoding="utf-8")
    if bind:
        _write_binding(root, concept=concept, logic=logic, data=data)
    return source


def _entries(root: Path):
    return discover_dome_entrypoints(
        root,
        search_roots=[(root / "sol_common", True)],
    )


def test_valid_facet_folder_selects_outer_dome_and_outer_execution_root(tmp_path: Path):
    source = _facet_dome(tmp_path)

    entry = next(entry for entry in _entries(tmp_path) if entry.dome_id == "axioms")
    selection = select_executable_entrypoint(
        tmp_path, "axioms", dimension="common", include_package_internal=False)

    assert entry.shape_version == SHAPE_FACET_FOLDER_V4
    assert entry.status == "canonical"
    assert entry.source_relpath == "sol_common/sol_axioms/terra_logic/do.py"
    assert entry.meta_path == str(source.parent / "meta.json")
    assert any(evidence.kind == "canon_shape_binding" for evidence in entry.evidence)
    assert selection.status == "selected"
    assert selection.selected_dome_id == "axioms"
    assert selection.execution_cwd_path == str(source.parent.parent)
    assert execution_cwd_for_source(tmp_path, source) == source.parent.parent
    assert inventory_summary([entry])["facet_folder_entrypoints"] == 1


def test_symlinked_logic_facet_is_equivalent_without_general_link_traversal(tmp_path: Path):
    owner = tmp_path / "owner-logic"
    source = owner / "do.py"
    _source(source)
    (owner / "meta.json").write_text(json.dumps({
        "shape_version": SHAPE_FACET_FOLDER_V4,
        "dimension": "common",
        "folder": "sol_axioms",
        "concept": "axioms",
        "entrypoint": "terra_logic/do.py",
        "facets": {"logic": "terra_logic", "data": "terra_data"},
    }), encoding="utf-8")
    dome = tmp_path / "sol_common" / "sol_axioms"
    dome.mkdir(parents=True)
    (dome / "terra_data").mkdir()
    (dome / "terra_logic").symlink_to(owner, target_is_directory=True)
    _write_binding(tmp_path)

    entry = next(entry for entry in _entries(tmp_path) if entry.dome_id == "axioms")
    selection = select_executable_entrypoint(
        tmp_path, "axioms", dimension="common", include_package_internal=False)

    assert entry.shape_version == SHAPE_FACET_FOLDER_V4
    assert entry.status == "canonical"
    assert entry.source_relpath == "sol_common/sol_axioms/terra_logic/do.py"
    assert selection.status == "selected"
    assert selection.execution_cwd_path == str(dome)


def test_broken_symlinked_logic_facet_is_not_an_entrypoint(tmp_path: Path):
    dome = tmp_path / "sol_common" / "sol_axioms"
    dome.mkdir(parents=True)
    (dome / "terra_data").mkdir()
    (dome / "terra_logic").symlink_to(
        tmp_path / "absent-owner-logic", target_is_directory=True)
    _write_binding(tmp_path)

    assert not [entry for entry in _entries(tmp_path) if entry.dome_id == "axioms"]
    selection = select_executable_entrypoint(
        tmp_path, "axioms", dimension="common", include_package_internal=False)
    assert selection.status == "unresolved"
    assert selection.reason == "not_found"


def test_source_folder_v3_remains_selectable_during_window(tmp_path: Path):
    source = tmp_path / "sol_common" / "sol_legacy" / "do.py"
    _source(source)

    selection = select_executable_entrypoint(
        tmp_path, "legacy", dimension="common", include_package_internal=False)

    assert selection.status == "selected"
    assert selection.selected_shape_version == SHAPE_SOURCE_FOLDER_V3
    assert selection.execution_cwd_path == str(source.parent)


def test_nested_do_without_facet_manifest_does_not_self_authorize(tmp_path: Path):
    source = tmp_path / "sol_common" / "sol_ghost" / "terra_logic" / "do.py"
    _source(source)

    assert not [entry for entry in _entries(tmp_path) if entry.dome_id == "ghost"]
    selection = select_executable_entrypoint(
        tmp_path, "ghost", dimension="common", include_package_internal=False)
    assert selection.status == "unresolved"
    assert selection.reason == "not_found"


def test_facet_manifest_without_exact_canon_binding_fails_closed(tmp_path: Path):
    _facet_dome(tmp_path, bind=False)

    entry = next(entry for entry in _entries(tmp_path) if entry.dome_id == "axioms")
    selection = select_executable_entrypoint(
        tmp_path, "axioms", dimension="common", include_package_internal=False)

    assert entry.status == "invalid"
    assert "facet_binding_not_authorized" in {
        diagnostic.code for diagnostic in entry.diagnostics}
    assert selection.status == "unresolved"
    assert selection.reason == "authority_not_selectable"


def test_facet_manifest_must_match_every_bound_path_and_role(tmp_path: Path):
    _facet_dome(tmp_path)
    _write_binding(tmp_path, data="other_data")

    entry = next(entry for entry in _entries(tmp_path) if entry.dome_id == "axioms")
    selection = select_executable_entrypoint(
        tmp_path, "axioms", dimension="common", include_package_internal=False)

    assert entry.status == "invalid"
    assert "facet_binding_mismatch" in {
        diagnostic.code for diagnostic in entry.diagnostics}
    assert selection.status == "unresolved"
    assert selection.reason == "authority_not_selectable"


def test_invalid_facet_manifest_fails_closed(tmp_path: Path):
    source = _facet_dome(tmp_path)
    manifest = source.parent / "meta.json"
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["entrypoint"] = "other_logic/do.py"
    manifest.write_text(json.dumps(payload), encoding="utf-8")

    entry = next(entry for entry in _entries(tmp_path) if entry.dome_id == "axioms")
    selection = select_executable_entrypoint(
        tmp_path, "axioms", dimension="common", include_package_internal=False)

    assert entry.status == "invalid"
    assert "facet_manifest_entrypoint_mismatch" in {
        diagnostic.code for diagnostic in entry.diagnostics}
    assert selection.reason == "authority_not_selectable"


def test_mixed_v3_and_v4_authority_is_unselectable(tmp_path: Path):
    _facet_dome(tmp_path)
    _source(tmp_path / "sol_common" / "sol_axioms" / "do.py")

    entries = [entry for entry in _entries(tmp_path) if entry.dome_id == "axioms"]
    selection = select_executable_entrypoint(
        tmp_path, "axioms", dimension="common", include_package_internal=False)

    assert len(entries) == 2
    assert {entry.status for entry in entries} == {"duplicate_conflict"}
    assert all(
        "mixed_shape_authority" in {diagnostic.code for diagnostic in entry.diagnostics}
        for entry in entries
    )
    assert selection.status == "unresolved"
    assert selection.reason == "authority_not_selectable"


def test_entrypoint_schema_admits_facet_folder_v4(tmp_path: Path):
    jsonschema = pytest.importorskip("jsonschema")
    _facet_dome(tmp_path)
    entry = next(entry for entry in _entries(tmp_path) if entry.dome_id == "axioms")

    jsonschema.Draft202012Validator(DOME_ENTRYPOINT_JSON_SCHEMA).validate(entry.to_dict())

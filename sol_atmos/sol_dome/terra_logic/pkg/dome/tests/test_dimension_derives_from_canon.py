"""The dimension a path resolves to comes from CANON, never from a table in this file (T3235).

WHY THIS TEST EXISTS. On 2026-09-12 the fleet's dimension references were aligned after the
``sol_basis`` -> ``sol_atmos`` rename. The alignment found FIVE literal copies of the folder ->
dimension mapping; a structural search by SHAPE rather than by remembered symbol names found a
sixth the same day. Every copy had drifted identically: each still carried the retired ``basis``,
and none carried ``bodig`` (J164). A bodig dome therefore resolved to no dimension at all and was
dropped from its own layer -- silently, because "this folder is not in my table" and "this folder
is not a dimension" are the same answer to a caller.

A table in the runtime is a SECOND AUTHORITY beside canon_matrix.yaml. It cannot be held correct
by discipline: it goes stale the moment canon changes and nothing measures the gap. The class
already ruled on this in ``_addressable_dimensions`` -- "a fallback table is the second authority
again, just later" -- and the sweep that removed four copies did not remove this one, in the very
file it swept.

WHAT NO EXISTING TEST COVERED. Nothing held this mapping at all. The resolver's tests exercised
binding SEMANTICS against a dimension set they supplied themselves, so they passed while the live
mapping named a dimension that canon had retired. The one test that did touch the mapping asserted
the RETIRED name and went red only when the alignment corrected the source.

These tests hold the DERIVATION, not the values: adding a dimension to canon must be enough to
make it addressable, and a runtime that cannot reach canon must REFUSE rather than answer from
memory. A test that enumerated the current dimensions would be the sixth table.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dome import resolve  # noqa: E402


def _canon(root: Path, dimensions, retired=()) -> Path:
    """Write a canon matrix and return the directory DOME_CANON_ROOT should name.

    C177: the guard is exercised against a matrix this test builds, never against the live one.
    Nothing here reads or writes the running mentspace's canon.
    """
    matrix_dir = root / "canon"
    matrix_dir.mkdir(parents=True, exist_ok=True)
    body = ["schema: canon_matrix.v1", "dimensions:", "- root"]
    body += [f"- {d}" for d in dimensions]
    if retired:
        body.append("retired_dimensions:")
        body += [f"- {d}" for d in retired]
    (matrix_dir / "canon_matrix.yaml").write_text("\n".join(body) + "\n", encoding="utf-8")
    return matrix_dir


def _dome_at(root: Path, *segments: str) -> Path:
    path = root.joinpath(*segments)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('"""fixture dome."""\n', encoding="utf-8")
    return path


# ---- 1. the derivation: canon is the only place a dimension name comes from --------------------

def test_a_dimension_declared_only_in_canon_resolves_with_no_code_change(tmp_path, monkeypatch):
    """THE POINT OF T3235. `probedim` appears in no table in this runtime and never will.

    If this passes, a new dimension costs a canon edit and nothing else -- no source change, no
    pack recompose, no per-seat enrol across the fleet. If it fails, the runtime is still carrying
    its own second authority and the next rename will cost what the last one did.
    """
    monkeypatch.setenv("DOME_CANON_ROOT", str(_canon(tmp_path, ["atmos", "mind", "probedim"])))
    source = _dome_at(tmp_path, "ada", "sol_probedim", "sol_thing", "do.py")

    workspace, dimension = resolve.entrypoint_dimension_for_path(source)

    assert dimension == "probedim"
    assert workspace == (tmp_path / "ada").resolve()


def test_a_dimension_canon_retires_stops_resolving(tmp_path, monkeypatch):
    """A retired name has no valid address. `basis` is the live case: it was renamed to `atmos`,
    and a guess is precisely how a retired name keeps answering long after canon removed it."""
    monkeypatch.setenv("DOME_CANON_ROOT", str(_canon(tmp_path, ["atmos", "mind"], retired=["basis"])))
    source = _dome_at(tmp_path, "ada", "sol_basis", "sol_thing", "do.py")

    workspace, dimension = resolve.entrypoint_dimension_for_path(source)

    assert (workspace, dimension) == (None, None)


# ---- 2. the alias window, which canon does NOT know -------------------------------------------

def test_the_legacy_self_folder_still_resolves_to_mind(tmp_path, monkeypatch):
    """J076 dual-path. Canon has no knowledge of `self` at all -- the alias lives at this layer,
    in `addressable_dimensions`, deliberately "so the ALIAS window is visible and removable".

    The fold must survive the move to a derived mapping: `sol_self` yields the segment "self",
    and the DIMENSION is "mind". Returning "self" here would silently change every address built
    from a legacy path.
    """
    monkeypatch.setenv("DOME_CANON_ROOT", str(_canon(tmp_path, ["atmos", "mind", "work"])))
    source = _dome_at(tmp_path, "ada", "sol_self", "sol_thing", "do.py")

    workspace, dimension = resolve.entrypoint_dimension_for_path(source)

    assert dimension == "mind"
    assert workspace == (tmp_path / "ada").resolve()


# ---- 3. the walk: deepest wins, which is NOT what canon's own dimension() answers --------------

def test_the_deepest_dimension_folder_wins(tmp_path, monkeypatch):
    """This function's contract is the DEEPEST dimension segment plus the root above it.

    Canon's `dimension(path)` answers a different question -- the first match in matrix order,
    anywhere in the string -- so it is not a drop-in for this walk. What is delegated to canon is
    the SET; the walk stays here, and this test is what keeps the two from being confused.
    """
    monkeypatch.setenv("DOME_CANON_ROOT", str(_canon(tmp_path, ["atmos", "mind", "work"])))
    source = _dome_at(tmp_path, "ada", "sol_work", "nested", "sol_mind", "sol_thing", "do.py")

    workspace, dimension = resolve.entrypoint_dimension_for_path(source)

    assert dimension == "mind"
    assert workspace == (tmp_path / "ada" / "sol_work" / "nested").resolve()


def test_a_path_with_no_dimension_folder_resolves_to_nothing(tmp_path, monkeypatch):
    monkeypatch.setenv("DOME_CANON_ROOT", str(_canon(tmp_path, ["atmos", "mind"])))
    source = _dome_at(tmp_path, "ada", "notadimension", "do.py")

    assert resolve.entrypoint_dimension_for_path(source) == (None, None)


# ---- 4. the refusal: no canon means no answer, not a remembered one ----------------------------

def test_an_unreachable_canon_refuses_instead_of_guessing(tmp_path, monkeypatch):
    """The refusal is the point, and it is the same rule canon states for `mentspace_root_of`:
    "There is no fallback here and there must be none in any caller."

    A literal table answers happily with no canon present, which is exactly how a retired name
    kept a valid address for weeks. `DOME_CANON_ROOT` is the DECLARED input for a locus that
    carries no canon of its own; pointed at a directory holding none, the caller must hear
    CanonUnavailable.
    """
    empty = tmp_path / "no-canon-here"
    empty.mkdir()
    monkeypatch.setenv("DOME_CANON_ROOT", str(empty))
    source = _dome_at(tmp_path, "ada", "sol_mind", "sol_thing", "do.py")

    with pytest.raises(resolve.CanonUnavailable):
        resolve.entrypoint_dimension_for_path(source)

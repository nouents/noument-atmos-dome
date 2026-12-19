"""Control on WHERE the canon matrix is found, across the migration that moves it.

WHY THIS TEST EXISTS. On 2026-08-27 every facet-folder dome in the fleet became
unaddressable and nothing reported it. resolve_facet_folder_binding admits a
facet-folder dome only against the canon matrix; _matrix_path hardcoded the
canon 1 location; the canon dome migrated and took its matrix with it. The
binder then said canon_matrix_missing -> authority_unavailable ->
facet_binding_not_authorized, and 5 of 5 terra domes failed to resolve while
2 of 2 flat controls resolved -- across two mentspaces, including the canon dome
that is the migration's own authority.

The circularity is the reason this needs a permanent guard rather than a fix:
canon carries the authority that admits the new shape, and canon ADOPTING the
new shape is what hides that authority. Any future move of the matrix
re-arms exactly this failure, and its symptom appears far from its cause -- as a
dome-not-found for some unrelated dome, or as a persist test failing on a
signature dome in another mentspace.

WHAT NO EXISTING TEST COVERED. The resolver's tests exercised binding SEMANTICS
against a matrix they placed themselves, so they passed while the real fleet
could not find one. A test that supplies the input it is meant to locate cannot
fail in the direction that matters.
"""
from __future__ import annotations

import pytest

from dome.shape_contracts import _MATRIX_CANDIDATES, _matrix_path


def _write_matrix(root, parts):
    path = root.joinpath(*parts)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("schema: canon_matrix.v1\n", encoding="utf-8")
    return path


def test_finds_the_matrix_in_the_facet_folder_shape(tmp_path):
    """The migrated location: terra_logic/lib/matrix/canon_matrix.yaml."""
    expected = _write_matrix(tmp_path, _MATRIX_CANDIDATES[0])
    assert _matrix_path(tmp_path) == expected


def test_finds_the_matrix_in_canon_1_presolar_shape(tmp_path):
    """A mentspace at canon 1 must resolve, and not as a courtesy: v1 was
    fully canon and its matrix is fully authoritative for it. Domes sit at one
    version or the other at any moment, so a resolver that assumed a single
    version would strand half the fleet while calling them deficient."""
    expected = _write_matrix(tmp_path, _MATRIX_CANDIDATES[1])
    assert _matrix_path(tmp_path) == expected


def test_prefers_the_later_canon_version_when_both_exist(tmp_path):
    """Mid-migration both versions can be on disk. The later version is the
    dome's current truth; the earlier one is what the move left behind. Order
    by VERSION, not by age on disk -- a v1 matrix rewritten after the cutover
    would otherwise win on mtime and answer for a dome that has moved to v2."""
    _write_matrix(tmp_path, _MATRIX_CANDIDATES[1])
    current = _write_matrix(tmp_path, _MATRIX_CANDIDATES[0])
    assert _matrix_path(tmp_path) == current


def test_absent_matrix_names_the_current_shape(tmp_path):
    """With no matrix anywhere the refusal must point where the matrix belongs
    TODAY. Naming the retired path sends the reader to a location that is
    correctly empty, which is how this defect stayed unexplained: the diagnostic
    described the old world confidently."""
    assert _matrix_path(tmp_path) == tmp_path.joinpath(*_MATRIX_CANDIDATES[0])


@pytest.mark.parametrize("parts", _MATRIX_CANDIDATES)
def test_every_declared_candidate_is_actually_findable(tmp_path, parts):
    """Guard against a candidate being added to the tuple but unreachable --
    a shape declared and never resolved is worse than one never declared,
    because it reads as covered."""
    expected = _write_matrix(tmp_path, parts)
    assert _matrix_path(tmp_path) == expected

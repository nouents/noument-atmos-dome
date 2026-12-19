"""T1259 regression: _dimension_collect_domes must not list archived dome copies.

Defect (noument, 2026-07-17): the flat-dome sweep used a bare
``rglob("sol_*_do.py")`` which descended into archive payloads —
``sol_canon/packages/CANON-PKG*/payload.expanded/`` — and listed archived
umbrella snapshots as live domes (17 phantom rows on noument's
``common.list.domes``; 47 rows instead of 31).

Contract under test: a candidate's every intermediate directory below the
dimension root must be sol_-namespaced. Archive/package payload paths
(``packages/``, ``payload.expanded/``, ``_archive/``, ``records/``) are not,
so they are excluded; the layer-root dome, flat concept domes, folder-form
concept domes, and the sol_domain common-service special case remain.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dome.sol_dome_do import Dome  # noqa: E402


class _Collector:
    """Minimal stub binding only what _dimension_collect_domes touches."""

    _dimension_parse_meta = staticmethod(Dome._dimension_parse_meta)
    _dimension_parse_purpose = staticmethod(Dome._dimension_parse_purpose)
    _dimension_parse_scenarios = staticmethod(Dome._dimension_parse_scenarios)
    _dimension_collect_domes = Dome._dimension_collect_domes


def _touch(path: Path, text: str = '"""stub dome."""\n') -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _mentspace_root() -> Path:
    """Walk up to the mentspace by the CANON ANCHOR, never by a fixed depth.

    A hardcoded parents[N] is the same positional assumption this whole test
    is about: it breaks the moment the package moves, silently resolving to
    the wrong root. The launcher already identifies a mentspace as the
    ancestor holding sol_common plus at least one other sol_ dimension.
    """
    for anc in Path(__file__).resolve().parents:
        if (anc / "sol_common").is_dir() and any(
            c.name.startswith("sol_") and c.name != "sol_common" and c.is_dir()
            for c in anc.iterdir()
        ):
            return anc
    raise RuntimeError("mentspace root not found from test file")


_MATRIX_SRC = (
    _mentspace_root()
    / "sol_common" / "sol_canon" / "terra_logic" / "lib" / "matrix" / "canon_matrix.yaml"
)


def _mentspace(tmp_path: Path) -> Path:
    """A tree the RESOLVER will accept, which is stricter than a shaped tree.

    A facet dome is canonical only when its manifest DECLARES shape_version,
    binds its exact entrypoint and outer identity, NAMES both facets, and the
    canon matrix AUTHORIZES the binding -- absent the matrix every entry comes
    back `invalid` with facet_binding_not_authorized / canon_matrix_missing.
    That authority check is why the resolver survived the facet migration
    while three path-globbing scanners did not, so the fixture satisfies it
    rather than routing around it.
    """
    ws = tmp_path / "mentspace"
    mx = ws / "sol_common" / "sol_canon" / "terra_logic" / "lib" / "matrix"
    mx.mkdir(parents=True)
    (mx / "canon_matrix.yaml").write_text(
        _MATRIX_SRC.read_text(encoding="utf-8"), encoding="utf-8"
    )
    return ws


def _facet_dome(ws: Path, dimension: str, concept: str, under=None) -> Path:
    root = (under or ws / f"sol_{dimension}") / f"sol_{concept}"
    (root / "terra_logic").mkdir(parents=True, exist_ok=True)
    (root / "terra_data").mkdir(parents=True, exist_ok=True)
    _touch(root / "terra_logic" / "do.py")
    (root / "terra_logic" / "meta.json").write_text(
        json.dumps({
            "shape_version": "facet_folder_v4",
            "concept": concept,
            "dimension": dimension,
            "entrypoint": "terra_logic/do.py",
            "folder": f"sol_{concept}",
            "facets": {"logic": "terra_logic", "data": "terra_data"},
        }),
        encoding="utf-8",
    )
    return root


def test_collect_excludes_archive_payloads_and_keeps_live_domes(tmp_path: Path) -> None:
    """T1259 + T3183, re-expressed against canonical facet shape (T3164).

    The SUBJECT is unchanged and is why this test exists: an archived or
    packaged copy of a dome must never be listed as a live dome (17 phantom
    rows on common.list.domes, 2026-07-17). What moved is the FIXTURE. The
    original built pre-facet shapes because _dimension_collect_domes globbed
    for them; candidates now come from the resolver, which does not classify
    those shapes as canonical, so a pre-facet fixture would assert a contract
    nothing holds any more.

    Every decoy is a FULLY VALID facet dome -- same manifest, same facets,
    same authority -- so exclusion cannot pass merely because a decoy was
    malformed. Only its location differs.
    """
    ws = _mentspace(tmp_path)

    _facet_dome(ws, "common", "alpha")
    _facet_dome(ws, "common", "beta")

    pkg = ws / "sol_common" / "sol_canon" / "packages" / "CANON-PKG999-snap" / "payload.expanded"
    _facet_dome(ws, "common", "ghostpkg", under=pkg)
    _facet_dome(ws, "common", "ghostarc", under=ws / "sol_common" / "sol_x" / "_archive")
    # T3183: the payload shape that IS collected at HEAD by the glob version
    _facet_dome(ws, "common", "ghostrec", under=ws / "sol_common" / "sol_x" / "records")

    paths = sorted(d["path"] for d in _Collector()._dimension_collect_domes("common", ws))

    # non-vacuity FIRST: an empty result would satisfy every exclusion below
    assert paths, "no live domes collected — exclusions would pass vacuously"
    assert "sol_common/sol_alpha/terra_logic/do.py" in paths, paths
    assert "sol_common/sol_beta/terra_logic/do.py" in paths, paths

    # THE PROPERTY: no archived or packaged copy survives
    banned = ("_archive", "packages", "payload.expanded", "records")
    for path_str in paths:
        segments = Path(path_str).parts
        for seg in banned:
            assert seg not in segments, (seg, path_str)


def test_collect_keeps_sol_namespaced_nested_flat_dome(tmp_path: Path) -> None:
    """A dome nested under sol_-namespaced dirs only is still collected —
    the fix bounds the sweep by namespace, it does not drop recursion."""
    ws = tmp_path / "mentspace"
    _touch(ws / "sol_work" / "sol_outer" / "sol_inner_do.py")

    domes = _Collector()._dimension_collect_domes("work", ws)
    paths = [d["path"] for d in domes]

    assert paths == ["sol_work/sol_outer/sol_inner_do.py"], paths

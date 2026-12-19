"""T13428: an umbrella discovers its members in its OWN dimension folder, not in the whole mentspace.

Measured 2026-11-28 on noument's tree: the work umbrella spent 11.0 of 11.7 s discovering 1,969 entrypoints over
15,045 directories to keep 16. And a sister's sol_common and sol_atmos are links into the custodian's tree, which the
mentspace walk does not follow: clawent's `common.list.domes` answered success with "Domes: 0", against 29 on noument.

Pinned:
  * the walk made for one dimension never enters another dimension's folder;
  * a dimension reached through a link has the members its target has (RED FIRST: zero before the change);
  * on the real tree every dimension keeps the members the whole-mentspace discovery gave it.
"""
from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1] / "pkg"
ROOT = Path(__file__).resolve().parents[4]
for p in (str(ROOT), str(PKG)):
    if p not in sys.path:
        sys.path.insert(0, p)

umbrella = importlib.import_module("dome.umbrella")
resolve = importlib.import_module("dome.resolve")
DIMENSIONS = ("sol_atmos", "sol_bodig", "sol_common", "sol_domain", "sol_mind", "sol_work")


def test_the_walk_for_one_dimension_never_enters_another(monkeypatch):
    entered = []
    real = os.walk

    def walk(base, **kw):
        for cur, dirs, files in real(base, **kw):
            entered.append(cur)
            yield cur, dirs, files
    monkeypatch.setattr(resolve.os, "walk", walk)
    resolve._discover_dome_entrypoints_cached.cache_clear()
    got = umbrella.discover_concepts(ROOT / "sol_bodig")
    assert got, "bodig has members on the custodian's tree"
    outside = [d for d in entered if not str(d).startswith(str(ROOT / "sol_bodig"))]
    assert outside == [], outside[:3]


def test_a_dimension_reached_through_a_link_has_its_targets_members(tmp_path):
    sister = tmp_path / "sister"
    sister.mkdir()
    for dim in DIMENSIONS:                          # a sister's linked dimensions; the classifier reads canon in them
        os.symlink(ROOT / dim, sister / dim)
    own = set(umbrella.discover_concepts(ROOT / "sol_bodig"))
    linked = umbrella.discover_concepts(sister / "sol_bodig")
    assert own and set(linked) == own
    for d in linked.values():                       # T1960: the members stay the running ment's paths
        assert str(d.meta_path).startswith(str(sister)), d.meta_path


def test_every_dimension_keeps_the_members_the_whole_mentspace_discovery_gave_it():
    whole = resolve.discover_dome_entrypoints(ROOT)
    for dim in DIMENSIONS:
        layer = dim[len("sol_"):]
        want = {str(e.meta_path) for e in whole
                if e.status == "canonical" and e.layer == layer and e.dome_id != layer and e.meta_path}
        got = {str(d.meta_path) for d in umbrella.discover_concepts(ROOT / dim).values()}
        assert got <= want and len(got) >= 1, (dim, sorted(got - want)[:3])
        assert len(got) == len({umbrella._read_meta_json(Path(m)).get("concept") or m for m in want
                                if umbrella._read_meta_json(Path(m)) is not None}) or got == want, dim

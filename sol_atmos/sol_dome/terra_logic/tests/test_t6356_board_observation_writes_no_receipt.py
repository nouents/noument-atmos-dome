"""T6356 s005: the POL036 board can be OBSERVED -- measured against its bond with no receipt written.

Why: a standing check runs the board on a cadence. The receipts directory is tracked and holds the bond (law 7 reads
the newest receipt's record sha), so a scheduled run that wrote a receipt would leave one file a day in the tree that
no seat commits. `run_board(write=False)` is the observation a watch calls.

Also pinned here: a row whose probe REFUSED was counted nowhere, so a board with an unreadable subject could still read
board_current. It is now listed (refused_rows) and the board reads board_partial (law 4: never green).

Failing direction first (L166): each test asserts what the write path and the old verdict did, not only the new path.
All records and receipt directories are scratch (C177: a guard is never tested on the live board).
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import yaml

LIB = Path(__file__).resolve().parents[1] / "lib" / "formulation_board.py"


def _board():
    spec = importlib.util.spec_from_file_location("formulation_board_t6356", LIB)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _record(tmp_path: Path, invariants=None) -> Path:
    rec = {"id": "POL036-SCRATCH", "current_deltas_owned": [],
           "invariants": invariants or [{"id": "S1", "statement": "no binding",
                                         "red_demonstration": {"status": "observed"}}]}
    rp = tmp_path / "rec.yaml"
    rp.write_text(yaml.safe_dump(rec))
    return rp


def test_observation_measures_and_writes_no_receipt(tmp_path):
    fb = _board()
    rp, rd = _record(tmp_path), tmp_path / "receipts"
    written = fb.run_board(rp, rd, fast=True)                      # the write path, for contrast
    assert Path(written["receipt_path"]).is_file() and len(list(rd.glob("*-board.json"))) == 1
    seen = fb.run_board(rp, rd, fast=True, write=False)
    assert seen["observed_only"] is True and seen["receipt_path"] is None
    assert len(list(rd.glob("*-board.json"))) == 1, "an observation left a receipt behind"
    assert seen["verdict"] == written["verdict"] and seen["unrun_rows"] == written["unrun_rows"]


def test_observation_creates_no_receipts_directory(tmp_path):
    fb = _board()
    rp, rd = _record(tmp_path), tmp_path / "never-made"
    fb.run_board(rp, rd, fast=True, write=False)
    assert not rd.exists()


def test_observation_still_refuses_a_drifted_record(tmp_path):
    fb = _board()
    rp, rd = _record(tmp_path), tmp_path / "receipts"
    fb.run_board(rp, rd, fast=True)                                 # bonds the record
    rec = yaml.safe_load(rp.read_text())
    rec["invariants"][0]["statement"] = "no binding (drifted)"
    rp.write_text(yaml.safe_dump(rec))
    seen = fb.run_board(rp, rd, fast=True, write=False)
    assert seen["verdict"] == "refusal" and "drift" in seen["reason"], seen
    assert "red_breach_count" not in seen, "a refusal must not carry counts a watch could read as a pass"


def test_observation_cannot_rebond(tmp_path):
    fb = _board()
    rp, rd = _record(tmp_path), tmp_path / "receipts"
    fb.run_board(rp, rd, fast=True)
    seen = fb.run_board(rp, rd, fast=True, rebond=True, write=False)
    assert seen["verdict"] == "refusal" and "cannot rebond" in seen["reason"], seen
    assert len(list(rd.glob("*-board.json"))) == 1


def test_counts_are_numbers_a_watch_can_compare(tmp_path):
    fb = _board()
    rp, rd = _record(tmp_path), tmp_path / "receipts"
    seen = fb.run_board(rp, rd, fast=True, write=False)
    assert seen["red_breach_count"] == len(seen["red_breaches"]) == 0
    assert seen["unmeasured_row_count"] == 1 and seen["unrun_rows"] == ["S1"]
    assert seen["verdict"] == "board_partial"


def test_a_refused_row_is_listed_and_the_board_is_not_current(tmp_path, monkeypatch):
    fb = _board()
    rp = _record(tmp_path, invariants=[{"id": "S9", "statement": "subject unreadable",
                                        "red_demonstration": {"status": "observed"},
                                        "probe_exec": {"kind": "census"}}])
    monkeypatch.setattr(fb, "_exec_probe", lambda px, fast, cache: {"state": "refusal", "detail": "unreadable"})
    seen = fb.run_board(rp, tmp_path / "receipts", fast=True, write=False)
    assert seen["refused_rows"] == ["S9"] and seen["unrun_rows"] == []
    assert seen["verdict"] == "board_partial", "a refused row read board_current before T6356"
    assert seen["unmeasured_row_count"] == 1
    json.dumps(seen)                                                # the payload stays serialisable

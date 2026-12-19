"""T9237 (channent msg-20261022-021533-channent-709c, her T7223): dome.test reads how many tests a scope collected
even when a mentspace's pytest.ini makes the collect run at -qq.

MEASURED by channent on 2026-10-22: dome.test counted collected tests only from pytest's "(N) tests collected"
summary line. Her root pytest.ini had `addopts = -q`. With dome.test's own -q added, the collect ran at -qq, where
pytest prints one "path/test_x.py: N" line per file and no summary line. So every channent domain scope (screencast
60, ledger 12) was refused as "collected ZERO" while its tests were there. She removed the addopts (f4d3597). Any
mentspace with the same ini reads zero the same way. The count now has a fallback: when the summary line is absent,
it sums the per-file lines. The ini's addopts are not overridden, because they may legitimately shape collection
(plugins, markers).
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_ROOT = next(p for p in Path(__file__).resolve().parents
             if (p / "sol_common").is_dir() and (p / "sol_mind").is_dir())
sys.path.insert(0, str(_ROOT / "sol_atmos" / "sol_dome" / "terra_logic" / "pkg"))
_SPEC = importlib.util.spec_from_file_location("dome_do_t9237", _ROOT / "sol_atmos/sol_dome/terra_logic/do.py")
_DO = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_DO)

_SUMMARY = "tests/test_a.py::test_one\ntests/test_a.py::test_two\n\n2 tests collected in 0.01s\n"
_NARROWED = "tests/test_a.py::test_one\n\n1/12 tests collected (11 deselected) in 0.02s\n"
_QQ = ("sol_domain/sol_screencast/terra_logic/tests/test_capture.py: 5\n"
       "sol_domain/sol_screencast/terra_logic/tests/test_render.py: 3\n")


def test_collected_count_reads_the_summary_line():
    assert _DO._collected_count(_SUMMARY) == 2


def test_collected_count_keeps_the_narrowed_summary_reading():
    # unchanged behaviour: "1/12 tests collected" reads the total the summary names, as dome.test always has
    assert _DO._collected_count(_NARROWED) == 12


def test_collected_count_sums_per_file_lines_when_an_ini_quiets_the_summary():
    assert _DO._collected_count(_QQ) == 8          # channent's case: read as 0 before T9237


def test_collected_count_of_nothing_is_zero():
    assert _DO._collected_count("") == 0 and _DO._collected_count(None) == 0

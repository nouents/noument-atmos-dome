"""T8895 (found 2026-10-19 ~16:42Z): a red dome.test must NAME what failed.

The full common/cgit run answered '1 failed, 1705 passed' and nothing else: the envelope carried counts, never a test id,
so a red run could not be acted on without running pytest again outside the dome. dome.test now asks pytest for its
short summary (-rfE) and returns each FAILED/ERROR node id in `failed`, and the first ones in its message.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

_DO = Path(__file__).resolve().parents[1] / "do.py"


def _dome():
    spec = importlib.util.spec_from_file_location("dome_do_t8895", _DO)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


REPORT = """\
.....F..E..
=========================== short test summary info ============================
FAILED tests/test_a.py::test_one - AssertionError: assert 1 == 2
ERROR tests/test_b.py::test_two - FileNotFoundError: x
1 failed, 8 passed, 1 error in 0.42s
"""


def test_t8895_failed_and_errored_node_ids_are_named():
    assert _dome()._failed_from_report(REPORT) == ["tests/test_a.py::test_one", "tests/test_b.py::test_two"]


def test_t8895_a_green_report_names_nothing():
    assert _dome()._failed_from_report("....\n4 passed in 0.1s\n") == []


def test_t8895_the_run_asks_pytest_for_its_short_summary():
    src = _DO.read_text(encoding="utf-8")
    i = src.index("run = _sp.run(base + [")
    assert '"-rfE"' in src[i:i + 120], "dome.test's run does not request pytest's short failure summary"


# adament a994 (2026-10-26, found closing her T9650): pytest-subtests writes "SUBFAILED(<params>) <nodeid>" in the short
# summary, so a suite whose only failures were subtests answered "1 failed" with failed=[] -- the gap T8895 closes.
SUB_REPORT = """\
=========================== short test summary info ============================
SUBFAILED(mode='--read') a/b.py::C::t - AssertionError: refused late
SUBPASSED(mode='--write') a/b.py::C::t
FAILED a/c.py::test_plain - assert 0
1 failed, 1 subtests failed, 9 passed in 0.5s
"""


def test_t8895_a_failed_subtest_is_named_and_a_passed_one_is_not():
    assert _dome()._failed_from_report(SUB_REPORT) == ["a/b.py::C::t", "a/c.py::test_plain"]

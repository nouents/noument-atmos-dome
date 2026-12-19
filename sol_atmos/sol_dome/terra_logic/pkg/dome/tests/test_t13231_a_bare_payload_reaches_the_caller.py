"""T13231 s005 (raeschent N10458 fix 3): a handler that answers a bare payload is not printed as an empty success.

_result_payload printed only success / message / data. A handler that returned its payload bare -- a dict with none
of the three keys -- printed {"success": true, "message": "", "data": {}}: every row it computed was dropped, and the
caller read "nothing". Measured 2026-11-26: ses.digest.list answered data {} over 1074 digests on disk. Fixed handler
by handler three times in one file (T5573 create, T11364 naming.audit, T13231 list); this is the cause beneath them.
T6266 rescued one key of the class (error); this keeps the whole bare payload as the data.

Pinned: when a handler sets no `data`, every key outside the envelope (success, message, data) prints as the data, so
a bare payload and {"success": True, "count": 2} both reach the caller; a handler's own `data` is printed as it is;
T6266's error rule holds.
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

_PKG = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_PKG))
dome = importlib.import_module("dome")


def test_a_bare_payload_becomes_the_data():
    rows = {"count": 2, "digests": [{"id": "DIG418"}, {"id": "DIG419"}]}
    out = dome._result_payload(rows)
    assert out["success"] is True and out["data"] == rows, out


def test_keys_beside_the_envelope_reach_the_data_when_the_handler_set_none():
    assert dome._result_payload({"success": True, "count": 2}) == {"success": True, "message": "", "data": {"count": 2}}
    assert dome._result_payload({"success": False, "reason": "x"})["data"] == {"reason": "x"}
    assert dome._result_payload({"message": "m", "rows": [1]}) == {"success": True, "message": "m", "data": {"rows": [1]}}


def test_a_handlers_own_data_is_printed_as_it_is():
    assert dome._result_payload({"success": True, "message": "ok", "data": {"a": 1}, "extra": 2}) == \
        {"success": True, "message": "ok", "data": {"a": 1}}


def test_a_bare_error_keeps_t6266s_rule():
    out = dome._result_payload({"error": "boom"})
    assert out == {"success": True, "message": "boom", "data": {"error": "boom"}}, out


def test_the_empty_dict_is_unchanged():
    assert dome._result_payload({}) == {"success": True, "message": "", "data": {}}

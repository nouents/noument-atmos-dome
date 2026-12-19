"""T6266 (channent 93c2, 2026-09-28): a handler's `error` reaches the caller.

_result_payload printed only success / message / data, so every other top-level key a handler returned was dropped --
including "error". Handlers across the fleet return {"success": False, "error": "..."}; the caller received
{"success": false, "message": "", "data": {}}: a failure with no reason. Measured by channent: 1288 handler lines in her
domain domes alone return an "error" key; ibrow.tab-open, pw.open and macwin refusals each printed an empty failure.

Pinned (channent's patch): an error becomes the message when the handler set none, and data.error keeps it; a
handler's own message is never overwritten; a result without an error is unchanged.
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

_PKG = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_PKG))
dome = importlib.import_module("dome")


def test_an_error_with_no_message_becomes_the_message_and_stays_in_data():
    out = dome._result_payload({"success": False, "error": "boom"})
    assert out == {"success": False, "message": "boom", "data": {"error": "boom"}}, out


def test_a_handler_message_is_never_overwritten_by_its_error():
    out = dome._result_payload({"success": False, "message": "m", "error": "e", "data": {"k": 1}})
    assert out["message"] == "m" and out["data"] == {"k": 1, "error": "e"}, out


def test_an_error_already_in_data_is_not_duplicated_or_replaced():
    out = dome._result_payload({"success": False, "error": "e", "data": {"error": "inner"}})
    assert out["data"]["error"] == "inner" and out["message"] == "e", out


def test_a_result_without_an_error_is_unchanged():
    assert dome._result_payload({"success": True, "message": "ok", "data": {"a": 1}}) == \
        {"success": True, "message": "ok", "data": {"a": 1}}
    assert dome._result_payload({}) == {"success": True, "message": "", "data": {}}

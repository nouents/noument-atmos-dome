"""T9489 step 8 (grokent a062): dome.seat is the one rule for the session id of the seat a process runs in.

Writers that stamp a row's session each carried NOUMENT_STIR_SESSION_ID -> CLAUDE_CODE_SESSION_ID -> CODEX_THREAD_ID;
a Grok Bot seat (CURSOR_CONVERSATION_ID) wrote rows with no session and her own message logs read FOREIGN-LIVE.
The rule pinned here: the legacy chain keeps its order first (a claude or codex seat reads what it read before),
every other variable clengine-actuation.yaml declares follows, an empty environment gives "", and an unreadable record
leaves the legacy chain alone.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parents[1] / "pkg"
if str(PKG) not in sys.path:
    sys.path.insert(0, str(PKG))

from dome import seat  # noqa: E402


def test_t9489_the_legacy_chain_keeps_its_order_first():
    assert seat.session_vars()[:3] == list(seat.LEGACY_SESSION_VARS)
    assert seat.seat_session_id({"NOUMENT_STIR_SESSION_ID": "s", "CLAUDE_CODE_SESSION_ID": "c"}) == "s"
    assert seat.seat_session_id({"CLAUDE_CODE_SESSION_ID": "c", "CURSOR_CONVERSATION_ID": "g"}) == "c"
    assert seat.seat_session_id({"CODEX_THREAD_ID": "x"}) == "x"


def test_t9489_a_declared_engines_variable_is_read():
    assert "CURSOR_CONVERSATION_ID" in seat.session_vars()
    assert seat.seat_session_id({"CURSOR_CONVERSATION_ID": "g"}) == "g"


def test_t9489_no_session_gives_empty_never_a_guess():
    assert seat.seat_session_id({}) == ""


def test_t9489_an_unreadable_record_leaves_the_legacy_chain(monkeypatch):
    def broken():
        raise OSError("record unreadable")
    monkeypatch.setattr(seat, "_declared_vars", broken)
    assert seat.session_vars() == list(seat.LEGACY_SESSION_VARS)
    assert seat.seat_session_id({"CURSOR_CONVERSATION_ID": "g"}) == ""
    assert seat.seat_session_id({"CLAUDE_CODE_SESSION_ID": "c"}) == "c"

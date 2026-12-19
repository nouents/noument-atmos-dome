"""The session id of the seat this process runs in -- one answer for every dome (T9489 step 8; ONT342).

Before: each writer that stamps a row with its session carried its own copy of one chain --
NOUMENT_STIR_SESSION_ID, then CLAUDE_CODE_SESSION_ID, then CODEX_THREAD_ID -- so a seat on any other engine wrote rows
with no session. grokent's Grok Bot seat (CURSOR_CONVERSATION_ID) found her own message logs refused as FOREIGN-LIVE:
"2 live rows with no session" (grokent a062).

The rule: the stir/hook payload's id first, then each engine's declared session variable from
sol_common/sol_clengine/terra_data/records/clengine-actuation.yaml. The legacy chain keeps its order at the front, so
a claude or codex seat reads exactly what it read before; every other declared engine's variables follow. When the
record cannot be read, the legacy chain alone answers -- a broken read never strips a row of its session.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import List, Mapping, Optional

LEGACY_SESSION_VARS = ("NOUMENT_STIR_SESSION_ID", "CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID")

_DECLARED: Optional[List[str]] = None


def _declared_vars() -> List[str]:
    """Every session variable the engine record declares, in record order (cached per process)."""
    global _DECLARED
    if _DECLARED is None:
        import importlib.util
        import yaml
        # dome/seat.py -> pkg -> terra_logic -> sol_dome -> sol_atmos -> the mentspace (abspath: a linked tree)
        root = Path(os.path.abspath(__file__)).parents[5]
        record = yaml.safe_load((root / "sol_common" / "sol_clengine" / "terra_data" / "records"
                                 / "clengine-actuation.yaml").read_text(encoding="utf-8")) or {}
        out: List[str] = []
        for entry in (record.get("clengines") or {}).values():
            session = (entry or {}).get("session") if isinstance((entry or {}).get("session"), dict) else {}
            if session.get("declared", True) is False:
                continue
            out += [str(v) for v in (session.get("env") or []) if str(v).strip() and str(v) not in out]
        _DECLARED = out
    return _DECLARED


def session_vars() -> List[str]:
    """The variables a seat's session id is read from: the legacy chain, then every other declared engine's."""
    try:
        extra = [v for v in _declared_vars() if v not in LEGACY_SESSION_VARS]
    except Exception:
        extra = []
    return list(LEGACY_SESSION_VARS) + extra


def seat_session_id(env: Optional[Mapping[str, str]] = None) -> str:
    """The first set session variable of this seat, or "" (an empty answer writes no field, never a guessed one)."""
    env = os.environ if env is None else env
    for var in session_vars():
        value = str(env.get(var) or "").strip()
        if value:
            return value
    return ""

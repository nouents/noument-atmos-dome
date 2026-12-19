"""T9944 step 4: a dome may declare WHY it refuses a flag on purpose, and the unknown-flag refusal states that reason
instead of a spelling neighbour.

T6192 made an unknown flag name its nearest accepted flag by spelling -- "spelling is all the framework can know". For a
flag a dome refuses BY DESIGN the dome knows the concept: ccomm refuses --agent because one layer down (sysent dcomm)
--agent is the RECIPIENT, so a sender's habitual --agent=<self> would address herself. T6192's spelling answer offered
--seat (measured 2026-10-28, s028), which names an unrelated concept. A dome that declares UNKNOWN_FLAG_REASONS gets its
reason stated; a dome that declares none refuses exactly as before. The refusal itself is unchanged: nothing runs.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from dome import Kernel  # noqa: E402

WHY = "here --agent is the recipient one layer down; name the recipient with --to"


def _env(capsys, excinfo):
    assert excinfo.value.code not in (0, None)
    out = capsys.readouterr().out
    return json.loads(out[out.find("{"):])


def test_t9944_a_declared_reason_replaces_the_spelling_neighbour(monkeypatch, capsys):
    ran = []
    k = Kernel(name="t9944")
    k.UNKNOWN_FLAG_REASONS = {"--agent": WHY}
    k.add_scenario("send", lambda app: ran.append(1) or {"success": True}, "sends")
    k.add_arg("seat", {"type": "string"})
    monkeypatch.setattr(sys, "argv", ["t9944", "-x", "send", "--agent=noument"])
    with pytest.raises(SystemExit) as excinfo:
        k.run()
    env = _env(capsys, excinfo)
    (u,) = env["data"]["unknown"]
    assert u["given"] == "--agent" and u["reason"] == WHY and u["nearest"] == [], u
    assert WHY in env["message"] and "--seat" not in env["message"] and ran == [], env


def test_t9944_without_a_declared_reason_the_refusal_is_unchanged(monkeypatch, capsys):
    k = Kernel(name="t9944b")
    k.add_scenario("send", lambda app: {"success": True}, "sends")
    k.add_arg("label", {"type": "string"})
    monkeypatch.setattr(sys, "argv", ["t9944b", "-x", "send", "--lable=a"])
    with pytest.raises(SystemExit) as excinfo:
        k.run()
    (u,) = _env(capsys, excinfo)["data"]["unknown"]
    assert u["nearest"][0] == "--label" and "reason" not in u, u

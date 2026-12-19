"""T5625 step 2: the FRAMEWORK refuses to run a scenario declared mutating without --yapply.

Operator direction via knowent (msg-20260924-155149; incident N6608): a verb that changes
anything acts ONLY with --yapply; without it, it previews and changes nothing. The safe
default belongs in the verb, not in the caller's memory -- and not in each dome's memory
either, so the framework does it uniformly: add_scenario(..., mutating=True).

Without --yapply the handler is NOT called (a handler that cannot preview is never trusted to
hold back); the answer FAILS loudly, so a caller that forgot --yapply learns it instead of
reading a silent no-op as done. A handler that computes its own preview declares preview=True
and is called with yapply false. An undeclared scenario is untouched (rollout is per dome).
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from dome import Kernel  # noqa: E402


def _kernel(calls):
    k = Kernel(name="t5625")

    def write(app):
        calls.append(("write", getattr(app.config, "yapply", None)))
        return {"success": True, "message": "written"}

    def previewing(app):
        calls.append(("preview", getattr(app.config, "yapply", None)))
        return {"success": True, "message": "would write" if not getattr(app.config, "yapply", False) else "written"}

    def read(app):
        calls.append(("read", None))
        return {"success": True, "message": "read"}

    k.add_scenario("x.write", write, "writes", mutating=True)
    k.add_scenario("x.preview", previewing, "previews itself", mutating=True, preview=True)
    k.add_scenario("x.read", read, "reads", read_only=True)
    return k


def test_RED_a_mutating_scenario_without_yapply_is_refused_and_its_handler_never_runs():
    calls = []
    res = asyncio.run(_kernel(calls).execute("x.write"))
    assert calls == [], "the handler ran without --yapply"
    assert res["success"] is False and res["data"]["failure_kind"] == "needs_yapply"
    assert res["data"]["applied"] is False and "--yapply" in res["message"]


def test_RED_with_yapply_it_runs_whether_the_flag_is_a_bool_or_the_string_true():
    for flag in (True, "true"):
        calls = []
        res = asyncio.run(_kernel(calls).execute("x.write", yapply=flag))
        assert res["success"] is True and calls == [("write", flag)]


def test_RED_the_string_false_is_not_consent():
    calls = []
    res = asyncio.run(_kernel(calls).execute("x.write", yapply="false"))
    assert calls == [] and res["success"] is False


def test_RED_a_self_previewing_handler_is_called_without_yapply():
    calls = []
    res = asyncio.run(_kernel(calls).execute("x.preview"))
    assert calls == [("preview", None)] and res["message"] == "would write"


def test_CONTROL_an_undeclared_scenario_is_untouched():
    calls = []
    res = asyncio.run(_kernel(calls).execute("x.read"))
    assert res["success"] is True and calls == [("read", None)]


def test_RED_declaring_a_mutating_scenario_registers_the_yapply_flag():
    k = _kernel([])
    assert "yapply" in k._args


# POL041 (ratified 2026-09-24): a write-unless-told-not-to verb converts with ONE declaration,
# preview_via="dry_run" -- the framework forces the verb's own dry-run path without consent and
# says PREVIEW; consent is --yapply or --run_mode=oprun (R2), never the misspelling 'uprun'.

def _kernel_optout(calls):
    k = Kernel(name="pol041")

    def optout(app):
        calls.append(bool(getattr(app.config, "dry_run", False)))
        return {"success": True, "message": "written" if not getattr(app.config, "dry_run", False) else "would write",
                "data": {}}

    k.add_scenario("x.optout", optout, "writes unless --dry_run", mutating=True, preview_via="dry_run")
    return k


def test_RED_preview_via_forces_the_verbs_own_dry_run_on_a_bare_call():
    calls = []
    res = asyncio.run(_kernel_optout(calls).execute("x.optout"))
    assert calls == [True] and res["success"] is True
    assert "PREVIEW" in res["message"] and res["data"]["applied"] is False


def test_RED_oprun_is_consent_and_uprun_is_not():
    for mode, expect_write in (("oprun", True), ("uprun", False)):
        calls = []
        asyncio.run(_kernel_optout(calls).execute("x.optout", run_mode=mode))
        assert calls == [not expect_write], (mode, calls)


def test_RED_yapply_writes_through_preview_via():
    calls = []
    res = asyncio.run(_kernel_optout(calls).execute("x.optout", yapply=True))
    assert calls == [False] and "PREVIEW" not in res["message"]


def test_RED_preview_via_keeps_the_wrapped_handlers_marks():
    """A dome that marks its handlers (projects' _flat_guard) must still see the mark through the
    POL041 wrapper -- found when j.normalize escaped the flat-guard registry check."""
    k = Kernel(name="pol041")

    def marked(app):
        return {"success": True, "message": "ok", "data": {}}
    marked._flat_guard = True

    k.add_scenario("x.marked", marked, "marked", mutating=True, preview_via="dry_run")
    wrapped = k._scenes["x.marked"].handler
    assert wrapped is not marked and getattr(wrapped, "_flat_guard", False) is True
    assert wrapped.__wrapped__ is marked and wrapped._pol041_preview_via == "dry_run"


# POL041: a READER that writes only when an argument is given (j.goal --set flow=W###) declares
# mutating_when=("set",). A plain read never needs consent; the write does. Found 2026-09-24 when
# dee337002 marked j.goal mutating=True and every read of a project's goal was refused (s000).

def _kernel_when(calls):
    k = Kernel(name="pol041w")
    k.add_arg("set", {"type": "string", "default": ""})

    def goal(app):
        calls.append(getattr(app.config, "set", ""))
        return {"success": True, "message": "goal", "data": {}}

    k.add_scenario("x.goal", goal, "reads; writes with --set", mutating_when=("set",))
    return k


def test_RED_mutating_when_a_plain_read_needs_no_consent():
    calls = []
    res = asyncio.run(_kernel_when(calls).execute("x.goal"))
    assert res["success"] is True and calls == [""]


def test_RED_mutating_when_the_writing_argument_needs_consent():
    calls = []
    res = asyncio.run(_kernel_when(calls).execute("x.goal", set="flow=W001"))
    assert calls == [] and res["success"] is False and res["data"]["failure_kind"] == "needs_yapply"
    calls = []
    res = asyncio.run(_kernel_when(calls).execute("x.goal", set="flow=W001", yapply=True))
    assert res["success"] is True and calls == ["flow=W001"]


def test_RED_a_refused_preview_keeps_the_handlers_refusal_in_the_message():
    """s000 2026-09-25: j.flatten refused (a collision) under the forced preview, yet the line a person
    reads said 'PREVIEW -- nothing written'. A refusal keeps its words, marked PREVIEW (refused)."""
    k = Kernel(name="pol041r")

    def refuses(app):
        return {"success": False, "message": "refused -- J093 collides with J094", "data": {"refusals": ["x"]}}

    k.add_scenario("x.refuses", refuses, "refuses", preview_via="dry_run")
    res = asyncio.run(k.execute("x.refuses"))
    assert res["success"] is False
    assert res["message"].startswith("x.refuses: PREVIEW (refused)") and "collides" in res["message"], res["message"]
    assert res["data"]["applied"] is False and res["data"]["refusals"] == ["x"]


def test_RED_a_consent_exempt_declaration_is_recorded_and_never_gates():
    """POL041 Q2 (operator, 2026-09-25): messaging is its own consent. The exemption is DECLARED in the verb
    (consent_exempt='POL041-Q2') so the audit can see it; it must never gate the call."""
    calls = []
    k = Kernel(name="pol041q2")

    def send(app):
        calls.append("sent")
        return {"success": True, "message": "sent", "data": {}}

    k.add_scenario("x.send", send, "sends", consent_exempt="POL041-Q2")
    assert k._scenes["x.send"].consent_exempt == "POL041-Q2" and k._scenes["x.send"].mutating is False
    res = asyncio.run(k.execute("x.send"))
    assert res["success"] is True and calls == ["sent"]


# POL041 Q4 (operator, 2026-09-25): an authorized opmode W run IS the consent; the engine passes
# --run_mode=oprun (or --yapply) on its dome calls, so EVERY dome must accept both words -- a dome's own
# declaration always wins.

def test_RED_every_dome_accepts_run_mode_oprun_as_consent(monkeypatch):
    calls = []
    k = Kernel(name="q4")

    def write(app):
        calls.append("wrote")
        return {"success": True, "message": "written", "data": {}}

    k.add_scenario("x.w", write, "writes", mutating=True)
    monkeypatch.setattr(sys, "argv", ["q4", "-x", "x.w", "--run_mode=oprun"])
    rc = k.run()
    assert calls == ["wrote"] and rc in (0, None)


def test_RED_a_domes_own_run_mode_declaration_wins_over_the_framework_word(monkeypatch):
    seen = []
    k = Kernel(name="q4own")
    k.add_arg("run_mode", {"type": "string", "default": "opmode", "help": "the W mode"})

    def read(app):
        seen.append(getattr(app.config, "run_mode", None))
        return {"success": True, "message": "read", "data": {}}

    k.add_scenario("x.r", read, "reads", read_only=True)
    monkeypatch.setattr(sys, "argv", ["q4own", "-x", "x.r"])
    k.run()
    assert seen == ["opmode"], seen

"""T6035 (J231 item 2; N6869; delegated by s007, placed 7e9c): a scenario whose job is to JUDGE answered success on red.

MEASURED. sysent/work/flows/w.lval exits 0, success:true, while its message reads 'ENGINE WOULD REFUSE 2 ACTIVE ...
3 ACTIVE WATCH(ES) NOT FIRING' (sysent dd2f); she had bound it as a done check and it would have passed before any work.
A done check (DEC177) is only as honest as the scenario it runs.

THE RULE these pin, at the framework (both parse paths: the full dome's create_and_run and the kernel's run):
  * a judging handler answers with Results.verdict(message, failing=[...]): data.judgement (schema dome.judgement.v1)
    carries red, the failing items and their count; red is success false, a non-zero exit, and the message NAMES the
    failing items;
  * the judgement is the verdict: a handler that says success while its own judgement is red exits non-zero anyway;
  * a scenario DECLARED judges=True that returns no judgement is refused -- the rule cannot be passed by omission;
  * judges="report_only" answers success on red, marked RED in its message, and --strict (added by the framework)
    makes the same red fail;
  * do.scenarios says which scenarios judge, so the population is readable by declaration from now on.
Both directions (L166): green exits 0.
"""
from __future__ import annotations

import asyncio
import io
import json
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import dome  # noqa: E402
from dome import Kernel, Results  # noqa: E402

RED = [{"id": "W094", "reason": "engine would refuse"}, {"id": "W934", "reason": "engine would refuse"}, "W077"]


def _probe_class(judges, failing, *, lie=False, no_judgement=False):
    class Probe(dome.DomainDome):
        DOMAIN = "t6035-probe"

        def register_scenarios(self, argx):
            if judges is None:                              # undeclared: registers on any framework version
                self.add_scenario("probe.check", self._check, "judges the probe world", read_only=True)
            else:
                self.add_scenario("probe.check", self._check, "judges the probe world", read_only=True,
                                  judges=judges)

        def register_args(self, argx):
            pass

        def _check(self, app):
            if no_judgement:
                return Results.ok("looks fine", {"rows": 3})
            if lie:                                         # a headline that disagrees with its own judgement, built
                return {"success": True, "message": "probe: fine",     # by hand so it needs nothing new to exist
                        "data": {"judgement": {"schema": "dome.judgement.v1", "red": True, "failing": list(failing),
                                               "failing_count": len(failing)}}}
            return Results.verdict("probe: 3 checked", failing=list(failing), data={"rows": 3}, checked=3)
    return Probe


def _run_full(probe_cls, argv):
    out, err = io.StringIO(), io.StringIO()
    old = sys.argv
    sys.argv = ["probe", "-x", "probe.check", "--format=json", *argv]
    try:
        with redirect_stdout(out), redirect_stderr(err):
            try:
                rc = asyncio.run(probe_cls(logger=dome.Colorian("t6035-probe")).create_and_run("probe"))
            except SystemExit as exc:
                rc = exc.code
    finally:
        sys.argv = old
    text = out.getvalue()
    env = json.loads(text[text.find("{"):])
    return rc, env


# --- the full dome (create_and_run) --------------------------------------------------------------------------------

def test_check_exits_red_a_red_judgement_exits_nonzero_and_names_the_failing_items():
    rc, env = _run_full(_probe_class(True, RED), [])
    assert rc not in (0, None), f"a red judgement answered rc {rc!r}"
    assert env["success"] is False
    j = env["data"]["judgement"]
    assert j["schema"] == "dome.judgement.v1" and j["red"] is True and j["failing_count"] == 3, j
    assert [f if isinstance(f, str) else f["id"] for f in j["failing"]] == ["W094", "W934", "W077"]
    for item in ("W094", "W934", "W077"):
        assert item in env["message"], f"the message does not name {item}: {env['message']}"


def test_check_exits_red_a_green_judgement_exits_zero():
    rc, env = _run_full(_probe_class(True, []), [])
    assert rc == 0 and env["success"] is True, (rc, env["message"])
    assert env["data"]["judgement"]["red"] is False and env["data"]["judgement"]["failing"] == []
    assert env["data"]["rows"] == 3, "the handler's own data survives beside the judgement"


def test_check_exits_red_the_judgement_overrules_a_handler_that_says_success():
    rc, env = _run_full(_probe_class(None, RED, lie=True), [])      # not even declared: the judgement still rules
    assert env["data"]["judgement"]["red"] is True, "the probe did not deliver its red judgement"
    assert rc not in (0, None) and env["success"] is False, (rc, env["message"])
    assert "W094" in env["message"], env["message"]


def test_check_exits_red_a_declared_judge_that_returns_no_judgement_is_refused():
    rc, env = _run_full(_probe_class(True, [], no_judgement=True), [])
    assert rc not in (0, None) and env["success"] is False, (rc, env["message"])
    assert "judgement" in env["message"] and "probe.check" in env["message"], env["message"]


def test_check_exits_red_report_only_answers_success_marked_red_and_strict_fails_it():
    rc, env = _run_full(_probe_class("report_only", RED), [])
    assert rc == 0 and env["success"] is True, (rc, env["message"])
    assert env["message"].startswith("RED") and "--strict" in env["message"] and "W094" in env["message"]
    assert env["data"]["judgement"]["red"] is True and env["data"]["judgement"]["mode"] == "report_only"
    rc, env = _run_full(_probe_class("report_only", RED), ["--strict"])
    assert rc not in (0, None) and env["success"] is False, (rc, env["message"])


def test_check_exits_red_report_only_green_stays_green_under_strict():
    rc, env = _run_full(_probe_class("report_only", []), ["--strict"])
    assert rc == 0 and env["success"] is True, (rc, env["message"])


def test_check_exits_red_the_catalogue_says_which_scenarios_judge():
    probe = _probe_class("report_only", [])(logger=dome.Colorian("t6035-probe"))
    old = sys.argv
    sys.argv = ["probe", "-x", "do.scenarios", "--format=json"]
    out = io.StringIO()
    try:
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            try:
                asyncio.run(probe.create_and_run("probe"))
            except SystemExit:
                pass
    finally:
        sys.argv = old
    text = out.getvalue()
    rows = {r["name"]: r for r in json.loads(text[text.find("{"):])["data"]["scenarios"]}
    assert rows["probe.check"]["judges"] == "report_only", rows["probe.check"]
    assert rows["do.scenarios"]["judges"] == "", "a reader that does not judge says so"


# --- the kernel-only dome (Kernel.run) ------------------------------------------------------------------------------

def test_check_exits_red_a_kernel_dome_exits_nonzero_on_red_and_names_the_items(monkeypatch, capsys):
    k = Kernel(name="t6035")
    k.add_scenario("x.check", lambda app: Results.verdict("x: 2 checked", failing=["a.py", "b.py"], checked=2),
                   "judges", read_only=True, judges=True)
    monkeypatch.setattr(sys, "argv", ["t6035", "-x", "x.check"])
    rc = k.run()
    out = capsys.readouterr().out
    assert rc not in (0, None), f"kernel red answered rc {rc!r}"
    assert "a.py" in out and "b.py" in out, out


def test_check_exits_red_a_kernel_report_only_judge_gets_strict(monkeypatch):
    k = Kernel(name="t6035")
    k.add_scenario("x.check", lambda app: Results.verdict("x", failing=["a.py"]), "judges", read_only=True,
                   judges="report_only")
    monkeypatch.setattr(sys, "argv", ["t6035", "-x", "x.check"])
    assert k.run() == 0
    monkeypatch.setattr(sys, "argv", ["t6035", "-x", "x.check", "--strict"])
    assert k.run() not in (0, None)


def test_check_exits_red_an_unknown_judges_value_is_a_registration_error():
    k = Kernel(name="t6035")
    with pytest.raises(ValueError):
        k.add_scenario("x.check", lambda app: None, "judges", read_only=True, judges="sometimes")


# --- --report (T6000's measured consumer: W944's step asks w.lval for its TOTAL, not its verdict) -------------------

def test_check_exits_red_report_lets_a_reader_of_the_data_take_a_gates_red_as_success():
    rc, env = _run_full(_probe_class(True, RED), ["--report"])
    assert rc == 0 and env["success"] is True, (rc, env["message"])
    assert env["message"].startswith("RED") and "--report" in env["message"] and "W094" in env["message"]
    assert env["data"]["judgement"]["red"] is True and env["data"]["judgement"]["report"] is True
    rc, env = _run_full(_probe_class(True, RED), [])
    assert rc not in (0, None), "without --report the gate still fails"


# --- judgement_from: a family whose handlers already compute a verdict declares HOW to read it (canon health: data.verdict
# pass|warn|fail) -- the handlers stay untouched, and in-process composition (which calls the handler) is unaffected ------

def _verdict_probe(verdict, components=None, judges=True):
    def _read(result):
        data = result.get("data") or {}
        v = str(data.get("verdict") or "").lower()
        if not v:
            return None
        if v != "fail":
            return []
        return [{"id": k, "reason": c["verdict"]} for k, c in sorted((data.get("components") or {}).items())
                if c.get("verdict") == "fail"] or [{"id": "probe.check", "reason": data.get("reason", "fail")}]

    class Probe(dome.DomainDome):
        DOMAIN = "t6035-probe"

        def register_scenarios(self, argx):
            self.add_scenario("probe.check", self._check, "judges", read_only=True, judges=judges,
                              judgement_from=_read)

        def register_args(self, argx):
            pass

        def _check(self, app):
            return Results.ok(f"probe {verdict}", {"verdict": verdict, "components": components or {}})
    return Probe


def test_check_exits_red_judgement_from_reads_a_red_verdict_and_names_its_components():
    rc, env = _run_full(_verdict_probe("fail", {"a": {"verdict": "pass"}, "b": {"verdict": "fail"},
                                                "c": {"verdict": "fail"}}), [])
    assert rc not in (0, None) and env["success"] is False, (rc, env["message"])
    assert [f["id"] for f in env["data"]["judgement"]["failing"]] == ["b", "c"]
    assert "b" in env["message"] and "c" in env["message"] and env["data"]["verdict"] == "fail"


def test_check_exits_red_judgement_from_leaves_warn_and_pass_green():
    for v in ("warn", "pass"):
        rc, env = _run_full(_verdict_probe(v), [])
        assert rc == 0 and env["success"] is True and env["data"]["judgement"]["red"] is False, (v, env["message"])


def test_check_exits_red_judgement_from_without_a_verdict_is_a_judge_without_judgement():
    rc, env = _run_full(_verdict_probe(""), [])
    assert rc not in (0, None) and env["data"].get("refused") == "judge_without_judgement", env["message"]


# --- declare_judge: a dome declares a family AFTER registration (canon composes its health leaves by discovery, so it
# declares them by the same rule) -- the same fields and the same flags as add_scenario(judges=...) -----------------------

def test_check_exits_red_declare_judge_after_registration_sets_the_rule_and_the_flag(monkeypatch):
    k = Kernel(name="t6035")
    k.add_scenario("x.check", lambda app: Results.ok("x", {"verdict": "fail", "reason": "boom"}), "judges",
                   read_only=True)
    k.declare_judge("x.check", judges=True,
                    judgement_from=lambda r: [] if r["data"]["verdict"] != "fail" else [r["data"]["reason"]])
    assert k._scenes["x.check"].judges == "gate" and "report" in k._args
    monkeypatch.setattr(sys, "argv", ["t6035", "-x", "x.check"])
    assert k.run() not in (0, None)
    monkeypatch.setattr(sys, "argv", ["t6035", "-x", "x.check", "--report"])
    assert k.run() == 0


def test_check_exits_red_declare_judge_on_an_unknown_scenario_is_an_error():
    k = Kernel(name="t6035")
    with pytest.raises(KeyError):
        k.declare_judge("nope.check", judges=True)

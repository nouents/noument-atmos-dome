"""T11342: every sentence a dome answers records what it cost, where the dome answers it.

The operator, 2026-11-12/13: "i think that the calls to sol calls is also consuming resources"; "a dome has verbs and
props / a verb plus props is a sentence / sol can run a sentence in belt convention / of course a dome can be called
with a scenario or a scene with bash". A sentence reaches a dome by sol on the command line, through the sol tool, or
by its verb run from the dome file, and every route ends in create_and_run (measured 2026-11-13, T11342 s001). The
framework appends one row per sentence to <speaker mentspace>/_logs/sol/sentences/<YYYYMMDD>.jsonl.

Pinned (names carry sentence_cost, the task's done check):
- the row holds the whole sentence: belt, verb and props as said, the verb selector left out;
- a prop token longer than the cap is cut there and its length kept;
- statement for a read-only verb, act for a writing verb said with consent, preview without it;
- the answer: exit code, and true only when it is 0;
- the route, read from what each route leaves in the environment;
- the row lands in the speaker's mentspace;
- an unwritable ledger, the off switch, and an in-process call (args passed) change nothing about the answer.
"""
from __future__ import annotations

import asyncio
import io
import json
import os
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import dome  # noqa: E402
from dome import Results  # noqa: E402


class Probe(dome.DomainDome):
    DOMAIN = "t11342-probe"

    def register_scenarios(self, argx):
        self.add_scenario("probe.read", self._read, "reads the probe world", read_only=True)
        self.add_scenario("probe.write", self._write, "writes the probe world")
        self.add_scenario("probe.fail", self._fail, "answers false", read_only=True)

    def register_args(self, argx):
        self.add_arg("name", {"type": "string", "default": "", "help": "a prop"})
        self.add_arg("text", {"type": "string", "default": "", "help": "a long prop"})

    def _read(self, app):
        return Results.ok("read", {})

    def _write(self, app):
        return Results.ok("wrote", {})

    def _fail(self, app):
        return Results.fail("no such probe", {})


ROUTE_VARS = ("DOME_MENTSPACE_ROOT", "SOL_CALLER_CWD", "SOL_CALLER_CWD_OWNER", "DOME_CALLER")


@pytest.fixture
def ledger(tmp_path, monkeypatch):
    for v in ROUTE_VARS + ("NOUMENT_SENTENCE_LEDGER",):
        monkeypatch.delenv(v, raising=False)
    d = tmp_path / "ledger"
    monkeypatch.setenv("NOUMENT_SENTENCE_LEDGER_DIR", str(d))
    return d


def _say(argv, args=None):
    out, err, old = io.StringIO(), io.StringIO(), sys.argv
    sys.argv = ["do.py", *argv]
    try:
        with redirect_stdout(out), redirect_stderr(err):
            try:
                rc = asyncio.run(Probe(logger=dome.Colorian("t11342-probe")).create_and_run("probe", args=args))
            except SystemExit as exc:
                rc = exc.code
    finally:
        sys.argv = old
    return rc


def _rows(d: Path) -> list:
    return [json.loads(line) for f in sorted(d.glob("*.jsonl")) for line in f.read_text().splitlines() if line.strip()] \
        if d.is_dir() else []


def test_sentence_cost_row_holds_the_whole_sentence_and_its_answer(ledger):
    assert _say(["-x", "probe.read", "--name=alpha", "--format=json"]) == 0
    (row,) = _rows(ledger)
    assert row["schema"] == dome.SENTENCE_SCHEMA
    assert row["verb"] == "probe.read" and row["belt"].endswith("/probe.read")
    assert row["props"] == ["--name=alpha", "--format=json"]          # the verb selector is not a prop
    assert row["kind"] == "statement" and row["answer"] == 0 and row["true"] is True
    assert row["framework_s"] >= 0 and row["process_cpu_user_s"] > 0 and row["process_max_rss_mb"] > 0


def test_sentence_cost_a_false_statement_is_recorded_false(ledger):
    assert _say(["-x", "probe.fail"]) == 1
    (row,) = _rows(ledger)
    assert row["kind"] == "statement" and row["answer"] == 1 and row["true"] is False


def test_sentence_cost_a_writing_verb_is_an_act_with_consent_and_a_preview_without(ledger):
    _say(["-x", "probe.write", "--yapply"])
    _say(["-x", "probe.write"])
    act, preview = _rows(ledger)
    assert act["kind"] == "act" and preview["kind"] == "preview"


def test_sentence_cost_a_long_prop_is_cut_and_its_length_kept(ledger):
    long = "--text=" + "x" * 5000
    _say(["-x", "probe.read", long])
    (row,) = _rows(ledger)
    assert len(row["props"][0]) == dome.SENTENCE_PROP_CAP
    assert row["props_capped"] == [{"index": 0, "len": len(long)}]


@pytest.mark.parametrize("env, route", [
    ({}, "direct"),                                                             # the verb run from its dome file
    ({"DOME_MENTSPACE_ROOT": "/x", "SOL_CALLER_CWD_OWNER": str(os.getppid())}, "sol"),
    ({"DOME_MENTSPACE_ROOT": "/x", "SOL_CALLER_CWD_OWNER": "1"}, "sol_tool"),
    ({"DOME_MENTSPACE_ROOT": "/x", "DOME_CALLER": "noument/tasks"}, "dome"),
])
def test_sentence_cost_names_the_route_the_sentence_came_by(ledger, monkeypatch, env, route):
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    _say(["-x", "probe.read"])
    (row,) = _rows(ledger)
    assert row["route"] == route
    if "DOME_CALLER" in env:
        assert row["caller_dome"] == "noument/tasks"


def test_sentence_cost_the_row_lands_in_the_speakers_mentspace(tmp_path, monkeypatch):
    for v in ROUTE_VARS + ("NOUMENT_SENTENCE_LEDGER_DIR", "NOUMENT_SENTENCE_LEDGER"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)                   # the guard below is pinned apart
    speaker = tmp_path / "speakerment"
    (speaker / "sol_work").mkdir(parents=True)
    (speaker / "sol_common").mkdir()
    (speaker / "deep" / "er").mkdir(parents=True)
    monkeypatch.setenv("SOL_CALLER_CWD", str(speaker / "deep" / "er"))
    _say(["-x", "probe.read"])
    (row,) = _rows(speaker / "_logs" / "sol" / "sentences")
    assert row["speaker"] == "speakerment"


def test_sentence_cost_under_pytest_without_a_redirect_writes_nothing(tmp_path, monkeypatch):
    for v in ROUTE_VARS + ("NOUMENT_SENTENCE_LEDGER_DIR", "NOUMENT_SENTENCE_LEDGER"):
        monkeypatch.delenv(v, raising=False)
    speaker = tmp_path / "speakerment"
    (speaker / "sol_work").mkdir(parents=True)
    (speaker / "sol_common").mkdir()
    monkeypatch.setenv("SOL_CALLER_CWD", str(speaker))
    assert os.environ.get("PYTEST_CURRENT_TEST")
    _say(["-x", "probe.read"])
    assert not (speaker / "_logs").exists()


def test_sentence_cost_off_switch_and_in_process_calls_write_nothing(ledger, monkeypatch):
    monkeypatch.setenv("NOUMENT_SENTENCE_LEDGER", "off")
    assert _say(["-x", "probe.read"]) == 0
    monkeypatch.delenv("NOUMENT_SENTENCE_LEDGER")
    probe = Probe(logger=dome.Colorian("t11342-probe"))
    argx_args = type("A", (), {"scene_or_stage": "probe.read", "format": "json"})()
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        asyncio.run(probe.create_and_run("probe", args=argx_args))
    assert _rows(ledger) == []


def test_sentence_cost_an_unwritable_ledger_leaves_the_answer_unchanged(ledger, monkeypatch, tmp_path):
    blocker = tmp_path / "not_a_dir"
    blocker.write_text("x")
    monkeypatch.setenv("NOUMENT_SENTENCE_LEDGER_DIR", str(blocker))
    assert _say(["-x", "probe.read"]) == 0
    assert _say(["-x", "probe.fail"]) == 1


def test_sentence_cost_a_credential_named_prop_keeps_its_name_and_loses_its_value(ledger):
    _say(["-x", "probe.read", "--name=alpha", "--text=--api_token=s3cr3t"])
    _say(["-x", "probe.read", "--secret_fifo=/tmp/fifo", "--passphrase=hunter2"])
    first, second = _rows(ledger)
    assert first["props"] == ["--name=alpha", "--text=--api_token=s3cr3t"]   # the prop's NAME decides, not its text
    assert second["props"] == ["--secret_fifo=<withheld:9 chars>", "--passphrase=<withheld:7 chars>"]


def test_sentence_cost_a_dome_that_moves_its_cwd_keeps_its_belt(ledger, monkeypatch, tmp_path):
    """Measured on the first live rows: work/tasks and common/csess lost their belt because a relative __file__ was
    made absolute after the dome moved to its mentspace root."""
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()

    class Mover(Probe):
        def _read(self, app):
            os.chdir(elsewhere)
            return Results.ok("read", {})

    here = os.getcwd()
    out, err, old = io.StringIO(), io.StringIO(), sys.argv
    sys.argv = ["do.py", "-x", "probe.read"]
    try:
        with redirect_stdout(out), redirect_stderr(err):
            asyncio.run(Mover(logger=dome.Colorian("t11342-probe")).create_and_run("probe"))
    finally:
        sys.argv = old
        os.chdir(here)
    (row,) = _rows(ledger)
    expected = dome._sentence_belt(os.path.abspath(__file__), "probe.read", "")
    assert row["belt"] == expected and "/" in expected.split("/probe.read")[0]


def test_sentence_cost_the_belt_comes_from_the_script_that_ran_not_a_rebound_file(ledger):
    """common/csess (and four more) rebind __file__ to <mentspace>/do.py in their bootstrap; sys.argv[0] still names
    the dome file the route ran (measured on the live rows, 2026-11-13)."""
    out, err, old = io.StringIO(), io.StringIO(), sys.argv
    sys.argv = ["/x/solar/someone/sol_common/sol_fake/terra_logic/do.py", "-x", "probe.read"]
    try:
        with redirect_stdout(out), redirect_stderr(err):
            asyncio.run(Probe(logger=dome.Colorian("t11342-probe")).create_and_run("probe"))
    finally:
        sys.argv = old
    (row,) = _rows(ledger)
    assert row["belt"] == "someone/common/fake/probe.read"

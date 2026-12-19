"""T6034 (J231, the sol tool honest and cheap; N6869; delegated by s007 cc07): a SCALAR flag given more than once was
silently collapsed to its LAST value.

MEASURED. s007's git.claim.acquire with --paths as a JSON list of 8 claimed ONE and answered success (09:16Z): the MCP
adapter maps a list to a repeated flag, and argparse's default store action keeps the last. Every dome inherits the
parser, so every dome did this.

THE RULE these pin, at the framework (both parse paths: Argumenter.parse_arguments for full domes, Kernel.run for
kernel-only ones):
  * a scalar flag given more than once with DIFFERENT values is REFUSED -- non-zero, a JSON envelope naming the flag and
    every value -- and the handler never runs. The same value twice loses nothing and is accepted (a caller appending
    --format=json defensively is not an error);
  * a flag declared as a LIST receives every repeat;
  * a string flag declared repeat=join receives every repeat joined with ',' -- for flags whose contract is already a
    comma-separated string (persist's --paths), so a list reaches them whole without changing what consumers get.
Both directions (L166).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import dome  # noqa: E402
from dome import Argumenter, Kernel  # noqa: E402


def _refusal(capsys, excinfo):
    assert excinfo.value.code not in (0, None), "a refused parse must exit non-zero"
    out = capsys.readouterr().out
    env = json.loads(out[out.find("{"):])
    assert env["success"] is False
    return env


# --- the full-dome parser (Argumenter) ----------------------------------------------------------------

def test_repeated_scalar_flag_different_values_are_refused_naming_the_flag(monkeypatch, capsys):
    argx = Argumenter("t6034").add_string("paths", help="one path")
    monkeypatch.setattr(sys, "argv", ["t6034", "-x", "s", "--paths=a.py", "--paths=b.py"])
    with pytest.raises(SystemExit) as excinfo:
        argx.parse_arguments()
    env = _refusal(capsys, excinfo)
    assert "--paths" in env["message"] and "a.py" in env["message"] and "b.py" in env["message"], env["message"]
    assert env["data"]["refused"] == "repeated_scalar_flag" and env["data"]["flags"]["paths"] == ["a.py", "b.py"]


def test_repeated_scalar_flag_an_int_is_refused_too(monkeypatch, capsys):
    argx = Argumenter("t6034").add_int("limit")
    monkeypatch.setattr(sys, "argv", ["t6034", "-x", "s", "--limit=1", "--limit=2"])
    with pytest.raises(SystemExit) as excinfo:
        argx.parse_arguments()
    assert "--limit" in _refusal(capsys, excinfo)["message"]


def test_repeated_scalar_flag_the_same_value_twice_loses_nothing_and_is_accepted(monkeypatch):
    argx = Argumenter("t6034").add_string("paths")
    monkeypatch.setattr(sys, "argv", ["t6034", "-x", "s", "--paths=a.py", "--paths=a.py", "--format=json",
                                      "--format=json"])
    args = argx.parse_arguments()
    assert args.paths == "a.py" and args.format == "json"


def test_repeated_scalar_flag_a_declared_list_receives_every_repeat(monkeypatch):
    argx = Argumenter("t6034").add_list("paths")
    monkeypatch.setattr(sys, "argv", ["t6034", "-x", "s", "--paths=a.py", "--paths=b.py", "--paths=c.py"])
    assert argx.parse_arguments().paths == ["a.py", "b.py", "c.py"]


def test_repeated_scalar_flag_a_join_string_receives_every_repeat_comma_joined(monkeypatch):
    argx = Argumenter("t6034").add_string("paths", repeat="join")
    monkeypatch.setattr(sys, "argv", ["t6034", "-x", "s", "--paths=a.py", "--paths=b.py"])
    assert argx.parse_arguments().paths == "a.py,b.py"
    monkeypatch.setattr(sys, "argv", ["t6034", "-x", "s", "--paths=a.py,b.py"])
    assert argx.parse_arguments().paths == "a.py,b.py", "a single comma-separated value is unchanged"


def test_repeated_scalar_flag_a_dome_declaration_reaches_the_parser_with_its_kind():
    """add_arg is how a dome declares: type list and repeat join must survive the bridge into the Argumenter."""
    k = dome.Dome.__new__(dome.Dome)
    argx = Argumenter("t6034")
    k._register_arg_with_argx("items", {"type": "list", "help": "many"}, argx)
    k._register_arg_with_argx("paths", {"type": "string", "repeat": "join"}, argx)
    kinds = {a["name"]: (a["type"], a.get("repeat")) for a in argx._arguments}
    assert kinds == {"items": ("list", None), "paths": ("string", "join")}, kinds


# --- the kernel-only parser (Kernel.run) --------------------------------------------------------------

def test_repeated_scalar_flag_a_kernel_dome_refuses_and_never_runs_the_handler(monkeypatch, capsys):
    ran = []
    k = Kernel(name="t6034")
    k.add_scenario("x.act", lambda app: ran.append(app.config.label) or {"success": True}, "acts")
    k.add_arg("label", {"type": "string"})
    monkeypatch.setattr(sys, "argv", ["t6034", "-x", "x.act", "--label=a", "--label=b"])
    with pytest.raises(SystemExit) as excinfo:
        k.run()
    assert "--label" in _refusal(capsys, excinfo)["message"]
    assert ran == [], "the handler ran with the last value"


def test_repeated_scalar_flag_a_kernel_list_flag_receives_every_repeat(monkeypatch):
    seen = []
    k = Kernel(name="t6034")
    k.add_scenario("x.act", lambda app: seen.append(app.config.paths) or {"success": True}, "acts")
    k.add_arg("paths", {"type": "list"})
    monkeypatch.setattr(sys, "argv", ["t6034", "-x", "x.act", "--paths=a", "--paths=b"])
    k.run()
    assert seen == [["a", "b"]], seen


# --- DoD 3: persist's --paths, the measured case (8 paths as a list claimed 1) ------------------------

def test_repeated_scalar_flag_persist_paths_takes_every_repeat():
    """The persist dome's own declaration: --paths given once per path (how a list arrives) keeps all of them."""
    src = Path(__file__).resolve().parents[6] / "sol_common" / "sol_cgit" / "terra_logic" / "do.py"
    text = src.read_text(encoding="utf-8")
    line = next(l for l in text.splitlines() if 'self.add_arg("paths", ' in l)
    assert '"repeat": "join"' in line, line
    argx = Argumenter("persist-shape").add_string("paths", repeat="join")
    import sys as _s
    saved = _s.argv
    _s.argv = ["persist", "-x", "git.claim.acquire"] + [f"--paths=p{i}.py" for i in range(8)]
    try:
        assert argx.parse_arguments().paths == ",".join(f"p{i}.py" for i in range(8))
    finally:
        _s.argv = saved


# --- a FULL dome's refusal is an envelope on STDOUT (measured live: it first landed on stderr, because create_and_run
# points sys.stdout at stderr while it parses; the saved stdout is where envelopes go) --------------------------------

def test_repeated_scalar_flag_a_full_domes_refusal_lands_on_stdout(monkeypatch):
    import asyncio
    import io
    from contextlib import redirect_stderr, redirect_stdout

    class Probe(dome.DomainDome):
        DOMAIN = "t6034-probe"

        def register_scenarios(self, argx):
            self.add_scenario("probe.echo", self._echo, "echoes --word", read_only=True)

        def register_args(self, argx):
            self.add_arg("word", {"type": "string", "default": "pong", "help": "word to echo"})

        def _echo(self, app):
            return dome.Results.ok("echo", {"word": getattr(app.config, "word", None)})

    monkeypatch.setattr(sys, "argv", ["probe", "-x", "probe.echo", "--word=a", "--word=b", "--format=json"])
    out, err = io.StringIO(), io.StringIO()
    rc = None
    with redirect_stdout(out), redirect_stderr(err):
        try:
            rc = asyncio.run(Probe(logger=dome.Colorian("t6034-probe")).create_and_run("probe"))
        except SystemExit as exc:                 # create_and_run may return the code or let the exit through
            rc = exc.code
    assert rc not in (0, None), f"a refused parse answered rc {rc!r}"
    env = json.loads(out.getvalue()[out.getvalue().find("{"):])
    assert env["data"]["refused"] == "repeated_scalar_flag" and env["data"]["flags"] == {"word": ["a", "b"]}
    assert '"repeated_scalar_flag"' not in err.getvalue(), "the refusal envelope went to stderr"


# --- s007's false catch (0bb0, measured live 10:58Z): notes' --verification / --caveat are DOCUMENTED repeatable (the
# dome re-reads sys.argv for them, T4278) and worked; the first cut refused them. A flag a dome makes repeatable must be
# DECLARED so (repeat=join with its own separator), and then every value arrives. --related (comma-separated) was the
# real silent loss: only the last survived. -------------------------------------------------------------------------

def _notes_declared():
    import ast
    src = Path(__file__).resolve().parents[6] / "sol_work" / "sol_notes" / "terra_logic" / "do.py"
    decl = {}
    for node in ast.walk(ast.parse(src.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Tuple) and len(node.elts) == 2 and isinstance(node.elts[0], ast.Constant) \
                and isinstance(node.elts[1], ast.Dict) and node.elts[0].value in (
                    "verification", "caveat", "caveats", "related", "set", "append"):
            try:
                decl[node.elts[0].value] = ast.literal_eval(node.elts[1])
            except ValueError:
                pass
    return decl


def test_repeated_scalar_flag_an_append_flag_given_three_times_passes_and_all_three_arrive(monkeypatch):
    decl = _notes_declared()
    assert set(decl) >= {"verification", "caveat", "related", "set", "append"}, sorted(decl)
    argx = Argumenter("notes-shape")
    for name, params in decl.items():
        argx.add_string(name, help="", repeat=params.get("repeat"), repeat_sep=params.get("repeat_sep", ","))
    monkeypatch.setattr(sys, "argv", ["notes", "-x", "n.create", "--verification=line one, with a comma",
                                      "--verification=line two", "--verification=line three",
                                      "--caveat=first", "--caveat=second", "--related=T5958", "--related=L307"])
    args = argx.parse_arguments()
    assert args.verification.split("\n") == ["line one, with a comma", "line two", "line three"], args.verification
    assert args.caveat.split("\n") == ["first", "second"]
    assert args.related == "T5958,L307", "the related list lost entries"


def test_repeated_scalar_flag_a_join_keeps_its_declared_separator(monkeypatch):
    argx = Argumenter("t6034").add_string("lines", repeat="join", repeat_sep="\n")
    monkeypatch.setattr(sys, "argv", ["t6034", "-x", "s", "--lines=a, b", "--lines=c"])
    assert argx.parse_arguments().lines == "a, b\nc"

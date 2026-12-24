"""T1003795, RSK0095 (sekker, msg-20261224-041827-sekker-6de7): this dome pushes nothing, and a call log keeps no credential.

pkg.public.publish pushed to any --remote_url on a flag its caller set for herself, past every gate of POL033. A public
repository has one door, publish.run. And _sentence_props withheld a credential only in the form --name=value."""
from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

TL = Path(__file__).resolve().parents[1]
if str(TL / "pkg") not in sys.path:
    sys.path.insert(0, str(TL / "pkg"))

import dome  # noqa: E402

SRC = (TL / "lib/dome_dome.py").read_text(encoding="utf-8")


def _strings():
    return [n.value for n in ast.walk(ast.parse(SRC)) if isinstance(n, ast.Constant) and isinstance(n.value, str)]


def test_the_dome_has_no_verb_and_no_option_that_publishes():
    said = set(_strings())
    assert not said & {"pkg.public.publish", "pkg.public.branch", "push", "human_approved", "remote", "remote_url"}
    assert {"pkg.public.stage", "pkg.public.scan", "pkg.public.prove", "pkg.public.prepare"} <= said, "preparing stays"


def test_no_command_of_the_dome_pushes():
    for call in (n for n in ast.walk(ast.parse(SRC)) if isinstance(n, (ast.List, ast.Tuple))):
        words = [e.value for e in call.elts if isinstance(e, ast.Constant)]
        assert not ("git" in words and {"push", "remote", "commit"} & set(words)), words
    assert "git push" not in SRC and "publish.run" in SRC


V = "s3cr3t-value"


@pytest.mark.parametrize("name", ["--token", "--client_secret", "--client-secret", "--db_passwd", "--private-key", "--private_key",
                                  "--api-key", "--cookie", "--otp", "--mail_otp", "--PASSWORD"])
@pytest.mark.parametrize("form", ["one", "two"])
def test_a_credential_leaves_no_value_in_either_form(name, form):
    argv = ["-x", "a.verb", *([f"{name}={V}"] if form == "one" else [name, V]), "--to=ann", "last"]
    props, _ = dome._sentence_props(argv, "a.verb")
    assert V not in " ".join(props) and name in " ".join(props) and f"<withheld:{len(V)} chars>" in " ".join(props)
    assert props[-2:] == ["--to=ann", "last"], "only the value itself is withheld"


def test_what_is_no_credential_stays_as_said():
    argv = ["-x", "a.verb", "--hotpath", "x", "--name", "ann", "--desktop=1"]
    assert dome._sentence_props(argv, "a.verb")[0] == argv[2:]


def test_a_switch_of_that_name_takes_nothing_from_the_next_option():
    assert dome._sentence_props(["--token", "--to", "ann"], "v")[0] == ["--token", "--to", "ann"]


def test_what_the_dome_offers_is_exactly_this():
    """The first cut of 4f3210f86 also took cli.install, cli.uninstall and register_args (sekker, 8a94): nothing was red."""
    calls = [n for n in ast.walk(ast.parse(SRC)) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.args
             and isinstance(n.args[0], ast.Constant)]
    verbs = {c.args[0].value for c in calls if c.func.attr == "add_scenario"}
    assert {"cli.install", "cli.uninstall", "pkg.scaffold.self"} <= verbs
    assert {v for v in verbs if v.startswith("pkg.public.")} == {f"pkg.public.{x}" for x in ("manifest", "stage", "scan", "prove", "prepare")}
    [cls] = [n for n in ast.walk(ast.parse(SRC)) if isinstance(n, ast.ClassDef) and n.name == "DomeDome"]
    assert {"register_scenarios", "register_args"} <= {f.name for f in cls.body if isinstance(f, ast.FunctionDef)}

"""T6192 (J231, the sol tool honest and cheap; N6869 item 7): an unknown flag is refused naming the nearest flag the
dome accepts -- an envelope, not argparse's whole usage followed by "unrecognized arguments".

MEASURED. N6869 (2026-09-27): git.show wants --commit and refused --ref/--commits with nothing but the usage; n.create's
note_class list appears only in its error. Again 2026-09-28, s005: `sol noument/common/ccomm/icomm.ask --agent=noument` answered
the dome's full usage and "unrecognized arguments: --agent=noument", naming no flag it does take.

THE RULE these pin, at the framework (both parse paths, as T6034's): an unknown flag makes the parse REFUSE -- non-zero,
a JSON envelope naming each unknown flag and the nearest accepted ones by spelling (difflib), or saying that none is
close -- and no handler runs. Spelling is all the framework can know: a flag that names another CONCEPT (--ref for
--commit) finds no near spelling, and the envelope says so instead of guessing. Every test carries
`unknown_flag_names_nearest`, T6192's selector.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import dome  # noqa: E402
from dome import Argumenter, Kernel  # noqa: E402

REPO = next(p for p in Path(__file__).resolve().parents if (p / "sol_common").is_dir() and (p / "sol_atmos").is_dir())


def _refusal(capsys, excinfo):
    assert excinfo.value.code not in (0, None), "a refused parse must exit non-zero"
    out = capsys.readouterr().out
    assert "{" in out, f"no envelope on stdout: {out!r}"
    env = json.loads(out[out.find("{"):])
    assert env["success"] is False and env["data"]["refused"] == "unknown_flag", env
    return env


def test_unknown_flag_names_nearest_a_misspelled_flag_names_the_right_one(monkeypatch, capsys):
    argx = Argumenter("t6192").add_string("commit", help="the commit")
    monkeypatch.setattr(sys, "argv", ["t6192", "-x", "s", "--comit=HEAD"])
    with pytest.raises(SystemExit) as excinfo:
        argx.parse_arguments()
    env = _refusal(capsys, excinfo)
    unk = env["data"]["unknown"]
    assert len(unk) == 1 and unk[0]["given"] == "--comit" and unk[0]["nearest"][0] == "--commit", unk  # closest first
    assert "--comit" in env["message"] and "--commit" in env["message"], env["message"]


def test_unknown_flag_names_nearest_a_far_flag_says_none_is_close(monkeypatch, capsys):
    argx = Argumenter("t6192").add_string("commit")
    monkeypatch.setattr(sys, "argv", ["t6192", "-x", "s", "--zebra=1"])
    with pytest.raises(SystemExit) as excinfo:
        argx.parse_arguments()
    env = _refusal(capsys, excinfo)
    assert env["data"]["unknown"] == [{"given": "--zebra", "nearest": []}], env["data"]
    assert "no accepted flag is close" in env["message"], env["message"]


def test_unknown_flag_names_nearest_a_kernel_dome_refuses_and_never_runs_the_handler(monkeypatch, capsys):
    ran = []
    k = Kernel(name="t6192")
    k.add_scenario("x.act", lambda app: ran.append(1) or {"success": True}, "acts")
    k.add_arg("label", {"type": "string"})
    monkeypatch.setattr(sys, "argv", ["t6192", "-x", "x.act", "--lable=a"])
    with pytest.raises(SystemExit) as excinfo:
        k.run()
    env = _refusal(capsys, excinfo)
    assert env["data"]["unknown"][0]["nearest"][0] == "--label" and ran == [], (env, ran)


def test_unknown_flag_names_nearest_on_a_real_dome():
    """persist's git.show: a misspelled --commit is refused naming --commit, before anything runs."""
    do = REPO / "sol_common" / "sol_cgit" / "terra_logic" / "do.py"
    import os
    env = dict(os.environ, PYTHONPATH=str(REPO / "sol_atmos" / "sol_dome" / "terra_logic" / "pkg"))
    r = subprocess.run([sys.executable, str(do), "-x", "git.show", "--comit=HEAD", "--format=json"],
                       capture_output=True, text=True, timeout=120, cwd=str(REPO), env=env)
    assert r.returncode != 0, r.stdout[-400:]
    out = r.stdout
    assert "{" in out, f"no envelope: stdout={out[-300:]!r} stderr={r.stderr[-300:]!r}"
    env = json.loads(out[out.find("{"):])
    assert env["data"]["refused"] == "unknown_flag" and env["data"]["unknown"][0]["nearest"][0] == "--commit", env

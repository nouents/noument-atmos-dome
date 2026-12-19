"""T5606 (2026-09-24): the framework says WHO CALLED, apart from whose substrate the call runs in.

Measured on the first behaviour seat (s007): a noument seat read channent's and dalent's service records through
sol, and the wserv migration block told the custodian "channent called services.list". The engine had only the
SUBJECT (the mentspace the launcher anchored it to) and named her the caller.

Failing direction first (L166): an empty environment is UNRESOLVED, never a guess; a location outside the solar
root resolves to nothing; a canon folder entangled into a sister's tree is HER tree, not noument's (symlinks inside
the path are not followed); the child's own cwd -- the subject's tree -- is never a candidate.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1] / "pkg"
if str(PKG) not in sys.path:
    sys.path.insert(0, str(PKG))

from dome.resolve import caller_identity  # noqa: E402


def _solar(tmp_path, monkeypatch, *ments):
    root = tmp_path / "solar"
    for m in ments:
        (root / m / "sol_common").mkdir(parents=True)
    monkeypatch.setenv("DOME_SOLAR_DIR", str(root))
    return root


def test_an_empty_environment_is_unresolved_never_a_guess(tmp_path, monkeypatch):
    _solar(tmp_path, monkeypatch, "noument", "channent")
    got = caller_identity({})
    assert got["ment"] is None and got["source"] == "unresolved" and got["session"] is None


def test_the_origin_location_names_the_caller(tmp_path, monkeypatch):
    root = _solar(tmp_path, monkeypatch, "noument", "channent")
    got = caller_identity({"SOL_CALLER_CWD": str(root / "noument" / "sol_common"),
                           "CLAUDE_PROJECT_DIR": str(root / "channent"),
                           "CLAUDE_CODE_SESSION_ID": "7dc9c307-0dcd"})
    assert got == {"ment": "noument", "source": "SOL_CALLER_CWD", "session": "7dc9c307-0dcd",
                   "session_source": "CLAUDE_CODE_SESSION_ID"}, "SOL_CALLER_CWD outranks CLAUDE_PROJECT_DIR"


def test_the_declared_agent_outranks_the_location_as_in_ccomm(tmp_path, monkeypatch):
    root = _solar(tmp_path, monkeypatch, "noument", "knowent")
    got = caller_identity({"NOUMENT_AGENT": "knowent", "SOL_CALLER_CWD": str(root / "noument")})
    assert got["ment"] == "knowent" and got["source"] == "NOUMENT_AGENT"


def test_a_location_outside_the_solar_root_resolves_to_nothing(tmp_path, monkeypatch):
    _solar(tmp_path, monkeypatch, "noument")
    elsewhere = tmp_path / "elsewhere" / "noument"
    elsewhere.mkdir(parents=True)
    got = caller_identity({"SOL_CALLER_CWD": str(elsewhere), "PWD": "/"})
    assert got["ment"] is None and got["source"] == "unresolved"


def test_an_entangled_canon_folder_is_the_standing_ments_tree(tmp_path, monkeypatch):
    root = _solar(tmp_path, monkeypatch, "noument", "channent")
    (root / "channent" / "sol_common").rmdir()
    os.symlink(root / "noument" / "sol_common", root / "channent" / "sol_common")
    got = caller_identity({"SOL_CALLER_CWD": str(root / "channent" / "sol_common")})
    assert got["ment"] == "channent", "following the symlink would name noument, whose copy it is"


def test_the_childs_own_cwd_is_never_a_candidate(tmp_path, monkeypatch):
    """The launcher runs the child in the SUBJECT's tree (D163); reading it back is the conflation itself."""
    root = _solar(tmp_path, monkeypatch, "noument", "channent")
    monkeypatch.chdir(root / "channent")
    got = caller_identity({})
    assert got["ment"] is None, "the subject's tree must not come back as the caller"

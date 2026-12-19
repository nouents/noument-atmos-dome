"""Regression coverage for the N159 direct ``dome/`` package contract."""

from __future__ import annotations
import os

import asyncio
import importlib.util
import json
import tarfile
from pathlib import Path
from types import SimpleNamespace


CONTROL = Path(os.path.abspath(__file__)).parents[1] / "do.py"


def _load_control():
    spec = importlib.util.spec_from_file_location("domepack_n159_control", CONTROL)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _candidate(candidate_home: Path) -> Path:
    source = candidate_home.parent / "source" / "dome"
    source.mkdir(parents=True)
    (source / "__init__.py").write_text("VALUE = 'direct'\n", encoding="utf-8")
    (source / "sol_dome_do.py").write_text("VALUE = 'direct'\n", encoding="utf-8")

    candidate = candidate_home / "DOME-PKG-candidate-test-20260802"
    candidate.mkdir(parents=True)
    (candidate / "manifest.json").write_text(
        json.dumps({"id": "DOME-PKG-candidate-test"}),
        encoding="utf-8",
    )
    with tarfile.open(candidate / "payload.tar.gz", "w:gz") as archive:
        archive.add(source, arcname="dome")
    return candidate


def test_apply_refuses_vendoring_and_writes_nothing(tmp_path, monkeypatch):
    """DEC091 retired per-ment vendoring. This test used to assert that _deploy
    INSTALLED a runtime copy; it has been asserting a behaviour the ruling
    removed, and failing, since the refusal landed. A test that demands the
    retired behaviour is a standing argument for resurrecting it.

    What it must prove now: the refusal is self-describing (J167 — state,
    permission, satisfaction) and NOTHING is written to the target."""
    module = _load_control()
    candidate_home = tmp_path / "candidates"
    _candidate(candidate_home)
    monkeypatch.setattr(module, "_CANDIDATE_HOME", candidate_home)

    target = tmp_path / "ment"
    result = module._deploy(str(target), apply=True)

    assert result["applied"] is False
    assert result["refusal"] == "vendoring_retired_DEC091"
    for key in ("state", "permitted", "what_would_satisfy"):
        assert result.get(key), f"refusal must answer {key} (J167)"
    # the retired geography must not appear on disk
    assert not (target / "_runtime").exists()


def test_live_apply_and_red_verify_handlers_fail_closed(monkeypatch, tmp_path):
    module = _load_control()
    control = module.DomePackDome()

    monkeypatch.setattr(
        module,
        "_deploy",
        lambda **_kwargs: {
            "mode": "apply",
            "ment_root": str(tmp_path),
            "applied": False,
            "error": "synthetic failure",
        },
    )
    # DEC091: the domepack has NO deploy step ("pkg.apply refuses" -- CONTRACT deploy_trigger), so the
    # apply handler this half once drove was retired; an apply that does not exist cannot succeed. The
    # fail-closed claim is now that no apply surface is registered at all (T5564: this half had been
    # red on the AttributeError since the retirement).
    assert not hasattr(control, "handle_apply")
    assert "pkg.apply refuses" in module.CONTRACT["deploy_trigger"]
    source = (Path(module.__file__)).read_text(encoding="utf-8")
    assert 'add_scenario("pkg.apply"' not in source

    monkeypatch.setattr(
        module,
        "_verify",
        lambda _root: {"green": False, "checks": [{"pass": False}]},
    )
    verify_app = SimpleNamespace(config=SimpleNamespace(ment_root=str(tmp_path)))
    verify_result = asyncio.run(control.handle_verify(verify_app))
    assert verify_result["success"] is False

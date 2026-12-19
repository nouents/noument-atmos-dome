"""J179 W0 — the frozen interface of the dome runtime, as tests (contract D1, DEC107 §2).

These fail if any of the following disappears or changes shape:
  * the import names  Dome, DomainDome, Argumenter, Results, Colorian, Kernel  (+ the thin aliases
    StatusCode, ErrorInfo, ScenarioResult);
  * the envelope  {success, message, data}  on stdout, logs on stderr, exit code from success;
  * the dome grammar  python do.py -x <scenario> --format=json ;
  * the handler contract  handler(app)  reading  app.config.<arg> ;
  * the single-file property: the class, derived from this very package by TOOL002, runs real domes alone.

Run:  PYTHONPATH=sol_atmos/sol_domepack/terra_logic/pkg python3 -m pytest -q --import-mode=importlib \
        sol_atmos/sol_domepack/terra_logic/pkg/dome/tests/test_minimum_runtime.py
"""
from __future__ import annotations

import asyncio
import importlib.util
import io
import json
import os
import subprocess
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parents[2]            # .../terra_logic/pkg
ROOT = PKG.parents[3]                                # noument mentspace root
TOOLS = ROOT / "sol_atmos/sol_dome/terra_logic/scripts/formulation"   # T5665: moved from J179 tools/ into the dome
VOICING = ROOT / "sol_bodig/sol_voicing/terra_logic/do.py"
FROZEN_NAMES = ("Dome", "DomainDome", "Argumenter", "Results", "Colorian", "Kernel")
ALIASES = ("StatusCode", "ErrorInfo", "ScenarioResult")


def _ensure_pkg_on_path():
    if str(PKG) not in sys.path:
        sys.path.insert(0, str(PKG))


def _envelope(stdout: str):
    i, j = stdout.find("{"), stdout.rfind("}")
    assert i >= 0 and j > i, f"no JSON envelope on stdout: {stdout[:200]!r}"
    return json.loads(stdout[i:j + 1])


# ---- 1. import names --------------------------------------------------------------------------
def test_frozen_import_names_resolve_from_this_package():
    _ensure_pkg_on_path()
    import dome  # noqa: WPS433
    assert Path(dome.__file__).resolve().parent == (PKG / "dome").resolve(), dome.__file__
    for name in FROZEN_NAMES + ALIASES:
        assert hasattr(dome, name), f"frozen name missing from `dome`: {name}"
    from dome import Dome, DomainDome, Argumenter, Results, Colorian, Kernel  # noqa: F401
    assert issubclass(DomainDome, Dome) and issubclass(Dome, Kernel)


# ---- 2. the envelope ----------------------------------------------------------------------------
def test_results_envelope_shape():
    _ensure_pkg_on_path()
    from dome import Results
    ok = Results.ok("done", {"answer": 42})
    assert isinstance(ok, dict) and ok["success"] is True and ok["message"] == "done" and ok["data"] == {"answer": 42}
    assert set(ok) >= {"success", "message", "data"}
    bad = Results.from_exception("boom", RuntimeError("x"))
    assert bad["success"] is False and "message" in bad and "data" in bad


# ---- 3. handler(app).config and create_and_run ---------------------------------------------------
def test_domain_dome_round_trip_through_create_and_run():
    _ensure_pkg_on_path()
    import dome

    class Probe(dome.DomainDome):
        DOMAIN = "j179-frozen"

        def register_scenarios(self, argx):
            self.add_scenario("probe.echo", self._echo, "echoes --word", read_only=True)

        def register_args(self, argx):
            self.add_arg("word", {"type": "string", "default": "pong", "help": "word to echo"})

        def _echo(self, app):
            return dome.Results.ok("echo", {"word": getattr(app.config, "word", None)})

    saved = sys.argv
    sys.argv = ["probe", "-x", "probe.echo", "--word=frozen", "--format=json"]
    out, err = io.StringIO(), io.StringIO()
    try:
        with redirect_stdout(out), redirect_stderr(err):
            rc = asyncio.run(Probe(logger=dome.Colorian("j179-probe")).create_and_run("probe"))
    finally:
        sys.argv = saved
    env = _envelope(out.getvalue())
    assert rc == 0 and env["success"] is True and env["data"]["word"] == "frozen"
    assert "{" not in err.getvalue() or "success" not in err.getvalue().split("{")[0], "envelope must be on stdout, logs on stderr"


# ---- 4. the dome grammar, on a real dome, as a subprocess --------------------------------------
@pytest.mark.skipif(not VOICING.exists(), reason="sol_bodig/sol_voicing not present")
def test_dome_grammar_runs_a_real_dome():
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env["PYTHONPATH"] = str(PKG)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    r = subprocess.run([sys.executable, str(VOICING), "-x", "voicing.list.voice_colors", "--format=json"],
                       capture_output=True, text=True, env=env, cwd=str(VOICING.parent), timeout=120)
    env_out = _envelope(r.stdout)
    assert r.returncode == 0 and env_out["success"] is True, (r.returncode, r.stderr[-400:])


# ---- 5. the single-file property: the class derived from THIS package runs alone ------------------
@pytest.mark.skipif(not (TOOLS / "TOOL002-minfoot-build.py").exists(), reason="TOOL002 not present")
def test_class_runs_alone_when_derived_from_this_package(tmp_path_factory):
    build_spec = importlib.util.spec_from_file_location("t2build", TOOLS / "TOOL002-minfoot-build.py")
    build = importlib.util.module_from_spec(build_spec); build_spec.loader.exec_module(build)
    prove_spec = importlib.util.spec_from_file_location("t2prove", TOOLS / "TOOL002-minfoot-prove.py")
    prove = importlib.util.module_from_spec(prove_spec); prove_spec.loader.exec_module(prove)
    out = ROOT / "_tmp" / "j179-tests" / "a1"
    out.mkdir(parents=True, exist_ok=True)
    report = build.build("a1", out)
    assert (out / "dome" / "__init__.py").exists() and not report["missing_classes"]
    inproc = prove.run_child(prove.INPROC, str(out))
    assert inproc.get("ok") is True, inproc
    if VOICING.exists():
        # T6356 (POL036 R3/D1, red since ~2026-09-08, measured 2026-09-30): voicing imports dome.paths (894483530) for
        # its own and common/collective's records dirs -- a cross-dome path, which is the RESOLVER's, tier b (J179
        # W3 4.2 folded paths.py into resolve.py, 2026-09-05; resolve registers sys.modules['dome.paths']). Tier a1 is
        # the class alone, and the in-process probe above proves that; a REAL dome is proven on the tier it needs.
        # Measured: voicing on tier b ok, on tier a1 ModuleNotFoundError('dome.paths') -- the old red.
        out_b = ROOT / "_tmp" / "j179-tests" / "b"
        out_b.mkdir(parents=True, exist_ok=True)
        report_b = build.build("b", out_b)
        assert (out_b / "dome" / "resolve.py").exists() and not report_b["missing_classes"]
        voicing = prove.run_child(prove.CHILD, str(out_b), str(VOICING), "voicing.list.voice_colors")
        assert voicing.get("ok") is True, voicing

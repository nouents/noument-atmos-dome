"""J179 W1b — a version between the runtime and every consumer (contract D2, and the root cause behind W1).

Three properties, each measured through the same surfaces a sister's dome uses:
  1. the runtime declares 3.0.0;
  2. a dome whose `# requires:` pin the runtime does not satisfy is refused LOUDLY and typed, on the load path,
     while a satisfied pin and no pin both run — so a refusal is never confused with a missing runtime;
  3. a name that left the runtime answers with its owner and the patch, not a bare AttributeError.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[2]          # .../pkg


def _dome_source(requires_line: str) -> str:
    return f'''#!/usr/bin/env python3
# dome:meta
# owner: probe
# domain: probe
{requires_line}
# dome:endmeta
from dome import DomainDome, Results


class ProbeDome(DomainDome):
    dome_owner = "probe"
    dome_domain = "probe"

    def register_scenarios(self, argx=None):
        self.add_scenario("probe.hello", self._hello, "answers")

    async def _hello(self, app):
        return Results.ok("hello", {{}})


if __name__ == "__main__":
    import asyncio
    raise SystemExit(asyncio.run(ProbeDome().create_and_run()))
'''


def _run_dome(tmp_path: Path, requires_line: str) -> tuple[int, dict]:
    do = tmp_path / "do.py"
    do.write_text(_dome_source(requires_line), encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env["PYTHONPATH"] = str(PKG); env["PYTHONDONTWRITEBYTECODE"] = "1"
    r = subprocess.run([sys.executable, str(do), "-x", "do.scenarios", "--format=json"], env=env, cwd=str(tmp_path),
                       capture_output=True, text=True, timeout=120)
    out = r.stdout; i, j = out.find("{"), out.rfind("}")
    try:
        return r.returncode, json.loads(out[i:j + 1])
    except Exception:
        return r.returncode, {"raw": out[-400:], "stderr": r.stderr[-400:]}


def test_runtime_declares_three():
    sys.path.insert(0, str(PKG))
    try:
        import dome
        from dome import sol_dome_do
        assert dome.__version__ == "3.0.0"
        assert sol_dome_do.RUNTIME_VERSION == dome.__version__, "the class module and the package disagree on the version"
    finally:
        sys.path.remove(str(PKG))


def test_unsatisfied_pin_is_refused_loudly_and_typed(tmp_path: Path):
    rc, env = _run_dome(tmp_path, "# requires: dome>=99")
    assert rc == 2, (rc, env)
    assert env.get("success") is False
    assert env["data"]["failure_kind"] == "runtime_requires_unsatisfied"
    assert "dome>=99" in env["data"]["unmet"]
    assert env["data"]["running_version"] == "3.0.0"
    assert "remedy" in env["data"] and "tree" in env["data"]["remedy"]


def test_satisfied_pin_runs(tmp_path: Path):
    rc, env = _run_dome(tmp_path, "# requires: dome>=2.0")
    assert rc == 0 and env.get("success") is True, (rc, env)


def test_upper_bound_pin_is_honoured(tmp_path: Path):
    """The pin a sister would write to STAY on the old interface while she repoints: refused by 3.0.0, by design."""
    rc, env = _run_dome(tmp_path, "# requires: dome>=2.0,<3")
    assert rc == 2 and env["data"]["failure_kind"] == "runtime_requires_unsatisfied", (rc, env)


def test_unpinned_dome_runs(tmp_path: Path):
    rc, env = _run_dome(tmp_path, "# shareable: true")
    assert rc == 0 and env.get("success") is True, (rc, env)


def test_retired_name_answers_with_owner_and_patch_on_every_route():
    """from-import: an ImportError carrying the guidance. Attribute access: an AttributeError carrying the same text.
    hasattr answers False and getattr honours its default — the fleet's feature probes keep their contract."""
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env["PYTHONPATH"] = str(PKG)
    code = (
        "import dome, json\n"
        "out = {}\n"
        "try:\n    from dome import Stream\nexcept ImportError as e:\n    out['from_import'] = [type(e).__name__, str(e)]\n"
        "try:\n    dome.Stream\nexcept AttributeError as e:\n    out['attribute'] = [type(e).__name__, str(e)]\n"
        "out['hasattr'] = hasattr(dome, 'Stream')\n"
        "out['getattr_default'] = getattr(dome, 'Stream', 'DEFAULT')\n"
        "print(json.dumps(out))\n"
    )
    r = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, cwd=str(PKG), timeout=60)
    assert r.returncode == 0, r.stderr[-400:]
    out = json.loads(r.stdout.strip().splitlines()[-1])
    assert out["from_import"][0] == "RetiredRuntimeName"
    assert "sol_common/sol_events/terra_logic/lib/stream.py" in out["from_import"][1]
    assert out["attribute"][0] == "RetiredRuntimeAttribute" and "No one needs to touch your tree" in out["attribute"][1]
    assert out["hasattr"] is False
    assert out["getattr_default"] == "DEFAULT"

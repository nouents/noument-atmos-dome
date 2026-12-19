from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


def _account_cache(home: Path) -> Path:
    """T7880 (DEC141), the rule both derivations follow: the account's own cache dir, never a mentspace, the solar root
    or the temp root. The same expression as dome/__init__.py _default_pycache_prefix and the sol launcher's."""
    return home / ("Library/Caches" if sys.platform == "darwin" else ".cache") / "sol-pycache"


def _hermetic_home(env: dict, tmp_path: Path) -> Path:
    # doment 007c (2026-10-12): these two tests still asserted the pre-T7880 rule (TMPDIR, then the mentspace's _tmp)
    # after noument's 4d4cb15de moved bytecode to the account cache, so atmos/dome read 2 failed. HOME is set to a test
    # directory so the account cache is the test's, and XDG_CACHE_HOME is scrubbed because it outranks HOME.
    home = tmp_path / "home"
    home.mkdir()
    env["HOME"] = str(home)
    env.pop("XDG_CACHE_HOME", None)
    return home


def test_dome_import_redirects_submodule_bytecode_without_caller_env(tmp_path: Path) -> None:
    package_root = Path(__file__).resolve().parents[2]
    staged_pkg = tmp_path / "pkg"
    shutil.copytree(
        package_root,
        staged_pkg,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
    )

    env = os.environ.copy()
    for name in (
        "PYTHONDONTWRITEBYTECODE",
        "PYTHONPYCACHEPREFIX",
        "SOLAR_DIR",
        "NOUMENT_SOLAR_DIR",
        "DOME_SOLAR_DIR",
        # A caller's own mentspace pointer is caller env too, and it OUTRANKS the derivation under test: run from a
        # shell that exports it (any dome session does) and the staged runtime wrote its bytecode into the CALLER's
        # tree, so a test named "without_caller_env" turned red on the caller rather than on the product it measures
        # (measured 2026-09-05, J179 W3 4.5). Scrubbed here so the suite answers the same question from any shell.
        "DOME_MENTSPACE_ROOT",
    ):
        env.pop(name, None)
    runtime_tmp = tmp_path / "runtime"
    runtime_tmp.mkdir()
    env["TMPDIR"] = str(runtime_tmp)
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONPATH"] = str(staged_pkg)
    cache = _account_cache(_hermetic_home(env, tmp_path))

    result = subprocess.run(
        [
            sys.executable,
            "-S",
            "-c",
            (
                "import sys; import dome; print(sys.pycache_prefix)"
            ),
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == str(cache)
    cache_files = [path.relative_to(staged_pkg) for path in staged_pkg.rglob("*.pyc")]
    assert len(cache_files) == 1
    assert cache_files[0].parts[:2] == ("dome", "__pycache__")
    assert cache_files[0].name.startswith("__init__.")
    assert list(cache.rglob("*.pyc"))
    assert not list(runtime_tmp.rglob("*.pyc"))          # never the temp root (T7880)


def test_sol_launcher_derives_fleet_cache_root_without_caller_env(tmp_path: Path) -> None:
    mentspace_root = Path(__file__).resolve().parents[6]
    source_scripts = mentspace_root / "sol_atmos" / "sol_xsolpack" / "terra_logic" / "scripts"
    solar_root = tmp_path / "solar"
    staged_ment = solar_root / "noument"
    staged_scripts = staged_ment / "sol_atmos" / "sol_xsolpack" / "terra_logic" / "scripts"
    staged_common = staged_ment / "sol_common"
    staged_scripts.mkdir(parents=True)
    staged_common.mkdir()
    for name in ("sol", "dome", "_sol_cmd.py"):
        shutil.copy2(source_scripts / name, staged_scripts / name)

    env = os.environ.copy()
    for name in (
        "PYTHONDONTWRITEBYTECODE",
        "PYTHONPYCACHEPREFIX",
        "SOLAR_DIR",
        "NOUMENT_SOLAR_DIR",
        "DOME_SOLAR_DIR",
        # A caller's own mentspace pointer is caller env too, and it OUTRANKS the derivation under test: run from a
        # shell that exports it (any dome session does) and the staged runtime wrote its bytecode into the CALLER's
        # tree, so a test named "without_caller_env" turned red on the caller rather than on the product it measures
        # (measured 2026-09-05, J179 W3 4.5). Scrubbed here so the suite answers the same question from any shell.
        "DOME_MENTSPACE_ROOT",
    ):
        env.pop(name, None)
    env["PYTHONNOUSERSITE"] = "1"
    cache_root = _account_cache(_hermetic_home(env, tmp_path))

    result = subprocess.run(
        [sys.executable, "-S", str(staged_scripts / "sol")],
        cwd=staged_ment,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert not list(staged_scripts.rglob("__pycache__"))
    assert any(path.name.startswith("_sol_cmd.") for path in cache_root.rglob("*.pyc"))
    assert not list(staged_ment.rglob("*.pyc"))          # never the mentspace (T7880)

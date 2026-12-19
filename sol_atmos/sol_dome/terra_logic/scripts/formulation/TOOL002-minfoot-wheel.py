#!/usr/bin/env python3
"""minfoot/wheel.py — build a PEP 427 wheel from a derived tier with the stdlib only (no setuptools, no network),
then import `dome` from that single file in a neutral cwd. Proves: the runtime travels as ONE artifact.

    python3 sol_atmos/_tmp/minfoot/wheel.py --tier b
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import subprocess
import tempfile
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
# T5665 (DEC191): moved from J179's tools/ into the dome. The mentspace is found upward, as TOOL002-build does; the
# --tier mode builds under <mentspace>/_tmp/minfoot (its designed home), never beside this script in terra_logic.
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "sol_mind").is_dir() and (p / "sol_atmos").exists())
WORK = ROOT / "_tmp" / "minfoot"
NAME, VERSION = "dome", "0.0.0+minfoot"


def record_line(arcname: str, data: bytes) -> str:
    digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
    return f"{arcname},sha256={digest},{len(data)}"


def build(tier: str) -> Path:
    src = WORK / tier / "dome"
    out_dir = WORK / "wheel"
    out_dir.mkdir(parents=True, exist_ok=True)
    whl = out_dir / f"{NAME}-{VERSION.replace('+', '_')}-py3-none-any.whl"
    dist = f"{NAME}-{VERSION}.dist-info"
    records = []
    with zipfile.ZipFile(whl, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(src.rglob("*.py")):
            if "__pycache__" in p.parts:
                continue
            arc = "dome/" + str(p.relative_to(src))
            data = p.read_bytes()
            z.writestr(arc, data)
            records.append(record_line(arc, data))
        meta = f"Metadata-Version: 2.1\nName: {NAME}\nVersion: {VERSION}\nRequires-Python: >=3.9\nRequires-Dist: pyyaml\n".encode()
        wheel = b"Wheel-Version: 1.0\nGenerator: minfoot/wheel.py\nRoot-Is-Purelib: true\nTag: py3-none-any\n"
        for arc, data in ((f"{dist}/METADATA", meta), (f"{dist}/WHEEL", wheel), (f"{dist}/top_level.txt", b"dome\n")):
            z.writestr(arc, data)
            records.append(record_line(arc, data))
        records.append(f"{dist}/RECORD,,")
        z.writestr(f"{dist}/RECORD", "\n".join(records) + "\n")
    return whl



# ---- J179 W6 7.2: THE LIVE WHEEL CARRIES NO CANON ----------------------------------------------------------------
# The tier build above proves a DERIVED package can be a wheel. This mode asks the question the seal depends on: the
# wheel the dome itself mints from the LIVE package — does it carry canon, and does it import alone? Canon is a
# DECLARED INPUT (W3 4.4, DOME_CANON_ROOT). A wheel that shipped a copy of the matrix would put a second authority
# in every locus that installs it, and the locus would have no way to know which one it was reading.
def verify_live() -> int:
    import importlib.util as _ilu
    root = ROOT
    do_py = root / "sol_atmos/sol_dome/terra_logic/do.py"
    spec = _ilu.spec_from_file_location("_domepack_for_wheel", str(do_py))
    dome_do = _ilu.module_from_spec(spec); sys.modules["_domepack_for_wheel"] = dome_do; spec.loader.exec_module(dome_do)

    import tempfile
    with tempfile.TemporaryDirectory() as td:
        built = dome_do._build_wheel(root / "sol_atmos/sol_dome/terra_logic/pkg/dome", Path(td))
        canon = built["canon_members"]
        env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
        env["PYTHONPATH"] = built["wheel_path"]
        code = ("import dome, json, importlib.util; s=importlib.util.find_spec('dome'); "
                "print(json.dumps({'origin': s.origin, 'version': dome.__version__}))")
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, cwd="/", timeout=120)
        try:
            got = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            got = {"error": (r.stderr or r.stdout)[-200:]}
        imports = str(got.get("origin", "")).endswith(".whl/dome/__init__.py") or ".whl" in str(got.get("origin", ""))
    ok = not canon and imports
    print(json.dumps({"success": ok,
                      "message": (f"live wheel: {built['member_count']} members, version {built['version']}; "
                                  f"canon members {len(canon)}; imports from the wheel alone: {imports}"),
                      "data": {"canon_members": canon, "wheel_content_sha256": built["wheel_content_sha256"],
                               "import_probe": got}}))
    return 0 if ok else 1


def main() -> int:
    if "--verify-live" in sys.argv:
        return verify_live()
    tier = sys.argv[sys.argv.index("--tier") + 1] if "--tier" in sys.argv else "b"
    whl = build(tier)
    size = whl.stat().st_size
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env["PYTHONPATH"] = str(whl)
    probe = ("import dome, importlib.util, json, sys; spec=importlib.util.find_spec('dome'); "
             "print(json.dumps({'origin': spec.origin, 'names': [n for n in ('Dome','DomainDome','Argumenter','Results','Colorian','Kernel') if hasattr(dome,n)], "
             "'submodules': [m for m in ('paths','entrypoints','shape_contracts','call','coupling') if importlib.util.find_spec('dome.'+m)]}))")
    r = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, env=env, cwd=tempfile.mkdtemp(prefix="sol-child-"), timeout=60)
    res = {"tier": tier, "wheel": str(whl), "bytes": size, "members": len(zipfile.ZipFile(whl).namelist()),
           "import_from_wheel": json.loads(r.stdout.strip().split("\n")[-1]) if r.returncode == 0 and r.stdout.strip() else {"error": r.stderr[-400:]}}
    (WORK / "wheel" / "wheel-report.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
    return 0 if r.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

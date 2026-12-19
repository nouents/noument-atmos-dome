"""sol_domepack_do.py - doment domepack control dome (SELF-CONTAINED, full cycle).

One domain dome per pack. ALL of domepack's logic lives HERE — no shared-library import
(self-contained by design: everything domepack does lives at sol_atmos/sol_domepack;
route: sol <ment>/atmos/domepack/<scenario>). domepack is the DOME-PKG framework-runtime
pack, topology per-ment-by-value.

Cycle:
  pkg.status   maintenance — contract + composed instances
  pkg.compose  maintenance — snapshot the pkg/dome product -> candidate / canon-issued canonical (N159)
  pkg.verify   maintenance — gate 6.5 (P033): framework imports BY VALUE under the ment root
  pkg.apply    application — per-member vendor of the framework bundle (dry-run default;
               --apply does D083 archive -> unpack -> clean-isolation post-verify
               (python -S) -> rollback; runs when a new member joins, D007)
"""
# dome:meta
# owner: noument
# domain: dome
# requires: dome>=2.0
# skill:
#   description: Composes, verifies, and seals the DOME-PKG framework product (pkg/dome, the framework under its import name; one entangled copy per operator ruling 2026-07-10). Use when building, verifying, or installing the dome framework into a mentspace. Route: sol noument/atmos/domepack/<scenario>.
# dome:endmeta

from __future__ import annotations

DOME_REL_PATH = "sol_atmos/sol_dome"
DOME_DO_REL_PATH = "sol_atmos/sol_dome/terra_logic/do.py"
DOME_META_REL_PATH = "sol_atmos/sol_dome/terra_logic/meta.json"
SCHEMAS_REL_PATH = "sol_atmos/sol_dome/schemas"
RECORDS_REL_PATH = "sol_atmos/sol_dome/terra_data/records"
RECORDS_REL_PATHS = [RECORDS_REL_PATH]
DOMES_REL_PATH = "sol_atmos/sol_dome/domes"
SCRIPTS_REL_PATH = "sol_atmos/sol_dome/scripts"
TESTS_REL_PATH = "sol_atmos/sol_dome/tests"
COMPONENT_COLLECTIONS = {
    "schemas": SCHEMAS_REL_PATH,
    "records": RECORDS_REL_PATH,
    "domes": DOMES_REL_PATH,
    "scripts": SCRIPTS_REL_PATH,
    "tests": TESTS_REL_PATH,
}

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

__dome_owner__ = "noument"
__dome_domain__ = "dome"
__dome_version__ = "1.0.0"   # self-contained, no shared-lib import

# Canon-store root: symlink-resolved canonical home. The canonical package
# store remains here even when a symlinked custodian invokes pkg.compose.
_CANON_BASE = Path(os.path.abspath(__file__)).parents[3]

# Source/candidate root: the framework CUSTODIAN's mentspace. A symlinked custodian
# compose must snapshot the custodian's framework source, not the symlink target's tree.
# Fallback chain: CLAUDE_PROJECT_DIR (explicit) -> cwd when it IS a mentspace with a
# framework source (direct python invocations from a ment root) -> the declared
# custodian's mentspace by name (<solar_root>/doment — the sol runner pins cwd to the
# dome dir and passes no project env, so name resolution is the reliable leg) ->
# _CANON_BASE last (correct only when the canon host is also the framework author).
_CUSTODIAN = "noument"  # == dome:meta owner (DEC090 transfer 2026-09-01; header truth fixed in W5)
_SRC_BASE = (Path(os.environ["CLAUDE_PROJECT_DIR"]).resolve()
             if os.environ.get("CLAUDE_PROJECT_DIR")
             else (Path.cwd().resolve()
                   if (Path.cwd() / "sol_domain" / "dome_pkg").is_dir()
                   else ((_CANON_BASE.parent / _CUSTODIAN).resolve()
                         if (_CANON_BASE.parent / _CUSTODIAN / "sol_domain" / "dome_pkg").is_dir()
                         else _CANON_BASE)))

_BASE = _CANON_BASE                                     # compatibility alias for canon-rooted imports/defaults
# N159 design-of-record (899335a48): the compose SOURCE is the fixed-name product
# surface pkg/dome — the framework under its IMPORT NAME. The old sol_domain/dome_pkg
# source is archived; _dome_bootstrap is DEAD (no finder shim when the directory IS
# the name). records/ seal the product; a meta stamp binds pkg/ to its sealed id.
# T2695: the dome is Solar (87dbf6582) -- the product lives in the LOGIC facet and the
# package store in the DATA facet. The pre-migration coordinates below were left
# behind by the migration and pkg.status read source_present=False while pkg.apply
# happily vendored the last stale candidate (measured 2026-08-29).
_DOME_ROOT = Path(os.path.abspath(__file__)).parents[1]          # terra_logic/do.py -> dome root
_SD = _DOME_ROOT / "terra_logic" / "pkg"                # arcname base -> payload extracts as dome/
_SRC = _SD / "dome"                                     # the product: one entangled copy
_SRC_ROOTS = [_SRC]                                     # the whole bundle IS the product
_PKG_HOME = _DOME_ROOT / "terra_data" / "records" / "package"   # per-pack
# canonical instance store. records/package, NOT records: "package" is the RECORD KIND these
# instances declare in their own manifests, and records/ holds kinds rather than instances.
# sol_xsolpack was relayed the same way on 2026-08-27 and this pointer was NOT moved with it,
# so the track-prefix filter scanned a directory whose only entry was named "package", matched
# nothing, and pkg.verify reported "no composed instance" for a store holding ten.
_CANDIDATE_HOME = _SRC_BASE / "_tmp" / "domepack_candidates"   # per-pack TRANSIENT candidate store -> _tmp (gitignored, D083 §4 exempt); canonical durable -> sol_domepack
_TRACK = "DOME-PKG"
import re as _re
_CANON_ID_RE = _re.compile(rf"^{_TRACK}\d{{3,4}}$")

def _failed_from_report(stdout: str) -> List[str]:
    """T8895: the node ids pytest's short summary (-rfE) names as FAILED or ERROR, in its order. A red dome.test must
    name what failed; a count alone cannot be acted on. pytest-subtests writes 'SUBFAILED(<params>) <nodeid>' (adament
    a994, 2026-10-26): matched too; SUBPASSED is not."""
    out: List[str] = []
    for line in (stdout or "").splitlines():
        m = _re.match(r"^(?:SUB)?(?:FAILED|ERROR)(?:\([^)]*\))? (\S+)", line.strip())
        if m:
            out.append(m.group(1))
    return out


_EXCLUDE_DIRS = {"__pycache__", ".pytest_cache", "_logs", "_tmp"}  # extended exclusions (N159 request e: contamination measured in DOME-PKG004)
# T5609: dome.test must not recurse into transient or retired trees. A leftover sandbox under
# sol_work/sol_projects/terra_data/records/J162-.../_tmp/.../conftest.py made EVERY work/projects run
# "collected ZERO" (ImportPathMismatch), so no project test could run through this surface. The set
# is the packaging exclusions plus runtime/retired homes, with pytest's own defaults kept.
_PYTEST_DEFAULT_NORECURSE = ("*.egg", ".*", "_darcs", "build", "CVS", "dist", "node_modules", "venv", "{arch}")
_TEST_NORECURSE = tuple(_PYTEST_DEFAULT_NORECURSE) + tuple(sorted(_EXCLUDE_DIRS | {"_state", "_runtime", "_archive"}))


def _collected_count(stdout) -> int:
    """How many tests `pytest --collect-only` collected, read from its output (T9237, channent 709c).

    The summary line "(N) tests collected" when it is there. A mentspace pytest.ini with `addopts = -q` makes the
    collect run at -qq, where pytest prints one "path/test_x.py: N" line per file and NO summary -- that read as 0,
    and dome.test refused live suites as "collected ZERO". Then the per-file lines are summed. The ini's addopts are
    not overridden: they may legitimately shape what is collected."""
    text = stdout or ""
    m = _re.search(r"(\d+) tests? collected", text)
    if m:
        return int(m.group(1))
    return sum(int(n) for n in _re.findall(r"^\S+\.py: (\d+)$", text, _re.M))
_EXCLUDE_SUFFIXES = {".pyc", ".pyo"}
_EXCLUDE_NAMES = {".DS_Store"}
_PROBE_SKIP_DIRS = {
    "_archive",
    "_j050_evidence",
    "_runtime",
    "_state",
    "_tmp",
    "__pycache__",
    "dome_pkg",
    "node_modules",
    "venv",
    ".venv",
    "worktrees",
}

sys.path.insert(0, str(_BASE))

if str(_SD) not in sys.path:
    sys.path.insert(0, str(_SD))
from dome import Dome


CONTRACT = {
    "id": "domepack", "title": "Dome framework / runtime package",
    "source_home": "sol_atmos/sol_dome/terra_logic/pkg/dome (the fixed-name product, N159 design-of-record; organ sol_dome_es dissolved 2026-07-10)",
    "package_track": _TRACK,
    "topology": "entangled-source-live (D192; DEC091, operator-ratified 2026-09-01; per-ment-by-value retired)",
    "canonical_instance_home": "sol_atmos/sol_dome/terra_data/records/package/", "artifact_store": None,
    "install_target": "none -- every member resolves the framework from the ONE entangled source "
                      "<ment>/sol_atmos/sol_dome/terra_logic/pkg/dome through her own entanglement "
                      "symlink (D192; DEC091 source-live; the per-ment _runtime materialization is retired)",
    "legacy_install_target": "retired geography, detection-only: _runtime/domepack, _runtime/dome_pack, sol_domain/dome_pkg, _dome_bootstrap",
    "verify": "gate 6.5 (P033/D192 (DEC091)): `import dome` and `import dome.sol_dome_do` resolve to the ONE "
              "entangled source through the member's address space, from root AND a subdir; one dome "
              "scenario runs from both; NO _runtime instance exists (resurrection is a violation).",
    "owner": "noument (custody + source authority + contract; transferred from doment, operator ruling 2026-09-01, DEC090)",
    "contents": "the framework product under its import name: dome/ (base Dome/Kernel, cognition/, rhythm/, re-homed organ modules, "
                "call.py, coupling.py) — no bootstrap shim: the directory IS the import name",
    "deploy_trigger": "none (D192; DEC091) -- a new member receives the framework by creating her sol_atmos "
                      "entanglement symlink at D007 acceptance; there is no deploy step. pkg.apply refuses.",
    "status": "established",
}


# ── shared compose mechanics (self-contained copy) ────────────────────────────
def _is_excluded(path: Path) -> bool:
    return (any(p in _EXCLUDE_DIRS for p in path.parts)
            or path.suffix in _EXCLUDE_SUFFIXES or path.name in _EXCLUDE_NAMES)


def _walk_inventory(roots: List[Path], base: Path) -> List[Dict[str, Any]]:
    """Inventory every file relative to ``base`` so the payload extracts as ``dome/``."""
    inv: List[Dict[str, Any]] = []
    for root in roots:
        if not root.is_dir():
            continue
        for p in sorted(root.rglob("*")):
            rel = p.relative_to(base)
            # Exclusion is tested on the path RELATIVE to base. Testing absolute
            # parts made the verdict depend on where the tree happens to live: a
            # mentspace under any ancestor named _tmp/_logs/__pycache__ inventoried
            # to ZERO files, and a zero inventory still produces a well-formed hash
            # that simply never matches. Harmless while the source path was fixed;
            # wrong the moment the target became an argument (pkg.carry).
            if not p.is_file() or _is_excluded(rel):
                continue
            data = p.read_bytes()
            inv.append({"path": str(rel), "size": len(data),
                        "sha256": hashlib.sha256(data).hexdigest(),
                        "mode": oct(p.stat().st_mode & 0o777)[2:]})
    inv.sort(key=lambda e: e["path"])
    return inv




# ---- J179 W6 7.1: THE SEAL IS A WHEEL ---------------------------------------------------------------------------
_WHEEL_EPOCH = (1980, 1, 1, 0, 0, 0)   # the zip epoch: a fixed stamp, so two builds of one tree agree


def _runtime_version(src: Path) -> str:
    """__version__ from the class file, read as text — importing the package to ask would bind this process to it."""
    # TAKE THE QUOTED STRING, not everything after the equals sign: the declaration carries a trailing comment
    # ('__version__ = "3.0.0"  # J179 W1b: ...'), and splitting on = put that comment in the WHEEL FILENAME
    # (measured 2026-09-06, first mint). A version is what is between the quotes.
    init = src / "__init__.py"
    # _re is this file's own name for the module (line 99). My guard against a duplicate import tested the
    # substring "import re", which `import re as _re` satisfies — so nothing was added and the bare name was
    # undefined at runtime. Third substring bug of the day, all mine; use the convention the file already has.
    m = _re.search(r'^__version__\s*=\s*["\']([^"\']+)["\']', init.read_text(encoding="utf-8", errors="replace"), _re.M)
    return m.group(1) if m else "0.0.0"


def _wheel_members(src: Path):
    """(arcname, bytes) for every module of the runtime, sorted. Tests and bytecode do not travel."""
    for p in sorted(src.rglob("*.py")):
        rel = p.relative_to(src)
        if "__pycache__" in rel.parts or rel.parts[0] == "tests":
            continue
        yield "dome/" + str(rel), p.read_bytes()


def _build_wheel(src: Path, out_dir: Path) -> dict:
    """A PEP 427 wheel of the runtime, stdlib only, deterministic. Returns paths and both hashes."""
    import base64
    import zipfile
    version = _runtime_version(src)
    dist = f"dome-{version}.dist-info"
    members = list(_wheel_members(src))
    meta = (f"Metadata-Version: 2.1\nName: dome\nVersion: {version}\n"
            f"Requires-Python: >=3.9\nRequires-Dist: pyyaml\n").encode()
    wheel_meta = b"Wheel-Version: 1.0\nGenerator: domepack/pkg.compose\nRoot-Is-Purelib: true\nTag: py3-none-any\n"
    members += [(f"{dist}/METADATA", meta), (f"{dist}/WHEEL", wheel_meta), (f"{dist}/top_level.txt", b"dome\n")]

    records = []
    for arc, data in members:
        digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
        records.append(f"{arc},sha256={digest},{len(data)}")
    records.append(f"{dist}/RECORD,,")
    members.append((f"{dist}/RECORD", ("\n".join(records) + "\n").encode()))

    # the content digest: what verify compares, independent of the container's layout
    content = hashlib.sha256()
    for arc, data in sorted(members):
        content.update(arc.encode())
        content.update(b"\0")
        content.update(hashlib.sha256(data).digest())

    out_dir.mkdir(parents=True, exist_ok=True)
    whl = out_dir / f"dome-{version}-py3-none-any.whl"
    with zipfile.ZipFile(whl, "w", zipfile.ZIP_DEFLATED) as z:
        for arc, data in sorted(members):
            info = zipfile.ZipInfo(arc, date_time=_WHEEL_EPOCH)
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
    return {"wheel_path": str(whl), "wheel_name": whl.name, "version": version,
            "wheel_sha256": hashlib.sha256(whl.read_bytes()).hexdigest(),
            "wheel_content_sha256": content.hexdigest(),
            "member_count": len(members),
            # W6 7.2: canon does not travel in the wheel. Canon is a DECLARED INPUT (W3 4.4, DOME_CANON_ROOT); a
            # wheel that carried a copy would be a second authority shipped to every locus.
            "canon_members": sorted(a for a, _ in members if "canon" in a.lower())}


def _runtime_line_counts(src: Path) -> dict:
    """A6's measurement: the class file and the whole runtime, non-test modules only, as wc -l would count them."""
    modules = [p for p in sorted(src.rglob("*.py"))
               if "tests" not in p.relative_to(src).parts and "__pycache__" not in p.parts]
    per = {str(p.relative_to(src)): len(p.read_text(encoding="utf-8", errors="replace").splitlines())
           for p in modules}
    return {"class": per.get("__init__.py", 0), "runtime": sum(per.values()),
            "modules": len(per), "per_module": per}


def _compose(pkg_id: Optional[str] = None, expect_content_hash: Optional[str] = None) -> Dict[str, Any]:
    """Candidate (default) or canon-issued canonical compose of the ``dome/`` product."""
    if not _SRC.is_dir():
        raise FileNotFoundError(f"source_home not found: {_SRC}")
    # _dome_bootstrap guard removed (N159: the finder shim is dead — pkg/dome IS the import name)
    if not _PKG_HOME.is_dir():
        raise FileNotFoundError(f"package store not found: {_PKG_HOME}")
    inv = _walk_inventory(_SRC_ROOTS, _SD)
    total = sum(e["size"] for e in inv)
    listing = "\n".join(f"{e['path']}:{e['sha256']}" for e in inv) + "\n"
    content_hash = hashlib.sha256(listing.encode()).hexdigest()
    slug = "dome-pack-snapshot"
    now = datetime.now(timezone.utc)
    date_slug, now_iso = now.strftime("%Y%m%d"), now.strftime("%Y-%m-%dT%H:%M:%SZ")
    is_canon = pkg_id is not None
    if is_canon:
        if not _CANON_ID_RE.match(pkg_id):
            raise ValueError(f"canonical pkg_id must match {_TRACK}### (got {pkg_id!r}); canon-issued, never inferred")
        if expect_content_hash and expect_content_hash != content_hash:
            raise ValueError(f"content-hash mismatch: expected {expect_content_hash}, composed {content_hash}")
        existing = [p.name for p in _PKG_HOME.iterdir() if p.is_dir() and p.name.startswith(f"{pkg_id}-")]
        if existing:
            raise FileExistsError(f"canonical id {pkg_id} already has a local instance {existing}")
        out_id, pkg_dir, status = pkg_id, _PKG_HOME / f"{pkg_id}-{slug}-{date_slug}", "canonical"
        canon_home = "sol_atmos/sol_dome/terra_data/records/package/"
    else:
        out_id = f"{_TRACK}-candidate-{content_hash[:12]}"
        pkg_dir, status, canon_home = _CANDIDATE_HOME / f"{out_id}-{date_slug}", "candidate", None
    pkg_dir.mkdir(parents=True, exist_ok=True)
    payload = pkg_dir / "payload.tar.gz"
    with tarfile.open(payload, "w:gz") as tar:
        for e in inv:
            tar.add(_SD / e["path"], arcname=e["path"])
    abytes = payload.read_bytes()
    manifest = {"id": out_id, "type": "package", "pack": "domepack", "track": _TRACK,
                "topology": CONTRACT["topology"], "slug": slug, "status": status, "canonical": is_canon,
                "canon_issued_id": pkg_id, "authored_at": now_iso,
                "authored_by": CONTRACT["owner"].split()[0],
                "source_authority": CONTRACT["owner"], "content_hash": content_hash,
                "canonical_instance_home": canon_home, "artifact_store": None,
                "install_target": CONTRACT["install_target"],
                "manifest_summary": {"total_files": len(inv), "total_bytes": total, "hash_algo": "sha256"},
                "manifest_files": inv}
    # J179 W6 7.1: mint the wheel beside the payload and record BOTH hashes — the file's bytes for a downloader,
    # the content digest for verify's rebuild-and-compare.
    _wheel = _build_wheel(_SD / "dome" if (_SD / "dome").is_dir() else _SRC, pkg_dir)
    manifest["wheel_file"] = _wheel["wheel_name"]
    manifest["wheel_sha256"] = _wheel["wheel_sha256"]
    manifest["wheel_content_sha256"] = _wheel["wheel_content_sha256"]
    manifest["wheel_version"] = _wheel["version"]
    # A6 needs a recorded baseline or its growth rule can never fire
    manifest["line_counts"] = {k: v for k, v in _runtime_line_counts(_SRC).items() if k != "per_module"}
    manifest["wheel_member_count"] = _wheel["member_count"]
    try:
        import yaml
        (pkg_dir / "manifest.yaml").write_text(yaml.safe_dump(manifest, sort_keys=False), encoding="utf-8")
        mpath = pkg_dir / "manifest.yaml"
    except ImportError:
        import json
        (pkg_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        mpath = pkg_dir / "manifest.json"
    return {"pack": "domepack", "package_id": out_id, "track": _TRACK, "status": status,
            "canonical": is_canon, "manifest_path": str(mpath), "payload_path": str(payload),
            "content_hash": content_hash, "artifact_hash": hashlib.sha256(abytes).hexdigest(),
            "file_count": len(inv), "total_bytes": total, "artifact_size_bytes": len(abytes),
            "wheel_file": _wheel["wheel_name"], "wheel_sha256": _wheel["wheel_sha256"],
            "wheel_content_sha256": _wheel["wheel_content_sha256"]}


def _status() -> Dict[str, Any]:
    canon = sorted(p.name for p in _PKG_HOME.iterdir()
                   if p.is_dir() and p.name.startswith(_TRACK) and "candidate" not in p.name) if _PKG_HOME.is_dir() else []
    cand = sorted(p.name for p in _CANDIDATE_HOME.iterdir()
                  if p.is_dir() and p.name.startswith(f"{_TRACK}-candidate-")) if _CANDIDATE_HOME.is_dir() else []
    return {"pack": "domepack", "track": _TRACK, "topology": CONTRACT["topology"],
            "source_home": CONTRACT["source_home"], "source_present": _SRC.is_dir(),
            "install_target": CONTRACT["install_target"], "status": CONTRACT["status"],
            "verify_contract": CONTRACT["verify"], "canonical_instances": canon, "candidate_instances": cand}


# ── gate 6.5 verify (domepack-specific) ──────────────────────────────────────
def _resolves_to_entangled_source(path_str: str, ment_root: Path) -> bool:
    """DEC091: true when the resolved path lands inside the ONE entangled
    domepack source -- reached through the member's own sol_atmos address,
    which for a sister resolves across her entanglement symlink."""
    try:
        if not path_str:
            return False
        Path(path_str).resolve().relative_to((ment_root / "sol_atmos" / "sol_dome").resolve())
        return True
    except (ValueError, OSError):
        return False


def _under(path_str: str, root: Path) -> bool:
    try:
        if not path_str:
            return False
        Path(path_str).resolve().relative_to(root.resolve())
        return True
    except (ValueError, OSError):
        return False


def _manifest_for_instance(instance: Path) -> Dict[str, Any]:
    for name in ("manifest.yaml", "manifest.json"):
        p = instance / name
        if not p.is_file():
            continue
        if name.endswith(".yaml"):
            try:
                import yaml
                return yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            except Exception:
                return {}
        try:
            import json
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _instance_id(instance: Optional[Path], pkg_id: Optional[str] = None) -> str:
    if pkg_id:
        return pkg_id
    if instance:
        manifest_id = str(_manifest_for_instance(instance).get("id") or "").strip()
        if manifest_id:
            return manifest_id
        m = _re.match(rf"^({_TRACK}\d{{3,4}})", instance.name)
        if m:
            return m.group(1)
        return instance.name
    return "<DOME-PKG-id>"


def _runtime_root(ment_root: Path, instance: Optional[Path] = None, pkg_id: Optional[str] = None) -> Path:
    return ment_root / "_runtime" / "domepack" / _instance_id(instance, pkg_id)


def _runtime_instance_sort_key(path: Path) -> tuple:
    match = _re.match(rf"^{_TRACK}(\d+)", path.name)
    if match:
        return (1, int(match.group(1)), path.name)
    return (0, path.stat().st_mtime_ns, path.name)


def _runtime_instances(ment_root: Path) -> List[Path]:
    root = ment_root / "_runtime" / "domepack"
    if not root.is_dir():
        return []
    instances = []
    for path in root.iterdir():
        if not path.is_dir():
            continue
        direct = path / "dome" / "__init__.py"
        legacy = path / "_dome_bootstrap" / "dome" / "__init__.py"
        if direct.is_file() or legacy.is_file():
            instances.append(path)
    return sorted(instances, key=_runtime_instance_sort_key)


def _framework_layouts(ment_root: Path) -> List[Dict[str, Any]]:
    layouts: List[Dict[str, Any]] = []
    # DEC091 (2026-09-01): SOURCE-LIVE. The entangled source is the one truth and
    # sorts first; facet-first/presol-second is an address probe across the
    # migration boundary, not a version fallback. Runtime instances below stay
    # DETECTABLE only so verify can report resurrection as a violation.
    for _root, _name in ((ment_root / "sol_atmos" / "sol_dome" / "terra_logic" / "pkg", "source_facet"),
                         (ment_root / "sol_atmos" / "sol_dome" / "pkg", "source_presol")):
        if (_root / "dome" / "__init__.py").is_file():
            layouts.append({"layout": _name, "root": _root, "pythonpath": _root, "framework": _root / "dome"})
            break
    for inst in _runtime_instances(ment_root):
        direct = inst / "dome"
        if (direct / "__init__.py").is_file():
            layouts.append({
                "layout": "runtime_direct",
                "root": inst,
                "pythonpath": inst,
                "framework": direct,
            })
            continue
        legacy_boot = inst / "_dome_bootstrap"
        legacy_framework = legacy_boot / "dome"
        if (legacy_framework / "__init__.py").is_file():
            layouts.append({
                "layout": "runtime_bootstrap_legacy",
                "root": inst,
                "pythonpath": legacy_boot,
                "framework": legacy_framework,
            })
    legacy = ment_root / "sol_domain"
    legacy_boot = legacy / "bin" / "_dome_bootstrap"
    legacy_pkg = legacy / "dome_pkg"
    if legacy_boot.is_dir() and legacy_pkg.is_dir():
        layouts.append({
            "layout": "legacy_sol_domain",
            "root": legacy,
            "pythonpath": legacy_boot,
            "framework": legacy_boot / "dome",
        })
    sol_bin_boot = ment_root / "sol_bin" / "_dome_bootstrap"
    if sol_bin_boot.is_dir():
        layouts.append({
            "layout": "legacy_sol_bin",
            "root": ment_root / "sol_bin",
            "pythonpath": sol_bin_boot,
            "framework": sol_bin_boot / "dome",
        })
    return layouts


def _select_framework_layout(
    ment_root: Path,
    instance: Optional[Path] = None,
) -> Optional[Dict[str, Any]]:
    layouts = _framework_layouts(ment_root)
    if instance is not None:
        wanted = instance.resolve()
        return next(
            (layout for layout in layouts if Path(layout["root"]).resolve() == wanted),
            None,
        )
    source_layouts = [
        layout for layout in layouts if layout["layout"].startswith("source_")
    ]
    if source_layouts:
        return source_layouts[0]
    # DEC091: no vendored tier. Without a source package there is nothing to
    # select -- the caller reports absence LOUDLY instead of borrowing a copy.
    return None


def _find_probe_dome(ment_root: Path) -> Optional[Path]:
    for base in (ment_root, ment_root / "sol_domain", ment_root / "sol_mind",
                 ment_root / "sol_work", ment_root / "sol_common"):
        if base.is_dir():
            for p in sorted(base.glob("sol_*_do.py")):
                return p
            for pattern in ("sol_*/do.py", "sol_*/*/do.py"):
                for p in sorted(base.glob(pattern)):
                    return p
    # BOUNDED TO CONTROLLER POSITIONS. An unbounded rglob for the retired flat
    # shape accepts anything anywhere, and measured 2026-09-15 it accepted 49
    # files in this mentspace alone -- the first of them
    # sol_work/sol_projects/.../J050-dome-single-folder-migration/evidence/
    # removed-shim-archives/..., a shim that project DELETED when it migrated away
    # from this very shape. A last-resort probe that can return a deliberately
    # removed artifact is the L178 hazard by name: the import resolves, and what it
    # resolved to is not what anyone meant. A flat controller is only a controller
    # at a controller POSITION -- directly under the mentspace root, or directly
    # under a dimension. Measured the same day, exactly one live instance exists
    # fleet-wide (provent/sol_mind/sol_goals_do.py, depth 2), and this bound keeps
    # it working while excluding all 49.
    for p in sorted(ment_root.rglob("sol_*_do.py")):
        if any(part.startswith(".") or part in _PROBE_SKIP_DIRS for part in p.parts):
            continue
        if len(p.relative_to(ment_root).parts) > 2:
            continue
        return p
    return None


def _verify(ment_root: Path, timeout: int = 60) -> Dict[str, Any]:
    """Gate 6.5, DEC091 form — the framework resolves to the ONE ENTANGLED SOURCE
    through the member's own address space, from root AND a subdir; one dome
    scenario runs from both; NO runtime instance is present. RED blocks housing-safe."""
    ment_root = ment_root.resolve()
    checks: List[Dict[str, Any]] = []
    def add(n, ok, d): checks.append({"check": n, "pass": bool(ok), "detail": d})
    sol_path = next((p for p in (ment_root / "sol_domain" / "bin" / "sol", ment_root / "sol_bin" / "sol") if p.exists()), None)
    layout = _select_framework_layout(ment_root)
    if layout is None:
        add("framework_present", False, "no entangled source package (sol_atmos/sol_dome/terra_logic/pkg/dome, presol pkg/dome) -- D192 (DEC091) source-live has no vendored fallback")
        return {"ment_root": str(ment_root), "pack": "domepack", "green": False, "checks": checks}
    pythonpath = layout["pythonpath"]
    add("framework_present", True, {
        "layout": layout["layout"],
        "pythonpath": str(pythonpath),
        "framework": str(layout["framework"]),
        "runtime_root": str(layout["root"]),
    })
    env = os.environ.copy(); env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = os.pathsep.join([str(pythonpath), str(ment_root)])
    subdir = next((ment_root / d for d in ("sol_domain", "sol_mind", "sol_work") if (ment_root / d).is_dir()), ment_root)
    probes = {"import_dome": "import dome; print(dome.__file__); print(dome.__path__[0] if getattr(dome,'__path__',None) else '')",
              "import_dome_sol_dome_do": "import dome, dome.sol_dome_do as m; print(m.__file__); print(dome.__path__[0] if getattr(dome,'__path__',None) else '')"}
    for pname, code in probes.items():
        for cname, cwd in (("root", ment_root), ("subdir", subdir)):
            try:
                r = subprocess.run([sys.executable, "-c", code], cwd=str(cwd), env=env, capture_output=True, text=True, timeout=timeout)
                lines = r.stdout.strip().splitlines()
                p0, p1 = (lines[0] if lines else ""), (lines[1] if len(lines) > 1 else "")
                add(f"{pname}_from_{cname}", r.returncode == 0 and _resolves_to_entangled_source(p0, ment_root) and _resolves_to_entangled_source(p1, ment_root),
                    {"cwd": str(cwd), "rc": r.returncode, "resolved": p0, "framework_path": p1,
                     "stderr": r.stderr.strip()[-300:] if r.returncode else ""})
            except subprocess.TimeoutExpired:
                add(f"{pname}_from_{cname}", False, {"cwd": str(cwd), "error": "timeout"})
    probe = _find_probe_dome(ment_root)
    if probe is None:
        add("scenario_runs", False, "no dome _do.py found")
    else:
        for cname, cwd in (("root", ment_root), ("subdir", subdir)):
            try:
                r = subprocess.run([sys.executable, str(probe), "-x", "do.scenarios", "--format=json"], cwd=str(cwd), env=env, capture_output=True, text=True, timeout=timeout)   # J179 W2: do.doc left the class (typed refusal, rc 2); the catalog builtin is the liveness probe
                add(f"scenario_from_{cname}", r.returncode == 0,
                    {"cwd": str(cwd), "dome": probe.name, "rc": r.returncode, "stderr": r.stderr.strip()[-300:] if r.returncode else ""})
            except subprocess.TimeoutExpired:
                add(f"scenario_from_{cname}", False, {"cwd": str(cwd), "error": "timeout"})
    # J179 W6 7.1: the sealed wheel is REBUILT from the live source and compared. A recorded hash nobody
    # recomputes is a claim; recomputing it is the seal. 7.2 rides along: the wheel must carry no canon.
    try:
        import tempfile as _tf
        import yaml as _y
        _seals = sorted(p for p in _PKG_HOME.iterdir()
                        if p.is_dir() and p.name.startswith(_TRACK) and "candidate" not in p.name)             if _PKG_HOME.is_dir() else []
        _rec = _seals[-1] if _seals else None
        _sealed = (_y.safe_load((_rec / "manifest.yaml").read_text(encoding="utf-8")) or {})             if _rec and (_rec / "manifest.yaml").is_file() else {}
        _sealed_hash = str(_sealed.get("wheel_content_sha256") or "")
        with _tf.TemporaryDirectory() as _td:
            _built = _build_wheel(_SRC, Path(_td))
        add("wheel_reproducible", bool(_sealed_hash) and _sealed_hash == _built["wheel_content_sha256"],
            {"sealed_record": _rec.name if _rec else None,
             "sealed_content_sha256": _sealed_hash or None,
             "rebuilt_content_sha256": _built["wheel_content_sha256"],
             "members": _built["member_count"], "version": _built["version"],
             "rule": "the wheel rebuilt from live source must equal the sealed one by CONTENT digest; the container's "
                     "byte layout is not compared because zlib differences are not runtime differences"})
        add("no_canon_in_wheel", not _built["canon_members"],
            {"canon_members": _built["canon_members"],
             "rule": "J179 W6 7.2: canon is a DECLARED INPUT (DOME_CANON_ROOT), never cargo — a wheel carrying canon "
                     "ships a second authority to every locus"})
    except Exception as _wexc:
        add("wheel_reproducible", False, {"error": f"{type(_wexc).__name__}: {_wexc}"})

    # ---- A6: the seal refuses to exceed the budget, and refuses to grow -----------------------------------------
    try:
        import yaml as _y6
        _counts = _runtime_line_counts(_SRC)
        _seals6 = sorted(p for p in _PKG_HOME.iterdir()
                         if p.is_dir() and p.name.startswith(_TRACK) and "candidate" not in p.name) \
            if _PKG_HOME.is_dir() else []
        _prev = {}
        for _s in reversed(_seals6):
            _mf = _s / "manifest.yaml"
            if _mf.is_file():
                _m6 = _y6.safe_load(_mf.read_text(encoding="utf-8")) or {}
                if _m6.get("line_counts"):
                    _prev = {"seal": _s.name, **_m6["line_counts"]}
                    break
        # DEC113 (operator, 2026-09-06): THE RATCHET BINDS AND THE ABSOLUTE CAP IS RETIRED.
        # The cap read "class <= 3,000 and runtime <= 7,000" and was never once met. It was set
        # at W0 from a 7,907 baseline without accounting for ~515 lines of Colorian, a symbol
        # 374 files across 46 mentspaces import and D1/REQ-6 freezes. Measured 2026-09-06 at
        # runtime 7,716 after every provably dead line was removed: of seven combinations of the
        # remaining removals exactly one reached 7,000 — Colorian leaving AND both of ntent's
        # repoints — landing at 6,978, a 22-line margin against measured mean growth of 44.5
        # lines per growing commit. A target reachable one way and unholdable on arrival is not
        # a budget; it is a permanent red that teaches readers to ignore the check (L203).
        # The ratchet below needs no constant, cannot be satisfied by choosing a lucky number,
        # and compares the package only against itself.
        _head_c = (_prev.get("class") - _counts["class"]) if _prev.get("class") is not None else None
        _head_r = (_prev.get("runtime") - _counts["runtime"]) if _prev.get("runtime") is not None else None
        add("line_budget_retired", True,
            {"class": _counts["class"], "runtime": _counts["runtime"],
             "modules": _counts["modules"], "per_module": _counts["per_module"],
             "retired_cap": {"class_budget": 3000, "runtime_budget": 7000},
             "ruled_by": "DEC113",
             "rule": "The absolute cap is retired by POL036 (DEC113); A6 binds to no_growth_since_last_seal. "
                     "Counts are reported for visibility, not gated against a constant."})
        _grew = bool(_prev) and (_counts["class"] > _prev.get("class", 0)
                                 or _counts["runtime"] > _prev.get("runtime", 0))
        # T3584: HEADROOM IS A FIRST-CLASS NUMBER. The margin was invisible until seal time, so a
        # ment learned how close she stood only when the seal refused her. Measured growth across
        # the last 40 commits touching this package: 39 intervals, 11 of them growth, mean 44.5
        # lines, max 162. A reader comparing headroom against those figures can see whether her
        # next commit is likely to trip the ratchet BEFORE she writes it.
        add("no_growth_since_last_seal", not _grew,
            {"previous_seal": _prev.get("seal"), "previous": {k: v for k, v in _prev.items() if k != "seal"},
             "current": {"class": _counts["class"], "runtime": _counts["runtime"]},
             "headroom": {"class": _head_c, "runtime": _head_r},
             "headroom_note": "previous seal minus current; negative means this build has already grown. "
                              "Measured growth on this package: mean 44.5 lines per growing commit, max 162 "
                              "(39 intervals). Headroom under ~45 means an ordinary commit may trip the seal.",
             "rule": "J179 contract A6 as ruled by POL036 (DEC113): a build larger than the previous seal is refused, and "
                     "that refusal is the whole of A6. The first seal carrying counts sets the baseline."})
    except Exception as _exc6:
        add("line_budget", False, {"error": f"{type(_exc6).__name__}: {_exc6}"})

    _insts = _runtime_instances(ment_root)
    add("no_runtime_instances", not _insts,
        {"resurrected": [str(i) for i in _insts],
         "rule": "D192 (DEC091): the vendored tier is retired; any _runtime/domepack instance is a violation"})
    # J179 W4 5.3 (T3208): THE SHARED DEPENDENCY IS READ-ONLY AT RUNTIME. Measured 2026-09-05:
    # pkg/dome/_tmp/traint-blocks.jsonl, written by three guard scripts that logged to their working directory,
    # carrying entries from July and from the day before. Nothing asked, so it stayed. Every ment loads this
    # package; a file written into it at runtime is one ment's state inside everyone's dependency.
    _framework_source_fn = globals().get("_framework_source")  # T1001565: read, never named unbound (F821)
    _pkg = _framework_source_fn(ment_root) if _framework_source_fn else None
    _pkg = _pkg or (ment_root / "sol_atmos" / "sol_dome" / "terra_logic" / "pkg" / "dome")
    _residue = []
    if Path(_pkg).is_dir():
        for _p in Path(_pkg).rglob("*"):
            _parts = _p.relative_to(_pkg).parts
            if _p.is_dir() and _parts and _parts[-1] in ("_tmp", "_state", "_logs"):
                _residue.append(str(_p))
            elif _p.is_file() and any(seg in ("_tmp", "_state", "_logs") for seg in _parts):
                _residue.append(str(_p))
    add("no_runtime_residue", not _residue,
        {"residue": _residue[:10], "count": len(_residue), "package": str(_pkg),
         "rule": "J179 W4 5.3: nothing under pkg/dome is written at runtime; a trace belongs to the ment that made it"})
    green = all(c["pass"] for c in checks)
    return {"ment_root": str(ment_root), "pack": "domepack", "green": green,
            "sol_launcher": str(sol_path) if sol_path else None,
            "framework_probe": str(probe) if probe else None, "checks": checks}


def _select_instance(pkg_id: Optional[str]) -> tuple:
    """Pick the instance to vendor: canonical by --pkg_id (preferred for a real join), else the
    latest candidate (for dry-run / rehearsal)."""
    if pkg_id and _PKG_HOME.is_dir():
        m = [p for p in _PKG_HOME.iterdir() if p.is_dir() and p.name.startswith(f"{pkg_id}-")]
        if m:
            return m[0], "canonical"
        return None, None
    if _CANDIDATE_HOME.is_dir():
        m = sorted(
            (p for p in _CANDIDATE_HOME.iterdir() if p.is_dir() and p.name.startswith(f"{_TRACK}-candidate-")),
            key=lambda p: (p.stat().st_mtime, p.name),
        )
        if m:
            return m[-1], "candidate"
    return None, None


def _verify_framework(
    ment_root: Path,
    timeout: int = 60,
    instance: Optional[Path] = None,
) -> Dict[str, Any]:
    """Post-deploy proof that the vendored framework resolves BY VALUE under the member's root —
    NOT doment source, NOT the pyenv editable install. Runs under `python -S` (site disabled) per
    the N093 clean-isolation discipline (verify the verifier): a green here is real, not contaminated.
    Distinct from gate-6.5 _verify(): this checks the FRAMEWORK bundle alone (no business dome yet —
    the member's own domes are provisioned separately), so it omits the scenario-runs check."""
    target = ment_root.resolve()
    layout = _select_framework_layout(target, instance=instance)
    checks: List[Dict[str, Any]] = []
    def add(n, ok, d): checks.append({"check": n, "pass": bool(ok), "detail": d})
    add("bundle_present", bool(layout and Path(layout["framework"]).is_dir()),
        {"layout": layout.get("layout") if layout else None,
         "runtime_root": str(layout.get("root")) if layout else None,
         "framework": str(layout.get("framework")) if layout else None,
         "pythonpath": str(layout.get("pythonpath")) if layout else None})
    if layout is None:
        return {"green": False, "checks": checks, "isolation": "python -S"}
    pythonpath = layout["pythonpath"]
    env = os.environ.copy(); env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = os.pathsep.join([str(pythonpath), str(target)])
    probes = {"import_dome": "import dome; print(dome.__file__)",
              "import_dome_sol_dome_do": "import dome.sol_dome_do as m; print(m.__file__)"}
    for name, code in probes.items():
        try:
            r = subprocess.run([sys.executable, "-S", "-c", code], cwd=str(target), env=env,
                               capture_output=True, text=True, timeout=timeout)
            resolved = (r.stdout.strip().splitlines() or [""])[0]
            add(f"{name}_by_value_under_member", r.returncode == 0 and _under(resolved, target),
                {"rc": r.returncode, "resolved": resolved, "isolation": "python -S",
                 "stderr": r.stderr.strip()[-300:] if r.returncode else ""})
        except subprocess.TimeoutExpired:
            add(f"{name}_by_value_under_member", False, {"error": "timeout"})
    return {"green": all(c["pass"] for c in checks), "checks": checks, "isolation": "python -S"}


def _canonical_seals() -> List[Path]:
    """Canonical seals, oldest first, ordered by issued number rather than by name."""
    if not _PKG_HOME.is_dir():
        return []
    out = []
    for p in _PKG_HOME.iterdir():
        if not p.is_dir():
            continue
        parts = p.name.split("-")           # DOME-PKG013-dome-pack-... -> parts[1]
        if len(parts) < 2:
            continue
        digits = "".join(c for c in parts[1] if c.isdigit())
        if digits:
            out.append((int(digits), p))
    return [p for _, p in sorted(out)]


def _carry(ment_root: str, apply: bool = False) -> Dict[str, Any]:
    """Materialize the framework into a mentspace that CANNOT reach the entangled source.

    NOT the vendoring DEC091 retired. That put a second copy beside a WORKING
    entanglement symlink -- two truths, one selected by mtime accident, drifting
    in silence. A relocated mentspace has no symlink to be second to: her
    `sol_atmos` link is RELATIVE, so away from noument it dangles and she has no
    framework at all. Nor is it a PIN (amendment 4): she does not choose an old
    version over a live one, she carries the current seal and proves its hash.

    The discriminator is reachability, and it is checked, not asserted.
    """
    target = Path(ment_root).resolve()
    dest_pkg = target / "sol_atmos" / "sol_dome" / "terra_logic" / "pkg"
    dest_dome = dest_pkg / "dome"
    out: Dict[str, Any] = {
        "pack": "domepack", "mode": "apply" if apply else "dry-run",
        "ment_root": str(target), "target": str(dest_dome), "carried": False,
    }

    # THE DISCRIMINATOR. If the entangled source resolves from her own address,
    # a carried copy would be the second truth DEC091 retired.
    if (dest_dome / "__init__.py").is_file():
        out.update({
            "refusal": "entanglement_reachable",
            "state": "the entangled source resolves from this mentspace's own address",
            "permitted": "nothing to carry -- she already reaches the ONE source through her sol_atmos symlink",
            "what_would_satisfy": "carrying is for a mentspace whose entanglement link does not resolve (relocated, cloned or published away from noument)",
        })
        return out

    seals = _canonical_seals()
    if not seals:
        out.update({
            "refusal": "no_canonical_seal",
            "state": "no canonical DOME-PKG exists to carry",
            "permitted": "nothing",
            "what_would_satisfy": f"compose one: pkg.compose --pkg_id={_TRACK}###",
        })
        return out

    latest = seals[-1]
    manifest_path = latest / "manifest.yaml"
    payload = latest / "payload.tar.gz"
    if not (manifest_path.is_file() and payload.is_file()):
        out.update({"refusal": "seal_incomplete", "seal": latest.name})
        return out

    import yaml as _yaml
    manifest = _yaml.safe_load(manifest_path.read_text()) or {}
    sealed_hash = manifest.get("content_hash", "")
    out.update({"seal": latest.name, "seal_id": manifest.get("id"),
                "sealed_content_hash": sealed_hash,
                "topology": manifest.get("topology")})

    if not apply:
        out["would_extract"] = str(dest_pkg)
        return out

    # A relocated mentspace still carries her entanglement symlink, now DANGLING.
    # mkdir through a dangling link fails EEXIST, and the link is meaningless
    # where she now lives -- it names a sibling that is not there. Replace it
    # with a real directory. Only reachable here because the discriminator above
    # already proved the link does NOT resolve.
    atmos = target / "sol_atmos"
    if atmos.is_symlink() and not atmos.exists():
        out["replaced_dangling_link"] = os.readlink(atmos)
        atmos.unlink()
    dest_pkg.mkdir(parents=True, exist_ok=True)
    with tarfile.open(payload, "r:gz") as tar:
        tar.extractall(dest_pkg)

    # PROVE IT, with the composer's own inventory function -- not a second
    # implementation of the hash, which could only ever agree with itself.
    inv = _walk_inventory([dest_dome], dest_pkg)
    listing = "\n".join(f"{e['path']}:{e['sha256']}" for e in inv) + "\n"
    carried_hash = hashlib.sha256(listing.encode()).hexdigest()
    out.update({"carried_content_hash": carried_hash,
                "verified": carried_hash == sealed_hash,
                "file_count": len(inv)})

    # The marker says WHICH seal she runs, so a later liveness check has a
    # subject. A carried copy that cannot name its seal is the silent drift
    # DEC091 retired.
    marker = dest_pkg / ".dome-pkg-carried.json"
    marker.write_text(json.dumps({
        "schema": "domepack.carried.v1",
        "seal": latest.name,
        "seal_id": manifest.get("id"),
        "content_hash": carried_hash,
        "sealed_content_hash": sealed_hash,
        "verified": carried_hash == sealed_hash,
        "carried_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "authority": CONTRACT["owner"],
        "note": "verified replica of a named seal; NOT a pin and NOT a fork -- "
                "carried only because the entangled source is unreachable from here",
    }, indent=2) + "\n", encoding="utf-8")
    out["marker"] = str(marker)
    out["carried"] = carried_hash == sealed_hash
    if not out["carried"]:
        out["refusal"] = "hash_mismatch_after_extract"
    return out


def _deploy(ment_root: Optional[str], pkg_id: Optional[str] = None, apply: bool = False) -> Dict[str, Any]:
    """Per-ment-by-value VENDOR: install the framework package as ``dome/`` into
    <ment_root>/_runtime/domepack/<DOME-PKG-id>/ as the member's generated runtime copy. This is the mechanic that runs when a new
    member joins (D007). DRY-RUN default. The fleet-scale TRIGGER (which members, when) is
    noument's onboarding orchestration with accountable attribution; the mechanic lives here."""
    # DEC091 (operator-ratified 2026-09-01): VENDORING IS RETIRED. Refuse with the
    # three answers a self-describing gate owes (J167): state, permission, satisfaction.
    return {
        "pack": "domepack", "mode": "apply" if apply else "dry-run", "applied": False,
        "refusal": "vendoring_retired_DEC091",
        "state": "the framework is SOURCE-LIVE: one entangled truth at sol_atmos/sol_dome/terra_logic/pkg",
        "permitted": "nothing to vendor -- a new member receives the framework through her sol_atmos entanglement symlink",
        "what_would_satisfy": "for rollback: restore a sealed DOME-PKG from terra_data/records/package/ into the SOURCE (custodian act), never into _runtime",
    }
    instance, kind = _select_instance(pkg_id)
    target = Path(ment_root).resolve() if ment_root else None
    runtime = _runtime_root(target, instance, pkg_id) if target else None
    out: Dict[str, Any] = {
        "pack": "domepack", "topology": CONTRACT["topology"], "mode": "apply" if apply else "dry-run",
        "ment_root": str(target) if target else None, "instance": str(instance) if instance else None, "kind": kind,
        "targets": [str(runtime / "dome")] if runtime else None,
        "legacy_targets_not_written": [str(target / "sol_domain" / "dome_pkg"), str(target / "sol_domain" / "bin" / "_dome_bootstrap")] if target else None,
        "plan": ["preflight", "archive(D083) prior runtime materialization for this package id", "unpack bundle -> <ment>/_runtime/domepack/<DOME-PKG-id>/",
                 "post-verify framework-by-value under clean isolation (python -S)", "rollback on RED"],
        "trigger": "a new member joining (D007); noument orchestrates fan-out, this is the vendor mechanic"}
    if not apply:
        out["note"] = ("DRY-RUN — no writes. Live: --ment_root=<member> --pkg_id=DOME-PKG### --apply. "
                       "Onboarding (D007) invokes this once per new member.")
        return out
    if target is None:
        out["applied"] = False; out["error"] = "live apply needs --ment_root=<member>"; return out
    # Self-vendor is ALLOWED (operator ruling 2026-07-08): the custodian's source tree is
    # authoring-only; her RUNTIME consumes a deployed _runtime/domepack instance like every
    # other ment. The former source==runtime refusal encoded the centralized-on-source
    # assumption that silently made doment's checkout load-bearing for the fleet.
    # Unpack targets _runtime/, never sol_domain/, so there is no clobber risk.
    if instance is None:
        out["applied"] = False; out["error"] = "no instance to vendor; run pkg.compose first"; return out
    payload = instance / "payload.tar.gz"
    if not payload.is_file():
        out["applied"] = False; out["error"] = f"instance payload missing: {payload}"; return out
    now = datetime.now(timezone.utc)
    arch = target / "_archive" / f"{now.strftime('%Y%m%d')}-dome-pack-deploy"
    moved: List[tuple] = []
    extract_tmp = target / "_tmp" / f".dome-pack-deploy-{_instance_id(instance, pkg_id)}-{now.strftime('%H%M%S')}"
    try:
        runtime.parent.mkdir(parents=True, exist_ok=True)
        if runtime.exists():
            dest = arch / "_runtime" / "domepack" / runtime.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(runtime), str(dest))
            moved.append((".", dest))
        out["archived"] = [str(d) for _, d in moved]
        if extract_tmp.exists():
            shutil.rmtree(extract_tmp, ignore_errors=True)
        extract_tmp.mkdir(parents=True, exist_ok=True)
        with tarfile.open(payload) as tar:
            try:
                tar.extractall(extract_tmp, filter="data")
            except TypeError:
                tar.extractall(extract_tmp)
        dome_src = extract_tmp / "dome"
        if not dome_src.is_dir():
            raise FileNotFoundError(f"payload lacks N159 dome/: {payload}")
        runtime.mkdir(parents=True, exist_ok=True)
        shutil.move(str(dome_src), str(runtime / "dome"))
        shutil.rmtree(extract_tmp, ignore_errors=True)
        out["unpacked"] = True
        out["runtime_root"] = str(runtime)
        v = _verify_framework(target, instance=runtime)
        out["verify"] = {"green": v["green"], "isolation": v["isolation"],
                         "passed": sum(1 for c in v["checks"] if c["pass"]), "total": len(v["checks"]),
                         "checks": v["checks"]}
        if not v["green"]:
            raise RuntimeError("post-deploy framework verify RED (clean isolation) — member framework not self-contained")
        out["applied"] = True
        return out
    except Exception as exc:
        rolled = False
        try:
            if runtime and runtime.exists():
                shutil.rmtree(runtime, ignore_errors=True)
            for sub, dest in moved:
                runtime.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(dest), str(runtime))
            rolled = True
        except Exception:
            pass
        shutil.rmtree(extract_tmp, ignore_errors=True)
        out["applied"] = False; out["error"] = f"{type(exc).__name__}: {exc}"; out["rolled_back"] = rolled
        return out


class DomePackDome(Dome):
    dome_owner = "noument"        # T14212: the class line said doment while __dome_owner__ and meta.json said noument
    qualifier = "atmos"          # dimension (route: sol <ment>/atmos/dome; `basis` retired per canon_matrix, T3252); concept name lives in dome:meta domain:

    def __init__(self, **kwargs):
        super().__init__(component_name="dome", **kwargs)

    def _cfg(self, app, k):
        cfg = getattr(app, "config", None)
        return getattr(cfg, k, None) if cfg else None

    def register_args(self, argx: Any) -> None:
        super().register_args(argx)
        for _name, _spec in (
            ("day", {"type": "string", "default": "", "help": "sentence.cost: the ledger day, YYYYMMDD UTC (default today)"}),
            ("belt", {"type": "string", "default": "", "help": "sentence.cost: only belts starting with this"}),
            ("verb", {"type": "string", "default": "", "help": "sentence.cost: only this verb"}),
            ("session_id", {"type": "string", "default": "", "help": "sentence.cost: only sessions starting with this"}),
            ("route", {"type": "string", "default": "", "help": "sentence.cost: only this route (sol, sol_tool, dome, direct)"}),
            ("sentence_kind", {"type": "string", "default": "", "help": "sentence.cost: only statement, act or preview"}),
            ("top", {"type": "integer", "default": 15, "help": "sentence.cost: rows kept in the belt and session tables"}),
        ):
            self.add_arg(_name, _spec)
        self.add_arg("scope", {"type": "string", "default": None,
            "help": "dome.test: which tests to run -- <dim> or <dim>/<concept>. Required; "
                    "there is no default, because a default would collect from the mentspace "
                    "root, which is the unmanaged entry point this surface replaces."})
        self.add_arg("k", {"type": "string", "default": "",
            "help": "dome.test: run only tests whose name matches this expression (pytest -k). "
                    "The collected floor is not applied to a narrowed run."})
        self.add_arg("pkg_id", {"type": "string", "default": None,
            "help": "Canon-issued canonical pkg id (DOME-PKG###). Omit for a candidate compose."})
        self.add_arg("expect_content_hash", {"type": "string", "default": None,
            "help": "Canonical compose fails unless composed content_hash matches (promotion guard)."})
        self.add_arg("ment_root", {"type": "string", "default": None,
            "help": "Mentspace root for pkg.verify (default: CLAUDE_PROJECT_DIR or this repo root)."})
        self.add_arg("board", {"type": "string", "default": None,
            "help": "pkg.verify --board=formulation: run the POL036 invariant board "
                    "(record-driven, bonded, refusal on record drift)."})
        self.add_arg("fast", {"type": "bool", "default": False,
            "help": "board runs: skip the TOOL019 backend (its rows report UNRUN, never green)."})
        self.add_arg("rebond", {"type": "bool", "default": False,
            "help": "board runs: accept a deliberately amended POL036 and bond the new sha (law 7)."})
        self.add_arg("observe", {"type": "bool", "default": False,
            "help": "board runs: measure against the bond and write NO receipt (T6356) -- what a standing "
                    "check calls, so a scheduled run leaves nothing in the tracked receipts directory; "
                    "cannot be combined with --rebond."})

    async def handle_test(self, app):
        """dome.test: the run's fixture root is a TemporaryDirectory whose `with` block is the run (T9944 step 5).

        run:<path> fixtures (N6809) live under it and are gone when the run ends. That was an atexit rmtree of a
        mkdtemp root. The `with` form bounds the lifetime to the run itself. It is also the form the mutation
        audit can prove temporary (T5740), so dome.test's read_only declaration is checkable, not asserted."""
        import tempfile as _tempfile
        segs = [x for x in str(getattr(app.config, "scope", "") or "").strip().strip("/").split("/") if x]
        if len(segs) == 2 and segs[1] == "*":
            return await self._handle_dimension_test(app, segs[0])
        with _tempfile.TemporaryDirectory(prefix="dome-test-") as run_tmp:
            return await self._handle_test_in(app, run_tmp)

    async def _handle_dimension_test(self, app, dim: str):
        """dome.test --scope=<dim>/*: the dimension's umbrella and then each concept dome, one scope at a time.

        T11376 (N9676 W6 step 2): a dimension had no test reading of its own. Each fix to it wanted one as its
        last check, and the reading had to be assembled by hand from fifteen scope runs. Each row here is a full
        dome.test of one scope -- that scope's own declared runtime (DEC169), its own exclusions, its own floor --
        kept whole, and the total adds their pytest counts. A scope that cannot run (no tests, a refused runtime)
        is a red row, never a skipped one: a dimension reading that drops a dome is the silence this verb refuses.
        """
        import copy as _copy
        import os as _os
        import re as _re
        import tempfile as _tempfile
        from pathlib import Path as _P

        ment = _P(_os.environ.get("DOME_MENTSPACE_ROOT") or _P(__file__).resolve().parents[3])
        droot = ment / (dim if dim.startswith("sol_") else f"sol_{dim}")
        if not droot.is_dir():
            return Dome.fail(f"dome.test refused: dimension {dim!r} resolves to no directory",
                             {"scope": f"{dim}/*", "resolved": str(droot)})
        name = droot.name[len("sol_"):]
        scopes = [name] + [f"{name}/{p.name[len('sol_'):]}" for p in sorted(droot.glob("sol_*"))
                           if (p / "terra_logic").is_dir()]
        rows, totals = [], {"passed": 0, "failed": 0, "errors": 0, "skipped": 0}
        for scope in scopes:
            sub_config = _copy.copy(app.config)
            sub_config.scope = scope
            sub_app = _copy.copy(app)
            sub_app.config = sub_config
            with _tempfile.TemporaryDirectory(prefix="dome-test-") as run_tmp:
                try:
                    answer = await self._handle_test_in(sub_app, run_tmp)
                except Exception as exc:     # one scope's crash is its row, not the reading's end
                    answer = {"success": False, "message": f"dome.test {scope} raised {type(exc).__name__}: {exc}",
                              "data": {}}
            data = answer.get("data") or {}
            summary = str(data.get("summary") or "")
            counts = {k: 0 for k in totals}
            for n, word in _re.findall(r"(\d+) (passed|failed|errors?|skipped)", summary):
                counts["errors" if word.startswith("error") else word] += int(n)
            for k in totals:
                totals[k] += counts[k]
            rows.append({"scope": scope, "success": bool(answer.get("success")),
                         "collected": data.get("collected"), "summary": summary or None, **counts,
                         "failed_tests": list(data.get("failed") or [])[:20],
                         "message": str(answer.get("message") or "")[:400]})
        red = [{"id": r["scope"], "reason": r["message"][:200]} for r in rows if not r["success"]]
        message = (f"dome.test {name}/*: {len(rows)} scopes, {len(rows) - len(red)} green, {len(red)} red -- "
                   f"{totals['passed']} passed, {totals['failed']} failed, {totals['errors']} errors, "
                   f"{totals['skipped']} skipped")
        return Dome.verdict(message, red, {"scope": f"{name}/*", "rows": rows, "totals": totals,
                                           "scopes": scopes}, checked=len(rows))

    async def _handle_test_in(self, app, run_tmp):
        """Run a scope's tests with the framework home set by ATMOS, not by a
        file at the mentspace root.

        WHY THIS EXISTS. The mentspace root carries a conftest.py whose own
        closing line is "This inserts a path and nothing else" -- the path
        being <mentspace>/sol_atmos/sol_dome/terra_logic/pkg, which is THIS
        dome. The launcher already sets exactly that as PYTHONPATH. So the
        same meaning lived in two entry points, and the root copy existed
        only because `pytest` bypasses the runner. Atmos owns the framework;
        atmos owns the way in.

        AND IT REFUSES A ZERO. Measured 2026-09-15 with the root conftest and
        pytest.ini both in place: `pytest sol_work` collected NOTHING and
        wrote zero bytes at rc=2, while sol_work/sol_messages collected fine
        on its own -- sol_notes and sol_projects kill the run silently. A
        suite that cannot collect is SILENT, not red, so a pass/fail verdict
        cannot see it. This reports the COLLECTED COUNT and fails on zero,
        which is the one thing neither root file does.
        """
        import json as _json
        import os as _os
        import re as _re
        import secrets as _secrets
        import subprocess as _sp
        import sys as _sys
        from pathlib import Path as _P

        scope = str(getattr(app.config, "scope", "") or "").strip().strip("/")
        if not scope:
            return Dome.fail(
                "dome.test refused: --scope is required (<dim>, <dim>/<concept> or <dim>/* for the whole dimension). "
                "A default scope would collect from the mentspace root, which is the "
                "unmanaged entry point this surface replaces.",
                {"accepts": ["<dim>", "<dim>/<concept>", "<dim>/*"]})

        ment = _P(_os.environ.get("DOME_MENTSPACE_ROOT") or _P(__file__).resolve().parents[3])
        segs = [x for x in scope.split("/") if x]
        target = ment / (segs[0] if segs[0].startswith("sol_") else f"sol_{segs[0]}")
        if len(segs) > 1:
            target = target / (segs[1] if segs[1].startswith("sol_") else f"sol_{segs[1]}")
        if not target.is_dir():
            return Dome.fail(f"dome.test refused: {scope!r} resolves to no directory",
                                {"scope": scope, "resolved": str(target)})

        framework = ment / "sol_atmos" / "sol_dome" / "terra_logic" / "pkg"
        env = _os.environ.copy()
        # N6631 (2026-09-24): the launcher's anchor belongs to THIS dome.test process, not to the suite it runs.
        # Inherited, it made fixture tests read the LIVE substrate: work/messages' transport paths ignore a
        # fixture's tree whenever DOME_MENTSPACE_ROOT is set (T713), so that scope read 7 red here against 0
        # under plain pytest, and a fixture that writes would have written live records. A suite that needs an
        # anchor declares it in test_runtime.env, which is applied below.
        for _anchor in ("DOME_MENTSPACE_ROOT", "DOME_CALLER", "SOL_CALLER_CWD"):
            env.pop(_anchor, None)
        paths = [q for q in env.get("PYTHONPATH", "").split(_os.pathsep) if q]
        if str(framework) not in paths:
            env["PYTHONPATH"] = _os.pathsep.join([str(framework), *paths])
        env["PYTHONDONTWRITEBYTECODE"] = "1"

        # T5337: THE INTERPRETER IS PART OF THE SCOPE, AND A MISSING RUNTIME
        # IS A NAMED RED, NOT 31 IMPORT ERRORS.
        #
        # Measured 2026-09-20: domain/aula collected 151 with 31 collection
        # errors -- 21 fastapi_users, 8 bs4, 1 sqlalchemy, 1 jwt -- because
        # this runner uses the launcher's own interpreter (python3.14) and
        # aula's modules import the web stack at module scope. The run was
        # loud (rc=2), but it reported the symptom 31 times and the CAUSE
        # never once, and the count still sat above zero so the ratchet's
        # own refusal did not fire. A suite can go dark one import at a time.
        #
        # So a scope may declare `test_runtime` in its terra_logic/meta.json:
        #   {"interpreter": "<path relative to the mentspace>",   (optional)
        #    "requires": ["module", ...],                          (optional)
        #    "provision": "<the address that materializes it>"}    (optional)
        # The declared interpreter runs the suite; the declared modules are
        # probed in it FIRST and their absence refuses by name. Nothing is
        # skipped: a missing runtime is red, and it says which module and
        # which interpreter, because "unseeable is not absent" (C174).
        runtime, rt_err = {}, ""
        meta_path = target / "terra_logic" / "meta.json"
        if meta_path.is_file():
            try:
                runtime = (_json.loads(meta_path.read_text(encoding="utf-8"))
                           .get("test_runtime") or {})
            except Exception as exc:
                rt_err = f"{meta_path.name} unreadable: {type(exc).__name__}: {exc}"
            if not isinstance(runtime, dict):
                rt_err, runtime = f"{meta_path.name}: test_runtime must be an object", {}
        if rt_err:
            return Dome.fail(f"dome.test refused: {rt_err}", {"scope": scope})

        interpreter = _sys.executable
        declared = str(runtime.get("interpreter") or "").strip()
        if declared:
            cand = (ment / declared) if not declared.startswith("/") else _P(declared)
            if not cand.is_file():
                return Dome.fail(
                    f"dome.test REFUSED: {scope} declares an interpreter that is not there "
                    f"({declared}). A declared runtime that is absent is red, never a silent "
                    f"fallback to whatever interpreter happens to be running.",
                    {"scope": scope, "declared_interpreter": declared,
                     "resolved": str(cand),
                     "provision": runtime.get("provision", ""),
                     "reading": "the runtime is part of the scope's contract"})
            interpreter = str(cand)

        # A scope may also declare the ENVIRONMENT its suite needs. Values are
        # literals; a leading "./" makes them mentspace-relative and the path is
        # created. `env_random_hex` names variables that must be a FRESH random
        # value each run -- a test secret is a fixture, and writing a fixed one
        # into a tracked meta.json would put a credential-shaped string in canon.
        # N6809 (2026-09-26): a "./" path is SHARED -- by every run and by every OS account on the
        # mentspace. Aula declared its auth dir and state db that way; a run under the other account
        # left both mode 700, and under this one 28 test modules died at import with "Operation not
        # permitted" -- 28 symptoms, no cause. So: `run:<path>` is a FIXTURE path, fresh per run under
        # the invoking user's own temp and removed when the run ends (like env_random_hex's secret),
        # and a "./" path is refused by name before the suite sees it (T9944 step 5: always, see below).
        # T9944 step 5: the fixture root is run_tmp, the TemporaryDirectory handle_test holds open for the run.
        run_root = _P(run_tmp)
        for key, val in (runtime.get("env") or {}).items():
            text = str(val)
            if text.startswith("run:"):
                rel = text[len("run:"):].lstrip("/")
                if not rel or ".." in _P(rel).parts:
                    return Dome.fail(f"dome.test refused: test_runtime.env {key}={text!r} must name a "
                                        "path inside the run's fixture directory", {"scope": scope})
                p = run_root / rel
                (p.parent if p.suffix else p).mkdir(parents=True, exist_ok=True)
                text = str(p)
            elif text.startswith("./"):
                # T9944 step 5 (2026-10-28): a "./" path is RETIRED. It was the one way this handler wrote: it
                # created a SHARED directory in the mentspace for the suite to write into (N6809 named the harm
                # and gave run:). DEC177 says a done check must be read-only, and dome.test is DEC177's own
                # check, so it now declares read_only and holds to it by construction. Measured before retiring:
                # 0 of 52 scopes declaring test_runtime, in 48 ments, used "./".
                return Dome.fail(
                    f"dome.test refused: {scope} declares test_runtime.env {key}={text!r}, a shared path in the "
                    "mentspace. dome.test is read-only (DEC177: a done check is read-only), so it writes no "
                    "shared path for a suite. Declare the path as run:<path>: it is fresh per run and per user, "
                    "and it is removed when the run ends (N6809).",
                    {"scope": scope, "key": str(key), "declared": text, "use": f"run:{text[2:]}"})
            env[str(key)] = text
        for key in (runtime.get("env_random_hex") or []):
            env[str(key)] = _secrets.token_hex(32)

        requires = [str(m).strip() for m in (runtime.get("requires") or []) if str(m).strip()]
        if requires:
            probe = _sp.run([interpreter, "-c",
                             "import importlib.util,json,sys;"
                             "mods=json.loads(sys.argv[1]);"
                             "missing=[m for m in mods if importlib.util.find_spec(m) is None];"
                             "print(json.dumps(missing))", _json.dumps(requires)],
                            capture_output=True, text=True, env=env, timeout=120)
            # The probe's ANSWER is only usable when the probe itself ran. The
            # first version of this defaulted an empty stdout to "[]" -- so a
            # probe that crashed read as "nothing missing" and the gate could
            # not fail in the direction it exists for (L166). Caught 2026-09-20
            # by watching it wave through a missing httpx.
            if probe.returncode != 0:
                missing = requires
                probe_note = (f"the requirement probe itself failed (rc={probe.returncode}): "
                              f"{(probe.stderr or '').strip()[-200:]}")
            else:
                probe_note = ""
                try:
                    missing = _json.loads((probe.stdout or "").strip().splitlines()[-1])
                except Exception as exc:
                    missing = requires
                    probe_note = f"the probe answered unreadably: {type(exc).__name__}: {exc}"
            if missing:
                return Dome.fail(
                    f"dome.test REFUSED: {scope} declares {len(requires)} runtime module(s) and "
                    f"{len(missing)} are absent from {interpreter}: {', '.join(missing)}. "
                    "The suite would have reported this as import errors on individual files "
                    "while still collecting a plausible count.",
                    {"scope": scope, "interpreter": interpreter, "requires": requires,
                     "missing": missing, "probe_note": probe_note,
                     "provision": runtime.get("provision", ""),
                     "reading": ("a runtime this interpreter cannot import is a RED scope, not "
                                 "a smaller one: the tests that need it never ran")})

        # --k narrows the run to matching test names. Without it the only
        # way to check ONE new test in a scope with pre-existing reds was a
        # bare pytest, i.e. the bypass this surface exists to remove (D179).
        # The collected count and its floor are reported for the SELECTION,
        # and the floor is not applied to a narrowed run -- a filter is not
        # coverage loss.
        select = str(getattr(app.config, "k", "") or "").strip()
        base = [interpreter, "-m", "pytest", "-p", "no:cacheprovider",
                "-o", "norecursedirs=" + " ".join(_TEST_NORECURSE), str(target)]
        # T5609: a scope may DECLARE what is not its tests -- test_runtime.exclude, a list of
        # scope-relative paths, with test_runtime.exclude_reason. Declared, never guessed; each
        # must lie inside the scope; and every exclusion is echoed in the evidence, so a skipped
        # tree is visible rather than silent (C174).
        # T11351 (N9676 W6): an entry may be a glob pattern ("sol_*"), expanded against the scope
        # folder at run time, so a dimension scope that excludes its concept domes cannot go stale
        # when a dome is added. Each match is checked and echoed by its own path; a pattern that
        # matches nothing is echoed in exclude_unmatched, never dropped in silence.
        excluded = []
        unmatched = []
        for rel in (runtime.get("exclude") or []):
            rel = str(rel)
            if any(ch in rel for ch in "*?["):
                if ".." in Path(rel).parts or Path(rel).is_absolute():
                    return Dome.fail(f"dome.test refused: test_runtime.exclude {rel!r} lies outside {scope}",
                                     {"scope": scope})
                matches = sorted(target.glob(rel))
                if not matches:
                    unmatched.append(rel)
                rels = [str(m.relative_to(target)) for m in matches]
            else:
                rels = [rel]
            for one in rels:
                cand = (target / one).resolve()
                if target.resolve() not in cand.parents and cand != target.resolve():
                    return Dome.fail(f"dome.test refused: test_runtime.exclude {one!r} lies outside {scope}",
                                     {"scope": scope})
                base += ["--ignore", str(cand)]
                excluded.append(one)
        if select:
            base += ["-k", select]
        try:
            col = _sp.run(base + ["--collect-only", "-q"], capture_output=True,
                          text=True, env=env, cwd=str(ment), timeout=900)
        except Exception as exc:
            return Dome.fail(f"dome.test: collection did not run: {exc}", {"scope": scope})

        collected = _collected_count(col.stdout)   # T9237: survives an ini that quiets the summary line
        errors = len(_re.findall(r"^ERROR ", col.stdout or "", _re.M))
        ev = {"scope": scope, "target": str(target), "framework_home": str(framework),
              "interpreter": interpreter, "declared_runtime": bool(runtime),
              "collected": collected, "collect_errors": errors,
              "excluded": excluded, "exclude_reason": runtime.get("exclude_reason") if excluded else None,
              "exclude_unmatched": unmatched,
              "collect_rc": col.returncode,
              "collect_tail": (col.stdout or col.stderr or "").strip()[-400:],
              "reading": ("collected is the ratchet: a suite that cannot collect is SILENT, "
                          "not red, so pass/fail cannot detect it going dark")}
        if collected == 0:
            return Dome.fail(
                f"dome.test REFUSED: {scope} collected ZERO tests "
                f"(rc={col.returncode}, {errors} collect error(s)). A zero is not a pass -- "
                "it is coverage that has disappeared without reporting anything.", ev)

        # The floor makes the ratchet a CHECK rather than a reading. Zero was
        # the only number that could refuse, so a scope could lose four fifths
        # of its collection (domain/aula: 420 -> 151 under a runtime that could
        # not import its stack) and still answer with a plausible count.
        floor = runtime.get("collected_floor")
        ev["collected_floor"] = floor
        ev["selection"] = select or "(whole scope)"
        if select:
            floor = None                      # a narrowed run is not a shrunken suite
        if isinstance(floor, int) and collected < floor:
            return Dome.fail(
                f"dome.test REFUSED: {scope} collected {collected}, below its declared floor "
                f"of {floor}. Coverage went down, which is a red even when every collected "
                "test passes. Raise the floor deliberately when tests are retired.",
                dict(ev, missing_from_floor=floor - collected))

        run = _sp.run(base + ["-q", "-rfE"], capture_output=True, text=True, env=env,
                      cwd=str(ment), timeout=3600)
        tail = [l for l in (run.stdout or "").strip().splitlines() if l.strip()]
        ev["summary"] = tail[-1] if tail else (run.stderr or "").strip()[-200:]
        ev["run_rc"] = run.returncode
        ev["failed"] = _failed_from_report(run.stdout)
        msg = f"dome.test {scope}: collected {collected}, {ev['summary']}"
        if ev["failed"]:
            msg += " -- failed: " + ", ".join(ev["failed"][:5]) + (" ..." if len(ev["failed"]) > 5 else "")
        return Dome.ok(msg, ev) if run.returncode == 0 else Dome.fail(msg, ev)

    async def handle_status(self, app):
        s = _status()
        return Dome.ok(f"domepack: track={s['track']} topology={s['topology']} status={s['status']}", s)

    async def handle_seal(self, app):
        """DEC107 §2: the custodian seals on green — pkg.seal absorbs TOOL014 (T3690/T3574).

        A seal is a canon act: --pkg_id is REQUIRED and canon-issued, never
        inferred. Absent it this refuses rather than composing a candidate
        (T3574: a candidate returns success:true and advances steps on the
        wrong artifact). Given it: compose canonically, assert the status
        is 'canonical' (never merely success), then require pkg.verify
        GREEN. Compose survives as machinery serving the seal; its catalog
        registration retired in this same change (DEC107 W5)."""
        pkg_id = self._cfg(app, "pkg_id")
        if not pkg_id:
            return Dome.fail(
                "pkg.seal: --pkg_id is required. A canonical seal cannot be minted without a "
                "canon-issued DOME-PKG### id ('canon-issued, never inferred'). Composing without "
                "one yields a CANDIDATE, and a candidate is not a seal (T3574).",
                data={"refused": "pkg_id_absent", "would_have_produced": "candidate"})
        try:
            r = _compose(pkg_id=pkg_id, expect_content_hash=self._cfg(app, "expect_content_hash"))
        except Exception as exc:
            return Dome.from_exception("pkg.seal: compose failed", exc)
        if not r.get("canonical"):
            return Dome.fail(
                f"pkg.seal: compose did not yield a canonical seal (status={r.get('status')!r}); refusing",
                data=r)
        v = _verify(Path(os.environ.get("CLAUDE_PROJECT_DIR") or _BASE))
        if not v.get("green"):
            return Dome.fail(
                f"pkg.seal: {pkg_id} minted but pkg.verify is NOT green — the seal stands unproven",
                data={"seal": r, "verify": v})
        return Dome.ok(
            f"canonical seal {pkg_id} minted and pkg.verify green "
            f"({sum(1 for c in v['checks'] if c['pass'])}/{len(v['checks'])})",
            {"seal": r, "verify_green": True})

    async def handle_verify(self, app):
        board = self._cfg(app, "board")
        if board:
            if board != "formulation":
                return Dome.fail(f"pkg.verify: unknown board {board!r} (known: formulation)")
            try:
                from lib.formulation_board import run_board
            except ImportError:
                import importlib.util as _ilu
                _bp = Path(__file__).resolve().parent / "lib" / "formulation_board.py"
                _spec = _ilu.spec_from_file_location("formulation_board", _bp)
                _m = _ilu.module_from_spec(_spec)
                sys.modules[_spec.name] = _m
                _spec.loader.exec_module(_m)
                run_board = _m.run_board
            r = run_board(fast=bool(self._cfg(app, "fast")),
                          rebond=bool(self._cfg(app, "rebond")),
                          write=not bool(self._cfg(app, "observe")))
            v = r.get("verdict")
            msg = (f"POL036 board: {v}"
                   + (f" — breaches {r['red_breaches']}" if r.get("red_breaches") else "")
                   + (f"; declared reds {r['declared_reds_standing']}" if r.get("declared_reds_standing") else "")
                   + (f"; unrun {r['unrun_rows']}" if r.get("unrun_rows") else "")
                   + (f"; refused {r['refused_rows']}" if r.get("refused_rows") else "")
                   + ("; observed, no receipt written" if r.get("observed_only") else ""))
            if v == "refusal":
                return Dome.fail(f"POL036 board REFUSED: {r.get('reason')}", data=r)
            if v == "breached":
                return Dome.fail(msg, data=r)
            return Dome.ok(msg, r)
        mr = self._cfg(app, "ment_root")
        ment_root = Path(mr) if mr else Path(os.environ.get("CLAUDE_PROJECT_DIR") or _BASE)
        try:
            r = _verify(ment_root)
        except Exception as exc:
            return Dome.from_exception("pkg.verify failed", exc)
        n = sum(1 for c in r["checks"] if c["pass"])
        msg = f"domepack verify: {'GREEN' if r['green'] else 'RED'} ({n}/{len(r['checks'])} checks)"
        if not r["green"]:
            return Dome.fail(msg, data=r)
        return Dome.ok(msg, r)

    def handle_sentence_cost(self, app):
        """sentence.cost (T11342): what the sentences a ment said cost, read from her sentence ledger.

        The framework (pkg/dome, _SentenceMeter) appends one row per sentence a dome answers to <speaker
        mentspace>/_logs/sol/sentences/<YYYYMMDD>.jsonl. This reads one day of the speaking mentspace's ledger
        (--day, default today UTC), narrowed by --belt (a prefix), --verb, --session_id (a prefix), --route and
        --sentence_kind, and answers per belt, per session, per route and per kind: the count, how many answered
        false, the framework's seconds, the process's CPU and the largest peak memory. --top bounds the belt and
        session tables. A day with no ledger fails: no row means nothing was measured, never that nothing cost."""
        import os as _os
        from datetime import datetime as _dt, timezone as _tz
        from pathlib import Path as _P
        day = str(self._cfg(app, "day") or "").strip() or _dt.now(_tz.utc).strftime("%Y%m%d")
        filters = {k: str(self._cfg(app, k) or "").strip()
                   for k in ("belt", "verb", "session_id", "route", "sentence_kind")}
        top = max(1, int(self._cfg(app, "top") or 15))
        root = _os.environ.get("DOME_MENTSPACE_ROOT") or str(_P(_os.path.abspath(__file__)).parents[3])
        ledger = _P(root) / "_logs" / "sol" / "sentences" / f"{day}.jsonl"
        if not ledger.is_file():
            return Dome.fail(f"sentence.cost: no sentence ledger for {day} at {ledger} -- nothing was measured, "
                             "which is not zero cost (the framework writes it from T11342 on)",
                             {"ledger": str(ledger)})
        rows, read, unreadable = [], 0, 0
        with ledger.open(encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                read += 1
                try:
                    r = json.loads(line)
                except ValueError:
                    unreadable += 1
                    continue
                if filters["belt"] and not str(r.get("belt") or "").startswith(filters["belt"]):
                    continue
                if filters["verb"] and r.get("verb") != filters["verb"]:
                    continue
                if filters["session_id"] and not str(r.get("session_id") or "").startswith(filters["session_id"]):
                    continue
                if filters["route"] and r.get("route") != filters["route"]:
                    continue
                if filters["sentence_kind"] and r.get("kind") != filters["sentence_kind"]:
                    continue
                rows.append(r)
        if not rows:
            return Dome.fail(f"sentence.cost: {read} row(s) in {ledger.name}, none match the filters",
                             {"ledger": str(ledger), "rows_read": read, "unreadable": unreadable,
                              "filters": filters})

        def cpu(r):
            return float(r.get("process_cpu_user_s") or 0) + float(r.get("process_cpu_sys_s") or 0)

        def p95(vals):
            vals = sorted(vals)
            return round(vals[max(0, int(-(-0.95 * len(vals) // 1)) - 1)], 3) if vals else None

        def table(key):
            acc = {}
            for r in rows:
                a = acc.setdefault(str(r.get(key) or "?"), {"secs": [], "cpu": 0.0, "rss": 0.0, "false": 0})
                a["secs"].append(float(r.get("framework_s") or 0))
                a["cpu"] += cpu(r)
                a["rss"] = max(a["rss"], float(r.get("process_max_rss_mb") or 0))
                a["false"] += 0 if r.get("true") else 1
            out = [{key: k, "count": len(v["secs"]), "false": v["false"],
                    "framework_s_total": round(sum(v["secs"]), 2), "framework_s_p95": p95(v["secs"]),
                    "cpu_s_total": round(v["cpu"], 2), "max_rss_mb": round(v["rss"], 1)}
                   for k, v in acc.items()]
            return sorted(out, key=lambda x: -x["cpu_s_total"])

        by_belt = table("belt")
        data = {"schema": "dome.sentence_cost.v1", "ledger": str(ledger), "rows_read": read,
                "unreadable": unreadable, "rows_matched": len(rows), "filters": dict(filters, day=day),
                "first_at": min(str(r.get("at") or "") for r in rows),
                "last_at": max(str(r.get("at") or "") for r in rows),
                "cpu_s_total": round(sum(cpu(r) for r in rows), 2),
                "framework_s_total": round(sum(float(r.get("framework_s") or 0) for r in rows), 2),
                "by_belt": by_belt[:top], "belts_total": len(by_belt),
                "by_session": table("session_id")[:top], "by_route": table("route"), "by_kind": table("kind")}
        lead = by_belt[0]
        return Dome.ok(f"sentence.cost {day}: {len(rows)} sentence(s), {data['cpu_s_total']} s of CPU, "
                       f"{data['framework_s_total']} s answering; costliest {lead['belt']} "
                       f"({lead['cpu_s_total']} s CPU over {lead['count']})", data)

    def register_scenarios(self, argx: Any) -> None:
        super().register_scenarios(argx)
        self.add_scenario("sentence.cost", self.handle_sentence_cost,
                          "T11342: what the sentences a ment said cost, from her sentence ledger "
                          "(_logs/sol/sentences/<YYYYMMDD>.jsonl, written by the framework for every sentence a "
                          "dome answers, by any route) -- per belt, session, route and kind: count, false "
                          "answers, seconds, CPU, peak memory [--day=YYYYMMDD] [--belt=prefix] [--verb] "
                          "[--session_id=prefix] [--route=sol|sol_tool|dome|direct] "
                          "[--sentence_kind=statement|act|preview] [--top=N]; fails when no ledger exists",
                          read_only=True)
        self.add_scenario("dome.test", self.handle_test,
                          "Run a scope's tests with the framework home supplied by ATMOS (--scope=<dim>|<dim>/<concept>|<dim>/* -- the umbrella then each concept dome, one row each and one total, T11376), not by a conftest.py at the mentspace root. REFUSES a zero collection: a suite that cannot collect is SILENT, not red, so a pass/fail verdict cannot see coverage disappear. Reports the collected count as the ratchet.",
                          # T9944 step 5: read-only, as DEC177 requires of the done check it is. The handler
                          # writes nothing (its one write, a "./" shared path, is retired above). The suite runs
                          # with the live anchors removed (N6631), so its writes stay in fixtures, with no
                          # bytecode and no pytest cache; run: paths are host temp, removed at exit. A suite that
                          # writes live records has a defect of its own. heavy stays: the load gate reads only
                          # heavy, so the read is still deferred under load.
                          read_only=True, heavy=True)
        self.add_scenario("pkg.status", self.handle_status, "domepack contract + composed instances", read_only=True)
        self.add_scenario("pkg.seal", self.handle_seal,
            "POL036 (DEC107): seal on green — compose canonically (--pkg_id=DOME-PKG###, canon-issued, REQUIRED) "
            "and require pkg.verify GREEN; refuses candidates (T3574). The compose/carry/apply "
            "scenarios retired under POL036 (DEC107) W5: distribution is entanglement, full stop.", read_only=False)
        self.add_scenario("pkg.verify", self.handle_verify,
            "Gate 6.5 (P033/D192 (DEC091)): framework resolves to the ONE entangled source through the member's address space AND no _runtime instance exists; --ment_root=<path>. RED blocks housing-safe.", read_only=True)



if __name__ == "__main__":
    Dome.main()

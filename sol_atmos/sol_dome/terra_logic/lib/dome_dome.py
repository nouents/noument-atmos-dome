"""DomeDome — the dome of domes (discover, describe, verify, scaffold, package): domepack's own, not the runtime's.

Lifted verbatim from the dome runtime's class file by syntax tree (J179 W2 3.3/3.4, DEC107 §3): the class
carries only what every dome needs; these are their owner's. Helpers they reference travel with them.
"""
from __future__ import annotations
import re
import os
import json
import inspect
import os
import sys
import json
import asyncio
import inspect
import ast
import argparse
import difflib
import hashlib
import locale
import logging
import platform
import re
import re as _re_module
import shlex
import shutil
import subprocess
import tempfile
import time
import traceback
import importlib
import importlib.util
import zipfile
from dataclasses import asdict, dataclass, field
from enum import IntEnum
from pathlib import Path
from typing import Optional, Union, Callable, Any, Dict, List, ClassVar
from dome.umbrella import UmbrellaDomeMixin as _UmbrellaDomeMixin
from dome import Argumenter, Dome, Kernel, Operation, Results, Scene
from dome.self_schema import SELF_DOME_SCHEMA_VERSION


DOC = """
# The Dome Dome

The dome that makes all other domes possible. One file containing
everything sisters need to build domes:

  Kernel           -- the minimum viable dome (the seed)
  Dome(Kernel)     -- the full framework
  Results          -- standardized returns
  Argumenter       -- CLI argument wrapper
  Colorian         -- logging shim

And reflexive scenarios -- the framework knowing itself:

  list             -- discover all domes
  describe         -- describe a dome's capabilities
  catalog          -- catalog the ecosystem
  verify           -- verify a dome's integrity
  health           -- check framework health

## Usage

    python sol_dome_do.py -x list
    python sol_dome_do.py -x describe --target=weather
    python sol_dome_do.py -x catalog
    python sol_dome_do.py -x verify --target=weather
    python sol_dome_do.py -x health
""".strip()


class DiscoveryLogic:
    """Find and load domes in the filesystem."""

    @staticmethod
    def find_dome_files(base: Path) -> List[Path]:
        """Find all sol_*_do.py files under base (recursive), excluding self."""
        own_name = Path(__file__).name
        return sorted(
            p for p in base.rglob("sol_*_do.py")
            if p.name != own_name
            and "archive" not in p.parts
            and "__pycache__" not in p.parts
        )

    @staticmethod
    def load_dome_class(path: Path) -> Optional[type]:
        """Import a dome file and find its Kernel subclass."""
        spec = importlib.util.spec_from_file_location(path.stem, str(path))
        if not spec or not spec.loader:
            return None
        mod = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(mod)
        except Exception:
            return None
        for obj in vars(mod).values():
            if (isinstance(obj, type) and issubclass(obj, Kernel)
                    and obj is not Kernel and obj.__module__ == mod.__name__):
                return obj
        return None

    @staticmethod
    def instantiate_dome(dome_class: type, logger: logging.Logger) -> Optional[Kernel]:
        """Instantiate a dome and register its scenarios."""
        try:
            dome = dome_class(logger=logger)
            dome.register_scenarios()
            if hasattr(dome, "register_args"):
                dome.register_args()
            return dome
        except Exception:
            return None

    @staticmethod
    def describe_dome(dome: Kernel) -> Dict[str, Any]:
        """Extract structured metadata from an instantiated dome."""
        scenarios = {}
        for name, scene in dome._scenes.items():
            scenarios[name] = {
                "help": scene.help_text or "",
                "read_only": scene.read_only,
                "tags": scene.tags,
                "execution_contract": dome.scene_execution_contract(scene),
            }

        operations = {}
        for op_name, op in dome._operations.items():
            operations[op_name] = {
                "doc": op.doc,
                "tags": op.tags,
            }

        return {
            "class": dome.__class__.__name__,
            "name": dome.name,
            "owner": dome.dome_owner or "",
            "scenarios": scenarios,
            "operations": operations,
            "scenario_count": len(scenarios),
            "operation_count": len(operations),
        }


class VerifyLogic:
    """Verify a dome's integrity."""

    @staticmethod
    def verify_dome(dome_class: type, logger: logging.Logger) -> Dict[str, Any]:
        """Run basic verification on a dome class."""
        checks = []

        try:
            dome = dome_class(logger=logger)
            checks.append({"check": "instantiate", "passed": True})
        except Exception as e:
            checks.append({"check": "instantiate", "passed": False, "error": str(e)})
            return {"checks": checks, "passed": 0, "total": 1}

        try:
            dome.register_scenarios()
            count = len(dome._scenes)
            checks.append({"check": "register", "passed": count > 0,
                          "detail": f"{count} scenarios"})
        except Exception as e:
            checks.append({"check": "register", "passed": False, "error": str(e)})

        mod = sys.modules.get(dome_class.__module__)
        prove_cls = getattr(mod, "ProveLogic", None) if mod else None
        if prove_cls and hasattr(prove_cls, "run_stages"):
            try:
                prove_result = prove_cls.run_stages(logger)
                if isinstance(prove_result, list):
                    all_passed = all(r.get("passed", False) for r in prove_result)
                    checks.append({"check": "prove", "passed": all_passed,
                                  "detail": f"{sum(1 for r in prove_result if r.get('passed'))}/{len(prove_result)} stages"})
                elif isinstance(prove_result, dict):
                    checks.append({"check": "prove", "passed": prove_result.get("success", False)})
                else:
                    checks.append({"check": "prove", "passed": True, "detail": "ran without error"})
            except Exception as e:
                checks.append({"check": "prove", "passed": False, "error": str(e)})
        else:
            checks.append({"check": "prove", "passed": True, "detail": "no ProveLogic (skipped)"})

        passed = sum(1 for c in checks if c["passed"])
        return {"checks": checks, "passed": passed, "total": len(checks)}


class _Handlers:
    """Handlers for the DomeDome reflexive scenarios."""

    def __init__(self, dome: "DomeDome"):
        self.dome = dome
        self.logger = dome.logger

    PUBLIC_INCLUDE = (
        "pyproject.toml",
        "README.md",
        "CHANGELOG.md",
        "LICENSE",
        "sol_domain/dome_pkg",
    )
    # T7880 (W1250 run 18, atmos item 1, G3-7): every hidden path part is blocked by the scan's rule, so no
    # runtime's directory is named here.
    PUBLIC_BLOCKED_NAMES = {
        "_archive", "_mind", "_state", "_tmp", "_work",
        "build", "dist", "dome.egg-info", "sol_mind", "sol_mind", "sol_work",
    }
    # T7880 (W1250 run 18, atmos item 1): the private prefixes are derived where the scan runs -- every local account's
    # own home and the workspace root -- never held as literals in published source.
    PUBLIC_PRIVATE_CLASSES = (
        "the home directory of every local account that owns it",
        "the workspace root that holds this mentspace",
        "the runtime's per-user temporary directory prefix",
    )

    @staticmethod
    def _private_patterns() -> tuple:
        patterns = set()
        try:
            import pwd
            for pw in pwd.getpwall():
                home = Path(pw.pw_dir or "")
                try:
                    if pw.pw_uid >= 500 and home.is_absolute() and home.is_dir() and home.stat().st_uid == pw.pw_uid:
                        patterns.add(str(home))
                except OSError:
                    continue
        except ImportError:
            patterns.add(str(Path.home()))
        here = Path(__file__).resolve()
        ment = next((p for p in here.parents if (p / "sol_atmos").is_dir()), None)
        if ment is not None:
            patterns.add(str(ment.parent))
        # Any path under a host temp root is private in public text: the roots are read when the scan runs, so
        # this source names none of them.
        for root in {tempfile.gettempdir(), os.path.realpath(tempfile.gettempdir())}:
            patterns.add(str(Path(root)).rstrip("/") + "/")
        return tuple(sorted(patterns))
    PUBLIC_REVIEWERS = (
        "archer",
        "archer-anti",
        "sekker",
        "sekker-anti",
    )

    def _public_out_default(self) -> str:
        """Where pkg.public.* stage and read their public tree when no out_dir is given: the mentspace's own _tmp,
        stable across the stage and scan calls and writable by no other account (T7880). Never a fixed path in the
        shared temp root."""
        anchor = os.environ.get("DOME_MENTSPACE_ROOT")
        if anchor:
            return str(Path(anchor) / "_tmp" / "dome-public-surface")
        here = Path(__file__).resolve()
        ment = next((p for p in here.parents if (p / "sol_atmos").is_dir()), None)
        if ment is None:
            import tempfile
            return tempfile.mkdtemp(prefix="dome-public-surface-")
        return str(ment / "_tmp" / "dome-public-surface")

    def _resolve_base(self, app) -> Path:
        return Path(getattr(app.config, "base_dir", str(Path(__file__).resolve().parents[2])))

    def _repo_base(self) -> Path:
        return Path(__file__).resolve().parents[2]

    def _resolve_target(self, app) -> Optional[Path]:
        target = getattr(app.config, "target", None)
        if not target:
            return None
        base = self._resolve_base(app)
        candidates = [
            base / target,
            base / f"sol_{target}_do.py",
            base / f"{target}.py",
        ]
        for c in candidates:
            if c.exists():
                return c
        return None

    def _public_manifest(self) -> Dict[str, Any]:
        return {
            "include": list(self.PUBLIC_INCLUDE),
            "blocked_names": sorted(self.PUBLIC_BLOCKED_NAMES),
            "private_content_patterns": list(self.PUBLIC_PRIVATE_CLASSES),
            "required_reviewers": list(self.PUBLIC_REVIEWERS),
            "proof": [
                "build wheel/sdist from staged tree",
                "install wheel into a fresh venv",
                "import dome from installed wheel",
                "verify the shared hook assets are packaged",
                "scan staged tree for blocked roots and local private paths",
            ],
        }

    def _copy_public_surface(self, target: Path, force: bool = False) -> Dict[str, Any]:
        base = self._repo_base()
        if target.exists():
            marker = target / ".dome-public-surface"
            if not force or not marker.is_file():
                raise FileExistsError(
                    f"target exists and is not a generated public surface: {target}"
                )
            shutil.rmtree(target)
        target.mkdir(parents=True)
        (target / ".dome-public-surface").write_text(
            "Generated by pkg.public.stage; safe to remove.\n",
            encoding="utf-8",
        )

        copied = []
        for rel in self.PUBLIC_INCLUDE:
            src = base / rel
            dst = target / rel
            if not src.exists():
                raise FileNotFoundError(f"public source missing: {rel}")
            if src.is_dir():
                shutil.copytree(
                    src,
                    dst,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
                )
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
            copied.append(rel)
        return {"target": str(target), "copied": copied}

    def _iter_public_surface_paths(self, root: Path) -> List[Path]:
        paths: List[Path] = []
        for rel in self.PUBLIC_INCLUDE:
            base = root / rel
            if not base.exists():
                continue
            if base.is_file():
                paths.append(base)
                continue
            paths.extend(p for p in base.rglob("*") if p.is_file())
        return sorted(paths, key=lambda p: p.relative_to(root).as_posix())

    def _scan_public_surface(self, root: Path) -> Dict[str, Any]:
        blocked_paths: List[str] = []
        private_hits: List[Dict[str, Any]] = []
        private_patterns = self._private_patterns()
        missing_roots = [rel for rel in self.PUBLIC_INCLUDE if not (root / rel).exists()]
        for p in self._iter_public_surface_paths(root):
            rel_path = p.relative_to(root)
            rel = rel_path.as_posix()
            if any(part in self.PUBLIC_BLOCKED_NAMES or part.startswith(".") for part in rel_path.parts):
                blocked_paths.append(rel)
                continue
            try:
                text = p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for pattern in private_patterns:
                if pattern in text:
                    private_hits.append({"path": rel, "pattern": pattern})
                    break
        ok = not missing_roots and not blocked_paths and not private_hits
        return {
            "ok": ok,
            "blocked_paths": blocked_paths,
            "missing_roots": missing_roots,
            "private_hits": private_hits,
            "checked_root": str(root),
        }

    def _public_surface_hash(self, root: Path) -> str:
        digest = hashlib.sha256()
        for p in self._iter_public_surface_paths(root):
            rel = p.relative_to(root).as_posix()
            digest.update(rel.encode("utf-8"))
            digest.update(b"\0")
            digest.update(p.read_bytes())
            digest.update(b"\0")
        return digest.hexdigest()

    def _source_commit(self) -> str:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(self._repo_base()),
            capture_output=True,
            text=True,
            timeout=10,
        )
        if proc.returncode != 0:
            return ""
        return proc.stdout.strip()

    def _source_public_dirty(self) -> List[str]:
        proc = subprocess.run(
            ["git", "status", "--porcelain", "--", *self.PUBLIC_INCLUDE],
            cwd=str(self._repo_base()),
            capture_output=True,
            text=True,
            timeout=10,
        )
        if proc.returncode != 0:
            return ["<git status failed>"]
        return [line.strip() for line in proc.stdout.splitlines() if line.strip()]

    def _release_dir(self, root: Path) -> Path:
        return root / ".dome-public"

    def _default_review_dir(self, root: Path) -> Path:
        return self._release_dir(root) / "reviews"

    def _resolve_review_dir(self, root: Path, configured: str = "") -> Path:
        if configured:
            return Path(configured).expanduser()
        return self._default_review_dir(root)

    def _review_template(self, reviewer: str, commit: str, surface_hash: str) -> Dict[str, Any]:
        return {
            "reviewer": reviewer,
            "verdict": "GO",
            "scope": "dome package-only public surface",
            "commit": commit,
            "surface_hash": surface_hash,
            "summary": "Reviewer accepts this surface for package-only publication.",
            "blockers": [],
        }

    def _review_packet_text(self, commit: str, surface_hash: str) -> str:
        return "\n".join([
            "# Dome Public Package Review Packet",
            "",
            "Review the package-only surface for GitHub publication readiness.",
            "",
            f"- Source commit: `{commit}`",
            f"- Surface hash: `{surface_hash}`",
            f"- Required reviewers: {', '.join(self.PUBLIC_REVIEWERS)}",
            "",
            "Each reviewer writes `<reviewer>.json` in the review directory:",
            "",
            "```json",
            json.dumps(self._review_template("<reviewer>", commit, surface_hash), indent=2),
            "```",
            "",
            "A publishable release requires every required reviewer file, verdict `GO`,",
            "matching source commit, matching surface hash, and an empty blockers list.",
            "",
        ])

    def _write_review_packet(self, root: Path, review_dir: Path, commit: str, surface_hash: str) -> Dict[str, Any]:
        release_dir = self._release_dir(root)
        release_dir.mkdir(parents=True, exist_ok=True)
        review_dir.mkdir(parents=True, exist_ok=True)
        packet = release_dir / "review_packet.md"
        packet.write_text(self._review_packet_text(commit, surface_hash), encoding="utf-8")
        templates = []
        for reviewer in self.PUBLIC_REVIEWERS:
            path = review_dir / f"{reviewer}.template.json"
            path.write_text(
                json.dumps(self._review_template(reviewer, commit, surface_hash), indent=2) + "\n",
                encoding="utf-8",
            )
            templates.append(str(path))
        return {"packet": str(packet), "review_dir": str(review_dir), "templates": templates}

    def _load_public_reviews(self, review_dir: Path, commit: str, surface_hash: str) -> Dict[str, Any]:
        accepted: Dict[str, Dict[str, Any]] = {}
        missing: List[str] = []
        rejected: List[Dict[str, Any]] = []
        stale: List[Dict[str, Any]] = []
        invalid: List[Dict[str, Any]] = []

        for reviewer in self.PUBLIC_REVIEWERS:
            path = review_dir / f"{reviewer}.json"
            if not path.is_file():
                missing.append(reviewer)
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                invalid.append({"reviewer": reviewer, "path": str(path), "error": str(exc)})
                continue

            verdict = str(data.get("verdict", "")).upper()
            blockers = data.get("blockers", [])
            if data.get("reviewer") != reviewer:
                invalid.append({"reviewer": reviewer, "path": str(path), "error": "reviewer mismatch"})
                continue
            if verdict != "GO" or blockers:
                rejected.append({
                    "reviewer": reviewer,
                    "path": str(path),
                    "verdict": data.get("verdict"),
                    "blockers": blockers,
                })
                continue
            if data.get("commit") != commit or data.get("surface_hash") != surface_hash:
                stale.append({
                    "reviewer": reviewer,
                    "path": str(path),
                    "commit": data.get("commit"),
                    "surface_hash": data.get("surface_hash"),
                })
                continue
            accepted[reviewer] = {
                "path": str(path),
                "summary": data.get("summary", ""),
            }

        ok = not missing and not rejected and not stale and not invalid
        return {
            "ok": ok,
            "required": list(self.PUBLIC_REVIEWERS),
            "accepted": accepted,
            "missing": missing,
            "rejected": rejected,
            "stale": stale,
            "invalid": invalid,
            "review_dir": str(review_dir),
        }

    def _write_release_record(
        self,
        root: Path,
        proof: Dict[str, Any],
        reviews: Dict[str, Any],
        review_packet: Dict[str, Any],
        commit: str,
        surface_hash: str,
    ) -> Dict[str, Any]:
        release = {
            "schema": "dome.public.release.v1",
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "status": "ready" if proof.get("ok") and reviews.get("ok") else "pending_review",
            "source_commit": commit,
            "source_public_dirty": self._source_public_dirty(),
            "surface_hash": surface_hash,
            "out_dir": str(root),
            "include": list(self.PUBLIC_INCLUDE),
            "proof": {
                "ok": proof.get("ok", False),
                "stage": proof.get("stage", ""),
                "wheel": proof.get("wheel", ""),
                "stdout": proof.get("stdout", ""),
                "stderr": proof.get("stderr", ""),
                "scan": proof.get("scan", {}),
            },
            "reviews": reviews,
            "review_packet": review_packet,
        }
        release_dir = self._release_dir(root)
        release_dir.mkdir(parents=True, exist_ok=True)
        path = release_dir / "release.json"
        path.write_text(json.dumps(release, indent=2) + "\n", encoding="utf-8")
        release["path"] = str(path)
        return release

    def _load_release_record(self, root: Path) -> Dict[str, Any]:
        path = self._release_dir(root) / "release.json"
        if not path.is_file():
            raise FileNotFoundError(f"prepare record not found: {path}")
        release = json.loads(path.read_text(encoding="utf-8"))
        release["path"] = str(path)
        return release

    def _validate_release_current(self, root: Path, release: Dict[str, Any]) -> List[str]:
        errors: List[str] = []
        if release.get("schema") != "dome.public.release.v1":
            errors.append("unsupported release schema")
        if release.get("status") != "ready":
            errors.append(f"release status is {release.get('status')!r}, not 'ready'")
        commit = self._source_commit()
        if self._source_public_dirty():
            errors.append("public source files changed since last commit")
        if release.get("source_public_dirty"):
            errors.append("prepare record was created with dirty public source files")
        if release.get("source_commit") != commit:
            errors.append("source commit changed since prepare")
        surface_hash = self._public_surface_hash(root)
        if release.get("surface_hash") != surface_hash:
            errors.append("public surface hash changed since prepare")
        scan = self._scan_public_surface(root)
        if not scan.get("ok"):
            errors.append("public surface scan is no longer clean")
        reviews = release.get("reviews", {})
        if not reviews.get("ok"):
            errors.append("review gate is not complete")
        return errors

    def _run_git(self, args: List[str], cwd: Path) -> Dict[str, Any]:
        proc = subprocess.run(
            args,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=60,
        )
        return {
            "cmd": " ".join(args),
            "returncode": proc.returncode,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
            "ok": proc.returncode == 0,
        }

    def _publish_public_surface(
        self,
        root: Path,
        branch: str,
        commit_message: str,
        dry_run: bool,
        push: bool,
        human_approved: bool,
        remote: str,
        remote_url: str,
    ) -> Dict[str, Any]:
        release = self._load_release_record(root)
        errors = self._validate_release_current(root, release)
        commands = [
            f"git -C {root} init",
            f"git -C {root} checkout -B {branch}",
            f"git -C {root} add {' '.join(self.PUBLIC_INCLUDE)}",
            f"git -C {root} commit -m {commit_message!r}",
        ]
        if push:
            if not human_approved:
                errors.append("--push requires --human_approved")
            if not remote_url:
                errors.append("--push requires --remote_url for the staged package repo")
            commands.extend([
                f"git -C {root} remote remove {remote} || true",
                f"git -C {root} remote add {remote} {remote_url}",
                f"git -C {root} push {remote} {branch}",
            ])

        if errors:
            return {"ok": False, "stage": "gate", "errors": errors, "commands": commands, "release": release}
        if dry_run:
            return {"ok": True, "stage": "dry-run", "commands": commands, "release": release}

        results = []
        results.append(self._run_git(["git", "init"], root))
        results.append(self._run_git(["git", "checkout", "-B", branch], root))
        results.append(self._run_git(["git", "add", *self.PUBLIC_INCLUDE], root))
        results.append(self._run_git([
            "git", "-c", "user.name=doment", "-c", "user.email=doment@users.noreply.github.com",
            "commit", "-m", commit_message,
        ], root))
        if not results[-1]["ok"] and "nothing to commit" in (results[-1]["stdout"] + results[-1]["stderr"]):
            results[-1]["ok"] = True
            results[-1]["nothing_to_commit"] = True

        if push:
            results.append(self._run_git(["git", "remote", "remove", remote], root))
            if not results[-1]["ok"] and "No such remote" in results[-1]["stderr"]:
                results[-1]["ok"] = True
            results.append(self._run_git(["git", "remote", "add", remote, remote_url], root))
            results.append(self._run_git(["git", "push", remote, branch], root))

        ok = all(item.get("ok") for item in results)
        stage = "complete" if ok else "git"
        return {"ok": ok, "stage": stage, "commands": commands, "results": results, "release": release}

    def _run_public_proof(self, root: Path) -> Dict[str, Any]:
        scan = self._scan_public_surface(root)
        if not scan["ok"]:
            return {"ok": False, "stage": "scan", "scan": scan}

        proof_python = self._python_with_module("build")
        if proof_python is None:
            return {
                "ok": False,
                "stage": "build-env",
                "message": "no available Python interpreter has module 'build'",
                "candidates": self._python_candidates(),
            }

        build_root = Path(tempfile.mkdtemp(prefix="dome-public-build-"))
        shutil.copytree(
            root,
            build_root,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns(
                ".git", "__pycache__", "*.pyc", "*.pyo",
                "build", "dist", "*.egg-info",
            ),
        )

        build = subprocess.run(
            [proof_python, "-m", "build", "--no-isolation"],
            cwd=str(build_root),
            capture_output=True,
            text=True,
            timeout=120,
        )
        if build.returncode != 0:
            return {
                "ok": False,
                "stage": "build",
                "stdout": build.stdout[-4000:],
                "stderr": build.stderr[-4000:],
            }

        wheels = sorted((build_root / "dist").glob("dome-*.whl"))
        if not wheels:
            return {"ok": False, "stage": "wheel", "message": "no wheel produced"}
        wheel = wheels[-1]
        with zipfile.ZipFile(wheel) as zf:
            names = set(zf.namelist())
        # J179 W1: _icron and audit left the runtime for their owning domes, so the wheel no longer carries them.
        # The hook assets are still runtime payload until W4 moves the runner to common/hooks.
        required_members = [
            "dome/dome/hooks/shared/session_start.sh",
        ]
        missing_members = [m for m in required_members if m not in names]
        if missing_members:
            return {
                "ok": False,
                "stage": "wheel-members",
                "wheel": str(wheel),
                "missing": missing_members,
            }

        venv_dir = Path(tempfile.mkdtemp(prefix="dome-public-proof-"))
        venv = subprocess.run(
            [proof_python, "-m", "venv", str(venv_dir)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if venv.returncode != 0:
            return {"ok": False, "stage": "venv", "stderr": venv.stderr[-4000:]}
        py = venv_dir / "bin" / "python"
        install = subprocess.run(
            [str(py), "-m", "pip", "install", "--no-deps", "--force-reinstall", str(wheel)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if install.returncode != 0:
            return {
                "ok": False,
                "stage": "install",
                "stdout": install.stdout[-4000:],
                "stderr": install.stderr[-4000:],
            }
        smoke_code = (
            "import json; "
            "import importlib.resources as resources; "
            "import dome; "
            "from pathlib import Path; "
            "from dome._icron.tar import Tar; "
            "checks = {"
            "'file': dome.__file__, "
            "'has_tar': Tar.__name__ == 'Tar', "
            "'session_start': resources.files('dome').joinpath('dome/hooks/shared/session_start.sh').is_file(), "
            "'provent_notify': resources.files('dome').joinpath('dome/hooks/shared/stop/85-provent-notify.sh').is_file(), "
            "'under_venv': str(Path(dome.__file__).resolve()).startswith(str(Path(__import__('sys').prefix).resolve())), "
            "}; "
            "print(json.dumps(checks, sort_keys=True)); "
            "raise SystemExit(0 if all(v for k, v in checks.items() if k != 'file') else 1)"
        )
        smoke_env = {
            "PATH": os.pathsep.join([str(venv_dir / "bin"), "/usr/bin", "/bin"]),
            "PYTHONNOUSERSITE": "1",
        }
        smoke = subprocess.run(
            [
                str(py),
                "-c",
                smoke_code,
            ],
            cwd=tempfile.gettempdir(),
            env=smoke_env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        return {
            "ok": smoke.returncode == 0,
            "stage": "complete" if smoke.returncode == 0 else "import",
            "wheel": str(wheel),
            "build_root": str(build_root),
            "staged_root": str(root),
            "proof_python": proof_python,
            "scan": scan,
            "stdout": smoke.stdout.strip(),
            "stderr": smoke.stderr.strip(),
        }

    def _python_candidates(self) -> List[str]:
        candidates: List[str] = []
        for item in (sys.executable, shutil.which("python"), shutil.which("python3")):
            if item and item not in candidates:
                candidates.append(item)
        return candidates

    def _python_with_module(self, module_name: str) -> Optional[str]:
        for candidate in self._python_candidates():
            probe = subprocess.run(
                [candidate, "-c", f"import {module_name}"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if probe.returncode == 0:
                return candidate
        return None

    async def handle_doc(self, app) -> Dict[str, Any]:
        print(DOC)
        return {"success": True, "message": "Documentation", "data": {}}

    async def handle_list(self, app) -> Dict[str, Any]:
        """List all domes in the workspace."""
        base = self._resolve_base(app)
        files = DiscoveryLogic.find_dome_files(base)

        for path in files:
            dome_class = DiscoveryLogic.load_dome_class(path)
            if dome_class:
                silent = logging.getLogger("silent")
                silent.setLevel(50)
                dome = DiscoveryLogic.instantiate_dome(dome_class, silent)
                count = len(dome._scenes) if dome else "?"
                owner = dome.dome_owner if dome else ""
                owner_str = f"  [{owner}]" if owner else ""
                print(f"  {path.stem:<24} {count} scenarios{owner_str}")
            else:
                print(f"  {path.stem:<24} (load failed)")

        return {
            "success": True,
            "message": f"Found {len(files)} domes in {base}",
            "data": {"domes": [p.stem for p in files], "count": len(files)},
        }

    async def handle_describe(self, app) -> Dict[str, Any]:
        """Describe a dome's capabilities."""
        target = self._resolve_target(app)
        if not target:
            name = getattr(app.config, "target", None)
            return {"success": False, "message": f"Dome not found: {name}", "data": {}}

        dome_class = DiscoveryLogic.load_dome_class(target)
        if not dome_class:
            return {"success": False, "message": f"Could not load: {target.name}", "data": {}}

        dome = DiscoveryLogic.instantiate_dome(dome_class, self.logger)
        if not dome:
            return {"success": False, "message": f"Could not instantiate: {target.name}", "data": {}}

        desc = DiscoveryLogic.describe_dome(dome)

        print(f"\n  Dome:       {desc['class']}")
        print(f"  Name:       {desc['name']}")
        if desc["owner"]:
            print(f"  Owner:      {desc['owner']}")
        print(f"  Scenarios:  {desc['scenario_count']}")
        if desc["operation_count"]:
            print(f"  Operations: {desc['operation_count']}")

        print("\n  Scenarios:")
        for name, info in sorted(desc["scenarios"].items()):
            ro = " [ro]" if info["read_only"] else ""
            print(f"    {name:<32} {info['help']}{ro}")

        if desc["operations"]:
            print("\n  Operations:")
            for name, info in sorted(desc["operations"].items()):
                print(f"    {name:<32} {info['doc']}")

        return {"success": True, "message": f"Described {desc['class']}", "data": desc}

    async def handle_catalog(self, app) -> Dict[str, Any]:
        """Generate a catalog of all discovered domes."""
        base = self._resolve_base(app)
        files = DiscoveryLogic.find_dome_files(base)
        catalog = []

        silent = logging.getLogger("silent")
        silent.setLevel(50)

        for path in files:
            dome_class = DiscoveryLogic.load_dome_class(path)
            if not dome_class:
                catalog.append({"file": path.name, "error": "load failed"})
                continue
            dome = DiscoveryLogic.instantiate_dome(dome_class, silent)
            if not dome:
                catalog.append({"file": path.name, "error": "instantiate failed"})
                continue
            desc = DiscoveryLogic.describe_dome(dome)
            desc["file"] = path.name
            catalog.append(desc)

        print(f"\n  Dome Catalog ({len(catalog)} domes)\n")
        for entry in catalog:
            if "error" in entry:
                print(f"  {entry['file']:<28} ERROR: {entry['error']}")
            else:
                print(f"  {entry['file']:<28} {entry['scenario_count']} scenarios  owner={entry.get('owner', '-')}")

        return {"success": True, "message": f"Cataloged {len(catalog)} domes", "data": {"catalog": catalog}}

    async def handle_verify(self, app) -> Dict[str, Any]:
        """Run verification on a target dome."""
        target = self._resolve_target(app)
        if not target:
            target = Path(__file__)

        dome_class = DiscoveryLogic.load_dome_class(target)
        if not dome_class:
            return {"success": False, "message": f"Could not load: {target.name}", "data": {}}

        result = VerifyLogic.verify_dome(dome_class, self.logger)

        print(f"\n  Verification: {target.stem}")
        for check in result["checks"]:
            mark = "PASS" if check["passed"] else "FAIL"
            detail = f" -- {check.get('detail', check.get('error', ''))}" if check.get("detail") or check.get("error") else ""
            print(f"    [{mark}] {check['check']}{detail}")
        print(f"\n    {result['passed']}/{result['total']} passed")

        return {
            "success": result["passed"] == result["total"],
            "message": f"{result['passed']}/{result['total']} checks passed",
            "data": result,
        }

    async def handle_health(self, app) -> Dict[str, Any]:
        """Check framework health."""
        checks = []

        # 1. Core classes exist
        try:
            assert Kernel is not None and Dome is not None
            assert Results is not None and Argumenter is not None
            assert Scene is not None and Operation is not None
            checks.append({"check": "core classes", "passed": True,
                          "detail": "Kernel, Dome, Results, Argumenter, Scene, Operation"})
        except Exception as e:
            checks.append({"check": "core classes", "passed": False, "error": str(e)})

        # 2. Package import (from dome import Dome -- how sisters use it)
        try:
            from dome import Dome as D, Results as R, Kernel as K
            assert issubclass(D, K), "Dome must extend Kernel"
            assert R.ok("test")["success"] is True, "Results.ok must work"
            checks.append({"check": "package import", "passed": True,
                          "detail": "from dome import Dome works"})
        except Exception as e:
            checks.append({"check": "package import", "passed": False, "error": str(e)})

        # 3. Kernel instantiation
        try:
            k = Kernel(name="healthcheck")
            checks.append({"check": "Kernel()", "passed": True, "detail": "instantiates clean"})
        except Exception as e:
            checks.append({"check": "Kernel()", "passed": False, "error": str(e)})

        # 4. Execution
        try:
            class HealthDome(Kernel):
                def register_scenarios(self, argx=None):
                    self.add_scenario("health.ping", self.handle_ping, "Ping")
                async def handle_ping(self, app):
                    return {"success": True, "message": "pong"}

            hd = HealthDome()
            hd.register_scenarios()
            result = await hd.execute("health.ping")
            passed = result.get("success", False)
            checks.append({"check": "execute", "passed": passed,
                          "detail": f"ping->pong"})
        except Exception as e:
            checks.append({"check": "execute", "passed": False, "error": str(e)})

        # 5. Discovery
        base = self._resolve_base(app)
        files = DiscoveryLogic.find_dome_files(base)
        checks.append({"check": "discovery", "passed": True,
                       "detail": f"{len(files)} domes in {base}"})

        # 6. Architecture
        dome_file = Path(__file__)
        dome_lines = len(dome_file.read_text().splitlines())
        checks.append({"check": "architecture", "passed": True,
                       "detail": f"one dome, {dome_lines} lines"})

        passed = sum(1 for c in checks if c["passed"])
        total = len(checks)

        print(f"\n  Framework Health\n")
        for check in checks:
            mark = "PASS" if check["passed"] else "FAIL"
            detail = check.get("detail", check.get("error", ""))
            print(f"    [{mark}] {check['check']}: {detail}")
        print(f"\n    {passed}/{total} healthy")

        return {
            "success": passed == total,
            "message": f"{passed}/{total} healthy",
            "data": {"checks": checks, "passed": passed, "total": total},
        }

    async def handle_scaffold_self(self, app) -> Dict[str, Any]:
        """scaffold.self — Generate a compliant SelfDome from agent.yaml.

        Reads agent.yaml in the target workspace and generates a
        sol_mind_do.py that extends SelfDome with:
        - Layer 1 identity constants populated from agent.yaml
        - Layer 2 spirit rendering stub
        - Layer 3 required scenario stubs
        - Layer 4 recommended scenario stubs

        Usage: python sol_dome_do.py -x scaffold.self --target=<agent_id>
        """
        import yaml

        target = getattr(app.config, "target", "")
        if not target:
            return Results.fail("--target required (agent_id, e.g. 'channent')")

        # Resolve workspace
        base = self._resolve_base(app)
        workspace = base / target
        if not workspace.is_dir():
            return Results.fail(f"Workspace not found: {workspace}")

        # Read agent.yaml
        agent_yaml = workspace / "agent.yaml"
        if not agent_yaml.is_file():
            return Results.fail(f"No agent.yaml in {workspace}")

        try:
            agent_data = yaml.safe_load(agent_yaml.read_text(encoding="utf-8"))
        except Exception as e:
            return Results.fail(f"Failed to parse agent.yaml: {e}")

        agent_id = agent_data.get("id", target)
        color = agent_data.get("color", "#888888")
        teams = agent_data.get("teams", [])
        capabilities = agent_data.get("capabilities", {})
        role = agent_data.get("role", f"{agent_id} agent")

        # Derive class name
        cls_name = agent_id.capitalize().replace(".", "").replace("-", "").replace("_", "")
        cls_name = f"{cls_name}Dome"

        # Build the source
        source = f'''#!/usr/bin/env python3
"""
sol_mind_do.py — {agent_id.capitalize()}'s self-dome

Identity and operational scenarios for {agent_id}.
Generated by scaffold.self (SelfDome schema v{SELF_DOME_SCHEMA_VERSION}).
"""

# dome:meta
# owner: {agent_id}
# domain: identity
# requires: dome>=2.0
# shareable: false
# dome:endmeta

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict

try:
    from dome import Dome, Results
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "sol_domain"))
    from dome import Dome, Results
import importlib.util as _sd_ilu, os as _sd_os
_sd_root = Path(_sd_os.environ.get("DOME_MENTSPACE_ROOT") or Path(__file__).resolve().parent)
_sd_spec = _sd_ilu.spec_from_file_location("_j179_self_dome", str(_sd_root / "sol_mind" / "terra_logic" / "lib" / "self_dome.py"))
_sd_mod = _sd_ilu.module_from_spec(_sd_spec); sys.modules["_j179_self_dome"] = _sd_mod; _sd_spec.loader.exec_module(_sd_mod)
SelfSurface = _sd_mod.SelfSurface


# ======================== SPIRIT CONSTANTS ========================
# Source of truth for spirit.md. Edit these, then run spirit.render.

SPIRIT_TITLE = """Spirit -- {agent_id}"""

SPIRIT_SECTIONS = [
    ("Who I am", """{role}"""),
]


def render_spirit() -> str:
    """Compose spirit.md from dome constants."""
    lines = [f"# {{SPIRIT_TITLE}}"]
    lines.append("")
    for title, content in SPIRIT_SECTIONS:
        lines.append(f"## {{title}}")
        lines.append("")
        lines.append(content.strip())
        lines.append("")
    return "\\n".join(lines)


def get_spirit_text() -> str:
    return render_spirit()


# ======================== {agent_id.upper()} DOME ========================


class {cls_name}(Dome):
    """{agent_id.capitalize()}'s self-dome — identity and operations."""

    dome_owner = "{agent_id}"
    agent_id = "{agent_id}"
    SELF_SURFACE = SelfSurface
    def __init__(self, *args, **kwargs):
        self.surface = SelfSurface(self)
        super().__init__(*args, **kwargs)
    def __getattr__(self, name):
        surface = self.__dict__.get("surface")
        if surface is not None and name in type(surface).__dict__:
            return getattr(surface, name)
        return super().__getattr__(name)
    def _register_builtins(self):
        super()._register_builtins()
        self.surface._register_builtins()
    def self_describe(self):
        return self.surface.self_describe()
    # The package reference is held through SelfSurface.
    # Keep generic self scenarios here; place domain-owned work in
    # separate domain domes. If you truly need extra self scenarios,
    # declare SELF_DOME_EXTRA_SCENARIOS = ["..."] explicitly.

    # Layer 1 — Identity Constants
    AGENT_CODE = {agent_data.get("code", "None  # TODO: assign unique code")}
    AGENT_COLOR = "{color}"
    AGENT_TEAMS = {teams!r}
    AGENT_CAPABILITIES = {{}}\n'''

        # Add register_scenarios with L3 required + L4 recommended stubs
        source += f'''
    def register_scenarios(self, argx=None):
        # Layer 3 — Required scenarios
        self.add_scenario("spirit.render", self._handle_spirit,
                          self.self_help("Render spirit.md from dome constants",
                                         "spirit is this agent's own imprint"))
        self.add_scenario("identity.constants", self._handle_identity,
                          self.self_help("Generate identity information",
                                         "identity data is owned by self"), read_only=True)
        self.add_scenario("do.doc", self._handle_doc,
                          self.self_help("Self-documentation",
                                         "self must explain its own surface"), read_only=True)
        self.add_scenario("address.describe", self._handle_route,
                          self.self_help("Describe callable address and inbox surface",
                                         "callers need the local address and inbox for this identity"), read_only=True)

        # Layer 4 — Recommended scenarios
        self.add_scenario("self.heartbeat", self._handle_heartbeat,
                          self.self_help("Periodic self-check",
                                         "ongoing self-monitoring belongs in self"), read_only=True)
        self.add_scenario("self.plan", self._handle_plan,
                          self.self_help("Current plan and status",
                                         "current commitments and state belong in self"), read_only=True)

    # ---- Layer 3 handlers ----

    async def _handle_spirit(self, app):
        """Render spirit.md + .claude/CLAUDE.md from dome constants."""
        spirit_md = render_spirit()
        paths = self._write_spirit(spirit_md)
        return Results.ok("spirit.md + CLAUDE.md rendered", data=paths)

    async def _handle_identity(self, app):
        """Identity query."""
        return Results.ok("{agent_id}", data={{
            "agent_id": "{agent_id}",
            "role": """{role}""",
            "color": "{color}",
            "teams": {teams!r},
        }})

    async def _handle_doc(self, app):
        """Self-documentation."""
        doc = "\\n".join([
            "# {agent_id} dome",
            "",
            "Self-dome for {agent_id}.",
            "",
            "## Scenarios",
            "",
        ] + [f"  {{name}}" for name in sorted(self._scenes.keys())] + [
            "",
            "## Responsibility",
            "",
            "Responsible sister: {agent_id}",
            "If this doc is insufficient, icomm.tell {agent_id} before reading code or bypassing the dome.",
            "",
            "Source: sol_mind_do.py",
            "Owner:  {agent_id}",
        ])
        self.logger.info(doc)
        return Results.ok("{agent_id} documentation", data={{
            "description": "Self-dome for {agent_id}",
            "scenarios": list(self._scenes.keys()),
            "doc": doc,
        }})

    async def _handle_route(self, app):
        """Callable address and inbox information."""
        return Results.ok("{agent_id} routing", data={{
            "agent_id": "{agent_id}",
            "accepts": ["<dome>/<scenario>"],
            "inbox": "sol_work/messages/transport/inbox.jsonl",
        }})

    # ---- Layer 4 handlers ----

    async def _handle_heartbeat(self, app):
        """Periodic self-check."""
        compliance = self.validate_compliance()
        status = "healthy" if compliance["compliant"] else "needs attention"
        return Results.ok(f"{agent_id}: {{status}}", data=compliance)

    async def _handle_plan(self, app):
        """Current plan and status."""
        return Results.ok("{agent_id} plan", data={{
            "plan": "No active plan",
            "status": "idle",
        }})


if __name__ == "__main__":
    from dome import Dome
    Dome.main()
'''

        # Write the file
        output_path = workspace / "sol_mind_do.py"
        dry_run = getattr(app.config, "dry_run", False)

        if output_path.exists() and not getattr(app.config, "force", False):
            return Results.fail(
                f"{output_path.name} already exists. Use --force to overwrite.",
                data={"path": str(output_path), "exists": True},
            )

        if dry_run:
            print(source)
            return Results.ok(
                f"Dry run: would write {output_path.name}",
                data={"path": str(output_path), "lines": source.count("\n")},
            )

        output_path.write_text(source, encoding="utf-8")
        return Results.ok(
            f"Scaffolded {output_path.name} (SelfDome schema v{SELF_DOME_SCHEMA_VERSION})",
            data={
                "path": str(output_path),
                "lines": source.count("\n"),
                "agent_id": agent_id,
                "class_name": cls_name,
                "layers": {
                    "L1": ["AGENT_CODE", "AGENT_COLOR", "AGENT_TEAMS", "AGENT_CAPABILITIES"],
                    "L2": ["render_spirit", "get_spirit_text"],
                    "L3": ["spirit.render", "identity.constants", "doc", "address.describe"],
                    "L4": ["self.heartbeat", "self.plan"],
                },
            },
        )

    async def handle_public_manifest(self, app):
        """Describe the package-only public surface contract."""
        manifest = self._public_manifest()
        self.logger.info(json.dumps(manifest, indent=2))
        return Results.ok("public package manifest", data=manifest)

    async def handle_public_stage(self, app):
        """Stage a package-only public tree."""
        out_dir = getattr(app.config, "out_dir", "") or self._public_out_default()
        force = bool(getattr(app.config, "force", False))
        try:
            data = self._copy_public_surface(Path(out_dir).expanduser(), force=force)
        except Exception as exc:
            return Results.fail(str(exc))
        self.logger.info(f"staged public surface: {data['target']}")
        return Results.ok("public surface staged", data=data)

    async def handle_public_scan(self, app):
        """Scan a staged public tree for blocked roots and private path strings."""
        out_dir = getattr(app.config, "out_dir", "") or self._public_out_default()
        root = Path(out_dir).expanduser()
        if not root.is_dir():
            return Results.fail(f"public surface not found: {root}")
        scan = self._scan_public_surface(root)
        if scan["ok"]:
            return Results.ok("public surface scan clean", data=scan)
        return Results.fail("public surface scan failed", data=scan)

    async def handle_public_prove(self, app):
        """Stage if needed, scan, build, install, and import the package-only surface."""
        out_dir = getattr(app.config, "out_dir", "") or self._public_out_default()
        root = Path(out_dir).expanduser()
        force = bool(getattr(app.config, "force", False))
        if force or not root.is_dir():
            try:
                self._copy_public_surface(root, force=force)
            except Exception as exc:
                return Results.fail(str(exc))
        proof = self._run_public_proof(root)
        if proof["ok"]:
            return Results.ok("public package proof passed", data=proof)
        return Results.fail(f"public package proof failed at {proof.get('stage')}", data=proof)

    async def handle_public_prepare(self, app):
        """Prepare a supervised package-only release dossier."""
        out_dir = getattr(app.config, "out_dir", "") or self._public_out_default()
        root = Path(out_dir).expanduser()
        force = bool(getattr(app.config, "force", False))
        dirty = self._source_public_dirty()
        if dirty:
            return Results.fail(
                "public source files must be committed before supervised prepare",
                data={"dirty": dirty, "public_include": list(self.PUBLIC_INCLUDE)},
            )
        if force or not root.is_dir():
            try:
                self._copy_public_surface(root, force=force)
            except Exception as exc:
                return Results.fail(str(exc))

        proof = self._run_public_proof(root)
        if not proof.get("ok"):
            return Results.fail(f"public package proof failed at {proof.get('stage')}", data=proof)

        commit = self._source_commit()
        surface_hash = self._public_surface_hash(root)
        review_dir = self._resolve_review_dir(root, getattr(app.config, "review_dir", "") or "")
        review_packet = self._write_review_packet(root, review_dir, commit, surface_hash)
        reviews = self._load_public_reviews(review_dir, commit, surface_hash)
        release = self._write_release_record(root, proof, reviews, review_packet, commit, surface_hash)
        data = {
            "ready": release["status"] == "ready",
            "release": release,
            "required_reviewers": list(self.PUBLIC_REVIEWERS),
            "next": (
                f"python sol_domain/dome_pkg/sol_dome_do.py -x pkg.public.publish --out_dir={root} "
                "--branch=public-package --dry_run"
            ),
        }
        if data["ready"]:
            return Results.ok("public package prepared and reviewer-approved", data=data)
        return Results.fail("public package prepared; reviewer GO evidence incomplete", data=data)

    async def handle_public_publish(self, app):
        """Publish a prepared package-only surface; push requires human approval."""
        out_dir = getattr(app.config, "out_dir", "") or self._public_out_default()
        root = Path(out_dir).expanduser()
        branch = getattr(app.config, "branch", "") or "public-package"
        commit_message = getattr(app.config, "commit_message", "") or "Publish dome package surface"
        dry_run = bool(getattr(app.config, "dry_run", False))
        push = bool(getattr(app.config, "push", False))
        human_approved = bool(getattr(app.config, "human_approved", False))
        remote = getattr(app.config, "remote", "") or "origin"
        remote_url = getattr(app.config, "remote_url", "") or ""

        try:
            result = self._publish_public_surface(
                root=root,
                branch=branch,
                commit_message=commit_message,
                dry_run=dry_run,
                push=push,
                human_approved=human_approved,
                remote=remote,
                remote_url=remote_url,
            )
        except Exception as exc:
            return Results.fail(str(exc))
        if result["ok"]:
            return Results.ok(f"public package publish {result['stage']}", data=result)
        return Results.fail(f"public package publish blocked at {result.get('stage')}", data=result)

    async def handle_public_branch(self, app):
        """Return the non-pushing command sequence for a package-only branch."""
        out_dir = getattr(app.config, "out_dir", "") or self._public_out_default()
        branch = getattr(app.config, "branch", "") or "public-package"
        commands = [
            f"python sol_domain/dome_pkg/sol_dome_do.py -x pkg.public.prepare --out_dir={out_dir} --force",
            "collect archer, archer-anti, sekker, and sekker-anti GO JSON files",
            f"python sol_domain/dome_pkg/sol_dome_do.py -x pkg.public.prepare --out_dir={out_dir}",
            f"python sol_domain/dome_pkg/sol_dome_do.py -x pkg.public.publish --out_dir={out_dir} --branch={branch} --dry_run",
            "after human approval only: add --push --human_approved --remote_url=<url>",
        ]
        data = {"branch": branch, "out_dir": out_dir, "commands": commands}
        self.logger.info("\n".join(commands))
        return Results.ok("package-only branch recipe", data=data)


class DomeDome(Dome):
    """The framework as a dome. Self-reflexive: a dome that knows about domes.

    Two scenario families:
      pkg.*  — introspection and management of the dome package (list,
               describe, verify, health, scaffold.self)
      cli.*  — management of the ``dome`` command-line launcher
               (install, uninstall — both idempotent)

    The CLI scenarios absorb what used to be ``sol_install_do.py``. The
    install logic lives in ``dome.bootstrap`` (pure stdlib) so it can
    also run before the dome package is importable:

        python3 -m dome.bootstrap install
    """
    dome_owner = "doment"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.handlers = _Handlers(self)

    def register_scenarios(self, argx=None):
        # ─── pkg.* — package introspection ────────────────────────────
        self.add_scenario("pkg.list", self.handlers.handle_list,
                          "List all domes in the workspace (use --verbose for metadata)",
                          read_only=True)
        self.add_scenario("pkg.describe", self.handlers.handle_describe,
                          "Describe one dome's capabilities (--target=X)",
                          read_only=True)
        self.add_scenario("pkg.verify", self.handlers.handle_verify,
                          "Verify one dome's integrity (--target=X)",
                          read_only=True)
        self.add_scenario("pkg.health", self.handlers.handle_health,
                          "Framework-wide health roll-up across all domes",
                          read_only=True)
        self.add_scenario("pkg.scaffold.self", self.handlers.handle_scaffold_self,
                          "Generate a compliant SelfDome from agent.yaml")
        self.add_scenario("pkg.public.manifest", self.handlers.handle_public_manifest,
                          "Describe the package-only public surface contract",
                          read_only=True)
        self.add_scenario("pkg.public.stage", self.handlers.handle_public_stage,
                          "Stage a package-only public tree (--out_dir=PATH [--force])")
        self.add_scenario("pkg.public.scan", self.handlers.handle_public_scan,
                          "Scan a staged public tree for blocked roots/private paths",
                          read_only=True)
        self.add_scenario("pkg.public.prove", self.handlers.handle_public_prove,
                          "Stage if needed, scan, build, install, and import the public package")
        self.add_scenario("pkg.public.prepare", self.handlers.handle_public_prepare,
                          "Prepare supervised package-only release evidence with Archer/Sekker gates")
        self.add_scenario("pkg.public.publish", self.handlers.handle_public_publish,
                          "Publish a prepared package-only surface; push requires human approval")
        self.add_scenario("pkg.public.branch", self.handlers.handle_public_branch,
                          "Show non-pushing commands for a package-only publication branch",
                          read_only=True)

        # ─── cli.* — CLI launcher management ──────────────────────────
        # Lazy import: works both as a package (``from dome.bootstrap
        # import ...``) and when sol_dome_do.py is invoked directly.
        def _bootstrap():
            try:
                from dome.bootstrap import install, uninstall
            except ImportError:
                # Running this module directly from its file path —
                # dome package may not be on sys.path yet. Fall back to
                # loading bootstrap.py by relative path.
                import importlib.util
                bs_path = Path(__file__).resolve().parent / "bootstrap.py"
                spec = importlib.util.spec_from_file_location("_bootstrap", bs_path)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                install = mod.install
                uninstall = mod.uninstall
            return install, uninstall

        async def _handle_cli_install(app):
            install, _ = _bootstrap()
            dry = bool(getattr(app.config, "dry_run", False))
            result = install(dry_run=dry)
            tag = "OK" if result["success"] else "FAIL"
            self.logger.info(f"  {tag}: {result['message']}")
            for a in result.get("actions", []):
                self.logger.info(f"    {a}")
            if result["success"]:
                return Results.ok(result["message"], data=result)
            return Results.fail(result["message"], data=result)

        async def _handle_cli_uninstall(app):
            _, uninstall = _bootstrap()
            dry = bool(getattr(app.config, "dry_run", False))
            result = uninstall(dry_run=dry)
            tag = "OK" if result["success"] else "FAIL"
            self.logger.info(f"  {tag}: {result['message']}")
            if result["success"]:
                return Results.ok(result["message"], data=result)
            return Results.fail(result["message"], data=result)

        self.add_scenario(
            "cli.install", _handle_cli_install,
            "Install the dome CLI command (idempotent; probes state, acts if needed, verifies)",
        )
        self.add_scenario(
            "cli.uninstall", _handle_cli_uninstall,
            "Remove the dome CLI command from PATH (leaves non-ours files alone)",
        )

    def register_args(self, argx=None):
        self.add_arg("target", {"type": "string", "default": "", "help": "Dome to target (name or path)"})
        self.add_arg("base_dir", {"type": "string", "default": str(Path(__file__).resolve().parents[2]), "help": "Base directory for dome discovery"})
        self.add_arg("force", {"type": "bool", "default": False, "help": "Overwrite existing self dome"})
        self.add_arg("dry_run", {"type": "bool", "default": False, "help": "Print generated code without writing, or dry-run the install/uninstall"})
        self.add_arg("out_dir", {"type": "string", "default": "", "help": "Output directory for pkg.public.* scenarios (default: the mentspace's _tmp/dome-public-surface)"})
        self.add_arg("branch", {"type": "string", "default": "public-package", "help": "Package-only branch name for pkg.public.branch"})
        self.add_arg("review_dir", {"type": "string", "default": "", "help": "Directory containing reviewer GO JSON files for pkg.public.prepare"})
        self.add_arg("commit_message", {"type": "string", "default": "Publish dome package surface", "help": "Commit message for pkg.public.publish"})
        self.add_arg("remote", {"type": "string", "default": "origin", "help": "Git remote name for pkg.public.publish --push"})
        self.add_arg("remote_url", {"type": "string", "default": "", "help": "Git remote URL for pkg.public.publish --push"})
        self.add_arg("push", {"type": "bool", "default": False, "help": "Push the package branch after local publish gates pass"})
        self.add_arg("human_approved", {"type": "bool", "default": False, "help": "Required with --push to confirm human publication approval"})


# ============================== MAIN ==============================

if __name__ == "__main__":
    # Explicit: DomeDome is the runnable dome in this file.
    # Dome.main() would pick DomainDome alphabetically, which is a base class.
    sys.exit(DomeDome().run())

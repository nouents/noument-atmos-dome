"""bootstrap.py — dome CLI install logic, pure stdlib.

Called from two places:
  1. Standalone: `python3 -m dome.bootstrap install` (pre-install-time)
  2. Dome scenario: `dome cli.install` → delegates here

Kept free of dome imports so it works in a blank environment before the
dome package is usable. Idempotent: running install when already
installed is a no-op that verifies state and reports.

Public API:
    install(dry_run=False) -> dict     idempotent install (verify+act+verify)
    uninstall(dry_run=False) -> dict   remove sol/dome launchers from PATH
    status() -> dict                   read-only state probe (subset of install)
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Optional


# ──────────────────────────────── CONSTANTS ────────────────────────────────

MIN_PYTHON = (3, 10)

# Launcher sources live at doment/sol_domain/bin/{sol,dome}.
_DOMAIN_ROOT = Path(__file__).resolve().parent.parent
_REPO_ROOT = _DOMAIN_ROOT.parent
_SOL_BIN = _DOMAIN_ROOT / "bin"
CLI_SOURCES: Dict[str, Path] = {
    "dome": _SOL_BIN / "dome",   # primary command
    "sol":  _SOL_BIN / "sol",    # synonym (keeps muscle memory)
}

# Preferred install targets, first writable one on PATH wins.
INSTALL_TARGETS: List[Path] = [
    Path.home() / ".local" / "bin",
    Path("/usr/local/bin"),
]

# Launcher scripts carry one of these identifiers so we can tell "ours"
# from "theirs". Multiple accepted because launcher phrasing has evolved
# across generations and we want to recognise any of our own prior
# launchers. Add to the tuple, never remove — backward recognition is
# what lets idempotent install handle upgrades from older installs.
_FINGERPRINTS = (
    "launcher alias for dome scenario invocation",   # current (sol_domain/bin/*)
    "invoke any dome scenario by short reference",    # legacy sol
    "resolve_workspace",                              # very old
)


# ──────────────────────────── INTERNAL HELPERS ─────────────────────────────

def _is_writable_dir(p: Path) -> bool:
    if p.is_dir():
        return os.access(p, os.W_OK)
    try:
        p.mkdir(parents=True, exist_ok=True)
        return True
    except OSError:
        return False


def _find_install_target() -> Optional[Path]:
    path_dirs = set(os.environ.get("PATH", "").split(os.pathsep))
    for target in INSTALL_TARGETS:
        if str(target) in path_dirs and _is_writable_dir(target):
            return target
    return None


def _is_ours(path: Path) -> bool:
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return False
    return any(fp in text for fp in _FINGERPRINTS)


def _find_cli(name: str) -> Optional[Path]:
    found = shutil.which(name)
    return Path(found).resolve() if found else None


# ──────────────────────────────── STATUS ───────────────────────────────────

def status() -> Dict[str, object]:
    """Read-only state probe. Returns structured dict; does not modify."""
    checks: List[Dict[str, object]] = []

    # Python version
    v = sys.version_info[:2]
    checks.append({
        "name": "python_version",
        "ok": v >= MIN_PYTHON,
        "detail": f"Python {v[0]}.{v[1]}",
        "hint": "" if v >= MIN_PYTHON else f"Requires Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+",
    })

    # Launcher sources present in the repo
    missing_src = [n for n, p in CLI_SOURCES.items() if not p.is_file()]
    checks.append({
        "name": "cli_sources",
        "ok": not missing_src,
        "detail": "; ".join(f"{n}={p}" for n, p in CLI_SOURCES.items()),
        "hint": "" if not missing_src else f"Missing: {', '.join(missing_src)}",
    })

    # Writable PATH target available
    target = _find_install_target()
    checks.append({
        "name": "install_target",
        "ok": target is not None,
        "detail": str(target) if target else "none writable",
        "hint": "" if target else f"Add {INSTALL_TARGETS[0]} to PATH",
    })

    # Launchers on PATH and fingerprinted as ours
    details, missing, foreign = [], [], []
    for name in CLI_SOURCES:
        path = _find_cli(name)
        if path is None:
            missing.append(name)
        elif not _is_ours(path):
            foreign.append(f"{name}={path}")
        else:
            details.append(f"{name}={path}")
    checks.append({
        "name": "cli_on_path",
        "ok": not missing and not foreign,
        "detail": "; ".join(details) if details else "none installed",
        "hint": (
            f"Missing: {', '.join(missing)}" if missing else
            f"Non-ours: {', '.join(foreign)}" if foreign else ""
        ),
    })

    all_ok = all(c["ok"] for c in checks)
    return {
        "ok": all_ok,
        "installed": all_ok,
        "checks": checks,
        "sources": {n: str(p) for n, p in CLI_SOURCES.items()},
        "target": str(_find_install_target() or ""),
    }


# ──────────────────────────────── INSTALL ──────────────────────────────────

def install(dry_run: bool = False) -> Dict[str, object]:
    """Idempotent install. Runs a pre-flight state probe, installs any
    missing launcher, and runs a post-install verification. If everything
    is already correctly installed, reports that with `changed=False`.
    """
    pre = status()
    pre_checks = {c["name"]: c for c in pre["checks"]}

    # Gate on critical pre-flight
    if not pre_checks["python_version"]["ok"]:
        return {
            "success": False,
            "changed": False,
            "message": "Python version gate failed",
            "detail": pre_checks["python_version"],
        }
    if not pre_checks["cli_sources"]["ok"]:
        return {
            "success": False,
            "changed": False,
            "message": "Launcher source files missing",
            "detail": pre_checks["cli_sources"],
        }
    target = _find_install_target()
    if not target:
        tried = ", ".join(str(t) for t in INSTALL_TARGETS)
        return {
            "success": False,
            "changed": False,
            "message": f"No writable PATH directory. Tried: {tried}",
        }

    target.mkdir(parents=True, exist_ok=True)
    actions: List[str] = []
    changed = False

    for name, source in CLI_SOURCES.items():
        link = target / name
        if link.is_symlink() and link.resolve() == source.resolve():
            actions.append(f"{link}→{source} (already)")
            continue
        if link.exists() or link.is_symlink():
            if not _is_ours(link):
                return {
                    "success": False,
                    "changed": changed,
                    "message": (f"Non-ours '{name}' at {link}. "
                                "Remove it first or use uninstall."),
                }
            if dry_run:
                actions.append(f"[dry-run] replace {link}")
                continue
            link.unlink()
        if dry_run:
            actions.append(f"[dry-run] {link}→{source}")
            continue
        try:
            link.symlink_to(source)
        except OSError as e:
            return {"success": False, "changed": changed,
                    "message": f"symlink failed for {name}: {e}"}
        try:
            source.chmod(0o755)
        except OSError:
            pass
        actions.append(f"{link}→{source}")
        changed = True

    post = status()
    return {
        "success": post["ok"],
        "changed": changed,
        "message": (
            "Already installed; no changes" if not changed else
            f"Installed {len(CLI_SOURCES)} launcher(s)"
        ),
        "actions": actions,
        "paths": [str(target / n) for n in CLI_SOURCES],
        "post_status": post,
    }


# ─────────────────────────────── UNINSTALL ─────────────────────────────────

def uninstall(dry_run: bool = False) -> Dict[str, object]:
    """Remove our launchers from PATH. Leaves non-ours files alone."""
    path_dirs = os.environ.get("PATH", "").split(os.pathsep)
    removed: List[str] = []
    skipped: List[str] = []
    found_any = False

    for dir_str in path_dirs:
        for name, source in CLI_SOURCES.items():
            cli = Path(dir_str) / name
            if not cli.exists() and not cli.is_symlink():
                continue
            found_any = True
            is_our_symlink = (cli.is_symlink()
                              and cli.resolve() == source.resolve())
            is_our_copy = not cli.is_symlink() and _is_ours(cli)
            if is_our_symlink or is_our_copy:
                if dry_run:
                    removed.append(f"[dry-run] {cli}")
                else:
                    cli.unlink()
                    removed.append(str(cli))
            else:
                skipped.append(str(cli))

    if not found_any:
        return {"success": True, "changed": False,
                "message": "Nothing to remove"}
    msg_parts = []
    if removed:
        msg_parts.append(f"Removed: {', '.join(removed)}")
    if skipped:
        msg_parts.append(f"Skipped (not ours): {', '.join(skipped)}")
    return {
        "success": True,
        "changed": bool(removed),
        "message": "; ".join(msg_parts) if msg_parts else "Nothing to remove",
        "removed": removed,
        "skipped": skipped,
    }


# ─────────────────────────────── STANDALONE ────────────────────────────────

def _standalone_main(argv: List[str]) -> int:
    """Entry point for `python3 -m dome.bootstrap <command>`.

    Zero dome imports — runs from a blank environment.
    """
    dry_run = "--dry-run" in argv or "--dry_run" in argv
    argv = [a for a in argv if a not in ("--dry-run", "--dry_run")]

    if not argv or argv[0] in ("-h", "--help", "help"):
        print("Usage: python3 -m dome.bootstrap <status|install|uninstall> [--dry-run]")
        return 1
    cmd = argv[0]

    if cmd == "status":
        s = status()
        for c in s["checks"]:
            icon = "PASS" if c["ok"] else "FAIL"
            hint = f"  [hint: {c['hint']}]" if c["hint"] else ""
            print(f"  [{icon}] {c['name']}: {c['detail']}{hint}")
        print(f"\n  installed: {s['installed']}")
        return 0 if s["ok"] else 1

    if cmd == "install":
        result = install(dry_run=dry_run)
        tag = "OK" if result["success"] else "FAIL"
        print(f"  {tag}: {result['message']}")
        for action in result.get("actions", []):
            print(f"    {action}")
        return 0 if result["success"] else 1

    if cmd == "uninstall":
        result = uninstall(dry_run=dry_run)
        tag = "OK" if result["success"] else "FAIL"
        print(f"  {tag}: {result['message']}")
        return 0 if result["success"] else 1

    print(f"Unknown command: {cmd}")
    return 1


if __name__ == "__main__":
    raise SystemExit(_standalone_main(sys.argv[1:]))

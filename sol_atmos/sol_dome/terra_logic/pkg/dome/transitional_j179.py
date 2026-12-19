"""J179 transitional bindings — DECLARED, and removed when the fleet walk of their consumers is zero.

Two kinds live here, out of the class files so the class carries none of the names it no longer owns:

1. ICRON NAMES (W1): `from dome import Tar, Cycle, ...` for a file that has not repointed yet resolves to the
   owner's lib (work/wserv icron), loaded by path from the RUNNING ment's tree.
2. RETIRED METHODS (W2 3.2): a dome that still calls `self.ensure_tar_endpoints()` / `self.add_tar(...)` or reads
   `self.tar_specs` without subclassing `TarDomeMixin` gets the mixin's member bound onto her instance, plus one
   stderr line naming the patch. The class itself has no daemon on it (contract A5); nobody has to touch her
   tree to keep her running; she repoints on her own signal.

The mentspace root is DOME_MENTSPACE_ROOT (set by the launcher); the fallback is the resolved location of this
package, which is the custodian's tree — correct for the custodian and for every mirror, since the lib is the
same file through the entangled symlink.
"""
from __future__ import annotations

import importlib.util
import os
import sys
from typing import Optional
import types
from pathlib import Path

_ICRON_NAMES = (
    "Tar", "TarDaemon", "TarLoop", "TarRunner", "Cycle",
    "Trip", "TripEngine", "TripRegistry", "SceneType", "Playbill", "Trips",
    "Job", "CronScheduler", "next_cron_time", "compute_next_run", "format_duration", "format_schedule",
)

_TAR_MEMBERS = ("get_tar_specs", "get_tar_intervals", "register_tars", "add_tar", "list_tars",
                "make_tar_daemon", "ensure_tar_endpoints", "_collect_tar_kwargs", "tar_state_dir",
                "_tar_registry", "_tar_intervals", "_tar_endpoints_registered")
_TAR_CLASS_VARS = {"tar_specs": {}, "auto_tar_endpoints": False, "tar_schedule_specs": {}, "tar_extra_args": {}}

_ICRON_REL = Path("sol_common") / "sol_ccron" / "terra_logic" / "lib" / "icron"
_warned: set = set()


def _world_writable(path: Path) -> Optional[bool]:
    """True when every account may write `path`; None when it does not exist; True when its mode is unreadable.
    (The rule of resolve._world_writable, inlined: this module also loads flat, beside the class.)"""
    try:
        return bool(os.stat(path).st_mode & 0o002)
    except FileNotFoundError:
        return None
    except OSError:
        return True


def _is_mentspace(candidate: Path) -> bool:
    """A mentspace root is the directory that owns a sol_work dimension -- one no other account can write, since
    the tree found here is the one whose files load (T7880)."""
    try:
        return (candidate / "sol_work").is_dir() and _world_writable(candidate / "sol_work") is False
    except OSError:
        return False


def _ascend_to_mentspace(start: Path) -> Optional[Path]:
    """Walk up from `start` to the first mentspace root, LEXICALLY, ending at the first world-writable ancestor.

    os.path.abspath normalises without following symlinks, and that is the
    whole point: the shared framework tree is reached through a symlink in
    every sharing mentspace, so resolving is precisely the step that loses the
    tree the caller is standing in.

    A directory every account can write belongs to no tree in particular, and
    neither does anything above it, so the walk stops there (T7880).
    """
    try:
        here = Path(os.path.abspath(str(start)))
    except OSError:
        return None
    for candidate in (here, *here.parents):
        shared = _world_writable(candidate)
        if shared is None:
            continue
        if shared:
            return None
        if _is_mentspace(candidate):
            return candidate
    return None


def mentspace_root() -> Path:
    """The mentspace a dome call belongs to -- the STANDING tree, never the
    framework's.

    THE DEFECT THIS FIXES (clawent, msg-20260916-231732-clawent-5936,
    2026-09-16). Standing in her own mentspace she invoked a posts dome
    directly and it answered 17 -- noument's record count -- with success and
    no warning. Her first symptom was "no post matching POST113", which reads
    as a missing record and is in fact a lookup in another ment's tree.

    The fallback was Path(__file__).resolve().parents[5]. `sol_atmos` is a
    symlink to the custodian's shared sol_atmos in every sharing mentspace, so this file is
    literally noument's file (measured: same inode), and .resolve() followed
    that symlink out of the caller's tree. Every sharing mentspace therefore
    anchored to noument whenever DOME_MENTSPACE_ROOT was unset -- a surface
    reporting something true about the wrong subject.

    The anchor is taken from the dome that was INVOKED, because that is what
    names whose dome it is: the entrypoint script first (D163 allows either
    the mentspace root or the dome root as the working directory, and the
    script path answers for both), then the working directory for `python -c`
    and REPL callers where __main__ carries no file. The framework-relative
    value survives only as a last resort, and reaching it now means the caller
    is standing outside every mentspace.
    """
    standing = standing_mentspace_root()
    if standing is not None:
        return standing
    return Path(__file__).resolve().parents[5]


def standing_mentspace_root() -> Optional[Path]:
    """The mentspace the CALLER is standing in, or None if it cannot be told.

    Ruled by the operator 2026-09-16 ("keep it as discussed and it should be
    for all"): the standing tree anchors a dome call for EVERY dome, not only
    where the logic facet happens to be local. clawent measured why -- 13 of
    her 13 work domes have a canon-symlinked logic facet, so for her the
    shared-logic case IS the normal case.

    Precedence: the launcher's explicit anchor, then the entrypoint the caller
    actually named, then the working directory. Every step is LEXICAL --
    resolving symlinks is the operation that destroys the answer.

    Returns None rather than guessing, so each caller owns its own last
    resort; a None here means the caller is standing outside every mentspace.
    """
    env = os.environ.get("DOME_MENTSPACE_ROOT")
    if env and (Path(env) / "sol_work").is_dir():
        return Path(env)

    main = sys.modules.get("__main__")
    entry = getattr(main, "__file__", None) if main is not None else None
    if entry:
        found = _ascend_to_mentspace(Path(entry).parent)
        if found is not None:
            return found

    try:
        return _ascend_to_mentspace(Path.cwd())
    except OSError:
        return None


def load_icron():
    """The owner's icron package, loaded by path and cached — the same object the repointed consumers load."""
    cached = sys.modules.get("_j179_icron")
    if cached is not None and hasattr(cached, "Tar"):
        return cached
    lib = mentspace_root() / _ICRON_REL / "__init__.py"
    if not lib.is_file():
        raise ImportError(f"the execution primitives left the dome runtime (J179 W1); owner lib not reachable: {lib}")
    spec = importlib.util.spec_from_file_location("_j179_icron", str(lib), submodule_search_locations=[str(lib.parent)])
    mod = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("_j179_icron", mod)
    spec.loader.exec_module(mod)
    return mod


def load_tar_mixin():
    """TarDomeMixin from the owner's lib (work/wserv icron/tar_dome.py), loaded by path and cached."""
    cached = sys.modules.get("_j179_tar_dome")
    if cached is not None and hasattr(cached, "TarDomeMixin"):
        return cached.TarDomeMixin
    path = mentspace_root() / _ICRON_REL / "tar_dome.py"
    if not path.is_file():
        raise AttributeError(f"the tar surface left the dome class (J179 W2 3.2); owner lib not reachable: {path}")
    load_icron()   # tar_dome imports its sibling `.tar`; give the package a home first
    spec = importlib.util.spec_from_file_location("_j179_tar_dome", str(path))
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "_j179_icron"
    sys.modules["_j179_tar_dome"] = mod
    spec.loader.exec_module(mod)
    return mod.TarDomeMixin


def is_tar_member(name: str) -> bool:
    return name in _TAR_MEMBERS or name in _TAR_CLASS_VARS


def bind_tar_member(dome, name: str):
    """Bind one tar member of the mixin onto a dome instance that did not subclass it (transitional)."""
    if name in _TAR_CLASS_VARS:
        return _TAR_CLASS_VARS[name]
    mixin = load_tar_mixin()
    key = type(dome).__name__
    if key not in _warned:
        _warned.add(key)
        print(f"dome: {key} uses {name} without subclassing TarDomeMixin — the tar surface left the dome class "
              f"in 3.0.0 (J179 W2 3.2). Add the mixin to your bases from your own tree: load "
              f"sol_common/sol_ccron/terra_logic/lib/icron/tar_dome.py by path and `class {key}(TarDomeMixin, ...)`. "
              f"This transitional binding is removed when no dome depends on it.", file=sys.stderr)
    member = inspect_member(mixin, name)
    if isinstance(member, property):
        return member.__get__(dome, type(dome))
    if isinstance(member, staticmethod):
        return member.__func__
    if callable(member):
        return types.MethodType(member, dome)
    return member


def inspect_member(mixin, name: str):
    for klass in mixin.__mro__:
        if name in klass.__dict__:
            return klass.__dict__[name]
    raise AttributeError(name)


# ---- J179 W3 4.2: two owner PACKAGES the runtime no longer carries a directory for ------------------------------
# cognition left for the mind umbrella's lib and rhythm for common/rhythms in W1; each kept a shim DIRECTORY inside
# the runtime so `from dome.cognition.focus import X` and `from dome import CognitiveSelfDome` kept resolving. A
# directory is a file the minimum-runtime count sees (step 4.2 counts recursively), and both shims stated their own
# removal condition — the last HEAD importer of each has landed, measured. So the directories go and the SPELLINGS
# stay: the owner's package is loaded by path and registered under the old name, which is the same mechanism the
# icron names use. Removed when the fleet walk of these spellings is zero.
_OWNER_PACKAGES = {
    "cognition": Path("sol_mind") / "terra_logic" / "lib" / "cognition",
    # rhythm's owner is a MODULE, not a package: rhythm_handlers.py. Measured from the shim it replaces, which
    # loaded exactly that file — writing the package path here would have produced an ImportError naming a
    # directory that never existed.
    # "rhythm" entry removed: sol_rhythms dissolved into ccron (T4231) and
    # rhythm_handlers.py has no successor module — a compat import must fail
    # as unknown, not resolve to a dead path.
}


def owner_package_names() -> tuple:
    return tuple(_OWNER_PACKAGES)


def load_owner_package(name: str):
    """The owner's package for a spelling the runtime no longer holds, registered as `dome.<name>`.

    submodule_search_locations is what makes `dome.cognition.focus` resolve afterwards: the registered module
    carries the OWNER's directory as its search path, so the submodule import finds the owner's real files rather
    than a copy. One load, one object — a shim that re-executed the source under its own name would hand two
    callers two different classes of the same name.
    """
    key = f"_j179_owner_{name}"
    cached = sys.modules.get(key)
    if cached is not None:
        return cached
    rel = _OWNER_PACKAGES.get(name)
    if rel is None:
        raise ImportError(f"no owner package is declared for the spelling dome.{name}")
    target = mentspace_root() / rel
    is_package = target.is_dir()
    init = (target / "__init__.py") if is_package else target
    if not init.is_file():
        raise ImportError(f"dome.{name} left the runtime (J179 W1); the owner's lib is not reachable: {init}")
    spec = importlib.util.spec_from_file_location(
        key, str(init), submodule_search_locations=[str(target)] if is_package else None)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    sys.modules.setdefault(f"dome.{name}", mod)
    spec.loader.exec_module(mod)
    return mod

# ---- J179 A3: the fleet's geography lives HERE, not in the class -------------------------------------
# The class must know no path (A3: mentspace-blind, no sol_ reference). These two maps are the only reason
# it did: names that left the runtime in W2, and the six blocks that left for their owners under A6. Both
# are transitional by construction — each entry exists until the fleet walk of that spelling is zero — so
# this module is where they belong, and when it goes they go with it.
J179_RETIRED = {
    "DomeDome": ("sol_atmos/sol_dome/terra_logic/lib/dome_dome.py", "DomeDome"),
    "Stream": ("sol_common/sol_events/terra_logic/lib/stream.py", "Stream"),
    "ENTRY_TYPES": ("sol_common/sol_events/terra_logic/lib/stream.py", "ENTRY_TYPES"),
    "Watcher": ("sol_work/sol_messages/terra_logic/lib/watcher.py", "Watcher"),
    "is_external_origin_guarded": ("sol_work/sol_messages/terra_logic/lib/inbox.py", "is_external_origin_guarded"),
    "inbox_send": ("sol_work/sol_messages/terra_logic/lib/inbox.py", "inbox_send"),
    "inbox_read": ("sol_work/sol_messages/terra_logic/lib/inbox.py", "inbox_read"),
    "inbox_path": ("sol_work/sol_messages/terra_logic/lib/inbox.py", "inbox_path"),
    "resolve_spirit_path": ("sol_common/sol_collective/terra_logic/lib/spirit_utils.py", "resolve_spirit_path"),
    "assemble_knowledge": ("sol domain/knowmem (call it; the runtime carries no readers)", "assemble_knowledge"),
    "cc_settings": ("sol common/settings (call it)", "cc_settings"),
    "AuditEngine": ("sol_domain/sol_framework/terra_logic/lib/audit/__init__.py", "AuditEngine"),
    "AuditContext": ("sol_work/sol_tasks/terra_logic/lib/vtr/__init__.py", "AuditContext"),
    "audit_vtr_task_bindings": ("sol_work/sol_tasks/terra_logic/lib/vtr/__init__.py", "audit_vtr_task_bindings"),
    "SkillGenerator": ("sol_common/sol_projection/terra_logic/lib/introspection.py", "SkillGenerator"),
    "InlineProjector": ("sol_common/sol_projection/terra_logic/lib/introspection.py", "InlineProjector"),
    "HookGenerator": ("sol_common/sol_projection/terra_logic/lib/introspection.py", "HookGenerator"),
    "PluginGenerator": ("sol_common/sol_projection/terra_logic/lib/introspection.py", "PluginGenerator"),
    "DomeIntrospector": ("sol_common/sol_projection/terra_logic/lib/introspection.py", "DomeIntrospector"),
    "ProjectService": ("sol_common/sol_projection/terra_logic/lib/introspection.py", "ProjectService"),
}
A6_OWNERS = {
    "errors": "sol_atmos/sol_dome/terra_logic/lib/errors.py",
    "handlers": "sol_atmos/sol_dome/terra_logic/lib/handlers.py",
    "umbrella": "sol_atmos/sol_dome/terra_logic/lib/umbrella.py",
    "self_schema": "sol_mind/terra_logic/lib/self_schema.py",
    "_migration": "sol_mind/terra_logic/lib/_migration.py",
    "identity_store": "sol_mind/terra_logic/lib/identity_store.py",
}


def transitional_lib_dir():
    """The directory the package adds to its own __path__ so four re-homed spellings still import.

    The class used to compute this, which meant the class named sol_atmos and sol_common to find it. It is
    the same mentspace resolution this module already does for icron; asking once, here, keeps the class
    blind."""
    d = mentspace_root() / 'sol_atmos' / 'sol_dome' / 'terra_logic' / 'lib' / 'transitional'
    return d if d.is_dir() else None

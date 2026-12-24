from __future__ import annotations

# The framework's version, recorded rather than invented: all 98 domes in this
# tree already declare `# requires: dome>=2.0` in their dome:meta header, so 2.x
# is what consumers have been asserting. Until 2026-09-03 nothing in the package
# stated it -- 46 sisters depended on an artifact with no nameable version, and
# `pip show`/`importlib.metadata` had nothing to answer with.
#
# SINGLE SOURCE: pyproject.toml reads this attribute via
# [tool.setuptools.dynamic]; do not restate the number there. Two copies of a
# version is how a package starts lying about which one is installed.
__version__ = "3.0.0"  # J179 W1b: the organ modules left; a dome may pin


import os
import stat
import sys
from pathlib import Path

# T12278: a git READ (status, a diff that refreshes the index) takes the shared .git/index.lock unless this is 0, and
# a read killed while it holds the lock leaves it behind for every other seat of the ment (T12177). Every dome imports
# this package, so the process and every child it starts inherit it. A value the caller already set is kept.
os.environ.setdefault("GIT_OPTIONAL_LOCKS", "0")

# The shell/launcher boundary sets this before Python starts, which also covers
# this package's own __init__. Keep the same derivation here so dynamic imports
# cannot place any submodule bytecode in the shared physical package.
def _default_pycache_prefix() -> "str | None":
    # The account's own cache directory (T7880, G3-7; DEC141). Python loads bytecode from its prefix as well as
    # writing it there, so the prefix is never a mentspace, the solar root or the temp root, each of which other
    # writers can reach; it is used only when this account owns it and no other account can write it, and otherwise
    # there is no prefix. The same rule as resolve._account_pycache_dir, inlined because this runs before any
    # submodule may be imported.
    base = os.environ.get("XDG_CACHE_HOME") or str(
        Path.home() / ("Library/Caches" if sys.platform == "darwin" else ".cache"))
    cache = Path(base).expanduser() / "sol-pycache"
    try:
        cache.mkdir(mode=0o700, parents=True, exist_ok=True)
        st = os.lstat(cache)
    except OSError:
        return None
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o022:
        return None
    return str(cache)


_PYCACHE_PREFIX = os.environ.get("PYTHONPYCACHEPREFIX") or _default_pycache_prefix()
if _PYCACHE_PREFIX:
    os.environ["PYTHONPYCACHEPREFIX"] = _PYCACHE_PREFIX
    sys.pycache_prefix = _PYCACHE_PREFIX
else:
    # No cache this account alone can write: write no bytecode rather than write it where others can.
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    sys.dont_write_bytecode = True

# (the class is defined below — one file, one spelling; J179 W2 3.4)
# J043 P1 DOM-D4 — substrate-driven discovery primitives (J040 canonical).
pass  # umbrella folded into this module (J179 W3 4.2)
# J043 P3 — cognitive metabolism (per noument N4010 ratification 2026-05-15).
# J179 W1 (DEC107 §3): cognition LEFT the runtime for the mind umbrella's lib. This block now imports the
# TRANSITIONAL SHIM beside it, and exists only to keep HEAD's mind umbrella (`from dome import
# CognitiveSelfDome`) importing until her repointed copy is committed; it goes with the shim.
# Wrapped per sekker-anti red-team MEDIUM-6: if cognition import fails,
# the rest of dome_pkg (SelfDome / DomainDome / WorkDome / discovery) stays
# reachable. Otherwise doment can't load her own self-dome to debug the
# canonical cognition bug she just authored (bootstrapping deadlock).
# J179 W3 4.2: the cognition re-export block left with its shim directory. The six names it published
# (Boundary, Event, EVENTS, CognitionMixin, CognitiveSelfDome, RhythmScheduler) are served on demand by
# __getattr__ from the OWNER's lib, so `from dome import CognitiveSelfDome` still answers and no directory
# stands here for it. Removed when the fleet walk of those spellings is zero.

# ── Icron (internal execution primitives) ─────────────────────────
# Library classes for the icron dome (cron / tar / trip). Unified dome
# surface at sol_icron_do.py with cron.*, tar.*, trip.* scenarios. The
# _icron/ subpackage is private — its modules are library-only and
# intentionally not discoverable as flat `*_do.py` domes. Library classes
# re-exported from this package-level __init__.py so caller imports
# (`from dome import Tar`, etc.) keep working unchanged.
#
# Consolidation 2026-04-23 (MIGRATIONS[8]): merged cron / iserv / tars /
# trip four domes into a single icron dome. Old dome classes (CronDome,
# TarsDome, IservDome alias, TripDome) retired. Name follows `i*`
# framework-internal convention (icomm / iserv / ivey / idist / icron).
# J179 W1 (DEC107 §3): the execution primitives LEFT the runtime for
# sol_common/sol_ccron/terra_logic/lib/icron/ — a daemon is a service, not the dome class. Consumers load that
# package by path from their own sol_work, which is entangled in every mentspace.
# The names below are re-exported through the TRANSITIONAL SHIM at ._icron for ments who have not yet landed the
# repoint (ntent's four own-facet files, which the D162 lane refuses by design — conveyed to her). Both go when
# the fleet walk is zero.
# TRANSITIONAL (J179 W1, DEC107 §3): the execution primitives LEFT the runtime for
# sol_common/sol_ccron/terra_logic/lib/icron/ — a daemon is a service, not the dome class. This block resolves
# their names for a ment who has NOT yet landed the repoint. Four of ntent's files are own-facet domain logic,
# which the D162 custodial lane refuses by design (d162_facet_not_canon); that refusal converts to CONVEYANCE,
# so the patch is hers to apply and this block keeps her domes alive until she does. Delete it when the fleet
# walk is zero — it is the only place to delete.
#
# LAZY, for a measured reason: a consumer's own loader registers "_j179_icron" in sys.modules BEFORE executing
# it, the library then imports `dome`, and an eager binding here read that half-initialised module and raised
# AttributeError (sysent's tar_health, 2026-09-04). Resolving on first attribute access lets the circular
# import settle, and a caller that never touches these names pays nothing.
#
# TOLERANT BY CONTRACT, not by caution: condition A2 says the class RUNS ALONE, so importing `dome` must not
# require a mentspace around it. With no owner lib reachable, these names are simply absent.
# J179 W1 transitional: the execution primitives' names resolve to the owner's lib (see transitional_j179.py).
# Loaded LAZILY: the minimum package derived from this one carries no transitional module and must still run alone
# (contract A2); a package without it simply has no transitional names.
# The namespaces the framework registers for itself in every dome (do.help, do.list, do.scenarios, do.print): a dome
# declares its own namespaces, never these (animent b610).
FRAMEWORK_NAMESPACES = ("do",)

# T8233 (N8198): the load gate a scenario declared heavy runs behind. 4 per core is sysent's figure (her T8179 thread);
# it is pinned by behaviour tests, not by a measured throughput curve. A host sets its own with SOL_HEAVY_LOAD_PER_CORE.
_HEAVY_LOAD_PER_CORE_DEFAULT = 4.0


def _host_load_reader():
    """(1-minute load average, logical cores), or None when the host cannot say. Module-level so a test sets it."""
    try:
        return float(os.getloadavg()[0]), int(os.cpu_count() or 1)
    except (OSError, AttributeError):
        return None


# T10154: the second leg of the gate. On macOS the load average counts runnable threads, and a GUI event (2026-10-29
# 15:58Z: Chrome, Brave, distnoted, CMExtensionBroker) raised it from ~19 to 490 while the CPU stayed ~50% idle -- the
# load-only gate then deferred every heavy scenario for hours on a host with 8 free cores. At or above the load gate the
# CPU's measured idle share decides: at or above SOL_HEAVY_CPU_IDLE_MIN (default 0.25, 4 of 16 cores) the scenario runs.
_HEAVY_CPU_IDLE_MIN_DEFAULT = 0.25
import re as _re_t10154  # noqa: E402 -- the module imports re further down, after this gate
_TOP_IDLE = _re_t10154.compile(r"CPU usage:.*?([0-9]+(?:\.[0-9]+)?)%\s*idle")


def _parse_top_idle(text: str) -> Optional[float]:
    """The idle share (0..1) of the LAST `CPU usage:` line of macOS top -l output, or None. top's first sample has no
    interval behind it, so only the last one is a measurement."""
    found = _TOP_IDLE.findall(text or "")
    return round(float(found[-1]) / 100.0, 4) if found else None


_cpu_idle_last_error = ""     # T10396 (knowent d089): why the last reading was None, for the deferral's record


def _host_cpu_idle_reader() -> Optional[float]:
    """T10154: the CPU's idle share (0..1) measured over about a second, or None when the host cannot say. Called only
    at or above the load gate (it costs 1-5 s on a loaded host). Module-level so a test sets it."""
    global _cpu_idle_last_error
    _cpu_idle_last_error = ""
    try:
        if sys.platform == "darwin":
            import subprocess as _sp
            proc = _sp.run(["/usr/bin/top", "-l", "2", "-n", "0", "-s", "1"], capture_output=True, text=True,
                           timeout=20)
            idle = _parse_top_idle(proc.stdout)
            if idle is None:
                _cpu_idle_last_error = f"top rc={proc.returncode}, no CPU usage line: {(proc.stderr or proc.stdout)[:160]}"
            return idle
        proc_stat = Path("/proc/stat")
        if proc_stat.exists():
            import time as _t

            def _cpu():
                v = [int(x) for x in proc_stat.read_text().splitlines()[0].split()[1:]]
                return v[3] + (v[4] if len(v) > 4 else 0), sum(v)
            i0, t0 = _cpu()
            _t.sleep(1.0)
            i1, t1 = _cpu()
            return round((i1 - i0) / (t1 - t0), 4) if t1 > t0 else None
    except Exception as exc:                                            # noqa: BLE001 -- unmeasured is None
        _cpu_idle_last_error = f"{type(exc).__name__}: {str(exc)[:160]}"
        return None
    return None


def _heavy_cpu_idle_min() -> float:
    try:
        return float(os.environ.get("SOL_HEAVY_CPU_IDLE_MIN", "") or _HEAVY_CPU_IDLE_MIN_DEFAULT)
    except ValueError:
        return _HEAVY_CPU_IDLE_MIN_DEFAULT


def _cpu_idle_admits() -> Tuple[bool, Optional[float], float]:
    """T10154: (admits, measured idle, bound), asked only when the load gate would defer. An idle the host cannot
    measure never admits: the load verdict stands. Shared by every heavy gate (the framework's, wcron.fire, mcron.fire)."""
    idle = _host_cpu_idle_reader()
    bound = _heavy_cpu_idle_min()
    return (idle is not None and idle >= bound), idle, bound


def _seat_session_for_row() -> str:
    """T9489 s8: the session a framework row is stamped with -- dome.seat's one rule (the legacy chain first, then any
    declared engine's variable); the legacy chain alone if dome.seat cannot answer."""
    try:
        from .seat import seat_session_id
        return seat_session_id()
    except Exception:
        return (os.environ.get("NOUMENT_STIR_SESSION_ID") or os.environ.get("CLAUDE_CODE_SESSION_ID")
                or os.environ.get("CODEX_THREAD_ID") or "")


def _record_load_deferral(scenario: str, load1: float, cores: int, per_core: float, threshold: float,
                          cpu_idle: Optional[float] = None) -> None:
    """T9046 s4 (W1045 N8618; POL045): one row per load-gate deferral in <mentspace>/_logs/load_deferrals/<day>.jsonl,
    so the beats that ran without their heartbeat can be counted per day (cron.blink.last). Best effort by design:
    a write that fails is silent and never changes the deferral's answer."""
    try:
        import json as _json
        from datetime import datetime as _dt, timezone as _tz
        root = os.environ.get("DOME_MENTSPACE_ROOT") or ""
        if not root:
            from dome.resolve import mentspace_root_of as _mroot
            root = str(_mroot(Path.cwd()))
        now = _dt.now(_tz.utc)
        d = Path(root) / "_logs" / "load_deferrals"
        d.mkdir(parents=True, exist_ok=True)
        row = {"at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "scenario": scenario, "per_core": per_core,
               "threshold": threshold, "load1": load1, "cores": cores, "cpu_idle": cpu_idle,
               "session": _seat_session_for_row()}
        with (d / f"{now.strftime('%Y%m%d')}.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(_json.dumps(row) + "\n")
    except Exception:                                                   # noqa: BLE001 -- never change the answer
        pass


def _heavy_load_threshold() -> float:
    try:
        return float(os.environ.get("SOL_HEAVY_LOAD_PER_CORE", "") or _HEAVY_LOAD_PER_CORE_DEFAULT)
    except ValueError:
        return _HEAVY_LOAD_PER_CORE_DEFAULT


def _flag_given(val: Any) -> bool:
    """A boolean CLI flag's value: True/False, or the strings some domes register ('false' is not given)."""
    if isinstance(val, str):
        return val.strip().lower() in ("true", "1", "yes", "y")
    return bool(val)


def _oprun_sets_yapply(args: Any, *, framework_run_mode: bool) -> Any:
    """POL041 Q4 (T5960, 2026-09-27): --run_mode=oprun IS consent, so it must reach the handler as consent.

    2509798b0 made every dome ACCEPT --run_mode=oprun, and the consent gate (_yapply_given) honours it.
    But a handler that reads cfg.yapply itself -- 3693 such reads across the fleet's do.py files,
    sysent's wall.relayout and wall.nonce.prove among them -- still saw False, PREVIEWED, and returned
    success. An opmode W step whose act is such a scenario therefore passed with nothing done: the
    engine gives opmode acts --run_mode=oprun (wsteps.with_run_consent). Normalized once, here.
    Only where the framework registered --run_mode: a dome that declares its own run_mode (a W mode)
    keeps its meaning, and the engine gives such a dome --yapply instead."""
    if not framework_run_mode:
        return args
    mode = str(getattr(args, "run_mode", "") or "").strip().lower().replace("-", "_")
    if mode != "oprun":
        return args
    current = getattr(args, "yapply", False)
    setattr(args, "yapply", "true" if isinstance(current, str) else True)
    return args


def _j179_transitional():
    # by module path, never through the from-list: `from . import x` asks this package for `x` FIRST, which lands in
    # the module __getattr__ below and would ask this loader again (measured: unbounded recursion)
    import importlib as _il
    try:
        return _il.import_module(__name__ + ".transitional_j179")
    except ImportError:
        return None


def _j179_icron_names():
    _tj = _j179_transitional()
    return _tj._ICRON_NAMES if _tj is not None else ()


def _j179_load_icron():
    _tj = _j179_transitional()
    if _tj is None:
        raise ImportError("the execution primitives left the dome runtime (J179 W1); no transitional module in this package")
    return _tj.load_icron()



# J179 W1b — names that LEFT the runtime answer with their owner and the patch. A sister who still imports one
# gets a typed error she can act on in her own tree, on her own signal, instead of a bare AttributeError deep in
# her code — and nobody has to reach into her tree to keep her running.


class RetiredRuntimeName(ImportError):
    """A name that left the dome runtime (J179, DEC107 §3), asked for by `from dome import <name>`.
    The message carries the owner and the patch."""


class RetiredRuntimeAttribute(AttributeError):
    """The same name, asked for by attribute access. hasattr() and getattr(..., default) swallow only AttributeError,
    so this is what keeps the fleet's feature probes honest (measured 2026-09-05: with a single ImportError shape,
    hasattr(dome, "Stream") RAISED). Same message, same owner, same patch."""


def _j179_retired_map():
    """The names that left, with their owners — held by the transitional module, which is the one place
    allowed to know where the fleet keeps things (J179 A3). Empty when that module is gone, which is the
    correct answer then: nothing has left that anyone still asks for."""
    try:
        return _j179_transitional().J179_RETIRED
    except Exception:
        return {}


def _j179_retired_text(name):
    owner, symbol = _j179_retired_map()[name]
    return (
        f"dome.{name} left the dome runtime in 3.0.0 (J179, POL036 (DEC107) §3). Its owner is {owner}. "
        f"Load it from YOUR OWN mentspace by path — the address is entangled into every tree — e.g. "
        f"spec_from_file_location(\"_{symbol.lower()}\", <mentspace_root>/{owner.split(' ')[0]}) and bind {symbol}; "
        f"or pin the runtime below 3.0.0 in your dome:meta (`# requires: dome>=2.0,<3`) until you repoint. "
        f"No one needs to touch your tree for this."
    )


def _j179_retired(name):
    # Which route asked? `from dome import X` reaches module __getattr__ through importlib's _handle_fromlist, whose
    # hasattr() swallows AttributeError only — so an ImportError there carries the guidance to the caller. Plain
    # attribute access, hasattr() and getattr(..., default) get an AttributeError, as Python's contract requires.
    import sys as _sys
    try:
        caller = _sys._getframe(2).f_code.co_name
    except (AttributeError, ValueError):
        caller = ""
    exc = RetiredRuntimeName if caller == "_handle_fromlist" else RetiredRuntimeAttribute
    raise exc(_j179_retired_text(name))


def __getattr__(name):
    if name == "transitional_j179" or name.startswith("__"):
        raise AttributeError(name)          # a submodule or a dunder: never a transitional lookup
    if name in _j179_icron_names():
        value = getattr(_j179_load_icron(), name)
        globals()[name] = value      # bind once; later access is a plain attribute
        return value
    if name in ("Boundary", "Event", "EVENTS", "CognitionMixin", "CognitiveSelfDome", "RhythmScheduler"):
        value = getattr(_j179_transitional().load_owner_package("cognition"), name)
        globals()[name] = value      # bind once; later access is a plain attribute
        return value
    # T6301 (sysent c1e6): _a6_name is defined further down, so during a re-import's own initialization it does not
    # exist yet -- a miss then is a plain AttributeError, never NameError('_a6_name').
    a6_name = globals().get("_a6_name")
    if a6_name is not None:
        try:
            value = a6_name(name)         # J179 A6: a name that moved to its owner, served on demand
        except AttributeError:
            pass
        else:
            globals()[name] = value       # bind once; later access is a plain attribute
            return value
    if name in _j179_retired_map():
        _j179_retired(name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__():
    return sorted(set(globals()) | set(_j179_icron_names()))

# delivery dome retired 2026-04-23 — archived to _archive/domes/ per
# D001 (Telegram is a channent-domain concern, not framework; sisters
# that need external delivery dispatch via channent scenarios like
# `telegram.bot.send`). See MIGRATIONS[7].
#
class TelegramBackend:
    """Retired delivery backend compatibility facade.

    This preserves import/load compatibility for legacy domes. It does not send
    Telegram messages; external delivery should route through channent-owned
    scenarios.
    """

    available = False

    def __init__(self, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs

    def send(self, _message, **_kwargs):
        return {"success": False, "message": "TelegramBackend retired; route via channent"}


class DeliveryService:
    """Retired delivery service compatibility facade."""

    def __init__(self, logger=None):
        self.logger = logger
        self.backends = {}

    def register(self, name, backend):
        self.backends[name] = backend

    def send(self, name, message, **kwargs):
        backend = self.backends.get(name)
        if backend and hasattr(backend, "send"):
            return backend.send(message, **kwargs)
        return {"success": False, "message": f"delivery backend not available: {name}"}

    def deliver(self, message, title="", **kwargs):
        results = {}
        for name in list(self.backends):
            results[name] = self.send(name, message, title=title, **kwargs)
        if not results:
            return {"success": False, "message": "no delivery backends registered"}
        return {"success": any(bool(r.get("success")) for r in results.values()), "results": results}


# FrameworkDome intentionally NOT re-exported at dome_pkg level —
# it is a doment-owned domain dome living in doment's workspace as
# sol_framework_do.py. Sisters that need it import it directly from
# that path (they don't — it's doment-private custodial scenarios).
# Re-exporting here caused a circular import: dome_pkg/__init__ →
# sol_framework_do → dome_pkg.sol_dome_do → dome_pkg/__init__ (partial).
from .resolve import (
    dome_config_dir, dome_data_dir, dome_log_dir, dome_state_dir,
    solar_dir, resolve_workspace, load_workspaces_config,
    ws_memory_dir, ws_inbox_path, ws_inbox_read_path,
    ws_preamble_path, ws_episodes_dir,
    ws_working_dir, ws_tasks_path, ws_drafts_dir,
    ws_social_dir, ws_conversations_dir, ws_state_dir, ws_tmp_dir,
)
pass  # errors folded into this module (J179 W3 4.2)
from .resolve import call, DomeCallError
pass  # handlers folded into this module (J179 W3 4.2)
pass  # self_schema folded into this module (J179 W3 4.2)
pass  # _migration folded into this module (J179 W3 4.2)
# J070 dome-geography enabling aliases (s7 owner-packet, gated ->sol_dome
# rename): re-export the submodules consumers still reach via dome.* so
# they can switch to `from dome import <x>` and the eventual internal rename (behind
# an L002 dual-path shim) stays invisible to the fleet. Placed LAST on purpose:
# introspection does `from dome import Dome, Argumenter, Colorian` — by this point
# those names are already bound in this package namespace, so the back-import resolves
# without a partial-init circular deadlock (same hazard the cognition try/except guards).
from . import resolve as entrypoints  # noqa: E402,F401



# ---- J179 A6, transitional: six spellings served from their OWNERS, not from this file ---------------------------
# errors, handlers and umbrella are dome machinery and live with the domepack dome; self_schema, _migration and
# identity_store are self-dome concerns and live with mind, where SelfDome went in W2. None of them is referenced by
# the class body — they were folded in to reach a module COUNT and cost the class 1,832 lines against its budget.
# `from dome import umbrella` and `from dome.self_schema import X` keep resolving: each is loaded from its owner by
# path and registered under the old name. Removed when the fleet walk of these spellings is zero.
import importlib.util as _ilu_a6
import sys as _sys_a6
from pathlib import Path as _Path_a6



def _a6_owners():
    """Where the six re-homed blocks live — the transitional module's knowledge, not the class's."""
    try:
        return _j179_transitional().A6_OWNERS
    except Exception:
        return {}


def _a6_load(name):
    """The owner's module for a spelling this package no longer holds. One load, one object."""
    key = __name__ + "." + name
    got = _sys_a6.modules.get(key)
    if got is not None and not isinstance(got, str):
        return got
    # ASK THE ONE PLACE ALLOWED TO KNOW. This resolved the mentspace itself, by walking ancestors for sol_common —
    # the class seeing the fleet again (A3). The transitional module already does this resolution for the icron
    # names; it answers here too, and when it goes, this goes with it.
    try:
        base = _j179_transitional().mentspace_root()
    except Exception as _exc_a6:
        raise ImportError(f"dome.{name} left the runtime (J179 A6) and no mentspace is reachable: {_exc_a6}")
    path = base / _a6_owners()[name]
    if not path.is_file():
        raise ImportError(f"dome.{name} left the runtime (J179 A6); the owner's file is not reachable: {path}")
    spec = _ilu_a6.spec_from_file_location(key, str(path))
    mod = _ilu_a6.module_from_spec(spec)
    _sys_a6.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


def _a6_name(name):
    """A NAME the package used to re-export from one of the moved blocks.

    Consumers write `from dome import IdentityStore`, not `from dome.identity_store import IdentityStore` — the
    module loader alone left that spelling broken, and the runtime's own test said so. Rather than hardcode a
    name-to-owner table that would drift, the owners are asked in order and the answer is cached as a real global,
    so the walk happens once per name per process.
    """
    for _owner in _a6_owners():
        try:
            mod = _a6_load(_owner)
        except ImportError:
            continue
        if hasattr(mod, name):
            return getattr(mod, name)
    raise AttributeError(name)

# ======== results ========
"""Simplified Results factory — the fleet-convergent pattern.

Returns plain dicts with {success, message, data}. No StatusCode, no
ScenarioResult, no ErrorInfo wrapping. The framework dispatch
(Kernel.run, Dome.create_and_run) only reads success + message.

The old types (StatusCode, ScenarioResult, ErrorInfo) remain importable
from dome.sol_dome_do for backward compatibility but are not used
by this Results class.
"""

import traceback
from typing import Any, Dict, Optional, Tuple


class Results:
    """Factory for standardized handler return dicts."""

    @staticmethod
    def ok(message: str, data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return {"success": True, "message": message, "data": data or {}}

    @staticmethod
    def fail(message: str, data: Optional[Dict[str, Any]] = None, **_kw) -> Dict[str, Any]:
        """Return a failure dict.

        Accepts (and ignores) legacy keyword args ``code`` and ``error``
        for backward compatibility during the fleet transition.
        """
        return {"success": False, "message": message, "data": data or {}}

    @staticmethod
    def skipped(message: str, data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return {"success": True, "message": message, "data": {**(data or {}), "skipped": True}}

    @staticmethod
    def verdict(message: str, failing: Optional[list] = None, data: Optional[Dict[str, Any]] = None,
                checked: Optional[int] = None) -> Dict[str, Any]:
        """T6035: the answer of a scenario that JUDGES (check, verify, audit, lval, validate, parity).

        ``failing`` lists what is red -- ids, or dicts that carry one (id/item/name/path/key) and a reason; an empty
        list is green. A judgement IS its verdict: red is success false (a non-zero exit) and the message names the
        failing items; data.judgement (dome.judgement.v1) carries them for machines. A scenario declared
        judges="report_only" is answered success on red by the framework unless --strict."""
        items = list(failing or [])
        red = bool(items)
        judgement = {"schema": JUDGEMENT_SCHEMA, "red": red, "failing": items, "failing_count": len(items),
                     "checked": checked, "handler_message": message}
        text = f"RED -- {_judgement_headline(judgement)}" + (f" -- {message}" if message else "") if red else message
        return {"success": not red, "message": text, "data": {**(data or {}), "judgement": judgement}}


    @staticmethod
    def from_exception(message: str, exc: Exception, *,
                       data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        payload = {**(data or {}), "traceback": traceback.format_exc()}
        return {"success": False, "message": f"{message}: {exc}", "data": payload}


JUDGEMENT_SCHEMA = "dome.judgement.v1"
JUDGES_MODES = ("gate", "report_only")


def _judgement_item_id(item: Any) -> str:
    if isinstance(item, dict):
        for key in ("id", "item", "name", "path", "key"):
            if item.get(key) not in (None, ""):
                return str(item[key])
        return json.dumps(item, sort_keys=True, default=str)[:60]
    return str(item)


def _judgement_headline(judgement: Dict[str, Any], preview: int = 12) -> str:
    """'3 failing: W094, W934, W077' -- the failing items NAMED, never only counted (T6035)."""
    items = list(judgement.get("failing") or [])
    ids = [_judgement_item_id(i) for i in items[:preview]]
    more = f" (+{len(items) - preview} more)" if len(items) > preview else ""
    return f"{len(items)} failing: {', '.join(ids)}{more}"


def _normalize_judges(judges: Any) -> str:
    """add_scenario(judges=...): True -> 'gate' (red fails), 'report_only' (red answers success unless --strict)."""
    if judges in (None, False, ""):
        return ""
    if judges is True:
        return "gate"
    if isinstance(judges, str) and judges in JUDGES_MODES:
        return judges
    raise ValueError(f"judges must be True, 'gate' or 'report_only' (T6035); got {judges!r}")


# ======== colorian ========
"""dome.colorian -- Colour-aware logging wrapper.

Singleton-style per-name coloured loggers with contextual prefixes,
Unicode safety, file logging, and Windows code-page fallbacks.

Extracted from sol_dome_do.py (D028 -- framework modularization).
"""


import functools
import inspect
import importlib
import importlib.util
import json
import locale
import logging
import os
import platform
import re
import sys
import time
import traceback
from pathlib import Path
from typing import Optional, Union, Dict

ESC_SEQ_RE = re.compile(r'\033\[[0-9;]*m')


def _structured_output_mode(argv: Optional[list] = None) -> bool:
    """True when this process was launched in a structured (non-text) --format.

    The dome framework guarantees that in --format=json (and every other
    structured format) stdout carries ONLY the JSON envelope; all log/human
    output goes to stderr. sol_dome_do.create_and_run enforces this by
    redirecting sys.stdout->sys.stderr, but that redirect is installed AFTER
    the dome is constructed. Any Colorian logger created earlier — e.g. the
    per-dome ``logger = Colorian(...)`` in a do.py ``__main__`` block, or a
    logger touched during ``__init__``/import — would otherwise bind its
    non-error handler to the real stdout and leak instrumentation onto it
    before the redirect exists.

    Detecting structured mode here, at handler-construction time, lets the
    non-error handler bind to stderr from the first line, keeping stdout clean
    regardless of when the logger was created. The rule mirrors
    sol_dome_do._normalize_output_format exactly: default is json; only an
    explicit text/empty format (or -h/--help) is non-structured.
    """
    argv = list(sys.argv[1:]) if argv is None else list(argv)
    if "-h" in argv or "--help" in argv:
        return False
    fmt = "json"  # dome default when --format is omitted
    for i, item in enumerate(argv):
        if item == "--format" and i + 1 < len(argv):
            fmt = argv[i + 1]
        elif item.startswith("--format="):
            fmt = item.split("=", 1)[1]
    fmt = str(fmt or "json").strip().lower()
    if fmt == "":
        return False  # empty is the compat alias for text
    return fmt != "text"


class UnicodeStreamHandler(logging.StreamHandler):
    """StreamHandler with Unicode safety on Windows."""

    def __init__(self, stream=None):
        super().__init__(stream)
        self.unicode_fallbacks = getattr(Colorian, 'UNICODE_FALLBACKS', {})

    def emit(self, record):
        try:
            msg = self.format(record)
            if platform.system() == "Windows":
                for uc, af in self.unicode_fallbacks.items():
                    msg = msg.replace(uc, af)
            stream = self.stream
            out = msg + self.terminator
            try:
                stream.write(out)
                self.flush()
            except BlockingIOError:
                for _ in range(5):
                    try:
                        time.sleep(0.01)
                        stream.write(out)
                        self.flush()
                        break
                    except BlockingIOError:
                        continue
                else:
                    try:
                        stream.write(out[:256] + "\n")
                        self.flush()
                    except Exception:
                        pass
        except UnicodeEncodeError:
            try:
                safe_msg = self.format(record).encode('ascii', 'replace').decode('ascii')
                self.stream.write(safe_msg + self.terminator)
                self.flush()
            except Exception:
                self.stream.write("[ENCODING ERROR IN LOG MESSAGE]\n")
                self.flush()
        except Exception:
            self.handleError(record)


class Colorian:
    """
    Colour-aware, singleton-style logging wrapper.

    Per-name coloured loggers with contextual prefixes, Unicode safety,
    file logging, and Windows code-page fallbacks.
    """

    VERSION = "3.1.3"
    VERSION_DATE = "2024-12-19"
    VERSION_FEATURES = [
        "Unicode fallback mapping",
        "BaseConfig compatibility",
        "Enhanced error handling",
        "Windows CP1252 support",
        "File logging support",
    ]

    _instance: Optional["Colorian"] = None
    _loggers: Dict[str, "Colorian"] = {}
    _current_level: int = logging.INFO
    _file_handlers: Dict[str, logging.FileHandler] = {}

    COLORS: Dict[str, str] = {
        "QUOTE":     "94",
        "DEBUG":     "96",
        "INFO":      "92",
        "SUCCESS":   "92",
        "WARNING":   "93",
        "ERROR":     "91",
        "CRITICAL":  "97",
        "IMPORTANT": "95",
        "PREFIX":    "38;5;245",
    }

    UNICODE_FALLBACKS: Dict[str, str] = {
        '│': '|', '├': '|-', '└': '\\-', '┌': '/-', '┐': '-\\',
        '┘': '-/', '─': '-', '═': '=', '║': '||',
        '╔': '/=', '╗': '=\\', '╚': '\\=', '╝': '=/',
        '╠': '|=', '╣': '=|',
        '✓': '[OK]', '✔': '[OK]', '✕': '[X]', '✖': '[X]',
        '✗': '[X]', '✘': '[X]',
        '❌': '[X]', '✅': '[OK]', '⚠️': '[!]',
        '🔥': '[*]', '💡': '[i]', '🚀': '[^]', '⭐': '[*]', '🎯': '[O]',
        '📊': '[CHART]', '🏥': '[HEALTH]',
        '📈': '[UP]', '📉': '[DOWN]', '💻': '[PC]', '🔧': '[TOOL]',
        '⚙️': '[GEAR]', '🔒': '[LOCK]', '🔓': '[UNLOCK]',
        '📝': '[NOTE]', '📋': '[CLIP]', '📌': '[PIN]', '🔍': '[SEARCH]',
        '📁': '[FOLDER]', '📄': '[DOC]', '🔑': '[KEY]',
        '⏰': '[TIME]', '⏱️': '[TIMER]', '📞': '[PHONE]', '💬': '[MSG]',
        '👤': '[USER]', '👥': '[USERS]', '🌐': '[GLOBE]', '📡': '[SIGNAL]',
        '🔌': '[PLUG]', '⚡': '[BOLT]', '🛠️': '[TOOLS]', '🎨': '[ART]',
        '🎵': '[MUSIC]', '🎮': '[GAME]', '📺': '[TV]', '🖥️': '[SCREEN]',
        '⌨️': '[KEYBOARD]', '🖱️': '[MOUSE]', '🖨️': '[PRINT]',
        '📱': '[MOBILE]', '💾': '[DISK]', '💿': '[CD]', '📀': '[DVD]',
        '🎬': '[VIDEO]', '📷': '[CAMERA]', '📸': '[PHOTO]', '📦': '[BOX]',
        '→': '->', '←': '<-', '↑': '^', '↓': 'v',
        '∞': 'inf', '≈': '~=', '≠': '!=', '≤': '<=', '≥': '>=',
        '°': 'deg', '±': '+/-', '×': 'x', '÷': '/',
    }

    # ── Construction ──

    def __new__(
        cls,
        name: Optional[str] = None,
        *,
        level: Optional[Union[int, str]] = None,
        default_prefix: bool = True,
        debug: bool = False,
        log_file: Optional[Union[str, Path]] = None,
        log_level: Optional[Union[int, str]] = None,
        file_mode: str = 'a',
        formatter: Optional[Union[str, logging.Formatter]] = None,
        **kwargs,
    ):
        effective_level = level or log_level
        if effective_level is None:
            effective_level = logging.DEBUG if debug else logging.INFO
        elif isinstance(effective_level, str):
            effective_level = getattr(logging, effective_level.upper(), logging.INFO)

        if cls._instance is None:
            instance = super().__new__(cls)
            cls._instance = instance
            cls._current_level = effective_level
            instance.name = name if name is not None else "ColorianRoot"
            instance.default_prefix = default_prefix
            instance.log_file = None
            instance.file_handler = None
            instance._setup_logger_handlers(instance.name, log_file, file_mode, formatter)
            # (a Windows console once needed colorama here; this runtime imports no third-party module at any depth — A3/B3)
            if name:
                cls._loggers[name] = instance

        if name:
            if name not in cls._loggers:
                lg = super().__new__(cls)
                lg._setup_logger(name, default_prefix, log_file, file_mode, formatter)
                cls._loggers[name] = lg
            return cls._loggers[name]
        else:
            return cls._instance

    def _setup_logger(self, name, default_prefix, log_file=None, file_mode='a', formatter=None):
        self.name = name
        self.default_prefix = default_prefix
        self.log_file = log_file
        self.file_handler = None
        self._setup_logger_handlers(name, log_file, file_mode, formatter)

    def _setup_logger_handlers(self, name, log_file=None, file_mode='a', formatter=None):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(self.__class__._current_level)
        self.logger.handlers = []

        # Route log levels per standard UNIX convention:
        #   DEBUG / INFO / WARNING → stdout (instrumentation + status)
        #   ERROR / CRITICAL       → stderr (failure signals)
        #
        # This lets callers use standard shell piping (2>/dev/null suppresses
        # errors without swallowing data) and gives subprocess callers correct
        # signal separation via returncode + stderr. Dome's --format=json mode
        # already redirects all stdout→stderr globally (see sol_dome_do.py
        # ~1710), so JSON-mode output is unaffected by this split.
        #
        # Fix credit: sysent, msg-20260424-070058-sysent-a1f3. Surfaced when
        # icam's Unknown-scenario ERROR log wrote to stdout, causing noument's
        # send_slash to see empty stderr and emit silent Results.ok despite
        # rc=1 from the subprocess.
        # Filters (not level) are used on both handlers because Colorian._log
        # calls h.handle(rec) directly, bypassing Logger.callHandlers — which
        # means the handler's own .level attribute is NOT consulted. Filters
        # ARE consulted in handle() via filter(record). Using filters on both
        # handlers keeps the routing correct regardless of which code path
        # dispatches the record (Logger.callHandlers or direct h.handle()).
        # In structured (--format=json etc.) invocations, the non-error stream
        # must be stderr from the very first log line: a logger may be created
        # before create_and_run installs its stdout->stderr redirect, so binding
        # to sys.stdout here would leak init/import instrumentation onto the JSON
        # stdout. Text mode is unaffected (binds to stdout, byte-identical).
        _nonerr_stream = sys.stderr if _structured_output_mode() else sys.stdout
        stdout_handler = UnicodeStreamHandler(_nonerr_stream)
        stdout_handler.setFormatter(logging.Formatter("%(message)s"))
        stdout_handler.addFilter(lambda record: record.levelno < logging.ERROR)
        self.logger.addHandler(stdout_handler)

        stderr_handler = UnicodeStreamHandler(sys.stderr)
        stderr_handler.setFormatter(logging.Formatter("%(message)s"))
        stderr_handler.addFilter(lambda record: record.levelno >= logging.ERROR)
        self.logger.addHandler(stderr_handler)

        if log_file:
            self._add_file_handler(log_file, file_mode, formatter)
        self.logger.propagate = False

    def _add_file_handler(self, log_file, file_mode='a', formatter=None):
        try:
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            file_key = str(log_path)
            if file_key not in self.__class__._file_handlers:
                fh = logging.FileHandler(log_path, mode=file_mode, encoding='utf-8')
                if isinstance(formatter, logging.Formatter):
                    fh.setFormatter(formatter)
                elif isinstance(formatter, str):
                    fh.setFormatter(logging.Formatter(formatter))
                else:
                    fh.setFormatter(logging.Formatter(
                        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
                    ))
                self.__class__._file_handlers[file_key] = fh
            self.file_handler = self.__class__._file_handlers[file_key]
            self.logger.addHandler(self.file_handler)
        except Exception as e:
            try:
                self._log(logging.WARNING, f"Failed to setup file logging to {log_file}: {e}")
            except Exception:
                print(f"Warning: Failed to setup file logging to {log_file}: {e}")

    # ── Public interface ──

    @classmethod
    def get_logger(cls, name, default_prefix=True, debug=False, log_file=None, **kwargs):
        return cls(name, default_prefix=default_prefix, debug=debug, log_file=log_file, **kwargs)

    getLogger = get_logger

    @classmethod
    def set_level(cls, level):
        if isinstance(level, str):
            level = getattr(logging, level.upper(), logging.INFO)
        cls._current_level = level
        for lg in cls._loggers.values():
            lg.logger.setLevel(level)

    @classmethod
    def get_level(cls):
        return cls._current_level

    def getChild(self, suffix):
        return Colorian.get_logger(f"{self.name}.{suffix}")

    get_child = getChild




    def setLevel(self, level):
        if isinstance(level, str):
            level = getattr(logging, level.upper(), logging.INFO)
        self.logger.setLevel(level)

    def getEffectiveLevel(self):
        return self.logger.getEffectiveLevel()

    def isEnabledFor(self, level):
        return self.logger.isEnabledFor(level)

    # ── Version / diagnostics ──

    @classmethod
    def get_version(cls):
        return cls.VERSION

    @classmethod
    def get_version_info(cls):
        return {
            "version": cls.VERSION, "date": cls.VERSION_DATE,
            "features": cls.VERSION_FEATURES.copy(),
            "python_version": platform.python_version(),
            "platform": platform.system(),
            "encoding": locale.getpreferredencoding(),
            "unicode_support": True, "file_support": True,
            "baseconfig_support": True,
        }


    # ── Unicode helpers ──

    @classmethod
    def _replace_unicode_chars(cls, text):
        result = text
        for uc, af in cls.UNICODE_FALLBACKS.items():
            result = result.replace(uc, af)
        if platform.system() == "Windows":
            try:
                result.encode('cp1252')
            except UnicodeEncodeError:
                result = result.encode('cp1252', 'replace').decode('cp1252')
        return result

    @classmethod
    def _normalize_multiline_text(cls, text):
        if not isinstance(text, str):
            text = str(text)
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        if platform.system() == "Windows":
            lines = text.split('\n')
            safe_lines = []
            for line in lines:
                leading = len(line) - len(line.lstrip())
                stripped = line.lstrip()
                if stripped:
                    safe_lines.append(' ' * leading + cls._replace_unicode_chars(stripped))
                else:
                    safe_lines.append(line)
            text = '\n'.join(safe_lines)
        return text

    @staticmethod
    def _stream_safe_multiline(text, stream):
        enc = getattr(stream, "encoding", None) or locale.getpreferredencoding(False)
        lines = text.split('\n')
        safe_lines = []
        for line in lines:
            plain_parts = ESC_SEQ_RE.split(line)
            esc_parts = ESC_SEQ_RE.findall(line)
            rebuilt = []
            for i, chunk in enumerate(plain_parts):
                try:
                    chunk.encode(enc)
                    safe = chunk
                except UnicodeEncodeError:
                    safe = chunk.encode(enc, "replace").decode(enc, "replace")
                rebuilt.append(safe)
                if i < len(esc_parts):
                    rebuilt.append(esc_parts[i])
            safe_lines.append("".join(rebuilt))
        return '\n'.join(safe_lines)

    @staticmethod
    def _sequence():
        now = time.time()
        m = int(now / 60) % 100
        s = int(now) % 60
        t = int((now % 1) * 10)
        h = int((now % 0.1) * 100) % 10
        return f"{m:02d}.{s:02d}.{t}{h}"

    def _make_prefix(self, level, caller):
        lvl_name = logging.getLevelName(level)
        lvl_char = lvl_name[0] if lvl_name else "U"
        ci = caller.f_locals.get("self", None)
        if hasattr(ci, '__class__') and hasattr(ci.__class__, '__name__'):
            ctx = ci.__class__.__name__
        else:
            ctx = os.path.basename(caller.f_code.co_filename)
        return f"{lvl_char}:{self._sequence()}>[{ctx}:{caller.f_code.co_name}:{caller.f_lineno}] - "

    # ── Logging methods ──

    def debug(self, m, *a, **k):
        self._log(logging.DEBUG, m % a if a else m, self.COLORS["DEBUG"], **k)

    def info(self, m, *a, **k):
        self._log(logging.INFO, m % a if a else m, self.COLORS["INFO"], **k)

    def warning(self, m, *a, **k):
        self._log(logging.WARNING, m % a if a else m, self.COLORS["WARNING"], **k)

    def error(self, m, *a, **k):
        if k.get('exc_info') is True:
            k.pop('exc_info', None)
            self._log(logging.ERROR, m % a if a else m, self.COLORS["ERROR"])
            self._log(logging.ERROR, traceback.format_exc(), self.COLORS["ERROR"])
        else:
            self._log(logging.ERROR, m % a if a else m, self.COLORS["ERROR"])

    def critical(self, m, *a, **k):
        self._log(logging.INFO, m % a if a else m, self.COLORS["CRITICAL"], **k)

    def quote(self, m, *a, **k):
        self._log(logging.INFO, m % a if a else m, self.COLORS["QUOTE"], **k)

    def success(self, m, *a, **k):
        self._log(logging.INFO, m % a if a else m, self.COLORS["SUCCESS"], **k)

    def ether(self, m, *a, **k):
        pass

    def exception(self, m, *a, exc_info=True, **k):
        try:
            self.logger.exception(m, *a, exc_info=exc_info, **k)
        except Exception:
            self.error(m, *a)

    def dump(self, obj, msg=None, level=logging.INFO):
        import collections
        import dataclasses
        import enum
        project_root = Path.cwd()
        seen = set()

        def _jsonable(o):
            oid = id(o)
            if oid in seen:
                return "[Circular Reference]"
            if isinstance(o, (dict, list, tuple)) or hasattr(o, "__dict__"):
                seen.add(oid)
            if isinstance(o, Path):
                try:
                    return str(o.relative_to(project_root))
                except ValueError:
                    try:
                        return os.path.relpath(o, project_root)
                    except Exception:
                        return str(o)
            if isinstance(o, enum.Enum):
                return o.value
            if isinstance(o, collections.defaultdict):
                return dict(o)
            if isinstance(o, (list, tuple)):
                return [_jsonable(i) for i in o]
            if isinstance(o, dict):
                return {k: _jsonable(v) for k, v in o.items()}
            if dataclasses.is_dataclass(o):
                return {f.name: _jsonable(getattr(o, f.name)) for f in dataclasses.fields(o)}
            if hasattr(o, "__dict__"):
                return {k: _jsonable(v) for k, v in o.__dict__.items() if not k.startswith("_")}
            return str(o)

        try:
            body = json.dumps(_jsonable(obj), indent=2, ensure_ascii=False)
        except TypeError:
            body = str(obj)
        if msg:
            body = f"{msg}\n{body}"
        self._log(level, body, self.COLORS["INFO"])

    def errlog(self, msg, *args, exc_info=True, output=True, color=True):
        import linecache as _linecache
        COLORS = {"ERROR": "\033[91m", "RESET": "\033[0m"}
        ec = COLORS["ERROR"] if color else ""
        rc = COLORS["RESET"] if color else ""
        try:
            formatted = str(msg)
            if args:
                try:
                    formatted = formatted % args
                except (TypeError, ValueError):
                    formatted = f"{formatted} {' '.join(map(str, args))}"
            lines = [f"{ec}[ERROR] {formatted}{rc}"]
            if exc_info:
                etype, evalue, tb = sys.exc_info()
                if tb is None:
                    lines.append(f"{ec}No active exception to log traceback.{rc}")
                else:
                    lines.append("Traceback (most recent call last):")
                    for frame, lineno in traceback.walk_tb(tb):
                        fn = frame.f_code.co_filename
                        nm = frame.f_code.co_name
                        cl = _linecache.getline(fn, lineno).rstrip()
                        lines.append(f'  File "{fn}", line {lineno}, in {nm}')
                        if cl:
                            lines.append(f"    {ec}{cl}{rc}")
                    lines.append(f"{ec}{etype.__name__}: {evalue}{rc}")
            log_str = "\n".join(lines)
            if output:
                print(log_str, file=sys.stderr)
                return None
            else:
                return log_str
        except Exception as fe:
            fallback = f"[ERROR] {msg} (errlog failed: {fe})"
            if output:
                print(fallback, file=sys.stderr)
                return None
            return fallback

    def _log(self, level, msg, colour=None, **kwargs):
        if not self.logger.isEnabledFor(level):
            return

        if isinstance(msg, (dict, list)):
            try:
                msg = json.dumps(msg, ensure_ascii=False, indent=2)
            except Exception:
                msg = str(msg)
        msg = str(msg)
        msg = self._normalize_multiline_text(msg)
        caller = inspect.currentframe().f_back.f_back
        if colour is None:
            colour = self.COLORS.get(logging.getLevelName(level), "92")
        prefix = self._make_prefix(level, caller)
        prefix = self._normalize_multiline_text(prefix)
        base_msg = f"{prefix} {msg}" if self.default_prefix else f"{prefix}{msg}"

        if '\n' in msg:
            colored_lines = [f"\033[{colour}m{ln}\033[0m" for ln in msg.split('\n')]
            colored_msg = '\n'.join(colored_lines)
            coloured = (
                f"\033[{self.COLORS['PREFIX']}m{prefix}\033[0m {colored_msg}"
                if self.default_prefix
                else f"\033[{colour}m{prefix}{colored_msg}\033[0m"
            )
        else:
            coloured = (
                f"\033[{self.COLORS['PREFIX']}m{prefix}\033[0m"
                f"\033[{colour}m{msg}\033[0m"
                if self.default_prefix
                else f"\033[{colour}m{base_msg}\033[0m"
            )

        for h in self.logger.handlers:
            try:
                if isinstance(h, logging.StreamHandler) and h.stream in (sys.stdout, sys.stderr):
                    safe = self._stream_safe_multiline(coloured, h.stream)
                    rec = logging.LogRecord(
                        self.name, level, caller.f_code.co_filename, caller.f_lineno,
                        safe, (), None, caller.f_code.co_name,
                    )
                else:
                    rec = logging.LogRecord(
                        self.name, level, caller.f_code.co_filename, caller.f_lineno,
                        base_msg, (), None, caller.f_code.co_name,
                    )
                h.handle(rec)
            except UnicodeEncodeError:
                try:
                    ascii_msg = str(base_msg).encode('ascii', 'replace').decode('ascii')
                    rec = logging.LogRecord(
                        self.name, level, caller.f_code.co_filename, caller.f_lineno,
                        ascii_msg, (), None, caller.f_code.co_name,
                    )
                    h.handle(rec)
                except Exception:
                    print(f"LOGGING FAILED: {str(msg)[:50]}...", file=sys.stderr)
            except Exception as e:
                try:
                    print(f"LOGGING ERROR: {base_msg} (Error: {e})", file=sys.stderr)
                except Exception:
                    print(f"LOGGING ERROR: [MESSAGE ENCODING FAILED] (Error: {e})", file=sys.stderr)




# ======== the dome class ========
# sol/dome_do.py -- The Dome Dome The dome that makes all other domes possible. Everything lives here. The seed (Kernel, Scene, Operation), the framework (Dome, Results, Argumenter, Colorian, TAR, compo

# dome:meta
# owner: doment
# domain: framework
# type: common
# shareable: true
# requires: dome>=2.0
# constraints:
#   - intent: dome-first
#     description: Check dome scenarios before external tools or raw commands
# skill:
#   description: Framework base classes and shared infrastructure for all domes
#   emphasis: health, describe, list
#   hide: doc
# dome:endmeta


# J179 W1b: the runtime's version lives in the CLASS module, so a class derived alone (A2, TOOL002 tier a)
# still knows what it is. dome/__init__.py re-exports it as __version__; a test pins the two equal.
RUNTIME_VERSION = "3.0.0"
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


DOME_OUTPUT_FORMATS = ("json", "text", "yaml", "m2", "j2", "xml", "html", "table")






def _format_prop_contract() -> Dict[str, Any]:
    return {
        "name": "format",
        "type": "string",
        "default": "json",
        "choices": list(DOME_OUTPUT_FORMATS),
        "required": False,
        "scope": "framework-standard",
        "description": (
            "Render the standard {success,message,data} Results envelope. "
            "Use text for legacy logger-style output."
        ),
    }


def _normalize_output_format(value: Any) -> str:
    """Normalize the framework-standard response format.

    The historical empty value meant logger/text output. The canonical default is
    now JSON, but the empty value is still accepted internally as a compatibility
    alias for text when older callers pass it explicitly.
    """
    fmt = str(value or "json").strip().lower()
    if fmt == "":
        return "text"
    return fmt


def _result_payload(result: Dict[str, Any]) -> Dict[str, Any]:
    """The printed envelope. T6266 (channent 93c2, 2026-09-28): a handler's `error` reaches the caller -- it becomes
    the message when the handler set none, and data.error keeps it. Before, every top-level key but success, message
    and data was dropped, so {"success": False, "error": "..."} printed as a failure with no reason (1288 handler lines
    in channent's domes alone return an error key). A handler's own message is never overwritten."""
    message = result.get("message", "") or ""
    if "data" in result:
        data = result.get("data")
    else:
        # T13231 s005 (raeschent N10458): a handler that set no data had every key beside the envelope dropped, so a
        # bare payload printed as an empty success -- ses.digest.list read data {} over 1074 digests, and three handlers
        # in one file were fixed one at a time (T5573, T11364, T13231). Those keys ARE the handler's answer.
        data = {k: v for k, v in result.items() if k not in ("success", "message", "data")}
    err = result.get("error")
    if err not in (None, "") and not message:
        message = str(err)
    if err not in (None, "") and isinstance(data, dict) and "error" not in data:
        data = {**data, "error": err}
    return {
        "success": result.get("success", True),
        "message": message,
        "data": data,
    }


def _yaml_scalar(value: Any) -> str:
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, (int, float)):
        return str(value)
    text = str(value)
    if text == "" or any(ch in text for ch in ":\n#[]{}&*!|>'\"%@`"):
        return json.dumps(text)
    return text


def _to_yaml(value: Any, indent: int = 0) -> str:
    pad = " " * indent
    if isinstance(value, dict):
        if not value:
            return "{}"
        lines = []
        for key, item in value.items():
            k = str(key)
            if isinstance(item, (dict, list)):
                lines.append(f"{pad}{k}:")
                lines.append(_to_yaml(item, indent + 2))
            else:
                lines.append(f"{pad}{k}: {_yaml_scalar(item)}")
        return "\n".join(lines)
    if isinstance(value, list):
        if not value:
            return "[]"
        lines = []
        for item in value:
            if isinstance(item, (dict, list)):
                lines.append(f"{pad}-")
                lines.append(_to_yaml(item, indent + 2))
            else:
                lines.append(f"{pad}- {_yaml_scalar(item)}")
        return "\n".join(lines)
    return f"{pad}{_yaml_scalar(value)}"


def _xml_scalar(value: Any) -> str:
    from xml.sax.saxutils import escape

    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return escape(str(value))


def _to_xml(value: Any, tag: str = "result", indent: int = 0) -> str:
    from xml.sax.saxutils import escape

    pad = " " * indent
    safe_tag = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(tag)) or "item"
    if not re.match(r"^[A-Za-z_]", safe_tag):
        safe_tag = f"item_{safe_tag}"
    if isinstance(value, dict):
        lines = [f"{pad}<{safe_tag}>"]
        for key, item in value.items():
            lines.append(_to_xml(item, str(key), indent + 2))
        lines.append(f"{pad}</{safe_tag}>")
        return "\n".join(lines)
    if isinstance(value, list):
        lines = [f"{pad}<{safe_tag}>"]
        for item in value:
            lines.append(_to_xml(item, "item", indent + 2))
        lines.append(f"{pad}</{safe_tag}>")
        return "\n".join(lines)
    return f"{pad}<{safe_tag}>{_xml_scalar(value)}</{safe_tag}>"


def _render_result_payload(payload: Dict[str, Any], fmt: str) -> str:
    fmt = _normalize_output_format(fmt)
    if fmt == "json":
        return json.dumps(payload, indent=2, default=str)
    if fmt == "j2":
        return json.dumps({"format": "j2", "result": payload}, indent=2, default=str)
    if fmt == "yaml":
        return _to_yaml(payload)          # the runtime's own emitter: no third-party import at any depth (A3/B3)
    if fmt == "xml":
        return "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n" + _to_xml(payload, "response")
    if fmt == "html":
        from html import escape

        title = "success" if payload.get("success") else "failure"
        body = escape(json.dumps(payload, indent=2, default=str))
        return (
            "<!doctype html>\n"
            "<html><head><meta charset=\"utf-8\">"
            f"<title>dome response: {escape(title)}</title></head>"
            f"<body><pre>{body}</pre></body></html>"
        )
    if fmt == "m2":
        status = "success" if payload.get("success") else "failure"
        data = json.dumps(payload.get("data", {}), indent=2, default=str)
        return (
            f"# Dome Response\n\n"
            f"- status: {status}\n"
            f"- message: {payload.get('message', '')}\n\n"
            "```json\n"
            f"{data}\n"
            "```"
        )
    return str(payload.get("message", ""))



__dome_uuid__ = "eec99490-f947-409f-bcf5-7f679aa9284f"
__dome_owner__ = "noument"   # J179 W3 4.3: the package is the canon custodian's (DEC091 entangled-source-live)
__dome_version__ = "0.1.0"
__dome_updated__ = "2026-04-11"
__dome_type__ = "common"

# ============================== DOME ACCESS TYPES ==============================
# The five access types for dome invocation control.
# See call.py _check_dome_access() for enforcement logic.
#
#   private   — only the owner agent can invoke
#   common    — belongs to all, no owner semantics (framework, templates)
#   shared    — has owner but any sister invokes freely (DEFAULT)
#   sharable  — owner-gated: caller must have consent before use
#   visible   — delegation-only: caller asks owner to run and return output
#
DOME_TYPES = frozenset({"private", "common", "shared", "sharable", "visible"})
DOME_TYPE_DEFAULT = "shared"

# ============================== DOCUMENTATION ==============================



# ============================== SCENE / OPERATION ==============================

def _check_mutating_when(name: str, entries) -> None:
    """T5673: a mutating_when entry is `arg` or `arg=v1|v2`; one that cannot be read refuses to register."""
    for entry in tuple(entries or ()):
        arg, sep, values = str(entry).partition("=")
        if not arg.strip() or (sep and not [v for v in values.split("|") if v.strip()]):
            raise ValueError(f"Scenario {name}: mutating_when entry {entry!r} is neither 'arg' nor 'arg=v1|v2' (T5673)")


def _mutating_when_given(cfg: Any, entry: str) -> bool:
    """Is this mutating_when entry met by the call? `arg`: the argument is given (truthy). `arg=v1|v2`: its value,
    stripped, is one of the listed values -- any other value (or none) is not a write."""
    if cfg is None:
        return False
    arg, sep, values = str(entry).partition("=")
    value = getattr(cfg, arg.strip(), None)
    if not sep:
        return value not in (None, "", False, "false", [], 0)
    return str(value if value is not None else "").strip() in {v.strip() for v in values.split("|") if v.strip()}


# T6081 (grazient 8710 row 3; POL041 R2, R3, Q4, Q9): a procedurally complex verb's consent IS its run mode. The mode
# words are the ontoterms (R3); the W layer's words map onto them (Q4: an authorized opmode run IS an oprun). A verb
# declares which spelling it reads, and the framework hands it that spelling, so no caller and no handler changes.
_RUN_MODE_ONTOTERM = {"dryrun": "dryrun", "tmprun": "tmprun", "oprun": "oprun",
                      "drymode": "dryrun", "tmpmode": "tmprun", "opmode": "oprun"}
_RUN_MODE_SPELLING = {"ontoterm": {"dryrun": "dryrun", "tmprun": "tmprun", "oprun": "oprun"},
                      "wmode": {"dryrun": "drymode", "tmprun": "tmpmode", "oprun": "opmode"}}


def _run_mode_consent_kind(name: str, value: Any) -> str:
    """'' (not declared), 'ontoterm' (True) or 'wmode'; anything else refuses to register (T6081)."""
    if value is None or value is False or value == "":
        return ""
    if value is True:
        return "ontoterm"
    kind = str(value).strip().lower()
    if kind not in _RUN_MODE_SPELLING:
        raise ValueError(f"Scenario {name}: run_mode_consent={value!r} is not True, 'ontoterm' or 'wmode' (T6081)")
    return kind


@dataclass
class Scene:
    """A named action with a handler."""
    name: str
    handler: Optional[Callable] = None
    help_text: str = ""
    args: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    read_only: bool = False
    module: str = "base"
    namespace: str = ""
    alias_for: Optional[str] = None
    compatibility: Dict[str, Any] = field(default_factory=dict)
    execution_surface: str = "contained"
    surface_policy: str = "require_capability"
    execution_policy: str = "fail_closed"
    fallback: str = "forbidden_unless_declared"
    actuator_provider: str = "auto"
    receiver_readiness: str = "not_required"
    delivery_profile: Dict[str, Any] = field(default_factory=dict)
    delivery_contract: str = ""
    # T5625 (operator direction via knowent, N6608): a scenario that CHANGES anything declares
    # it; the framework then refuses to call its handler without --yapply (see _mutation_gate).
    mutating: bool = False
    # T6035: a scenario whose job is to JUDGE declares it: "gate" (red fails) or "report_only" (red answers success
    # unless --strict). The framework then reads its data.judgement (Results.verdict) and refuses a judge without one.
    judges: str = ""
    # T6035: how a family whose handlers already compute a verdict is READ -- result -> failing items ([] green, None
    # no verdict). Declared by the dome, applied by the framework on the CLI paths only (composition calls the handler).
    judgement_from: Optional[Callable[[Dict[str, Any]], Optional[list]]] = None
    preview: bool = False
    # POL041: the name of the verb's OWN preview flag (e.g. "dry_run"). Without consent the
    # framework sets it and labels the answer PREVIEW -- a write-unless-told-not-to verb
    # converts with this one declaration.
    preview_via: str = ""
    # POL041: a READER that writes only when one of these arguments is given (j.goal --set):
    # the gate applies only to that call; a plain read never needs consent.
    mutating_when: tuple = ()
    # T6081: "" | "ontoterm" | "wmode" -- the verb's consent is its run mode (POL041 R2), in that spelling.
    run_mode_consent: str = ""
    # POL041: an operator RULING that exempts this verb from the consent gate (e.g. "POL041-Q2": messaging is
    # its own consent). Declared in the verb so the exemption is visible where it applies; it never gates.
    consent_exempt: str = ""
    # POL041 Q6 (T6096): the verb's declared EFFECT. "read_external" = an effect-free external read (a listing, a
    # search, a status check): it changes nothing and spends nothing, so it is not gated. It never gates here; the
    # mutation audit accepts it only for a verb POL041 Q6's applies_to names and that reaches no write.
    effect: str = ""
    # T8233 (N8198): a scenario that loads the host (a fleet scan, a test suite, a rebuild) declares it; the framework
    # then defers it while the host is at or above the load gate (see _load_gate). It never gates a plain read.
    heavy: bool = False

    def is_executable(self) -> bool:
        return self.handler is not None


@dataclass
class Operation:
    """A composable sub-unit below the scenario level."""
    name: str
    handler: Callable = None
    doc: str = ""
    module: str = "base"
    tags: List[str] = field(default_factory=list)


# ============================== PRINTER MODE ==============================



# ============================== KERNEL ==============================

class Kernel:
    """
    The minimum viable dome.

    Subclass this, override register_scenarios(), add handlers.
    That's it. No colors, no MCP, no trips -- just scenarios.

    For the full framework, subclass Dome instead.
    """

    dome_owner: str = ""
    DOME_NAMESPACES: ClassVar[tuple[str, ...]] = ()


    def __init__(self, name: str = None, logger: logging.Logger = None):
        self.name = name or self._infer_name()
        self.logger = logger or logging.getLogger(self.name)
        self._scenes: Dict[str, Scene] = {}
        self._operations: Dict[str, Operation] = {}
        self._args: Dict[str, dict] = {}

    def _infer_name(self) -> str:
        cls_name = self.__class__.__name__
        if cls_name.endswith("Dome"):
            return cls_name[:-4].lower()
        return cls_name.lower()

    # ---- Registration ----

    @staticmethod
    def scenario_namespace(name: str) -> str:
        """Return the hosted namespace segment for dotted scenario names."""
        return name.split(".", 1)[0] if "." in name else ""

    @classmethod
    def declared_dome_namespaces(cls) -> tuple[str, ...]:
        """Return normalized namespace declarations for this dome class.

        DOME_NAMESPACES is the framework contract for hosted namespaces. Empty
        means the dome has no declared hosted namespace contract yet, preserving
        existing bare-action domes while audits migrate them deliberately.
        """
        raw = getattr(cls, "DOME_NAMESPACES", ())
        if isinstance(raw, str):
            raw = (raw,)
        elif isinstance(raw, dict):
            raw = tuple(raw.keys())
        try:
            return tuple(str(item).strip() for item in raw if str(item).strip())
        except TypeError:
            return ()

    def add_scenario(self, name: str, handler: Callable,
                     help_text: str = "", tags: List[str] = None,
                     read_only: bool = False, *, replace: bool = False,
                     alias_for: Optional[str] = None,
                     compatibility: Optional[Dict[str, Any]] = None,
                     execution_surface: str = "contained",
                     surface: Optional[str] = None,
                     surface_policy: str = "require_capability",
                     execution_policy: str = "fail_closed",
                     fallback: str = "forbidden_unless_declared",
                     actuator_provider: str = "auto",
                     receiver_readiness: str = "not_required",
                     delivery_profile: Optional[Dict[str, Any]] = None,
                     delivery_contract: str = "",
                     mutating: bool = False,
                     preview: bool = False,
                     preview_via: str = "",
                     mutating_when: tuple = (),
                     run_mode_consent: Any = False,
                     consent_exempt: str = "",
                     effect: str = "",
                     judges: Any = False,
                     judgement_from: Optional[Callable[[Dict[str, Any]], Optional[list]]] = None,
                     heavy: bool = False):
        """Register a named scenario with a handler.

        heavy=True (T8233, N8198): the scenario loads the host; the framework defers it -- the handler is NOT called --
        while the 1-minute load per core is at or above SOL_HEAVY_LOAD_PER_CORE (default 4) AND the CPU's measured idle
        share is below SOL_HEAVY_CPU_IDLE_MIN (default 0.25) or unmeasurable (T10154). --load_override=<reason> runs it
        anyway, on purpose.

        mutating=True (T5625): the scenario changes something, so the framework runs its handler
        only under --yapply; preview=True: the handler computes its own preview and is called
        without --yapply (it must hold back when yapply is false).

        mutating_when names the arguments that make a call write: an entry `name` gates when that argument is given;
        an entry `name=v1|v2` (T5673) gates when the argument's VALUE is one of those -- for a verb whose writing is a
        value of one argument, e.g. j.run's --mode=tmprun|oprun, while --mode=dryrun stays a free read.

        run_mode_consent (T6081, POL041 R2): a procedurally complex verb whose consent is its --run_mode. True reads the
        ontoterms (dryrun|tmprun|oprun); 'wmode' reads the W words (drymode|tmpmode|opmode). No mode is the dryrun
        preview; --yapply with no mode is oprun; an explicit mode wins; an unknown word is refused before the handler.
        It is the whole consent of the verb, so it combines with no other consent declaration."""
        _check_mutating_when(name, mutating_when)
        rm_kind = _run_mode_consent_kind(name, run_mode_consent)
        if rm_kind and (mutating or preview or preview_via or mutating_when or consent_exempt or read_only or effect):
            raise ValueError(f"Scenario {name}: run_mode_consent is the verb's whole consent (POL041 R2); it cannot "
                             "also declare mutating/preview/preview_via/mutating_when/consent_exempt/read_only/effect "
                             "(T6081)")
        effect = str(effect or "")
        if effect not in ("", "read_external"):
            raise ValueError(f"Scenario {name}: effect={effect!r} is not a known effect (known: 'read_external', T6096)")
        if effect == "read_external" and (mutating or preview or preview_via or mutating_when):
            raise ValueError(f"Scenario {name}: effect='read_external' declares an effect-free read, so it cannot also "
                             "declare mutating/preview/preview_via/mutating_when (POL041 Q6, T6096)")
        if name in self._scenes and not replace:
            raise ValueError(
                f"Scenario already registered: {name}. "
                "Use replace=True for intentional override or add_scenario_alias()."
            )
        judges_mode = _normalize_judges(judges)
        effective_surface = str(surface or execution_surface or "contained").strip() or "contained"
        scene = Scene(
            name=name,
            handler=handler,
            help_text=help_text or f"Run {name}",
            tags=tags or [],
            read_only=read_only,
            module=getattr(self, '_current_module', 'base'),
            namespace=self.scenario_namespace(name),
            alias_for=alias_for,
            compatibility=dict(compatibility or {}),
            execution_surface=effective_surface,
            surface_policy=surface_policy or "require_capability",
            execution_policy=execution_policy or "fail_closed",
            fallback=fallback or "forbidden_unless_declared",
            actuator_provider=actuator_provider or "auto",
            receiver_readiness=receiver_readiness or "not_required",
            delivery_profile=dict(delivery_profile or {}),
            delivery_contract=delivery_contract or "",
            mutating=bool(mutating or preview_via or mutating_when),
            preview=bool(preview or preview_via),
            preview_via=str(preview_via or ""),
            mutating_when=tuple(mutating_when or ()),
            run_mode_consent=rm_kind,
            consent_exempt=str(consent_exempt or ""),
            effect=effect,
            judges=judges_mode,
            judgement_from=judgement_from,
            heavy=bool(heavy),
        )
        if heavy and "load_override" not in self._args:
            self.add_arg("load_override", {"type": "string", "default": "",
                                           "help": "T8233: run a scenario declared heavy even at or above the load gate "
                                                   "(SOL_HEAVY_LOAD_PER_CORE, default 4 per core); give the reason"})
        if preview_via:
            scene.handler = self._pol041_preview_wrapper(name, handler, str(preview_via))
        self._scenes[name] = scene
        if (mutating or preview_via or mutating_when or rm_kind) and "yapply" not in self._args:
            # T6323 (knowent 216a): registered once per dome, so this default must be true of EVERY verb in it --
            # the per-verb contract is rendered at parse time by consent_help() from scene_consent().
            self.add_arg("yapply", {"type": "bool", "help": self.consent_help([])})
        self._register_judge_flags(judges_mode)

    def add_scenario_alias(self, alias_name: str, target_name: str,
                           help_text: str = "",
                           compatibility: Optional[Dict[str, Any]] = None,
                           tags: Optional[List[str]] = None,
                           read_only: Optional[bool] = None) -> None:
        """Register an explicit compatibility alias for an existing scenario.

        T10579: with no read_only passed, the alias states its target's -- an alias is the same verb under another
        name. The default used to be True and the target's was never read, so an alias of a writer was served
        read_only=True next to the consent gate T5673 copies (raeschent, 2026-11-04: the aliases of one product).
        """
        if target_name not in self._scenes:
            raise KeyError(f"Alias target is not registered: {target_name}")
        target_scene = self._scenes[target_name]

        compat = {"kind": "alias", "target": target_name}
        compat.update(compatibility or {})

        async def _alias_handler(
            app,
            _target=target_name,
            _dome=self,
            _alias=alias_name,
            _compat=compat,
        ):
            if (
                _compat.get("kind") == "compat_deprecation"
                and not bool(_compat.get("forward"))
            ):
                desc = _dome.self_describe()
                owner = desc.get("dome_owner", "")
                prefix = desc.get("name") or _dome.component_name
                address = f"sol {owner}/{prefix}/{_target}" if owner else f"sol <dome-address>/{_target}"
                message = (
                    f"'{_alias}' is a deprecated compatibility alias for "
                    f"'{_target}'. Use the canonical name."
                )
                return Results.fail(
                    message,
                    data={
                        "failure_kind": "deprecated_alias",
                        "deprecated_alias": _alias,
                        "canonical_target": _target,
                        "recovery_command": address,
                    },
                )
            handler = _dome._scenes[_target].handler
            if inspect.iscoroutinefunction(handler):
                return await handler(app)
            return handler(app)

        alias_tags = list(tags or [])
        if "alias" not in alias_tags:
            alias_tags.append("alias")
        self.add_scenario(
            alias_name,
            _alias_handler,
            help_text or f"Alias for {target_name}",
            alias_tags,
            target_scene.read_only if read_only is None else read_only,
            alias_for=target_name,
            compatibility=compat,
            execution_surface=target_scene.execution_surface,
            surface_policy=target_scene.surface_policy,
            execution_policy=target_scene.execution_policy,
            fallback=target_scene.fallback,
            actuator_provider=target_scene.actuator_provider,
            receiver_readiness=target_scene.receiver_readiness,
            delivery_profile=target_scene.delivery_profile,
            delivery_contract=target_scene.delivery_contract,
        )
        # T5673 (POL041, L172): an alias is the same verb under another name, so it carries its target's consent gate.
        # A gate is indexed by the scene it is given; the alias scene used to carry none of these, so `task.update`
        # wrote without consent while t.update refused. Copied as attributes, not re-declared: a preview_via target's
        # registered handler is already the wrapper the alias calls, so wrapping again would preview twice.
        alias_scene = self._scenes[alias_name]
        for attr in ("mutating", "preview", "preview_via", "mutating_when", "run_mode_consent",
                     "consent_exempt", "effect"):
            setattr(alias_scene, attr, getattr(target_scene, attr))

    def validate_namespace_contract(self) -> Dict[str, Any]:
        """Validate this dome's namespace declaration against registered scenes."""
        declared = list(self.declared_dome_namespaces())
        scenario_namespaces = sorted({
            scene.namespace for scene in self._scenes.values() if scene.namespace
        })
        # animent b610 (2026-10-12): the framework registers its own built-ins (do.help, do.list, do.scenarios,
        # do.print) under "do", which no dome declares -- so `undeclared` always held "do", ok was false in every dome,
        # and the two real gaps it hid (anim's avatar.*, wav2lip's stream.*) read as the same noise.
        undeclared = [
            namespace for namespace in scenario_namespaces
            if declared and namespace not in declared and namespace not in FRAMEWORK_NAMESPACES
        ]
        aliases = {
            name: {
                "target": scene.alias_for,
                "compatibility": dict(scene.compatibility),
            }
            for name, scene in sorted(self._scenes.items())
            if scene.alias_for
        }
        return {
            "declared_namespaces": declared,
            "scenario_namespaces": scenario_namespaces,
            "undeclared_scenario_namespaces": undeclared,
            "aliases": aliases,
            "ok": not undeclared,
        }

    @staticmethod
    def scene_execution_contract(scene: Scene) -> Dict[str, Any]:
        """Return OS059/OS060 execution metadata for a registered scene -- and its CONSENT gate (RC039).

        RC039 / knowent e518 X3 (N6718): no surface a caller reads before calling showed a verb's gate, so an exempt
        send read as a preview and sent twice. This function feeds every do.list, do.scenarios and describe row, so
        the gate is derived here, once, from what the Scene declares (Kernel.scene_consent)."""
        consent, detail = Kernel.scene_consent(scene)
        return {
            "execution_surface": scene.execution_surface,
            "surface_policy": scene.surface_policy,
            "execution_policy": scene.execution_policy,
            "fallback": scene.fallback,
            "actuator_provider": scene.actuator_provider,
            "receiver_readiness": scene.receiver_readiness,
            "delivery_profile": dict(scene.delivery_profile),
            "delivery_contract": scene.delivery_contract,
            "consent": consent,
            "consent_detail": detail,
        }

    # T6370: an exemption the operator has ruled STANDING renders as that ruling; any other consent_exempt is the
    # retired form SE038 (2026-09-25) ended. POL041 Q7: "no need of yapply for comm" -- the operator, 2026-09-29T21:38Z,
    # AskUserQuestion in raeschent's session 6bba8bd6 -- recorded as Q7-comm-needs-no-yapply in POL041's rulings.
    _STANDING_CONSENT_RULINGS = {
        "POL041-Q7": "the operator's standing ruling 2026-09-29 (POL041 Q7): no need of yapply for comm",
        # DEC229 r2: "The binding is the consent" -- the operator, 2026-09-29T22:34:29Z (session d8303363).
        "POL041-Q8": "the operator's standing ruling 2026-09-29 (POL041 Q8): a binding bound under --yapply is its "
                     "fires' consent",
    }

    _CONSENT_HELP_GENERIC = ("apply: the consent word (T5625). A verb DECLARED gated acts only with --yapply "
                             "and without it refuses or previews; an undeclared verb may write on a bare call. "
                             "THIS verb's contract: its do.list row, execution_contract.consent")

    def consent_help(self, argv) -> str:
        """T6323: --yapply's help for the scenario argv names (-x / --scene / --scenario, with or without '='),
        rendered from scene_consent() -- the source do.list reads. Unresolvable: only what is true of every verb."""
        argv = [str(a) for a in (argv or [])]
        name = None
        for i, a in enumerate(argv):
            if a in ("-x", "--scene", "--scenario") and i + 1 < len(argv):
                name = argv[i + 1]
                break
            for flag in ("--scene=", "--scenario="):
                if a.startswith(flag):
                    name = a[len(flag):]
                    break
            if name:
                break
        scene = self._scenes.get(name) if name else None
        if scene is None:
            return self._CONSENT_HELP_GENERIC
        consent, detail = self.scene_consent(scene)
        if consent == "yapply":
            without = detail.get("without") or "refused: needs_yapply, nothing done"
            only = f" (only with --{', --'.join(detail['only_when'])})" if detail.get("only_when") else ""
            return f"apply (T5625). THIS verb ({name}): gated{only} -- acts only with --yapply; without it: {without}"
        if consent == "run_mode":
            return (f"apply (T5625). THIS verb ({name}): a complex verb -- its run mode is the consent (POL041 R2): no "
                    "mode is a dryrun preview; --run_mode=tmprun writes only under _tmp; --run_mode=oprun (or "
                    "--yapply) acts live")
        if consent == "none":
            if detail.get("effect") == "read_external":
                return (f"apply (T5625). THIS verb ({name}): an effect-free external read (POL041 Q6) -- it changes and "
                        "spends nothing, so --yapply changes nothing")
            return f"apply (T5625). THIS verb ({name}): read-only -- --yapply changes nothing"
        if consent == "exempt":
            if detail.get("standing"):
                return (f"apply (T5625). THIS verb ({name}): exempt under {detail.get('ruling')} -- "
                        f"{detail.get('authority')}: it acts on every call; there is no preview, and --yapply changes "
                        "nothing")
            return (f"apply (T5625). THIS verb ({name}): exempt under {detail.get('ruling')} -- it ACTS WITHOUT "
                    "consent (a retired form, shown so it is seen)")
        return (f"apply (T5625). THIS verb ({name}): undeclared -- neither read-only nor gated; a bare call may "
                "WRITE. Whether it does is the mutation audit's to read (canon.dome.mutation.audit)")

    @staticmethod
    def scene_consent(scene: Scene):
        """(consent, detail) for a scene, from its declarations only (RC039; the operator's ontoterms, SE038):
        yapply | none | exempt | undeclared. `exempt` is a retired form under the operator's 2026-09-25 ruling
        (Q2 and Q5 superseded) and is shown so it is seen, not endorsed."""
        if getattr(scene, "consent_exempt", ""):
            standing = Kernel._STANDING_CONSENT_RULINGS.get(str(scene.consent_exempt))
            if standing:
                return "exempt", {"ruling": scene.consent_exempt, "acts_without_consent": True, "standing": True,
                                  "authority": standing}
            return "exempt", {"ruling": scene.consent_exempt, "acts_without_consent": True,
                              "retired_form": "the operator ruled 2026-09-25 (SE038) that --yapply and --run_mode "
                                              "are the only consent words; Q2 and Q5 are superseded"}
        rm_kind = getattr(scene, "run_mode_consent", "")
        if rm_kind:
            return "run_mode", {
                "forms": ["--run_mode=oprun", "--yapply"],
                "modes": {"dryrun": "reports only",
                          "tmprun": "writes only under the run's own _tmp storage root (POL041 Q9)",
                          "oprun": "the operational run: the consent to act live"},
                "spelling": rm_kind, "verb_words": dict(_RUN_MODE_SPELLING[rm_kind]),
                "without": "dryrun: no mode is the preview (POL041 R2); --yapply with no mode is oprun",
                "authority": "POL041 R2, R3, Q4, Q9 (T6081)"}
        if getattr(scene, "mutating", False):
            detail = {"forms": ["--yapply", "--run_mode=oprun"], "without": "refused: needs_yapply, nothing done"}
            when = list(getattr(scene, "mutating_when", ()) or ())
            if when:
                detail["only_when"] = when
            if getattr(scene, "preview_via", ""):
                detail["preview_via"] = scene.preview_via
                detail["without"] = f"PREVIEW through --{scene.preview_via}, nothing written"
            elif getattr(scene, "preview", False):
                # T9595: _mutation_gate calls a preview=True handler on a bare call and the handler holds back -- it is
                # not refused, and saying so stated a refusal that never happens
                detail["without"] = "PREVIEW: the handler computes its own preview, nothing written"
            return "yapply", detail
        if getattr(scene, "effect", "") == "read_external":
            return "none", {"reason": "declared effect-free external read (POL041 Q6)", "effect": "read_external"}
        if getattr(scene, "read_only", False):
            return "none", {"reason": "declared read-only"}
        return "undeclared", {"reason": "neither read-only nor gated -- whether it writes is the mutation audit's "
                                        "to read (canon.dome.mutation.audit)"}

    def _register_judge_flags(self, judges_mode: str) -> None:
        if judges_mode == "gate" and "report" not in self._args:
            # T6000: measured 2026-09-27, no dome declares --report. W944's step asks w.lval for its TOTAL, not its
            # verdict -- a reader of the data says so, and the gate stays the default for every done check.
            self.add_arg("report", {"type": "bool",
                                    "help": "a gate judge exits non-zero on red; --report answers success (the "
                                            "judgement and the RED message stay) for a caller that reads the data, "
                                            "not the verdict (T6035)"})
        if judges_mode == "report_only" and "strict" not in self._args:
            # T6035: measured 2026-09-27, no dome declares --strict, so the framework's cannot steal one.
            self.add_arg("strict", {"type": "bool",
                                    "help": "a report-only judge answers success on red; --strict makes that red "
                                            "fail (non-zero exit), as a gate or done check needs (T6035)"})

    def declare_judge(self, name: str, judges: Any = True,
                      judgement_from: Optional[Callable[[Dict[str, Any]], Optional[list]]] = None) -> None:
        """T6035: declare an already-registered scenario a judge -- for a family a dome composes by discovery (canon's
        health.*.check), declared by the same rule. Same fields and flags as add_scenario(judges=...)."""
        if name not in self._scenes:
            raise KeyError(f"declare_judge: no scenario {name!r} is registered")
        mode = _normalize_judges(judges)
        scene = self._scenes[name]
        scene.judges = mode
        if judgement_from is not None:
            scene.judgement_from = judgement_from
        self._register_judge_flags(mode)

    def _apply_judgement(self, scene: Scene, app: Any, result: Any) -> Any:
        """T6035: a judgement is its verdict, on every parse path.

        * a result carrying data.judgement (dome.judgement.v1) that is red answers success false and names its
          failing items -- whatever the handler's own headline said, declared or not;
        * judges="report_only" answers success on red, marked RED, unless --strict; a gate answers success on red
          only under --report, for a caller that reads the data rather than the verdict (marked RED all the same);
        * a scenario DECLARED a judge that returns no judgement is refused: without one, green and 'did not judge'
          read the same, which is the defect this rule removes (L173)."""
        mode = getattr(scene, "judges", "") or ""
        data = result.get("data") if isinstance(result, dict) else None
        judgement = data.get("judgement") if isinstance(data, dict) else None
        reader = getattr(scene, "judgement_from", None)
        if judgement is None and callable(reader) and isinstance(result, dict) and isinstance(data, dict):
            try:
                failing = reader(result)
            except Exception as exc:                        # a reader that breaks is not a green verdict
                failing = None
                data["judgement_reader_error"] = f"{type(exc).__name__}: {exc}"
            if failing is not None:
                judgement = {"schema": JUDGEMENT_SCHEMA, "red": bool(failing), "failing": list(failing),
                             "failing_count": len(failing), "checked": None,
                             "handler_message": str(result.get("message") or ""), "read_by": "judgement_from"}
                data["judgement"] = judgement
        if not (isinstance(judgement, dict) and judgement.get("schema") == JUDGEMENT_SCHEMA):
            if mode and not (isinstance(result, dict) and result.get("success", True) is False):
                return Results.fail(
                    f"{scene.name}: declared judges={mode!r} but returned no judgement ({JUDGEMENT_SCHEMA}) -- a "
                    f"judge that does not say red or green cannot be read as green; answer with Results.verdict (T6035)",
                    {**(data if isinstance(data, dict) else {}), "refused": "judge_without_judgement"})
            return result
        failing = list(judgement.get("failing") or [])
        red = bool(judgement.get("red")) or bool(failing)
        cfg = getattr(app, "config", None)
        strict = bool(getattr(cfg, "strict", False))
        report = bool(getattr(cfg, "report", False))
        judgement.update(red=red, failing_count=len(failing), mode=mode or "gate", strict=strict, report=report)
        if not red:
            result["success"] = result.get("success", True) is not False
            return result
        base = judgement.get("handler_message")
        if base is None:
            base = str(result.get("message") or "")
        head = _judgement_headline(judgement)
        if mode == "report_only" and not strict:
            result["success"] = True
            lead = "RED (report-only; --strict fails it)"
        elif mode == "gate" and report:
            result["success"] = True
            lead = "RED (--report: answered success for a reader of the data)"
        else:
            result["success"] = False
            lead = "RED (--strict)" if mode == "report_only" else "RED"
        result["message"] = f"{lead} -- {head}" + (f" -- {base}" if base else "")
        return result

    def set_execution_surface_resolver(self, resolver: Callable[..., Dict[str, Any]]) -> None:
        """Inject the clengine/runtime OS059 capability resolver."""
        self._execution_surface_resolver = resolver

    def _resolver_from_app(self, app: Any) -> Optional[Callable[..., Dict[str, Any]]]:
        cfg = getattr(app, "config", None)
        for attr in ("execution_surface_resolver", "surface_resolver", "capability_resolver"):
            resolver = getattr(cfg, attr, None) if cfg is not None else None
            if callable(resolver):
                if inspect.ismethod(resolver) and getattr(resolver, "__self__", None) is cfg:
                    resolver = resolver.__func__
                return resolver
        resolver = getattr(self, "_execution_surface_resolver", None)
        return resolver if callable(resolver) else None

    def _call_execution_surface_resolver(
        self,
        resolver: Callable[..., Dict[str, Any]],
        scene: Scene,
        app: Any,
    ) -> Dict[str, Any]:
        cfg = getattr(app, "config", None)
        payload = {
            "clengine": getattr(cfg, "clengine", "codex") if cfg is not None else "codex",
            "sandbox_mode": getattr(cfg, "sandbox_mode", "") if cfg is not None else "",
            "host_surface": getattr(cfg, "host_surface", "") if cfg is not None else "",
            "host_surface_evidence": getattr(cfg, "host_surface_evidence", "") if cfg is not None else "",
            "scene": scene,
            "scene_name": scene.name,
            "execution_surface": scene.execution_surface,
            "dome": self,
            "app": app,
        }
        try:
            signature = inspect.signature(resolver)
        except ValueError:
            return resolver()
        if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in signature.parameters.values()):
            return resolver(**payload)
        accepted = {
            key: value for key, value in payload.items()
            if key in signature.parameters
        }
        return resolver(**accepted)

    def _resolve_execution_surface(self, scene: Scene, app: Any) -> Dict[str, Any]:
        resolver = self._resolver_from_app(app)
        if resolver is None:
            return {
                "available_surfaces": ["contained"],
                "unavailable_surfaces": [scene.execution_surface] if scene.execution_surface != "contained" else [],
                "evidence": [],
                "confidence": "low",
                "failure_kind": "resolver_unavailable",
                "resolver_version": "",
                "policy": scene.surface_policy,
            }
        result = self._call_execution_surface_resolver(resolver, scene, app)
        return result if isinstance(result, dict) else {
            "available_surfaces": ["contained"],
            "unavailable_surfaces": [scene.execution_surface] if scene.execution_surface != "contained" else [],
            "evidence": [],
            "confidence": "low",
            "failure_kind": "resolver_invalid_result",
            "resolver_version": "",
            "policy": scene.surface_policy,
        }

    @staticmethod
    def _yapply_given(app: Any) -> bool:
        """POL041 consent: --yapply (a bool, or the string 'true' some domes register; 'false' is
        not consent) or --run_mode=oprun, the operational run. 'uprun' was a misspelling and is
        NOT consent -- it falls into the safe direction."""
        cfg = getattr(app, "config", None)
        val = getattr(cfg, "yapply", False)
        if isinstance(val, str):
            given = val.strip().lower() in ("true", "1", "yes", "y")
        else:
            given = bool(val)
        mode = str(getattr(cfg, "run_mode", "") or "").strip().lower().replace("-", "_")
        return given or mode == "oprun"

    def _pol041_preview_wrapper(self, name: str, handler: Callable, flag: str) -> Callable:
        """Wrap a write-unless-told-not-to handler: without consent, set its own preview flag and
        say PREVIEW (applied false). Only the REGISTERED handler is wrapped; direct in-dome calls
        to the original method are untouched."""
        kernel = self

        def _annotate(res):
            if isinstance(res, dict):
                handler_message = str(res.get("message") or "")
                if res.get("success") is False:
                    # A REFUSAL keeps its own words: a person must not read a clean preview of an
                    # act the handler refused (s000, j.flatten --j=J093, msg-20260925-065719).
                    res["message"] = f"{name}: PREVIEW (refused) -- {handler_message}"
                else:
                    res["message"] = f"{name}: PREVIEW -- nothing written; add --yapply to apply"
                data = res.get("data")
                if not isinstance(data, dict):
                    data = {}
                    res["data"] = data
                data["applied"] = False
                data["preview_forced"] = True
                data["handler_message"] = handler_message
            return res

        def _needs_preview(app) -> bool:
            if kernel._yapply_given(app):
                return False
            cfg = getattr(app, "config", None)
            if cfg is not None and bool(getattr(cfg, flag, False)):
                return False   # the caller asked for its own preview explicitly
            if cfg is not None:
                setattr(cfg, flag, True)
            return True

        if inspect.iscoroutinefunction(handler):
            async def _wrapped(app=None):
                forced = _needs_preview(app)
                res = await handler(app)
                return _annotate(res) if forced else res
        else:
            def _wrapped(app=None):
                forced = _needs_preview(app)
                res = handler(app)
                return _annotate(res) if forced else res
        # Carry the wrapped handler's identity AND its attributes (__dict__): a dome that marks its
        # handlers (projects' _flat_guard) must still see the mark through this wrapper.
        functools.update_wrapper(_wrapped, handler)
        _wrapped._pol041_preview_via = flag
        return _wrapped

    def _mutation_gate(self, scene: Scene, app: Any) -> Optional[Dict[str, Any]]:
        """T5625: a scenario declared mutating runs its handler only under --yapply.

        Without it the handler is NOT called -- a handler that cannot preview is never trusted to
        hold back -- and the answer FAILS, so a caller that forgot --yapply learns it instead of
        reading a silent no-op as done (N6608: 'a verb that writes by default makes every let-me-
        check a live change'). A handler that declares preview=True computes its own preview."""
        # T5673 (POL041): --read_only_call reaches only a scenario DECLARED read_only -- refused before the handler, and no
        # consent word unlocks it. A verb that runs record-supplied commands (t.queue's done-check probe) is then as safe
        # as the declarations, which the mutation audit verifies (declared_ro_but_writes).
        if _flag_given(getattr(getattr(app, "config", None), "read_only_call", False)) and not getattr(
                scene, "read_only", False):
            return Results.fail(
                f"{scene.name} is not declared read-only; a --read_only_call reaches only declared reads. Nothing ran.",
                {"failure_kind": "read_only_call_refused", "applied": False, "scenario": scene.name,
                 "rule": "T5673: a read-only call reaches only a scenario declared read_only"})
        if getattr(scene, "run_mode_consent", ""):
            return self._run_mode_consent_gate(scene, app)
        if not getattr(scene, "mutating", False) or getattr(scene, "preview", False):
            return None
        when = tuple(getattr(scene, "mutating_when", ()) or ())
        if when:
            cfg = getattr(app, "config", None)
            given = [a for a in when if _mutating_when_given(cfg, a)]
            if not given:
                return None   # a plain read: the writing arguments are absent
        if self._yapply_given(app):
            return None
        return Results.fail(
            f"{scene.name} changes state; nothing was done. Re-run with --yapply to apply.",
            {"failure_kind": "needs_yapply", "applied": False, "scenario": scene.name,
             "rule": "T5625: a verb that changes anything acts only with --yapply"},
        )

    def _load_gate(self, scene: Scene, app: Any) -> Optional[Dict[str, Any]]:
        """T8233 (N8198): a scenario declared heavy runs only below the load gate.

        Measured 2026-10-12: noument launched cron.beat.run into 243 and 310 load on 16 cores, twice, beside its own load
        check -- "check load first" was a habit, skipped exactly when it mattered. At or above the gate the handler is
        NOT called and the answer FAILS with failure_kind deferred_load: a deferral, never a pass, so a done-check that
        defers cannot close a task. --load_override=<reason> runs it. An unreadable load runs (said on stderr)."""
        if not getattr(scene, "heavy", False):
            return None
        cfg = getattr(app, "config", None)
        override = str(getattr(cfg, "load_override", "") or "").strip()
        reading = _host_load_reader()
        if reading is None:
            print(f"[load gate] {scene.name}: host load unreadable; running unmeasured (T8233)", file=sys.stderr)
            return None
        load1, cores = reading
        per_core = round(load1 / max(int(cores), 1), 2)
        threshold = _heavy_load_threshold()
        if per_core < threshold:
            return None
        if override:
            print(f"[load gate] {scene.name}: {per_core} load per core >= {threshold:g}; run by --load_override: "
                  f"{override}", file=sys.stderr)
            return None
        # T10154: load counts runnable threads, and a GUI event inflates it at an idle CPU -- the CPU's measured idle
        # share decides at or above the load gate. Unmeasured keeps the load verdict.
        admits, cpu_idle, idle_min = _cpu_idle_admits()
        if admits:
            print(f"[load gate] {scene.name}: {per_core} load per core >= {threshold:g}, but the CPU is "
                  f"{cpu_idle:.0%} idle (>= {idle_min:.0%}): running (T10154)", file=sys.stderr)
            return None
        _record_load_deferral(scene.name, load1, cores, per_core, threshold, cpu_idle=cpu_idle)
        idle_said = "unmeasured" if cpu_idle is None else f"{cpu_idle:.0%} idle"
        return Results.fail(
            f"{scene.name} is declared heavy and the host is at {per_core} load per core (>= {threshold:g}) with the "
            f"CPU {idle_said} (< {idle_min:.0%} or unmeasured): deferred, nothing ran. This is a deferral, not a "
            f"verdict on {scene.name}'s subject; it runs when the load drops, or now with --load_override=<reason>.",
            {"failure_kind": "deferred_load", "outcome": "deferred_load", "applied": False, "scenario": scene.name,
             "load1": load1, "cores": cores, "per_core": per_core, "threshold": threshold,
             "cpu_idle": cpu_idle, "cpu_idle_min": idle_min,
             "rule": "T8233 (N8198), T10154: a scenario declared heavy runs below the load gate, or above it while "
                     "the CPU is measurably idle"})

    def _run_mode_consent_gate(self, scene: Scene, app: Any) -> Optional[Dict[str, Any]]:
        """T6081 (POL041 R2, Q4, Q9): resolve a complex verb's run mode once, in the verb's own spelling.

        An explicit mode wins; with none, --yapply means oprun and nothing means the dryrun preview. A word that is
        neither an ontoterm nor a W word is refused before the handler ('uprun' was a misspelling, never consent).
        --yapply is set to exactly 'the mode is oprun', so a handler that reads it cannot act live in a dryrun or tmprun."""
        cfg = getattr(app, "config", None)
        if cfg is None:
            return None
        raw = str(getattr(cfg, "run_mode", "") or "").strip().lower()
        # The verb is told where its mode came from (given | yapply | default): WE001 spawns a step-shaped W's command
        # with no --run_mode and exports the engine's mode in its environment, so a verb on that boundary must tell a
        # mode its caller chose from the preview the framework filled in.
        source = "given" if raw else ("yapply" if self._yapply_given(app) else "default")
        setattr(cfg, "run_mode_source", source)
        if raw:
            onto = _RUN_MODE_ONTOTERM.get(raw)
            if onto is None:
                return Results.fail(
                    f"{scene.name}: --run_mode={raw} is not a run mode; nothing was done. Use dryrun, tmprun or oprun "
                    "(or the W words drymode, tmpmode, opmode).",
                    {"failure_kind": "run_mode_unknown", "applied": False, "scenario": scene.name, "given": raw,
                     "rule": "POL041 R2/R3: the run mode is the consent of a complex verb (T6081)"})
        else:
            onto = "oprun" if self._yapply_given(app) else "dryrun"
        setattr(cfg, "run_mode", _RUN_MODE_SPELLING[scene.run_mode_consent][onto])
        current = getattr(cfg, "yapply", False)
        live = onto == "oprun"
        setattr(cfg, "yapply", ("true" if live else "false") if isinstance(current, str) else live)
        return None

    def _execution_surface_gate(self, scene: Scene, app: Any) -> Optional[Dict[str, Any]]:
        required = scene.execution_surface or "contained"
        if required == "contained":
            return None
        resolver_result = self._resolve_execution_surface(scene, app)
        available = list(resolver_result.get("available_surfaces") or [])
        if required in available:
            return None
        unavailable = list(resolver_result.get("unavailable_surfaces") or [])
        if required not in unavailable:
            unavailable.append(required)
        contract = self.scene_execution_contract(scene)
        return Results.fail(
            f"required_surface={required} unavailable",
            {
                "failure_kind": "surface_unavailable",
                "needs_execution_surface": required,
                "needs_host_actuator": required in {"observed", "actuated", "external"},
                "available_surfaces": available,
                "unavailable_surfaces": unavailable,
                "surface_resolver": resolver_result,
                "execution_contract": contract,
                "resolver_failure_kind": resolver_result.get("failure_kind", ""),
            },
        )

    @staticmethod
    def verify_namespace_contracts(descriptions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Detect hosted namespace collisions across dome self_describe payloads."""
        owners: Dict[str, List[str]] = {}
        for desc in descriptions:
            dome_name = desc.get("name") or desc.get("source_file") or "<unknown>"
            for namespace in desc.get("dome_namespaces", []):
                owners.setdefault(namespace, []).append(dome_name)
        collisions = [
            {"namespace": namespace, "domes": sorted(set(domes))}
            for namespace, domes in sorted(owners.items())
            if len(set(domes)) > 1
        ]
        return {
            "ok": not collisions,
            "collisions": collisions,
            "namespaces": {key: sorted(set(value)) for key, value in sorted(owners.items())},
        }

    def add_operation(self, name: str, handler: Callable,
                      doc: str = "", tags: List[str] = None):
        """Register a composable operation."""
        self._operations[name] = Operation(
            name=name, handler=handler, doc=doc,
            tags=tags or [],
            module=getattr(self, '_current_module', 'base'),
        )

    def add_arg(self, name: str, params: dict):
        """Declare a CLI argument."""
        self._args[name] = params

    def _suggest_scenarios(self, unknown: str) -> str:
        """Build an 'Unknown scenario' message with similar scenario suggestions."""
        registered = list(self._scenes.keys())
        canonical_surface = {
            "doc": "do.doc",
            "scenarios": "do.scenarios",
            "list": "do.list",
            "skill": "do.skill",
            "plugin": "do.plugin",
            "ontology": "do.ontology",
        }.get(unknown)
        # Fuzzy match on full names
        similar = difflib.get_close_matches(unknown, registered, n=5, cutoff=0.4)
        # Also add prefix matches (e.g. "iterm." shows all iterm.* scenarios)
        prefix = unknown.split(".")[0] + "." if "." in unknown else None
        if prefix:
            prefix_matches = [s for s in registered if s.startswith(prefix) and s not in similar]
            similar.extend(prefix_matches[:5])
        msg = f"Unknown scenario: {unknown}"
        if canonical_surface and canonical_surface in registered:
            msg += (
                f". Noncanonical surface address '{unknown}' is not accepted; "
                f"use '{canonical_surface}'"
            )
        if similar:
            msg += f". Similar: {', '.join(similar)}"
        return msg

    def register_scenarios(self, argx=None):
        """Override this. Register your scenarios here."""

    def register_args(self, argx=None):
        """Override this. Register your arguments here."""
        pass

    # ---- Execution ----

    async def execute(self, scenario_name: str, **kwargs) -> Any:
        """Execute a scenario by name, passing kwargs as config attributes."""
        scene = self._scenes.get(scenario_name)
        if not scene or not scene.is_executable():
            raise ValueError(self._suggest_scenarios(scenario_name))

        config = type("Config", (), kwargs)()
        app = type("App", (), {"config": config})()

        blocked = (self._execution_surface_gate(scene, app) or self._mutation_gate(scene, app)
                   or self._load_gate(scene, app))
        if blocked is not None:
            return blocked

        handler = scene.handler
        if inspect.iscoroutinefunction(handler):
            return await handler(app)
        return handler(app)

    # ---- CLI (lightweight, for Kernel-only domes) ----

    def run(self):
        """CLI entry point. Parse args, find scenario, execute."""
        self.register_scenarios()
        self.register_args()

        parser = _DomeArgumentParser(description=f"{self.name} dome")           # T6192
        parser._flag_reasons = dict(getattr(self, "UNKNOWN_FLAG_REASONS", None) or {})   # T9944
        parser.add_argument("-x", "--scene", dest="scenario", help="Scenario to run")
        for name, params in self._args.items():
            arg_type = params.get("type", "string")
            kwargs = {}
            if params.get("help"):
                kwargs["help"] = params["help"]
            if params.get("default") is not None:
                kwargs["default"] = params["default"]
            if arg_type == "bool":
                kwargs["action"] = "store_true"
                parser.add_argument(f"--{name}", **kwargs)
            elif arg_type == "int":
                kwargs["type"] = int
                kwargs["action"] = _ScalarRepeat                  # T6034
                parser.add_argument(f"--{name}", **kwargs)
            elif arg_type == "list":
                kwargs["action"] = "append"                       # T6034: every repeat, in order
                parser.add_argument(f"--{name}", **kwargs)
            else:
                if params.get("repeat") == "join":
                    kwargs.update(action=_JoinRepeat, sep=params.get("repeat_sep", ","))
                else:
                    kwargs["action"] = _ScalarRepeat
                parser.add_argument(f"--{name}", **kwargs)

        # POL041 Q4 (operator, 2026-09-25): an authorized opmode W run is the consent, and the engine passes
        # --run_mode=oprun (or --yapply where the dome's own run_mode means a W mode) on its dome calls. So
        # every dome ACCEPTS both consent words; a dome's own declaration (added above) always wins.
        _declared = {a.dest for a in parser._actions}
        if "run_mode" not in _declared:
            parser.add_argument("--run_mode", type=str, default="",
                                help="POL041 consent: --run_mode=oprun is the operational run (framework-level)")
        if "read_only_call" not in _declared:
            parser.add_argument("--read_only_call", action="store_true", default=False,
                                help="T5673: reach only a scenario declared read-only; anything else is refused")
        if "yapply" not in _declared:
            # T6359 (raeschent 089d; T6323's case beside it): the help names THIS verb's consent from scene_consent --
            # a fixed "act, not preview" told a caller of an exempt verb (ccomm say) that a bare call previews; it sends.
            parser.add_argument("--yapply", action="store_true", default=False,
                                help=self.consent_help(sys.argv[1:]))

        args = _oprun_sets_yapply(_finish_repeats(parser, parser.parse_args()),
                                  framework_run_mode="run_mode" not in _declared)
        scenario_name = args.scenario
        if not scenario_name:
            print(f"\n  {self.name} dome\n")
            for name, scene in sorted(self._scenes.items()):
                ro = " [ro]" if scene.read_only else ""
                print(f"    {name:<32} {scene.help_text}{ro}")
            print()
            return 0

        scene = self._scenes.get(scenario_name)
        if not scene:
            print(self._suggest_scenarios(scenario_name), file=sys.stderr)
            return 1

        config_dict = {k: v for k, v in vars(args).items()
                       if k != "scenario" and v is not None}
        config = type("Config", (), config_dict)()
        app = type("App", (), {"config": config, "initialize": lambda self: None})()

        async def _run():
            blocked = (self._execution_surface_gate(scene, app) or self._mutation_gate(scene, app)
                   or self._load_gate(scene, app))
            if blocked is not None:
                return blocked
            handler = scene.handler
            if inspect.iscoroutinefunction(handler):
                return self._apply_judgement(scene, app, await handler(app))     # T6035
            return self._apply_judgement(scene, app, handler(app))

        try:
            result = asyncio.run(_run())
            if isinstance(result, dict):
                success = result.get("success", True)
                msg = result.get("message", "")
                if msg:
                    print(f"  {'OK' if success else 'FAIL'}: {msg}")
                return 0 if success else 1
            elif isinstance(result, int):
                return result
            return 0
        except KeyboardInterrupt:
            print("\nInterrupted")
            return 130
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            return 1

    @classmethod
    def main(cls):
        """Find subclass in __main__, instantiate, run."""
        module = sys.modules.get("__main__")
        if not module:
            sys.exit(1)
        for obj in vars(module).values():
            if (isinstance(obj, type) and issubclass(obj, Kernel)
                    and obj is not Kernel and obj.__module__ == module.__name__):
                sys.exit(obj().run())
        print("No Kernel subclass found in __main__", file=sys.stderr)
        sys.exit(1)


# ============================== RESULTS ==============================

class StatusCode(IntEnum):
    SUCCESS = 0
    FAILURE = 1
    ERROR   = 2
    SKIPPED = 3


@dataclass
class ErrorInfo:
    exc_type: str
    message: str
    handled: bool = True
    traceback: Optional[str] = None


@dataclass
class ScenarioResult:
    success: bool
    code: StatusCode
    message: str
    data: Dict[str, Any] = field(default_factory=dict)
    error: Optional[ErrorInfo] = None

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["code"] = int(self.code)
        return d


# Results: simplified fleet-convergent pattern (plain dicts).
# StatusCode, ScenarioResult, ErrorInfo above are kept for backward compat
# but are no longer used by Results itself.
try:
    from . import resolve as _paths        # the resolver (W3 4.2): the one place that knows the mentspace folders
except ImportError:
    import resolve as _paths   # type: ignore



try:
    pass  # self_schema folded into this module (J179 W3 4.2)
except ImportError:
    from self_schema import (
        SELF_DOME_REFERENCE,
        SELF_DOME_SCHEMA_VERSION,
        self_dome_reference_allowed,
        self_dome_reference_categories,
        self_dome_reference_curation,
        self_dome_reference_indicators,
        self_dome_reference_recommended,
        self_dome_reference_required,
    )


# ============================== ARGUMENTER ==============================

# ---------------------------------------------------------------------------------------------------------------
# T6034 (J231; N6869): A SCALAR FLAG GIVEN MORE THAN ONCE WAS SILENTLY COLLAPSED TO ITS LAST VALUE. argparse's default
# store action keeps the last occurrence, and the MCP adapter maps a list to a repeated flag, so git.claim.acquire given
# 8 paths claimed 1 and answered success. Every scalar flag now records each occurrence; after parsing, one given with
# DIFFERENT values is refused -- a JSON envelope naming the flag and every value, exit 2, before any handler runs. The
# same value twice loses nothing and passes. A flag declared type "list" receives every repeat; a string flag declared
# repeat="join" receives every repeat joined with "," (for flags whose contract is already a comma-separated string).
# ---------------------------------------------------------------------------------------------------------------

class _ScalarRepeat(argparse.Action):
    """Store like argparse's default, and remember every value given, so a repeat can be judged after parsing."""

    def __call__(self, parser, namespace, values, option_string=None):
        seen = parser.__dict__.setdefault("_dome_repeats", {})
        seen.setdefault(self.dest, []).append(values)
        setattr(namespace, self.dest, values)


class _JoinRepeat(argparse.Action):
    """A string flag whose repeats are all kept: joined with its declared separator after parsing (_finish_repeats).
    The separator is the flag's own contract -- ',' for a comma-separated list (persist --paths, notes --related), a
    newline for one-value-per-flag evidence whose values may carry commas (notes --verification, --caveat)."""

    def __init__(self, *args, sep=",", **kwargs):
        self.sep = sep
        super().__init__(*args, **kwargs)

    def __call__(self, parser, namespace, values, option_string=None):
        joined = parser.__dict__.setdefault("_dome_joins", {})
        joined.setdefault(self.dest, (self.sep, []))[1].append(values)
        setattr(namespace, self.dest, values)


class _DomeArgumentParser(argparse.ArgumentParser):
    """T6192 (J231; N6869 item 7): an unknown flag is REFUSED as an envelope naming the nearest flag this dome accepts.

    argparse answered the dome's whole usage and "unrecognized arguments: --x", naming nothing the caller could use
    (git.show refused --ref with no word of --commit; ccomm ask refused --agent the same way). Spelling is all the
    framework can judge: a flag that names another concept finds no near spelling, and the envelope says so. The
    envelope goes to the stream envelopes use (T6034: create_and_run hands the real stdout over as _dome_stream)."""

    _dome_stream = None
    # T9944: flags a dome refuses ON PURPOSE, with why -- its UNKNOWN_FLAG_REASONS, set by run(). Spelling is all the
    # framework knows (T6192); the dome knows the concept, so a declared reason replaces the spelling neighbour.
    _flag_reasons: Dict[str, str] = {}

    def error(self, message):
        if not str(message).startswith("unrecognized arguments:"):
            return super().error(message)
        import difflib
        accepted = sorted({s for a in self._actions for s in a.option_strings
                           if s.startswith("--") and a.help != argparse.SUPPRESS})
        reasons = dict(self._flag_reasons or {})
        unknown = []
        for token in str(message).split(":", 1)[1].split():
            given = token.split("=", 1)[0]
            if given in reasons:
                unknown.append({"given": given, "nearest": [], "reason": str(reasons[given])})
                continue
            near = difflib.get_close_matches(given, accepted, n=3, cutoff=0.6) if given.startswith("-") else []
            unknown.append({"given": given, "nearest": near})
        said = "; ".join(f"{u['given']} ({u['reason']})" if u.get("reason")
                         else f"{u['given']} (nearest: {', '.join(u['nearest'])})" if u["nearest"]
                         else f"{u['given']} (no accepted flag is close)" for u in unknown)
        argv = list(sys.argv[1:])
        scene = next((argv[i + 1] for i, a in enumerate(argv[:-1]) if a in ("-x", "--scene", "--scenario")),
                     next((a.split("=", 1)[1] for a in argv if a.startswith(("--scene=", "--scenario="))), ""))
        name = scene or self.description or self.prog
        print(json.dumps({
            "success": False,
            # the words "unrecognized arguments" stay in the message: consumers match them (ccron's argv probe,
            # engine._argv_probes, reads stdout+stderr for them) and must still see a parse failure (T6192)
            "message": (f"refused (unrecognized arguments): {name} does not accept {said}. Nothing ran. --help lists "
                        f"every flag it accepts (T6192)."),
            "data": {"refused": "unknown_flag", "unknown": unknown},
        }, indent=2), file=self._dome_stream or sys.stdout, flush=True)
        sys.exit(2)


def _finish_repeats(parser, args, stream=None):
    """After parse_args: refuse a scalar given with different values; join the repeat=join flags. The refusal is an
    ENVELOPE, so it goes to the stream envelopes use -- create_and_run points sys.stdout at stderr while it parses and
    hands the saved stdout here (stream); a bare parse (Kernel.run, a test) uses sys.stdout."""
    for dest, (sep, parts) in (parser.__dict__.get("_dome_joins") or {}).items():
        setattr(args, dest, sep.join(str(p) for p in parts if str(p) != ""))
    conflicts = {dest: vals for dest, vals in (parser.__dict__.get("_dome_repeats") or {}).items()
                 if len({json.dumps(v, sort_keys=True, default=str) for v in vals}) > 1}
    if conflicts:
        names = ", ".join(f"--{d} ({' | '.join(str(v) for v in vals)})" for d, vals in conflicts.items())
        print(json.dumps({
            "success": False,
            "message": (f"refused: a scalar flag was given more than once with different values -- {names}. It keeps "
                        f"ONE value, and the last would have been used silently (T6034). Give it once; if the scenario "
                        f"takes many, use its list form."),
            "data": {"refused": "repeated_scalar_flag", "flags": {d: [str(v) for v in vals]
                                                                  for d, vals in conflicts.items()}},
        }, indent=2), file=stream or sys.stdout, flush=True)
        sys.exit(2)
    return args


class Argumenter:
    """Thin CLI argument wrapper. Builds argparse, tracks scenarios for help display."""

    def __init__(self, description: Optional[str] = None, logger=None):
        self.description = description
        self.logger = logger or logging.getLogger("argumenter")
        self._arguments: List[Dict[str, Any]] = []
        self._scenarios: Dict[int, Dict[str, str]] = {}
        self._next_scenario_idx = 0

    # --- Typed arg builders ---

    def add_bool_flag(self, name, help="bool arg", aliases=None, default=False):
        self._arguments = [a for a in self._arguments if not (a["type"] == "bool" and a["name"] == name)]
        self._arguments.append({"type": "bool", "name": name, "help": help,
                                "aliases": aliases or [], "default": default})
        return self

    def add_string(self, name, help="str arg", default=None, choices=None, aliases=None, repeat=None, repeat_sep=","):
        self._arguments = [a for a in self._arguments if not (a["type"] == "string" and a["name"] == name)]
        entry = {"type": "string", "name": name, "help": help,
                 "default": default, "choices": choices or [], "aliases": aliases or []}
        if repeat:
            entry["repeat"] = repeat                          # T6034: "join" -- repeats joined, never dropped
            entry["repeat_sep"] = repeat_sep
        self._arguments.append(entry)
        return self

    def add_list(self, name, help="list arg", default=None, aliases=None):
        """T6034: a flag that takes MANY values -- every repeat is kept, in order."""
        self._arguments = [a for a in self._arguments if not (a["type"] == "list" and a["name"] == name)]
        self._arguments.append({"type": "list", "name": name, "help": help,
                                "default": default, "aliases": aliases or []})
        return self

    def add_int(self, name, help="int arg", default=None, aliases=None):
        self._arguments = [a for a in self._arguments if not (a["type"] == "int" and a["name"] == name)]
        self._arguments.append({"type": "int", "name": name, "help": help,
                                "default": default, "aliases": aliases or []})
        return self

    def add_float(self, name, help="float arg", default=None, aliases=None):
        self._arguments = [a for a in self._arguments if not (a["type"] == "float" and a["name"] == name)]
        self._arguments.append({"type": "float", "name": name, "help": help,
                                "default": default, "aliases": aliases or []})
        return self

    def add_scenario_line(self, usage: str, description: str, handler_name=None) -> int:
        idx = self._next_scenario_idx
        self._scenarios[idx] = {"usage": usage, "description": description}
        self._next_scenario_idx += 1
        return idx

    # --- Parser ---

    def parse_arguments(self):
        parser = _DomeArgumentParser(                                                    # T6192
            description=self.description,
            formatter_class=argparse.RawTextHelpFormatter,
            conflict_handler='resolve',
        )
        parser._dome_stream = getattr(self, "_envelope_stream", None)
        parser._flag_reasons = dict(getattr(self, "_flag_reasons", None) or {})                 # T9944

        # Scene selector: -x / --scene / --scenario
        parser.add_argument("-x", "--scene", dest="scene_or_stage", type=str,
                            help="Select a scene by name (e.g., -x ref.hello)")
        parser.add_argument("--scenario", dest="scene_or_stage", help=argparse.SUPPRESS)

        # Standard flags
        parser.add_argument("--debug", action="store_true", default=False, help="Enable debug logging")
        parser.add_argument("--log_file", type=str, default=None, help=argparse.SUPPRESS)
        parser.add_argument("--format", type=str, default="json", choices=DOME_OUTPUT_FORMATS, action=_ScalarRepeat,
                            help="Output format: json (default), text, yaml, m2, j2, xml, html")

        # Schema-based flags
        for arg in self._arguments:
            t = arg["type"]
            name = arg["name"]
            aliases = arg.get("aliases", [])
            kwargs = {"help": arg["help"]}

            if t == "bool":
                kwargs["action"] = "store_true"
                kwargs["default"] = arg.get("default", False)
                parser.add_argument(f"--{name}", *aliases, **kwargs)
            elif t == "string":
                kwargs["type"] = str
                kwargs["default"] = arg.get("default")
                if arg.get("choices"):
                    kwargs["choices"] = arg["choices"]
                if arg.get("repeat") == "join":                                                  # T6034
                    kwargs.update(action=_JoinRepeat, sep=arg.get("repeat_sep", ","))
                else:
                    kwargs["action"] = _ScalarRepeat
                parser.add_argument(f"--{name}", *aliases, **kwargs)
            elif t == "int":
                kwargs["type"] = int
                kwargs["default"] = arg.get("default")
                kwargs["action"] = _ScalarRepeat
                parser.add_argument(f"--{name}", *aliases, **kwargs)
            elif t == "float":
                kwargs["type"] = float
                kwargs["default"] = arg.get("default")
                kwargs["action"] = _ScalarRepeat
                parser.add_argument(f"--{name}", *aliases, **kwargs)
            elif t == "list":
                kwargs["type"] = str
                kwargs["default"] = arg.get("default")
                kwargs["action"] = "append"                   # T6034: every repeat, in order
                parser.add_argument(f"--{name}", *aliases, **kwargs)

        # POL041 Q4 (operator, 2026-09-25): an authorized opmode W run is the consent, and the engine passes
        # --run_mode=oprun (or --yapply where the dome's own run_mode means a W mode) on its dome calls. So
        # every dome ACCEPTS both consent words; a dome's own declaration (added above) always wins.
        _declared = {a.dest for a in parser._actions}
        if "run_mode" not in _declared:
            parser.add_argument("--run_mode", type=str, default="",
                                help="POL041 consent: --run_mode=oprun is the operational run (framework-level)")
        if "read_only_call" not in _declared:
            parser.add_argument("--read_only_call", action="store_true", default=False,
                                help="T5673: reach only a scenario declared read-only; anything else is refused")
        if "yapply" not in _declared:
            # T6359: the dome renders THIS verb's consent (Kernel.consent_help) into _consent_help before parsing;
            # without it, only what holds for every verb -- never "act, not preview", which is false of an exempt verb.
            parser.add_argument("--yapply", action="store_true", default=False,
                                help=getattr(self, "_consent_help", "") or Kernel._CONSENT_HELP_GENERIC)

        return _oprun_sets_yapply(_finish_repeats(parser, parser.parse_args(),
                                                  stream=getattr(self, "_envelope_stream", None)),
                                  framework_run_mode="run_mode" not in _declared)


# ============================== COLORIAN ==============================
# Extracted to dome/colorian.py (D028 -- framework modularization).


# UnicodeStreamHandler and Colorian classes removed — now in dome/colorian.py
# (old inline code: 530 lines removed)



# ============================== DOME ==============================

# ── The sentence ledger (T11342) ─────────────────────────────────────────────────────────────────────────────────
# WHAT A SENTENCE COST, recorded where the dome answers it. A sentence is a verb with its props (ONT149, ONT368). It
# reaches a dome by sol on the command line, through the sol tool, or by its verb run from the dome file (bash, a
# hook), and every route ends in create_and_run (measured 2026-11-13, T11342 s001). One row per sentence, appended to
# <speaker mentspace>/_logs/sol/sentences/<YYYYMMDD>.jsonl: the belt and the verb, the props as said (a token longer
# than SENTENCE_PROP_CAP characters is cut there and its length kept), the route, the speaker, the ment that answered,
# the session, statement, act or preview, the answer, the framework's seconds, and the process's CPU and peak memory.
# Writing it never raises. NOUMENT_SENTENCE_LEDGER=off switches it off; NOUMENT_SENTENCE_LEDGER_DIR redirects it;
# under pytest it writes only when redirected, so a test suite does not fill a live ledger.
SENTENCE_SCHEMA = "noument.dome.sentence_cost.v1"
SENTENCE_PROP_CAP = 2000
_SENTENCE_CONSENT = ("--yapply", "--apply", "--apply=true", "--run_mode=oprun")


def _sentence_mentspace(start) -> Optional[Path]:
    """The mentspace holding `start`: its first ancestor (symlinks kept) that holds sol_work and sol_common."""
    try:
        here = Path(start).absolute()
    except Exception:  # noqa: BLE001
        return None
    for p in (here, *here.parents):
        if (p / "sol_work").is_dir() and (p / "sol_common").is_dir():
            return p
    return None


def _sentence_belt(dome_file: str, verb: str, fallback: str) -> str:
    """The belt (ONT301) of `verb` on the dome at `dome_file`: <ment>/<dim>/(<dome>)/<verb>, read off the path
    convention -- the sol_ folders above the logic strat. Falls back to the dome's component name."""
    parts = Path(dome_file).parts if dome_file else ()
    if "terra_logic" in parts:
        i = len(parts) - 1 - parts[::-1].index("terra_logic")
        segs, j = [], i - 1
        while j >= 0 and parts[j].startswith("sol_"):
            segs.insert(0, parts[j][len("sol_"):])
            j -= 1
        if segs and j >= 0:
            return "/".join([parts[j], *segs, verb])
    return f"{fallback}/{verb}" if fallback else verb


_SENTENCE_WITHHELD = ("secret", "token", "password", "passphrase", "passwd", "api_key", "apikey", "private_key", "cookie")


def _sentence_withholds(name: str) -> bool:
    """Whether a prop of this name carries a credential. `otp` counts as a word of its own, not inside another."""
    said = name.lower().replace("-", "_")
    return any(w in said for w in _SENTENCE_WITHHELD) or "otp" in said.split("_")


def _sentence_said_verb(argv) -> str:
    """The verb as said on the command line, for a sentence that was refused before the framework resolved it."""
    toks = [str(t) for t in argv]
    for k, t in enumerate(toks):
        if t in ("-x", "--scenario") and k + 1 < len(toks):
            return toks[k + 1]
        if t.startswith("--scenario="):
            return t.split("=", 1)[1]
    return ""


def _sentence_props(argv, verb: str):
    """The props as said: argv without the verb selector (-x <verb>, --scenario <verb>, --scenario=<verb>), each token
    cut at SENTENCE_PROP_CAP characters, with the cut ones listed by index and length. A prop whose NAME holds a
    credential word keeps its name and loses its value, which is replaced by its length: a ledger on disk must not
    become a second copy of what argv carried for one process. Both forms lose it, --name=value and --name value."""
    props, capped, toks, k, dropped, withhold = [], [], [str(t) for t in argv], 0, False, False
    while k < len(toks):
        t = toks[k]
        if not dropped and t in ("-x", "--scenario") and k + 1 < len(toks) and toks[k + 1] == verb:
            dropped, k = True, k + 2
            continue
        if not dropped and t == f"--scenario={verb}":
            dropped, k = True, k + 1
            continue
        if t.startswith("--"):
            name, eq, value = t.partition("=")
            named = _sentence_withholds(name)
            if eq and named:
                t = f"{name}=<withheld:{len(value)} chars>"
            withhold = named and not eq
        elif withhold:
            t, withhold = f"<withheld:{len(t)} chars>", False
        if len(t) > SENTENCE_PROP_CAP:
            capped.append({"index": len(props), "len": len(t)})
            t = t[:SENTENCE_PROP_CAP]
        props.append(t)
        k += 1
    return props, capped


class _SentenceMeter:
    """One sentence's costs, taken at create_and_run's entry and exit. Reads the route from what each route leaves:
    the sol command sets DOME_MENTSPACE_ROOT for the dome process; the sol tool owns SOL_CALLER_CWD_OWNER (its pid,
    not the dome's parent); a dome speaking through sol carries DOME_CALLER; a verb run from its dome file carries
    none of them."""

    def __init__(self, dome_obj=None):
        env = os.environ
        self.t0 = time.monotonic()
        self.argv = list(sys.argv[1:])
        # THE DOME FILE, FIXED AT THE START. A dome run as `python do.py` has a relative __file__, and many domes move
        # to their mentspace root before they answer (D163), so the same path made absolute at the end named a file
        # that is not there -- measured on the first live rows: work/tasks and common/csess lost their belt.
        # AND FROM THE SCRIPT THAT RAN, NOT FROM __file__: a family of domes rebinds __file__ to <mentspace>/do.py in
        # its bootstrap (common/csess do.py line 52, the J050 shape), so the class's file names a file that is not
        # there -- measured on the live rows: csess, cam, dcomm, sess.runtime and qmodelscatalog lost their belt.
        # sys.argv[0] is never rebound; the class's file is the fallback (a dome driven in-process, a test).
        self.dome_file = ""
        candidates = []
        try:
            if sys.argv and sys.argv[0]:
                candidates.append(os.path.abspath(sys.argv[0]))
        except Exception:  # noqa: BLE001
            pass
        try:
            if dome_obj is not None:
                candidates.append(os.path.abspath(inspect.getfile(type(dome_obj))))
        except Exception:  # noqa: BLE001
            pass
        self.dome_file = next((c for c in candidates if "terra_logic" in Path(c).parts),
                              candidates[-1] if candidates else "")
        self.caller_dome = env.get("DOME_CALLER", "")      # read before create_and_run exports this dome's own
        self.via_sol = bool(env.get("DOME_MENTSPACE_ROOT"))
        owner = env.get("SOL_CALLER_CWD_OWNER", "")
        self.anchor_is_parent = bool(owner) and owner == str(os.getppid())
        self.speaker_cwd = env.get("SOL_CALLER_CWD") or os.getcwd()
        self.session = (env.get("CLAUDE_CODE_SESSION_ID") or env.get("HOOK_SESSION_ID")
                        or env.get("CLAUDE_SESSION_ID") or env.get("CODEX_THREAD_ID") or "")

    def route(self) -> str:
        if not self.via_sol:
            return "direct"
        if self.caller_dome:
            return "dome"
        return "sol" if self.anchor_is_parent else "sol_tool"

    def finish(self, dome_obj, rc) -> None:
        try:
            env = os.environ
            if env.get("NOUMENT_SENTENCE_LEDGER", "").strip().lower() in ("off", "0", "false", "no"):
                return
            override = env.get("NOUMENT_SENTENCE_LEDGER_DIR", "").strip()
            if not override and env.get("PYTEST_CURRENT_TEST"):
                return
            # A sentence the parser refuses answers before the framework learns its verb; it is still a sentence said,
            # so its verb is read off what was said (-x <verb>, --scenario <verb>, --scenario=<verb>).
            verb = str(getattr(dome_obj, "_said_verb", "") or "") or _sentence_said_verb(self.argv)
            scene = dome_obj._scenes.get(verb) if verb else None
            read_only = None if scene is None else bool(getattr(scene, "read_only", False))
            dome_file = self.dome_file
            props, capped = _sentence_props(self.argv, verb)
            consent = any(p in _SENTENCE_CONSENT for p in props)
            if read_only is None:
                kind = "unknown"
            elif read_only:
                kind = "statement"
            else:
                kind = "act" if consent else "preview"
            answerer = _sentence_mentspace(dome_file) if dome_file else None
            speaker = _sentence_mentspace(self.speaker_cwd) or answerer
            base = Path(override) if override else (speaker / "_logs" / "sol" / "sentences" if speaker else None)
            if base is None:
                return
            import resource as _resource
            from datetime import datetime as _dt, timezone as _tz
            ru_self = _resource.getrusage(_resource.RUSAGE_SELF)
            ru_kids = _resource.getrusage(_resource.RUSAGE_CHILDREN)
            rss_div = 1024 * 1024 if sys.platform == "darwin" else 1024
            row = {
                "schema": SENTENCE_SCHEMA,
                "at": _dt.now(_tz.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
                "belt": _sentence_belt(dome_file, verb, str(getattr(dome_obj, "component_name", "") or "")),
                "verb": verb,
                "props": props,
                "route": self.route(),
                "caller_dome": self.caller_dome,
                "speaker": speaker.name if speaker else "",
                "answerer": answerer.name if answerer else "",
                "session_id": self.session,
                "kind": kind,
                "answer": rc,
                "true": rc == 0,
                "seconds_from": "framework",
                "framework_s": round(time.monotonic() - self.t0, 3),
                "process_cpu_user_s": round(ru_self.ru_utime, 3),
                "process_cpu_sys_s": round(ru_self.ru_stime, 3),
                "process_max_rss_mb": round(ru_self.ru_maxrss / rss_div, 1),
                "children_cpu_user_s": round(ru_kids.ru_utime, 3),
                "children_cpu_sys_s": round(ru_kids.ru_stime, 3),
                "children_max_rss_mb": round(ru_kids.ru_maxrss / rss_div, 1),
                "pid": os.getpid(),
            }
            if capped:
                row["props_capped"] = capped
            base.mkdir(parents=True, exist_ok=True)
            day = _dt.now(_tz.utc).strftime("%Y%m%d")
            with (base / f"{day}.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, separators=(",", ":")) + "\n")
        except Exception:  # noqa: BLE001
            return


class Dome(Kernel):
    """
    The full dome framework. Everything sisters need, nothing they don't.

    Extends Kernel with: Argumenter CLI, Colorian logging, Results returns,
    create_and_run() orchestrator, find_subclass() discovery, stages,
    TAR integration, composed scenarios.

    The one parent of every dome (J273). DomainDome is an alias of this class.
    """

    # The reply is what every verb does, so it is the parent's (J275 R1). Named by its class, Dome.ok(...) works in a handler class or a module function, where `self`
    # is not the dome, and a dome needs no second name to answer. These are the functions Results holds; Results stays, frozen (POL036 R3).
    ok = staticmethod(Results.ok)
    fail = staticmethod(Results.fail)
    skipped = staticmethod(Results.skipped)
    verdict = staticmethod(Results.verdict)
    from_exception = staticmethod(Results.from_exception)

    # What a dome may declare about itself. None means undeclared, and self_describe then reads the dome:meta header, which is
    # what resolve enforces on: a class default here would report a private dome as shared.
    DOMAIN: ClassVar[Optional[str]] = None        # e.g. "workspace", "delivery", "scheduling"
    SHAREABLE: ClassVar[Optional[bool]] = None    # usable by agents outside its workspace
    DOME_TYPE: ClassVar[Optional[str]] = None     # private, common, shared, sharable, visible (DOME_TYPES)

    # ---- J179 W2 3.2: the tar/daemon surface is work/services' (icron/tar_dome.py: TarDomeMixin) ---------------
    def __getattr__(self, name: str):
        # Only reached when normal lookup fails. A dome that still calls the tar surface without subclassing the
        # mixin gets the member bound from the owner's lib, transitional and loud; every other missing name is a
        # plain AttributeError, as Python's contract requires.
        if name.startswith("__"):
            raise AttributeError(name)
        _tj = None
        try:
            from . import transitional_j179 as _tj          # the full package
        except ImportError:
            try:
                import transitional_j179 as _tj              # a flat layout beside the class
            except ImportError:
                _tj = None                                    # the derived single-file class: no transitional names
        if _tj is not None and _tj.is_tar_member(name):
            return _tj.bind_tar_member(self, name)
        raise AttributeError(f"{type(self).__name__!r} object has no attribute {name!r}")



    # Class-level configuration
    dome_owner: ClassVar[str] = ""
    qualifier: ClassVar[str] = "domain"

    # Trip/TAR/MCP hooks
    trip_specs: ClassVar[Dict[str, Any]] = {}
    auto_trip_endpoints: ClassVar[bool] = False
    mcp_enabled: ClassVar[bool] = True
    skill_enabled: ClassVar[bool] = True
    DOME_LINE: ClassVar[str] = ""
    DOME_OWNS: ClassVar[List[str]] = []
    DOME_USE_WHEN: ClassVar[List[str]] = []
    DOME_FIRST_COMMANDS: ClassVar[List[str]] = []
    DOME_DO_NOT: ClassVar[List[str]] = []
    DOME_TRY_COMMANDS: ClassVar[List[str]] = []
    DOME_TRY_TIMEOUT: ClassVar[int] = 30
    DOME_SURFACE_NAME: ClassVar[str] = ""
    DOME_SURFACE_NAMESPACES: ClassVar[List[str]] = []

    def __init__(self, component_name=None, app=None, logger=None, **kwargs):
        # Kernel uses name=, sisters pass component_name=
        name = component_name or kwargs.get("name")
        super().__init__(name=name, logger=logger)

        # Backward compat: sisters access self.component_name
        self.component_name = self.name
        self.app = app

        # If no logger provided, create a Colorian
        if logger is None:
            self.logger = Colorian(self.name)

        # Stage registry (documentation/prove commands)
        self._stages: Dict[int, tuple] = {}
        self._pending_stages: List[tuple] = []
        self._next_stage_idx = 0

        # Legacy compat: some sisters read _scenarios dict
        self._scenarios: Dict[str, Dict[str, Any]] = {}


        # Argumenter instance (set during create_and_run)
        self._current_argx: Optional[Argumenter] = None

    # ---- Owner-resolved state paths (D031, AG163) ----

    @property
    def mentspace_root(self) -> Path:
        """Resolve the current sister's mentspace root for this dome.

        This anchors nested and flat dome shapes to the actual workspace root
        that owns the source file, so callers do not need to repeat positional
        prologues like ``Path(__file__).parent.parent``.
        """
        # THE STANDING TREE ANCHORS THE CALL (T4992; operator ruling
        # 2026-09-16, "keep it as discussed and it should be for all").
        # _resolved_source_path RESOLVES, and a dome's logic facet is routinely
        # a canon symlink into noument's tree -- so anchoring on it sent every
        # sharing ment's DATA lookups home to noument. clawent measured it:
        # standing in her own mentspace, post.count answered 17 (mine) instead
        # of 107 (hers), with success and no warning, and her first symptom was
        # a record that looked missing. Her facet split was correct throughout:
        # terra_logic canon-symlinked, terra_data really hers. The logic is
        # shared ON PURPOSE; the data is not, and the caller's own address says
        # which ment is asking.
        standing = _j179_transitional().standing_mentspace_root()
        if standing is not None:
            return standing

        source_path = self._resolved_source_path(self.self_describe())
        if source_path and source_path.is_file():
            workspace_root, _dimension = self._entrypoint_dimension_for_path(source_path)
            if workspace_root is not None:
                return workspace_root
            return source_path.parent
        return Path.cwd().resolve()

    @property
    def solar_root(self) -> Path:
        """Resolve the solar root containing the current mentspace."""
        return self.mentspace_root.parent


    # ---- Discovery ----

    @classmethod
    def find_subclass(cls, module=None) -> type:
        """Find the most concrete subclass of this Dome in the given module.

        Skips intermediate base classes (SelfDome, DomainDome) that are
        imported but not the actual dome implementation.
        """
        module = module or sys.modules.get("__main__")
        if module is None:
            raise RuntimeError("__main__ module not available.")
        # Collect all Dome subclasses defined or imported in the module
        candidates = []
        for _, obj in inspect.getmembers(module, inspect.isclass):
            if issubclass(obj, cls) and obj is not cls:
                candidates.append(obj)
        if not candidates:
            raise RuntimeError("No Dome subclass found in module.")
        # Prefer the most derived class (fewest other candidates are its subclass)
        # This skips SelfDome/DomainDome when a concrete subclass exists
        for c in candidates:
            if not any(issubclass(other, c) and other is not c for other in candidates):
                return c
        return candidates[-1]

    # ---- Scenario registration (extends Kernel) ----

    def add_scenario(self, name: str, handler: Callable,
                     help_text: str = "", tags: List[str] = None,
                     read_only: bool = False, *, replace: bool = False,
                     alias_for: Optional[str] = None,
                     compatibility: Optional[Dict[str, Any]] = None,
                     execution_surface: str = "contained",
                     surface: Optional[str] = None,
                     surface_policy: str = "require_capability",
                     execution_policy: str = "fail_closed",
                     fallback: str = "forbidden_unless_declared",
                     actuator_provider: str = "auto",
                     receiver_readiness: str = "not_required",
                     delivery_profile: Optional[Dict[str, Any]] = None,
                     delivery_contract: str = "",
                     mutating: bool = False,
                     preview: bool = False,
                     preview_via: str = "",
                     mutating_when: tuple = (),
                     run_mode_consent: Any = False,
                     consent_exempt: str = "",
                     effect: str = "",
                     judges: Any = False,
                     judgement_from: Optional[Callable[[Dict[str, Any]], Optional[list]]] = None,
                     heavy: bool = False):
        """Register a scenario. Extends Kernel to also track in _scenarios for compat."""
        super().add_scenario(
            name,
            handler,
            help_text,
            tags,
            read_only,
            replace=replace,
            alias_for=alias_for,
            compatibility=compatibility,
            execution_surface=execution_surface,
            surface=surface,
            surface_policy=surface_policy,
            execution_policy=execution_policy,
            fallback=fallback,
            actuator_provider=actuator_provider,
            receiver_readiness=receiver_readiness,
            delivery_profile=delivery_profile,
            delivery_contract=delivery_contract,
            mutating=mutating,
            preview=preview,
            preview_via=preview_via,
            mutating_when=mutating_when,
            run_mode_consent=run_mode_consent,
            consent_exempt=consent_exempt,
            effect=effect,
            judges=judges,
            judgement_from=judgement_from,
            heavy=heavy,
        )
        scene = self._scenes[name]
        # Legacy compat dict
        self._scenarios[name] = {
            "handler": handler,
            "help": help_text,
            "namespace": scene.namespace,
            "alias_for": scene.alias_for,
            "compatibility": dict(scene.compatibility),
            "execution_contract": self.scene_execution_contract(scene),
        }

    def add_composed_scenario(self, name: str, operation_names: List[str],
                              help_text: str = "", critical_ops: Optional[List[str]] = None,
                              finally_ops: Optional[List[str]] = None,
                              tags: Optional[List[str]] = None) -> None:
        """Register a scenario that chains operations sequentially.

        Each operation_name must be a registered operation (via add_operation).
        At execution time, operations run in order. If a critical op fails, the chain stops.
        finally_ops always run (like try/finally), e.g. browser.release.
        """
        # Validate all operations exist
        all_ops = list(operation_names) + (finally_ops or [])
        missing = [op for op in all_ops if op not in self._operations]
        if missing:
            raise KeyError(f"Composed scenario '{name}' references unknown operations: {missing}")

        ops_list = list(operation_names)
        finally_list = list(finally_ops or [])
        critical_set = set(critical_ops) if critical_ops else set(ops_list)

        async def _composed_handler(app):
            self.op_context = {}
            completed = 0
            total = len(ops_list)
            failed_op = None
            critical_fail = False

            try:
                for op_name in ops_list:
                    op = self._operations[op_name]
                    try:
                        if inspect.iscoroutinefunction(op.handler):
                            result = await op.handler(app)
                        else:
                            result = op.handler(app)
                        success = result.get("success", True) if isinstance(result, dict) else True
                        if not success and op_name in critical_set:
                            failed_op = op_name
                            critical_fail = True
                            break
                        completed += 1
                    except Exception as exc:
                        self.logger.error(f"Op '{op_name}' error: {exc}")
                        if op_name in critical_set:
                            failed_op = op_name
                            critical_fail = True
                            break
                        completed += 1
            finally:
                for fop_name in finally_list:
                    try:
                        fop = self._operations[fop_name]
                        if inspect.iscoroutinefunction(fop.handler):
                            await fop.handler(app)
                        else:
                            fop.handler(app)
                    except Exception as fexc:
                        self.logger.warning(f"Finally-op '{fop_name}' failed: {fexc}")
                op_ctx = dict(self.op_context)
                self.op_context = {}

            success = not critical_fail
            return {
                "success": success,
                "message": f"Composed '{name}': {completed}/{total} operations",
                "data": {
                    "completed": completed,
                    "total": total,
                    "failed_op": failed_op,
                    "op_context": op_ctx,
                },
            }

        self.add_scenario(name, _composed_handler, help_text, tags=tags)

    # ---- TAR integration ----









    # ---- Stage registration ----

    def add_stage(self, command: str, stage_help: str, module: Optional[str] = None):
        """Register a stage (documented CLI example for prove/doc)."""
        argx = self._current_argx
        if argx is not None:
            idx = argx.add_scenario_line(command, stage_help)
            self._stages[idx] = (command, stage_help)
        else:
            self._pending_stages.append((command, stage_help))

    def register_stages(self, argx=None):
        """Override this to register stages. Called during create_and_run."""
        pass

    def _flush_pending_stages(self, argx: Argumenter):
        """Register any stages that were queued before argx existed."""
        for command, stage_help in self._pending_stages:
            idx = argx.add_scenario_line(command, stage_help)
            self._stages[idx] = (command, stage_help)
        self._pending_stages.clear()

    # ---- Arg registration (extends Kernel) ----

    def add_arg(self, name: str, params: dict):
        """Register an argument. Extends Kernel to also register with Argumenter if available."""
        super().add_arg(name, params)
        argx = self._current_argx
        if argx is not None:
            self._register_arg_with_argx(name, params, argx)

    def _register_arg_with_argx(self, name: str, params: dict, argx: Argumenter):
        """Push a declared arg into the Argumenter."""
        arg_type = params.get("type", "string")
        if isinstance(arg_type, type):
            arg_type = {bool: "bool", int: "int", float: "float"}.get(arg_type, "string")
        help_text = params.get("help", "")
        default = params.get("default")
        choices = params.get("choices")
        aliases = params.get("aliases", [])

        if arg_type == "bool":
            argx.add_bool_flag(name, help=help_text, aliases=aliases, default=default or False)
        elif arg_type == "int":
            argx.add_int(name, help=help_text, aliases=aliases, default=default)
        elif arg_type == "float":
            argx.add_float(name, help=help_text, aliases=aliases, default=default)
        elif arg_type == "list":
            argx.add_list(name, help=help_text, aliases=aliases, default=default)      # T6034
        else:
            argx.add_string(name, help=help_text, aliases=aliases, default=default, choices=choices,
                            repeat=params.get("repeat"), repeat_sep=params.get("repeat_sep", ","))

    # ---- Dome meta parsing ----

    @staticmethod
    def parse_dome_meta(source: str) -> Dict[str, Any]:
        """Parse the # dome:meta ... # dome:endmeta block from source text.

        Returns a dict with all declared fields. Supports:
          - Simple key: value pairs (owner, domain, shareable, requires)
          - List fields via comma separation (requires: dome>=2.0, colorian)
          - constraints: block (list of {intent, description} dicts)
          - skill: block ({description, emphasis[], hide[]} dict)

        Example dome:meta block::

            # dome:meta
            # owner: doment
            # domain: framework
            # requires: dome>=2.0
            # constraints:
            #   - intent: block-raw-subprocess
            #     description: Use dome.call() instead of raw subprocess
            #   - intent: validate-agent-exists
            #     description: Verify --agent refers to a known sister
            # skill:
            #   description: Framework base classes for all domes
            #   emphasis: health, describe
            #   hide: doc
            # dome:endmeta
        """
        meta: Dict[str, Any] = {}

        # Extract the meta block
        import re
        match = re.search(
            r'#\s*dome:meta\s*\n(.*?)#\s*dome:endmeta',
            source,
            re.DOTALL,
        )
        if not match:
            return meta

        block = match.group(1)
        lines = []
        for raw in block.split("\n"):
            stripped = raw.strip()
            if stripped.startswith("#"):
                stripped = stripped[1:].strip()
            if stripped:
                lines.append(stripped)

        # Parse lines into structured data
        current_section = None  # 'constraints' or 'skill'
        current_item: Dict[str, str] = {}

        def _flush_item():
            nonlocal current_item
            if current_section == "constraints" and current_item:
                meta.setdefault("constraints", []).append(dict(current_item))
            current_item = {}

        for line in lines:
            # Indented line within a section (starts with -)
            if line.startswith("- ") and current_section == "constraints":
                _flush_item()
                # Parse "- key: value"
                kv = line[2:].strip()
                if ":" in kv:
                    k, v = kv.split(":", 1)
                    current_item[k.strip()] = v.strip()
                continue

            # Continuation of a constraint item (indented key: value)
            if current_section == "constraints" and current_item and ":" in line and not line.endswith(":"):
                k, v = line.split(":", 1)
                k = k.strip()
                if k in ("intent", "description"):
                    current_item[k] = v.strip()
                    continue

            # Skill sub-field
            if current_section == "skill" and ":" in line and not line.endswith(":"):
                k, v = line.split(":", 1)
                k, v = k.strip(), v.strip()
                if k == "description":
                    meta.setdefault("skill", {})["description"] = v
                elif k in ("emphasis", "hide"):
                    meta.setdefault("skill", {})[k] = [
                        s.strip() for s in v.split(",") if s.strip()
                    ]
                continue

            # Top-level key: value
            if ":" in line:
                _flush_item()
                k, v = line.split(":", 1)
                k, v = k.strip(), v.strip()

                if k == "constraints":
                    current_section = "constraints"
                    continue
                elif k == "skill":
                    current_section = "skill"
                    if v:  # inline skill description
                        meta.setdefault("skill", {})["description"] = v
                    continue
                else:
                    current_section = None

                # Simple fields
                if k == "shareable":
                    meta[k] = v.lower() in ("true", "yes", "1")
                elif k == "type":
                    v_lower = v.lower().strip()
                    if v_lower in DOME_TYPES:
                        meta[k] = v_lower
                    # else: silently ignore invalid types, default applies
                elif k == "requires":
                    meta[k] = [s.strip() for s in v.split(",") if s.strip()]
                elif v:
                    meta[k] = v

        _flush_item()
        return meta

    # ---- Introspection ----

    def self_describe(self) -> Dict[str, Any]:
        """Structured metadata about this dome.

        Returns a complete self-description dict suitable for consumption
        by reconciliation engines (ments) or any portability layer.
        Includes scenarios, args, operations, stages, dome:meta fields,
        constraints, and skill metadata.
        """
        cls = self.__class__
        mod = sys.modules.get(cls.__module__)
        # T637 defect-fix (noument s000 A040, completed across two ground-truth
        # re-runs): the launcher executes domes as __main__ SCRIPTS (so __spec__
        # is None) and the J050 single-folder bootstrap reassigns __file__ to a
        # nonexistent flat path. So both __spec__.origin and __file__ fail for
        # exactly the live population. The bootstraps preserve the true path in a
        # module global, but the NAME is irregular (REAL_FILE, _REAL_FILE,
        # _J050_REAL_FILE, _J050_REAL, _J010_REAL_FILE, ...) so name-guessing is
        # fragile. By construction the launcher's sys.argv[0] IS the real dome
        # file for the script case — it covers every variant without guessing.
        # Chain: __spec__.origin (imported) -> __file__ if real -> sys.argv[0] if
        # real -> any *REAL* global pointing to a real file (last resort).
        source_path = ""
        if mod is not None:
            spec = getattr(mod, "__spec__", None)
            origin = getattr(spec, "origin", "") if spec is not None else ""
            argv0 = sys.argv[0] if sys.argv else ""
            if origin and os.path.isfile(origin):
                source_path = origin
            elif (_mf := getattr(mod, "__file__", "")) and os.path.isfile(_mf):
                source_path = _mf
            elif argv0 and argv0.endswith(".py") and os.path.isfile(argv0):
                source_path = argv0
            else:
                for _g_name, _g_val in vars(mod).items():
                    if "REAL" in _g_name:
                        _cand = str(_g_val)
                        if _cand and os.path.isfile(_cand):
                            source_path = _cand
                            break
                if not source_path:
                    source_path = getattr(mod, "__file__", "") or ""

        docstring = ""
        if mod and mod.__doc__:
            docstring = mod.__doc__.strip()
        elif cls.__doc__:
            docstring = cls.__doc__.strip()

        description_line = ""
        if docstring:
            for line in docstring.split("\n"):
                line = line.strip()
                if line and not line.startswith(("---", "===", "Usage", "python")):
                    description_line = line
                    break

        scenarios = []
        for name, scene in sorted(self._scenes.items()):
            scenarios.append({
                "name": name,
                "help": scene.help_text or f"Run {name}",
                "read_only": scene.read_only,
                "judges": getattr(scene, "judges", "") or "",
                "tags": scene.tags,
                "module": scene.module,
                "namespace": scene.namespace,
                "alias_for": scene.alias_for,
                "compatibility": dict(scene.compatibility),
                "execution_contract": self.scene_execution_contract(scene),
                "props": {
                    "format": _format_prop_contract(),
                },
            })

        args_list = []
        for arg_name, params in self._args.items():
            p = params if isinstance(params, dict) else {}
            args_list.append({
                "name": arg_name,
                "type": p.get("type", "string"),
                "help": p.get("help", ""),
                "default": p.get("default"),
            })

        stages = []
        for idx, (cmd, help_text) in sorted(self._stages.items()):
            stages.append({"index": idx, "command": cmd, "help": help_text})

        operations = []
        for op_name, op in sorted(self._operations.items()):
            operations.append({"name": op_name, "doc": op.doc or ""})

        # Parse dome:meta from source file
        dome_meta: Dict[str, Any] = {}
        if source_path and os.path.isfile(source_path):
            try:
                with open(source_path, "r", encoding="utf-8") as f:
                    dome_meta = Dome.parse_dome_meta(f.read())
            except (OSError, UnicodeDecodeError):
                pass

        # Dome identity fields (module-level __dome_*__ constants)
        dome_uuid = getattr(mod, "__dome_uuid__", "") if mod else ""
        dome_owner = (
            getattr(mod, "__dome_owner__", "")
            or getattr(self, "dome_owner", "")
            or dome_meta.get("owner", "")
        )
        dome_version = (
            getattr(mod, "__dome_version__", "")
            or getattr(mod, "__version__", "")
        )
        dome_updated = getattr(mod, "__dome_updated__", "") if mod else ""

        # Resolve dome type: dunder > dome:meta > infer from shareable > default
        dome_type = getattr(mod, "__dome_type__", "") if mod else ""
        if not dome_type:
            dome_type = dome_meta.get("type", "")
        if not dome_type:
            # Backward compat: shareable:false implies private
            if dome_meta.get("shareable") is False:
                dome_type = "private"
            else:
                dome_type = DOME_TYPE_DEFAULT
        dome_type = self.DOME_TYPE or dome_type

        return {
            "name": self.component_name,
            "class": cls.__name__,
            "dome_uuid": dome_uuid,
            "dome_owner": dome_owner,
            "dome_version": dome_version,
            "dome_updated": dome_updated,
            "dome_type": dome_type,
            "qualifier": getattr(self, "qualifier", "domain"),
            "dome_namespaces": list(self.declared_dome_namespaces()),
            "namespace_contract": self.validate_namespace_contract(),
            "description": description_line,
            # N4922: authored, generator-independent skill description override
            # (module-level constant in the dome source; trusted verbatim).
            "skill_description": (str(getattr(mod, "SKILL_DESCRIPTION", "") or "").strip() if mod else ""),
            "docstring": docstring,
            "source_path": source_path,
            "source_file": os.path.basename(source_path) if source_path else "",
            "scenarios": scenarios,
            "args": args_list,
            "operations": operations,
            "stages": stages,
            "scenario_count": len(scenarios),
            # Portability fields (D009)
            "constraints": dome_meta.get("constraints", []),
            "skill_meta": dome_meta.get("skill", {}),
            "requires": dome_meta.get("requires", []),
            "domain": self.DOMAIN or dome_meta.get("domain", ""),
            "shareable": dome_meta.get("shareable", True) if self.SHAREABLE is None else self.SHAREABLE,
        }



    def _resolved_source_path(self, desc: Optional[Dict[str, Any]] = None) -> Optional[Path]:
        """Resolve a dome source path, tolerating legacy introspection path drift."""
        desc = desc or self.self_describe()
        raw = desc.get("source_path") or ""
        if raw:
            path = Path(raw).expanduser()
            if path.is_file():
                return path.resolve()
        source_file = desc.get("source_file") or ""
        candidates: List[Path] = []
        if source_file:
            cwd = Path.cwd()
            candidates.extend(_paths.source_file_candidates(cwd, source_file))   # the resolver knows the folders
        for candidate in candidates:
            if candidate.is_file():
                return candidate.resolve()
        return Path(raw).expanduser().resolve() if raw else None

    def _addressable_dimensions(self):
        """The dimension names an address may carry, from CANON via the resolver — or None when canon is unreachable.

        J179 W3 4.3 (T3235): the class carried four literal dimension tables. Every one of them still listed the
        retired `basis` and none listed `bodig`, which is what a second authority does — it drifts, and the drift is
        invisible until an address stops resolving. The class now asks, and when canon cannot be read it gets None
        and each caller says so in its own terms rather than falling back to a table (a fallback table is the second
        authority again, just later).
        """
        try:
            return _paths.addressable_dimensions(getattr(self, "mentspace_root", None))
        except Exception:
            return None

    def _source_dimension(self, desc: Optional[Dict[str, Any]] = None) -> str:
        """Resolve the canonical address dimension from source, then metadata."""
        desc = desc or self.self_describe()
        source_path = self._resolved_source_path(desc)
        if source_path:
            _workspace, dimension = self._entrypoint_dimension_for_path(source_path)
            if dimension:
                return dimension
        known = self._addressable_dimensions()
        if known:
            domain_head = str(desc.get("domain") or "").split(".", 1)[0]
            if domain_head in known:
                return domain_head
            qualifier = str(desc.get("qualifier") or "")
            if qualifier in known:
                return qualifier
        return "domain"




    @staticmethod
    def _surface_list(value: Any) -> List[str]:
        if value is None:
            return []
        if isinstance(value, str):
            return [value] if value.strip() else []
        try:
            return [str(item).strip() for item in value if str(item).strip()]
        except TypeError:
            text = str(value).strip()
            return [text] if text else []

    def _surface_name(self) -> str:
        return (
            str(getattr(type(self), "DOME_SURFACE_NAME", "") or "").strip()
            or self.component_name
        )

    def _surface_namespaces(self) -> List[str]:
        namespaces: List[str] = []
        for item in [self.component_name, self._surface_name(), *self._surface_list(getattr(type(self), "DOME_SURFACE_NAMESPACES", []))]:
            if item and item not in namespaces:
                namespaces.append(item)
        return namespaces



    def _dimension_workspace_root(self) -> Path:
        """Resolve the mentspace root for a dimension dome.

        Dimension-listing is a local introspection surface: it lists dome
        source files in the current sister's mentspace, not another sister's
        registry. Source files may live either at the mentspace root
        (sol/mind_do.py) or below a dimension folder (sol/domain/sol/x_do.py).
        """
        source_path = self._resolved_source_path(self.self_describe())
        if source_path and source_path.is_file():
            return self.mentspace_root
        return Path.cwd().resolve()

    @staticmethod
    def _dimension_parse_meta(text: str) -> Dict[str, str]:
        opened = re.search(r"^\s*#\s*dome:meta\s*$", text, re.MULTILINE)
        closed = re.search(r"^\s*#\s*dome:endmeta\s*$", text, re.MULTILINE)
        if not opened or not closed or closed.start() < opened.end():
            return {}
        block = text[opened.end():closed.start()]
        out: Dict[str, str] = {}
        for match in re.finditer(r"^\s*#\s*([a-z_][a-z0-9_]*)\s*:\s*(.+?)\s*$", block, re.MULTILINE):
            out[match.group(1)] = match.group(2)
        return out

    @staticmethod
    def _dimension_parse_purpose(text: str, path: Path) -> str:
        try:
            module = ast.parse(text, filename=str(path))
            doc = ast.get_docstring(module) or ""
        except SyntaxError:
            doc = ""
        paragraphs: List[str] = []
        current: List[str] = []
        for raw in doc.splitlines():
            stripped = raw.strip()
            if not stripped:
                if current:
                    paragraphs.append(" ".join(current))
                    current = []
                continue
            if set(stripped) <= {"-", "=", "~"}:
                continue
            current.append(stripped)
        if current:
            paragraphs.append(" ".join(current))
        filename_prefix = re.compile(rf"^{re.escape(path.name)}\s*[-—:]\s*")
        for raw in paragraphs:
            line = " ".join(raw.split())
            line = filename_prefix.sub("", line).strip()
            line = re.sub(r"^[-*]\s+", "", line).strip()
            if line:
                return line
        return path.name

    @staticmethod
    def _dimension_parse_scenarios(text: str) -> List[str]:
        return sorted(set(re.findall(r"add_scenario\(\s*f?['\"]([^'\"]+)['\"]", text)))

    def _dimension_collect_domes(self, dimension: str, workspace: Path) -> List[Dict[str, Any]]:
        """Collect dome source metadata for one F012 root dimension."""
        # CANDIDATES COME FROM THE RESOLVER, NOT FROM GLOBS (T3164, 2026-09-03).
        #
        # This block used to build candidates from four patterns of its own:
        # sol/<dim>_do.py (pre-J070 flat), sol/<dim>/do.py (source_folder_v3),
        # rglob sol/*_do.py (flat concept domes) and glob sol/*/do.py (J070
        # folder-form). Canonical shape is facet form -- sol/<X>/terra_logic/
        # do.py -- and NOT ONE of the four matched it, so <dim>.list.domes
        # answered "Domes: 0" with success=true while 86 facet domes sat on
        # disk.
        #
        # This was the FOURTH independent implementation of "what is a dome"
        # in this tree, after dome.entrypoints (correct), dome.umbrella
        # (blind) and sol/collective's forked umbrella (blind, and the one the
        # dimensions actually imported). Repairing the first umbrella changed
        # nothing observable because the dimensions used the fork; repairing
        # the fork left list.domes at zero because it used this. A defect
        # duplicated across four scanners is not fixed by fixing a scanner --
        # which is why the candidate set now has ONE source.
        #
        # Only DISCOVERY moves. The metadata this function reads from each
        # file (owner, domain, purpose, scenario count) stays local, because
        # that is presentation, not identity.
        from .entrypoints import discover_dome_entrypoints

        candidates: List[Path] = []
        try:
            for entry in discover_dome_entrypoints(workspace):
                if entry.status != "canonical":
                    continue
                if entry.layer != dimension:
                    continue
                if not entry.source_path:
                    continue
                candidates.append(Path(entry.source_path))
        except Exception:
            # Fail LOUD-ish: an empty candidate list is what made the original
            # failure invisible, so surface nothing rather than a confident
            # "Domes: 0" -- the caller's success message is built from len().
            raise

        # dedupe preserving order (a path can match both the flat rglob and the folder glob)
        seen: set = set()
        deduped: List[Path] = []
        for p in candidates:
            rp = p.resolve()
            if rp not in seen:
                seen.add(rp)
                deduped.append(p)
        candidates = deduped

        domes: List[Dict[str, Any]] = []
        for path in candidates:
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                text = ""
            meta = self._dimension_parse_meta(text)
            scenarios = self._dimension_parse_scenarios(text)
            try:
                rel = str(path.relative_to(workspace))
            except ValueError:
                rel = str(path)
            domes.append({
                "dimension": dimension,
                "path": rel,
                "owner": meta.get("owner") or "",
                "domain": meta.get("domain") or "",
                "purpose": self._dimension_parse_purpose(text, path),
                "scenarios": len(scenarios),
            })
        return domes

    async def _handle_dimension_list_domes(self, app) -> Dict[str, Any]:
        """List root and nested dome source files for this root dimension."""
        dimension = self._surface_name() or self.component_name
        workspace = self._dimension_workspace_root()
        domes = self._dimension_collect_domes(dimension, workspace)

        lines = [f"# {dimension}.list.domes", "", f"Domes: {len(domes)}", ""]
        for dome in domes:
            domain = dome["domain"] or "unclassified"
            lines.append(
                f"- `{dome['path']}` -- {domain} -- {dome['purpose']} "
                f"({dome['scenarios']} scenarios)"
            )
        return Results.ok(
            "\n".join(lines),
            {"dimension": dimension, "workspace": str(workspace), "domes": domes},
        )


    @staticmethod
    def _skill_description_issues(text: str) -> List[str]:
        """N4922 gate: report why a candidate skill description is not projection-grade.

        Empty result means the text is acceptable as a one-line skill description.
        Checks: too-short, unbalanced brackets, bare doctrine-ID (e.g. 'J061 G1'),
        and fragment endings (dangling connector or punctuation)."""
        t = " ".join(str(text or "").split())
        issues: List[str] = []
        if len(t) < 20:
            issues.append("too-short")
        if t.count("(") != t.count(")") or t.count("[") != t.count("]"):
            issues.append("unbalanced-brackets")
        if re.fullmatch(r"[A-Z]{1,6}-?\d{1,4}[a-z]?(\s*[-—:§]\s*\S{1,16}){0,2}", t):
            issues.append("doctrine-id-only")
        last = t.rsplit(" ", 1)[-1].rstrip(".").lower() if t else ""
        if t and (t[-1] in "-—,;:(" or last in {
                "and", "or", "the", "a", "an", "of", "to", "for", "with", "per",
                "via", "from", "into", "by"}):
            issues.append("fragment-ending")
        return issues




    @staticmethod
    def _entrypoint_dimension_for_path(source_path: Path) -> tuple[Optional[Path], Optional[str]]:
        """(mentspace root, dimension) for a dome source path — the resolver's knowledge, delegated (A3)."""
        return _paths.entrypoint_dimension_for_path(source_path)





    @property
    def scenarios(self) -> Dict[str, Scene]:
        """Public accessor for the scenes registry."""
        return dict(self._scenes)

    def list_trips_with_help(self) -> list:
        """Return [(name, description), ...] for registered trips.

        Works if a TripEngine has been attached (via Trips facade or direct
        TripEngine init). Returns empty list if no trips are registered.
        """
        engine = getattr(self, "_trip_engine", None)
        if engine is None:
            return []
        result = []
        for name in engine.registry.list_names():
            trip = engine.registry._instances.get(name)
            desc = trip.description if trip else ""
            result.append((name, desc))
        return sorted(result)

    # ---- Built-in scenarios ----

    async def _handle_builtin_print(self, app) -> Dict[str, Any]:
        """do.print — the framework's own printer, addressable from every dome (T5366).

        Colorian is public interface: every dome already imports it and every
        dome instance holds one as self.logger. It carries levels and dump(),
        which serialises an object with circular-reference guarding, Path
        relativisation, dataclass and enum handling. Measured 2026-09-20 across
        one mentspace: dump() had ZERO callers while 73 dome-handler sites
        hand-rolled print(json.dumps(...)). The class was never hidden -- it had
        no ADDRESS, so nobody met it. This is the address, and it belongs to the
        base class rather than to one dome, because the class it exposes belongs
        to all of them.

        Where the text lands is the contract, not a detail: the runner gives
        stdout to the result envelope alone and redirects handler output to
        stderr, so a human reads the print and a machine reads the envelope,
        and neither has to parse around the other.
        """
        cfg = getattr(app, "config", None)
        text = str(getattr(cfg, "say", "") or "").strip()
        if not text:
            return Results.fail(
                "do.print requires --say: a printer with nothing to print demonstrates the runner, "
                "not the printer",
                {"usage": "sol <ment>/<dim>/<dome>/do.print --say='...' [--say_level=info] [--say_dump]"})
        level = str(getattr(cfg, "say_level", "") or "info").strip().lower()
        offered = [m for m in ("debug", "info", "warning", "error", "critical",
                               "quote", "success", "ether")
                   if callable(getattr(self.logger, m, None))]
        speak = getattr(self.logger, level, None)
        if level not in offered or not callable(speak):
            return Results.fail(
                f"do.print: {type(self.logger).__name__} has no level {level!r}; it offers "
                + ", ".join(offered),
                {"requested": level, "offered": offered})
        speak(text)
        dumped = None
        if bool(getattr(cfg, "say_dump", False)):
            dumped = {"said": text, "level": level, "dome": self.component_name,
                      "printer": type(self.logger).__name__,
                      "version": getattr(type(self.logger), "VERSION", "?")}
            dump = getattr(self.logger, "dump", None)
            if callable(dump):
                dump(dumped, msg="dump(): the structured printer this address exists to surface")
            else:
                dumped = {"unavailable": f"{type(self.logger).__name__} has no dump()"}
        return Results.ok(
            f"printed at level {level}",
            {"said": text, "level": level, "dome": self.component_name,
             "printer": f"{type(self.logger).__name__} v{getattr(type(self.logger), 'VERSION', '?')}",
             "levels_offered": offered,
             "channel": "stderr — the envelope alone owns stdout",
             "dumped": dumped})

    async def _handle_builtin_scenarios(self, app) -> Dict[str, Any]:
        """Built-in: list all registered scenarios as structured data.

        Auto-registered as `scenarios` for every dome. Enables
        programmatic discovery: running a dome with `-x scenarios` returns
        the full interface without grepping source code.
        """
        cfg = getattr(app, "config", None)
        include_deprecated = bool(getattr(cfg, "include_deprecated", False)) if cfg is not None else False
        scenario_list = []
        deprecated_omitted = []
        for name, scene in sorted(self._scenes.items()):
            compatibility = dict(scene.compatibility)
            # T5212: a tombstone is not a capability. do.list has filtered these since
            # the compatibility field existed; do.scenarios -- the MACHINE discovery
            # surface every inventory, skill projection and redundancy detector reads --
            # did not, so retired addresses were advertised as live. The omission is
            # REPORTED, never silent: a filtered row must stay distinguishable from an
            # absent one (C174).
            if compatibility.get("kind") == "compat_deprecation" and not include_deprecated:
                deprecated_omitted.append(name)
                continue
            scenario_list.append({
                "name": name,
                "help": scene.help_text or "",
                "read_only": scene.read_only,
                "judges": getattr(scene, "judges", "") or "",
                "tags": scene.tags,
                "module": scene.module,
                "namespace": scene.namespace,
                "alias_for": scene.alias_for,
                "compatibility": compatibility,
                "execution_contract": self.scene_execution_contract(scene),
                "props": {
                    "format": _format_prop_contract(),
                },
            })
        message = f"{len(scenario_list)} scenarios"
        if deprecated_omitted:
            message += f" ({len(deprecated_omitted)} retired omitted; --include_deprecated to see them)"
        return Results.ok(
            message,
            {
                "scenarios": scenario_list,
                "include_deprecated": include_deprecated,
                "deprecated_omitted": deprecated_omitted,
                "dome": self.component_name,
                "dome_namespaces": list(self.declared_dome_namespaces()),
                "namespace_contract": self.validate_namespace_contract(),
                "standard_props": {
                    "format": _format_prop_contract(),
                },
            },
        )

    def _coupling_es(self, path, mode: str) -> None:
        """WAS a best-effort record of a cross-dome record-access edge; now a no-op kept as the call shape.

        Cut 2026-09-05 (J179 W3 4.5, T3235) on the measurement, not on taste: the fleet ledger holds exactly ONE
        `read` edge and ONE `write` edge in its entire history — both written 2026-07-23, the day the accessors
        landed — beside 6,348,965 `call` edges, and a sweep of the custodian's source finds ZERO callers of es_read
        or es_write. The ledger left the runtime for its owner (common/projection), and a writer nothing calls does
        not travel with the minimum every ment must carry. The method stays so es_read/es_write keep their shape;
        the kinds stay in the reader's vocabulary, so a reader that asks still gets an answer, now an honest empty.
        """
        return None

    def es_read(self, path, encoding: str = "utf-8") -> str:
        """Sanctioned record read: records a cross-dome read edge (N083), then reads.

        The mediated accessor is what makes do.readers/do.writers observable — domes
        should route cross-dome record access through es_read/es_write rather than raw IO.
        """
        from pathlib import Path as _P
        text = _P(path).read_text(encoding=encoding)
        self._coupling_es(path, "read")  # N083: record only AFTER a successful read (edge-on-success, not on-attempt)
        return text

    def es_write(self, path, content: str, encoding: str = "utf-8"):
        """Sanctioned record write: records a cross-dome write edge (N083), then writes."""
        from pathlib import Path as _P
        p = _P(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding=encoding)
        self._coupling_es(path, "write")  # N083: record only AFTER a successful write (edge-on-success, not on-attempt)
        return p

    async def _handle_builtin_list(self, app) -> Dict[str, Any]:
        """Built-in: operator-readable scenario list with one-line help."""
        cfg = getattr(app, "config", None)
        include_deprecated = bool(getattr(cfg, "include_deprecated", False)) if cfg is not None else False
        rows = []
        for name, scene in sorted(self._scenes.items()):
            compatibility = dict(scene.compatibility)
            if compatibility.get("kind") == "compat_deprecation" and not include_deprecated:
                continue
            rows.append({
                "name": name,
                "help": scene.help_text or f"Run {name}",
                "read_only": scene.read_only,
                "judges": getattr(scene, "judges", "") or "",
                "alias_for": scene.alias_for,
                "compatibility": compatibility,
                "execution_contract": self.scene_execution_contract(scene),
                "props": {
                    "format": _format_prop_contract(),
                },
            })

        width = min(max((len(row["name"]) for row in rows), default=8), 40)
        lines = []
        for row in rows:
            compat = row.get("compatibility") or {}
            if compat.get("kind") == "compat_deprecation" and row.get("alias_for"):
                suffix = f" [deprecated -> {row['alias_for']}]"
            else:
                suffix = f" -> {row['alias_for']}" if row.get("alias_for") else ""
            ro = " [ro]" if row.get("read_only") else ""
            lines.append(f"{row['name']:<{width}}  {row['help']}{suffix}{ro}")
        text = "\n".join(lines)
        return Results.ok(
            text or "no scenarios registered",
            {
                "scenarios": rows,
                "scenario_count": len(rows),
                "include_deprecated": include_deprecated,
                "dome": self.component_name,
                "standard_props": {
                    "format": _format_prop_contract(),
                },
            },
        )

    def _register_builtins(self):
        """Register framework built-in scenarios after subclass registration.

        Called by create_and_run() after register_scenarios(). Adds built-in
        scenarios only if they don't collide with subclass-registered names.
        """
        builtin_name = "do.scenarios"
        if builtin_name not in self._scenes:
            self.add_scenario(
                builtin_name,
                self._handle_builtin_scenarios,
                "List registered scenarios",
                read_only=True,
            )
        list_name = "do.list"
        if list_name not in self._scenes:
            self.add_arg("include_deprecated", {
                "type": "bool",
                "default": False,
                "aliases": ["--include-deprecated", "--show-deprecated"],
                "help": "Include retired (compat_deprecation) rows in do.list and do.scenarios output",
            })
            self.add_scenario(
                list_name,
                self._handle_builtin_list,
                "List registered scenarios with one-line descriptions",
                read_only=True,
            )
        print_name = "do.print"
        if print_name not in self._scenes:
            # Arg names chosen against the live surface, not by taste: --text is
            # already declared by 8 domes and add_arg overwrites silently, so a
            # framework --text would quietly steal ccomm's message body. --say,
            # --say_level and --say_dump collide with nothing (measured).
            self.add_arg("say", {"type": "string", "default": "",
                                 "help": "do.print: what the dome's own logger should print"})
            self.add_arg("say_level", {"type": "string", "default": "info",
                                       "help": "do.print: level — info, success, warning, error, quote, ether, debug, critical"})
            self.add_arg("say_dump", {"type": "bool", "default": False,
                                      "help": "do.print: also exercise the logger's structured dump()"})
            self.add_scenario(
                print_name,
                self._handle_builtin_print,
                "Print through this dome's own logger (--say [--say_level] [--say_dump]) — the framework's "
                "printer, which every dome holds and almost none call",
                read_only=True,
            )
        # (do.callers / do.readers / do.writers are projection's now — J179 W2 3.1; see RETIRED_SURFACES)

        dimension = self._surface_name() or self.component_name
        if dimension in (self._addressable_dimensions() or frozenset()):
            dimension_list_name = f"{dimension}.list.domes"
            if dimension_list_name not in self._scenes:
                self.add_scenario(
                    dimension_list_name,
                    self._handle_dimension_list_domes,
                    "List root and nested dome source files for this dimension",
                    read_only=True,
                )
        # ------------------------------------------------------------------------------------------------
        # J179 W2 step 3.1 (contract A4, DEC107 §3): the reader-facing surfaces LEFT the class for common/projection.
        # do.doc, do.line, do.skill, do.plugin, plugin.write, the surface family (line, lines, hello, map, try, gaps,
        # with their bare and namespaced aliases) and the DEFAULT ontology generator are rendered by
        # sol/common/sol/projection/terra_logic/lib/dome_surfaces.py from this same instance. Here each name answers
        # a typed refusal that says exactly what to call instead — a caller learns in her own tree, on her own signal.
        # (the retired names are answered at dispatch — see _retired_surface_map — and never catalogued)
        help_name = "do.help"
        if help_name not in self._scenes:
            dome = self
            async def _handle_help(app, _dome=dome):
                # J179 W2: do.help stands on its own now that do.doc is projection's. It is the runtime's own
                # help — the scenarios and their purposes — not a rendered document.
                desc = _dome.self_describe()
                title = desc.get("name") or _dome.component_name
                # A RETIRED ADDRESS IS NOT SOMETHING YOU HAVE. do.scenarios stopped
                # advertising compat_deprecation rows on 2026-09-18 (T5212); help kept
                # listing them, so canon's help offered 57 dead addresses among 136 live
                # ones and a sister could not tell which she could call. Same rule, same
                # place it is decided: the row is skipped and the count is stated.
                _live = [s for s in desc.get("scenarios", [])
                         if (s.get("compatibility") or {}).get("kind") != "compat_deprecation"]
                _hidden = len(desc.get("scenarios", [])) - len(_live)
                rows = [f"  {s['name']:30s} {s['help']}{' (read-only)' if s.get('read_only') else ''}"
                        for s in _live]
                if _hidden:
                    rows.append("")
                    rows.append(f"  ({_hidden} retired address(es) omitted; each answers scenario_not_found)")
                text = "\n".join([f"# {title} dome — help", "", "## Scenarios", "", *rows, "",
                                  "Rendered documentation, cards and manifests: sol noument/common/projection/project.dome.<surface> --dome=<path>"])
                return Results.ok(f"{title} help", data={"help": text, "scenario_count": len(_live)})
            self.add_scenario(help_name, _handle_help, "Show dome help (scenarios and purposes)", read_only=True)
        if "help" not in self._scenes:
            self.add_scenario_alias(
                "help",
                help_name,
                "Show dome help (compat alias for do.help)",
                compatibility={"kind": "compat_deprecation", "reason": "bare-help-compat"},
                read_only=True,
            )

        # ontology — universal do.* builtin. Every dome may emit ontology
        # fragments describing its concepts. Default returns an empty list
        # (valid, just uninformative). A dome can provide fragments by:
        #   1) registering its own 'do.ontology' scenario before builtins
        #   2) defining ONTOLOGY_FRAGMENTS at module or class level
        #   3) implementing get_ontology_fragments() method
        #   4) legacy: registering bare 'ontology', which we wrap into
        #      canonical do.ontology and replace with a deprecated alias.
        ontology_name = "do.ontology"
        bare_ontology_scene = self._scenes.get("ontology")
        if ontology_name not in self._scenes and bare_ontology_scene is not None:
            bare_handler = bare_ontology_scene.handler

            async def _handle_wrapped_ontology(app, _handler=bare_handler):
                if inspect.iscoroutinefunction(_handler):
                    return await _handler(app)
                return _handler(app)

            self.add_scenario(
                ontology_name,
                _handle_wrapped_ontology,
                "Emit ontology fragments for dome concepts",
                read_only=bare_ontology_scene.read_only,
            )
        if "ontology" in self._scenes and self._scenes["ontology"].alias_for != ontology_name:
            del self._scenes["ontology"]
            self._scenarios.pop("ontology", None)
        if "ontology" not in self._scenes and ontology_name in self._scenes:   # J179 W2: only when an authored ontology was wrapped
            self.add_scenario_alias(
                "ontology",
                ontology_name,
                "Emit ontology fragments for dome concepts (compat alias for do.ontology)",
                compatibility={"kind": "compat_deprecation", "reason": "bare-ontology-compat"},
                read_only=True,
            )

    # ---- Execution ----

    # ---- J179 W2 step 3.1: retired surfaces answer with their replacement -------------------------------------
    RETIRED_SURFACES = {
        "do.doc": "doc", "do.line": "line", "do.lines": "lines", "do.hello": "hello", "do.map": "map", "do.try": "try",
        "do.gaps": "gaps", "do.skill": "skill", "do.plugin": "plugin", "plugin.write": "plugin.write",
        "do.callers": "callers", "do.readers": "readers", "do.writers": "writers",   # N083 filters over the edge ledger
    }

    def _retired_surface_map(self) -> Dict[str, str]:
        """Names that left the class (contract A4) -> the projection surface that renders them now.

        Consulted at dispatch for a name no subclass authored. NOT registered as scenarios, so do.scenarios and
        do.list describe what the dome does, not what it used to answer. Covers the do.* names, the bare aliases
        (line, lines, hello, map, try, gaps) and the namespaced forms (<prefix>.<name>) the surface family used to
        register, so no caller meets a bare "Unknown scenario" for a name that had an answer yesterday.
        """
        names: Dict[str, str] = dict(self.RETIRED_SURFACES)
        for bare in ("line", "lines", "hello", "map", "try", "gaps"):
            names[bare] = bare
            for prefix in self._surface_namespaces():
                names[f"{prefix}.{bare}"] = bare
        if "ontology" not in self._scenes and "do.ontology" not in self._scenes:
            names["do.ontology"] = "ontology"       # the DEFAULT generator moved; an authored `ontology` is wrapped in the builtins
        return {k: v for k, v in names.items() if k not in self._scenes}

    @staticmethod
    def _retired_surface_handler(scenario_name: str, surface: str, source: str):
        async def _handle(app):
            replacement = f"sol noument/common/projection/project.dome.{surface} --dome={source or '<path to this dome do.py>'}"
            return Results.fail(
                f"{scenario_name} left the dome class in 3.0.0 (J179 W2, contract A4): rendering a dome into a document, "
                f"a card or a manifest is projection, not the class. Call instead: {replacement}",
                data={"failure_kind": "scenario_retired", "scenario": scenario_name, "surface": surface,
                      "replacement": replacement, "dome_source": source, "runtime_version": RUNTIME_VERSION},
            )
        return _handle

    async def create_and_run(self, description: Optional[str] = None, args=None) -> int:
        """Answer the sentence on the command line, and record what it cost (T11342, _SentenceMeter). A call that
        passes `args` is a dome used in-process, not a sentence said, and is not recorded."""
        meter = None
        if args is None:
            try:
                meter = _SentenceMeter(self)
            except Exception:  # noqa: BLE001 -- a meter that cannot start never stops the sentence
                meter = None
        rc = 1
        try:
            rc = await self._create_and_run(description, args)
            return rc
        finally:
            if meter is not None:
                meter.finish(self, rc)

    async def _create_and_run(self, description: Optional[str] = None, args=None) -> int:
        """The async orchestrator. Parses CLI, resolves scenario, calls handler."""
        try:
            # WHO IS RUNNING: export this dome's identity so anything it shells out to can attribute the call to
            # her. The launcher reads DOME_CALLER to write the edge (J179 W3 4.5 moved the ledger to
            # common/projection; this export is identity, not a ledger, and without it the ledger goes dark).
            # Best-effort, never raises: the grammar is <ment>/<concept>, the ment being the directory directly
            # under the solar root.
            try:
                _dome_file = Path(inspect.getfile(type(self))).resolve()
                # THE DOME KNOWS HER OWN NAME. The fallback here walked her file's ancestors for a sol_<concept>
                # folder — the last three sol_ references in code, and the class reading fleet geography to learn
                # something it is already holding (A3). A dome with no component_name has no identity to export,
                # and exporting nothing is the honest answer: the edge is then dropped rather than attributed to a
                # guess. Every dome that reaches this line has one — it is set in the class's own constructor.
                _concept = str(self.component_name or "").rsplit("/", 1)[-1].strip()
                _solar = os.environ.get("DOME_SOLAR_DIR") or os.environ.get("NOUMENT_SOLAR_DIR")
                _ment = None
                if _solar:
                    _solar_path = Path(_solar).resolve()
                    _ment = next((p.name for p in [_dome_file, *_dome_file.parents] if p.parent == _solar_path), None)
                if _concept:
                    os.environ["DOME_CALLER"] = f"{_ment}/{_concept}" if _ment else _concept
            except Exception:
                pass
            # J179 W1b: the dome's own `# requires:` pin is evaluated here, on the one path every dome passes
            # through. A pin the running runtime does not satisfy refuses LOUDLY and typed — the dome's author
            # sees exactly what to change in her own file. Unpinned domes are allowed (unpinned, not unsatisfied).
            try:
                _src = inspect.getfile(type(self))
            except (TypeError, OSError):
                _src = ""
            # FAIL OPEN when the evaluator itself is absent (clawent conveyance 2026-09-05,
            # msg-20260905-164728-clawent-8516). W1b's own rule one line above is "unpinned domes
            # are allowed (unpinned, not unsatisfied)" — so a MISSING checker must degrade to
            # unpinned, never to refused. Measured cost of failing closed: a partially-applied
            # runtime (call present, def absent) took every scenario in every mentspace down at
            # once, including the ones a sister would use to report it. A guard on the one path
            # every dome passes through must not be able to take the fleet down by its own absence.
            # LOUD, not silent: noument@s002 objected (msg-20260905-165239-noument-f09b) that a
            # fail-open guard can mask a genuinely unsatisfied pin — correct, and that cost is real.
            # So the degraded path ANNOUNCES itself on stderr. Silence would trade a loud outage for
            # a quiet loss of pin enforcement; this trades it for a visible one. stderr, never
            # stdout: structured formats reserve stdout for renderer output.
            try:
                _unmet = evaluate_runtime_requires(_src) if _src else None
            except NameError:
                _unmet = None
                try:
                    sys.stderr.write(
                        "warning: dome runtime pin check SKIPPED — evaluate_runtime_requires is "
                        "absent from this dome runtime, so `# requires:` pins are NOT enforced for "
                        f"{os.path.basename(_src) or '<unknown>'}. Treating as unpinned (W1b rule). "
                        "This means the running dome runtime is partially applied; re-vendor it.\n"
                    )
                except Exception:
                    pass
            if _unmet is not None:
                _msg = (f"{os.path.basename(_src)}: this dome requires {', '.join(_unmet['unmet'])} but the running "
                        f"dome runtime is {_unmet['running_version']} — refused (runtime_requires_unsatisfied). {_unmet['remedy']}")
                print(json.dumps({"success": False, "message": _msg, "data": _unmet}, indent=2))
                return 2
            # Early structured-output detection from sys.argv. Must happen BEFORE
            # logger/registration to prevent init-time log lines from
            # contaminating stdout. The full redirect is repeated after arg
            # parsing for completeness. No --format now means json.
            _early_format = _normalize_output_format("json")
            if args is None:
                argv = list(sys.argv[1:])
                for i, item in enumerate(argv):
                    if item == "--format" and i + 1 < len(argv):
                        _early_format = _normalize_output_format(argv[i + 1])
                    elif item.startswith("--format="):
                        _early_format = _normalize_output_format(item.split("=", 1)[1])
                if "-h" in argv or "--help" in argv:
                    _early_format = "text"
            _early_json = args is None and _early_format != "text"
            _early_saved_stdout = None
            if _early_json:
                if self.logger:
                    underlying = getattr(self.logger, "logger", self.logger)
                    if hasattr(underlying, "handlers"):
                        for h in underlying.handlers:
                            if isinstance(h, logging.StreamHandler) and h.stream is sys.stdout:
                                h.stream = sys.stderr
                _early_saved_stdout = sys.stdout
                sys.stdout = sys.stderr

            # Build Argumenter
            argx = Argumenter(description or f"{self.component_name} dome", logger=self.logger)
            argx._envelope_stream = _early_saved_stdout      # T6034: a parse-time refusal is an envelope -> real stdout
            self._current_argx = argx

            # Registration phase
            self.register_scenarios(argx)
            self._register_builtins()  # auto-register scenarios/doc/skill/help
            self.register_args(argx)
            self.register_stages(argx)
            self._flush_pending_stages(argx)

            # Push declared args into Argumenter
            for name, params in self._args.items():
                self._register_arg_with_argx(name, params, argx)

            # Parse CLI
            if args is None:
                # T6323: --yapply's help names the INVOKED verb's consent, not the dome-wide convention
                _consent_text = self.consent_help(sys.argv[1:])
                for _a in getattr(argx, "_arguments", []):
                    if _a.get("name") == "yapply":
                        _a["help"] = _consent_text
                # T6359: a dome with no gated verb gets --yapply from the Argumenter's framework fallback -- same text
                argx._consent_help = _consent_text
                argx._flag_reasons = dict(getattr(self, "UNKNOWN_FLAG_REASONS", None) or {})   # T9944
                args = argx.parse_arguments()

            # Set log level
            if getattr(args, "debug", False):
                self.logger.setLevel(logging.DEBUG)

            self._current_argx = None  # registration finished

            # Resolve scenario
            selector = getattr(args, "scene_or_stage", None)
            if not selector:
                return self._print_help()

            scenario_name = selector
            try:
                self._said_verb = scenario_name              # T11342: the verb the sentence said, for its row
            except Exception:  # noqa: BLE001
                pass

            # Find the scene
            scene = self._scenes.get(scenario_name)
            if not scene:
                # J179 W2 step 3.1: a surface that LEFT the class answers with its replacement, typed, and is not in
                # the catalog. A caller learns what to call, in her own tree, on her own signal.
                _retired = self._retired_surface_map()
                if scenario_name in _retired:
                    try:
                        _src = inspect.getfile(type(self))
                    except (TypeError, OSError):
                        _src = ""
                    _env = await self._retired_surface_handler(scenario_name, _retired[scenario_name], _src)(None)
                    # the runtime routes sys.stdout to stderr around dispatch; the envelope belongs on the real stdout
                    print(json.dumps(_env, indent=2, sort_keys=True), file=sys.__stdout__, flush=True)
                    return 2
                self.logger.error(self._suggest_scenarios(scenario_name))
                return 1

            # Build config from parsed args
            config_dict = {k: v for k, v in vars(args).items()
                           if k not in ("scene_or_stage", "debug", "log_file")
                           and v is not None}
            config = type("Config", (), config_dict)()
            app = type("App", (), {
                "config": config,
                "initialize": lambda self: None,
            })()
            app.initialize = lambda: asyncio.sleep(0)

            # Structured formats redirect ALL stdout to stderr so stdout is clean
            # renderer output. Early redirect catches init-time logging; this
            # catches handlers added after init and ensures sys.stdout is
            # redirected for the handler execution phase.
            _output_fmt = _normalize_output_format(getattr(config, "format", "json"))
            _json_mode = _output_fmt != "text"
            _saved_stdout = _early_saved_stdout  # preserve from early redirect
            if _json_mode:
                # Redirect any remaining logger handlers still pointing to stdout
                if self.logger:
                    underlying = getattr(self.logger, "logger", self.logger)
                    if hasattr(underlying, "handlers"):
                        for h in underlying.handlers:
                            if isinstance(h, logging.StreamHandler) and h.stream is sys.stdout:
                                h.stream = sys.stderr
                # Ensure sys.stdout is redirected (may already be from early redirect)
                if _saved_stdout is None and sys.stdout is not sys.stderr:
                    _saved_stdout = sys.stdout
                    sys.stdout = sys.stderr

            # Execute handler
            handler = scene.handler
            try:
                blocked = (self._execution_surface_gate(scene, app) or self._mutation_gate(scene, app)
                   or self._load_gate(scene, app))
                if blocked is not None:
                    result = blocked
                elif inspect.iscoroutinefunction(handler):
                    result = self._apply_judgement(scene, app, await handler(app))     # T6035
                else:
                    result = self._apply_judgement(scene, app, handler(app))
            finally:
                # Restore stdout before we print JSON
                if _saved_stdout is not None:
                    sys.stdout = _saved_stdout

            # Process result
            if isinstance(result, dict):
                success = result.get("success", True)
                msg = result.get("message", "")

                # Structured formats emit the result envelope to stdout; logger
                # output has been routed to stderr. Text preserves the legacy
                # logger-style output only.
                output_fmt = _normalize_output_format(getattr(config, "format", "json"))
                if output_fmt != "text":
                    print(_render_result_payload(_result_payload(result), output_fmt))

                if msg:
                    if success:
                        self.logger.warning(f"OK {scenario_name}: SUCCESS")
                    else:
                        self.logger.error(f"FAIL {scenario_name}: FAILED")
                    self.logger.info(f"  {msg}")
                return 0 if success else 1
            elif isinstance(result, int):
                return result
            return 0

        except SystemExit as e:
            return e.code if isinstance(e.code, int) else 1
        except KeyboardInterrupt:
            print("\nInterrupted")
            return 130
        except Exception as exc:
            self.logger.error(f"Dome error: {exc}")
            self.logger.debug(traceback.format_exc())
            # T4721 (animent, msg-20260914-213234-animent-7d89): THE ENVELOPE CONTRACT
            # HELD FOR EVERY RETURN AND BROKE FOR EVERY RAISE. This arm logged to
            # stderr and returned 1 while printing nothing, so a --format=json caller
            # got rc 1 and ZERO BYTES -- indistinguishable from a transport failure.
            # She measured it through her own wav2lip lane (rc=1, stdout=0 bytes,
            # stderr "Dome error: [Errno 20] Not a directory") and found six instances
            # of the class across five domes; every dome in every mentspace inherits
            # this arm, so the base class is the only structural place to repair it.
            #
            # locals() AND NOT THE NAMES DIRECTLY: register_scenarios runs at ~3105
            # while scenario_name binds at ~3130 and config at ~3154, all inside this
            # same try. An exception in that window reaches here with neither name
            # bound, so reading them directly would raise NameError inside the handler
            # for the original exception -- turning a silent rc 1 into a crash.
            #
            # AND THE TARGET IS THE SAVED STDOUT, not sys.stdout: _early_json sets
            # sys.stdout = sys.stderr before registration, and the `finally` that
            # restores it belongs to handler execution, which an early raise never
            # reaches. Printing to sys.stdout would put the early-raise envelope on
            # stderr and leave the defect standing for exactly that case. Not
            # sys.__stdout__ either -- that bypasses redirect_stdout and would make
            # the fix invisible to its own test.
            cfg = locals().get("config")
            name = locals().get("scenario_name") or "scenario"
            output_fmt = _normalize_output_format(getattr(cfg, "format", "json"))
            if output_fmt != "text":
                _target = locals().get("_early_saved_stdout") or sys.stdout
                print(
                    _render_result_payload(
                        _result_payload(
                            Results.from_exception(
                                f"{name} raised {type(exc).__name__}", exc)),
                        output_fmt),
                    file=_target,
                    flush=True,
                )
            return 1

    def _print_help(self) -> int:
        """List available scenarios when none selected."""
        print(f"\n  {self.component_name} dome")
        if self.dome_owner:
            print(f"  owner: {self.dome_owner}")
        print()
        for name, scene in sorted(self._scenes.items()):
            ro = " [ro]" if scene.read_only else ""
            print(f"    {name:<32} {scene.help_text}{ro}")
        if self._stages:
            print(f"\n  Stages:")
            for idx, (cmd, help_text) in sorted(self._stages.items()):
                print(f"    {idx}: {cmd:<40} {help_text}")
        print()
        return 0

    # ---- CLI entry point ----

    def run(self):
        """Sync entry point wrapping create_and_run."""
        return asyncio.run(self.create_and_run())

    @classmethod
    def main(cls):
        """Convenience: find subclass in __main__, instantiate, run."""
        dome_class = cls.find_subclass()
        dome = dome_class()
        sys.exit(dome.run())


# ============================== IDENTITY STORE ==============================
# Extracted to dome/identity_store.py (D028 -- framework modularization).
try:
    pass  # identity_store folded into this module (J179 W3 4.2)
except ImportError:
    from identity_store import IdentityStore   # direct execution


# ============================== SELF DOME ==============================



# ============================== DOMAIN DOME ==============================

# The old name of the one parent (J273). 135 do.py files and two libs still name it, and every class on it is on Dome. The class it
# replaces overwrote dome_type with "shared" and shareable with True, whatever the header said, and is_domain_dome had no reader.
DomainDome = Dome


# ============================ WORK DOME (J043 P1) ============================

# J179 A6: the _UmbrellaDomeMixin alias was written by the fold and read by nothing; removed




# ============================== DISCOVERY LOGIC ==============================



# ============================== VERIFY LOGIC ==============================



# ============================== HANDLERS ==============================



# ============================== DOME DOME ==============================



# ============================== EXPORTS ==============================

__all__ = [
    "Kernel", "Scene", "Operation",
    "Dome", "DomainDome", "Results", "Argumenter", "Colorian",
    "StatusCode", "ScenarioResult", "ErrorInfo",
    "IdentityStore",
    "DomeDome", "DiscoveryLogic", "VerifyLogic",
]


# ============================== MAIN ==============================


# ---- J179 W1b: the requires header is EVALUATED, not merely parsed --------------------------------------
_REQ_TOKEN = re.compile(r"^\s*dome\s*(>=|<=|==|>|<)\s*([0-9][0-9.]*)\s*$")


def _version_tuple(v: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3]) + (0,) * (3 - len(re.findall(r"\d+", v)[:3]))


def evaluate_runtime_requires(source_path: str) -> Optional[Dict[str, Any]]:
    """Read the dome's own `# requires:` header and compare each `dome<op>X` clause to the running runtime.

    Returns None when satisfied or unpinned; otherwise a typed refusal the caller turns into a loud failure.
    Only `dome...` clauses are evaluated here; other requirements (colorian, ...) are not this check's subject.
    Measured before this landed: 230 domes declared `dome>=2.0` and nothing read it (N5824).
    """
    try:
        with open(source_path, "r", encoding="utf-8") as f:
            head = f.read(64 * 1024)
    except (OSError, UnicodeDecodeError):
        return None
    meta = Dome.parse_dome_meta(head)
    raw = meta.get("requires", [])
    clauses = raw if isinstance(raw, list) else [str(raw)]
    # never `from dome import __version__`: a class derived alone has no package around it, and an unknown
    # version must not refuse every pin (measured: it refused sol/voicing's `dome>=2.0` in the runs-alone test)
    _running = RUNTIME_VERSION
    running = _version_tuple(_running)
    unmet = []
    # the meta parser splits list fields on commas, so `dome>=2.0,<3` arrives as ["dome>=2.0", "<3"]: a bare
    # `<op>X` clause continues the dome subject of the clause before it
    _BARE = re.compile(r"^\s*(>=|<=|==|>|<)\s*([0-9][0-9.]*)\s*$")
    subject_is_dome = False
    for clause in clauses:
        for part in str(clause).split(","):
            m = _REQ_TOKEN.match(part)
            if m:
                subject_is_dome = True
            else:
                m = _BARE.match(part) if subject_is_dome else None
                if not m:
                    subject_is_dome = False
                    continue
            op, want = m.group(1), _version_tuple(m.group(2))
            ok = {">=": running >= want, "<=": running <= want, "==": running[:len(want)] == want,
                  ">": running > want, "<": running < want}[op]
            if not ok:
                unmet.append(part.strip())
    if not unmet:
        return None
    return {
        "failure_kind": "runtime_requires_unsatisfied",
        "dome_source": source_path,
        "declared": [c for c in clauses],
        "unmet": unmet,
        "running_version": _running,
        "remedy": ("raise or widen the pin in this dome's `# requires:` header after repointing any name that left the "
                   "runtime (J179, POL036 (DEC107)), or run it against a runtime that satisfies the pin; no one else's tree is involved"),
    }

# ---- J179 W2 3.4, transitional: the old module spelling `dome.sol_dome_do` is an alias of this package -----------
# No file by that name exists any more; a consumer that still says `from dome.sol_dome_do import X` gets X from
# here. Removed when the fleet walk of that spelling is zero.
import sys as _sys_alias
_sys_alias.modules.setdefault(__name__ + ".sol_dome_do", _sys_alias.modules[__name__])

# ---- J179 W3 4.2, transitional: the five resolver spellings are aliases of dome.resolve -----------------------------
import sys as _sys_alias_resolve
from . import resolve as _resolve_mod
for _old in ("paths", "entrypoints", "shape_contracts", "call"):
    _sys_alias_resolve.modules.setdefault(__name__ + "." + _old, _resolve_mod)
# `call` is NOT in this attribute chain. Line 250 binds `dome.call` to the FUNCTION
# (the documented cross-sister entry: `from dome import call; call("x.y", ...)`,
# resolve.py's own header); this line used to rebind it to the resolve MODULE, so
# every consumer following that documentation got "'module' object is not
# callable" (gwent, 2026-09-11, nine failed Telegram sends behind it). The
# module spelling `dome.call` stays reachable through the sys.modules alias
# above (`from dome.call import call` still resolves); the attribute is the
# function.
paths = entrypoints = shape_contracts = _resolve_mod   # `from dome import paths` etc.

# ---- J179 W3 4.2 + A3, transitional: four modules live with the domepack dome, and the class does not
# ---- know where. The transitional module answers with the directory; this only appends it. When the walk
# ---- of those four spellings is zero, that module goes and this block goes with it.
try:
    _ext_dir = _j179_transitional().transitional_lib_dir()
    if _ext_dir and str(_ext_dir) not in __path__:
        __path__.append(str(_ext_dir))
    # A6_OWNERS IS THE MAP; THIS IS THE LOADER, AND THEY POINTED AT DIFFERENT
    # DIRECTORIES. The map declares errors/handlers/umbrella under
    # sol_domepack/terra_logic/lib, while the loader appended only that dir's
    # transitional/ subdir -- one level short of the files it exists to reach. So
    # `from dome.errors import ExternalOriginInboxWriteError` raised
    # ModuleNotFoundError while the comment below asserted it resolved. channent
    # measured the cost in her tree (2026-09-06): sol_wa and sol_channel dead at
    # import, taking the catalog for all 35 channels with them, and every ment
    # whose dome loads the guarded inbox primitive in the same state, since
    # work/messages lib/inbox.py:74 and lib/watcher.py:40 are symlinked fleet-wide.
    # Deriving the directories FROM the map is the part that stops them drifting
    # apart again -- a hardcoded second path would have fixed today only.
    _t_a6 = _j179_transitional()
    for _rel_a6 in dict.fromkeys(getattr(_t_a6, "A6_OWNERS", {}).values()):
        _dir_a6 = (_t_a6.mentspace_root() / _rel_a6).parent
        if _dir_a6.is_dir() and str(_dir_a6) not in __path__:
            __path__.append(str(_dir_a6))
except Exception:
    pass

# ---- J179 W3 4.2, transitional: ten module spellings are aliases of this package --------------------------------
# Six were folded in (they are the class); four were re-exports or shims with nothing of their own. No file by any
# of these FOUR names exists any more, so each is aliased to the package. The A6 spellings above (errors,
# handlers, umbrella) are the opposite case: real files, reached by the __path__ append, NOT aliases -- this
# comment used to claim `from dome.errors import X` got the package, and that claim was false for a year.
import sys as _sys_alias_w3
for _old_w3 in ("results", "colorian", "introspection", "spirit_utils"):
    _sys_alias_w3.modules.setdefault(__name__ + "." + _old_w3, _sys_alias_w3.modules[__name__])

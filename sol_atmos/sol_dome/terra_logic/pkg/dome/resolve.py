"""resolve — the dome runtime's resolver (J179 W3 step 4.2, DEC107: the runtime is the class, the resolver and the
launcher). One module: the mentspace/workspace paths, the facet folder binding, the entrypoint discovery and
selection, the coupling edge ledger, and the `call` facade a dome uses to call another dome's scenario. The five
files these were are gone; `dome.paths`, `dome.entrypoints`, `dome.shape_contracts`, `dome.call`, `dome.coupling`
are aliases of this module (transitional: removed when the fleet walk of those spellings is zero).
"""
from __future__ import annotations


# ======== resolve ========
# resolve — the dome runtime's resolver (J179 W3 step 4.2, DEC107: the runtime is the class, the resolver and the launcher). One module: the mentspace/workspace paths, the facet folder binding, the entrypoint discovery and


# ======== paths ========
# dome.paths -- Platform-aware path resolution for the dome framework. Workspace and directory resolution that is: - Platform-independent (macOS, Linux, Windows) - Topology-independent (flat siblings, scattered repos, cont

import importlib.util
import os
import stat
import sys
from pathlib import Path
from typing import Dict, Optional

# (__all__ folded into the module's union below)



# The community name determines the directory name inside platform dirs.
# Default "noument" for backward compat with existing installations.
# A third community sets DOME_COMMUNITY and all paths adjust.
_COMMUNITY = os.environ.get("DOME_COMMUNITY", "noument")


# =============================================================================
# PLATFORM DIRECTORIES
# =============================================================================

def dome_config_dir() -> Path:
    """Platform-appropriate configuration directory.

    Stores: workspaces.yaml, agent configs, community settings.

    Override: DOME_CONFIG_DIR or NOUMENT_CONFIG_DIR env var.
    """
    for var in ("DOME_CONFIG_DIR", "NOUMENT_CONFIG_DIR"):
        env = os.environ.get(var)
        if env:
            return Path(env)

    if sys.platform == "win32":
        base = Path(os.environ.get(
            "APPDATA", Path.home() / "AppData" / "Roaming"
        ))
    else:
        # macOS and Linux: XDG convention
        base = Path(os.environ.get(
            "XDG_CONFIG_HOME", Path.home() / ".config"
        ))
    return base / _COMMUNITY


def dome_data_dir() -> Path:
    """Platform-appropriate data directory.

    Stores: persistent data, databases, embeddings.

    Override: DOME_DATA_DIR or NOUMENT_DATA_DIR env var.
    """
    for var in ("DOME_DATA_DIR", "NOUMENT_DATA_DIR"):
        env = os.environ.get(var)
        if env:
            return Path(env)

    if sys.platform == "win32":
        base = Path(os.environ.get(
            "LOCALAPPDATA", Path.home() / "AppData" / "Local"
        ))
        return base / _COMMUNITY
    elif sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / _COMMUNITY
    else:
        base = Path(os.environ.get(
            "XDG_DATA_HOME", Path.home() / ".local" / "share"
        ))
        return base / _COMMUNITY


def dome_log_dir() -> Path:
    """Platform-appropriate log directory.

    Stores: iserv logs, daemon output, audit trails.

    Override: DOME_LOG_DIR or NOUMENT_LOG_DIR env var.
    """
    for var in ("DOME_LOG_DIR", "NOUMENT_LOG_DIR"):
        env = os.environ.get(var)
        if env:
            return Path(env)

    if sys.platform == "win32":
        base = Path(os.environ.get(
            "LOCALAPPDATA", Path.home() / "AppData" / "Local"
        ))
        return base / _COMMUNITY / "logs"
    elif sys.platform == "darwin":
        return Path.home() / "Library" / "Logs" / _COMMUNITY
    else:
        base = Path(os.environ.get(
            "XDG_STATE_HOME", Path.home() / ".local" / "state"
        ))
        return base / _COMMUNITY / "logs"


def dome_state_dir() -> Path:
    """Platform-appropriate state directory.

    Stores: runtime state, spool files, TAR state.

    Override: DOME_STATE_DIR or NOUMENT_STATE_DIR env var.
    """
    for var in ("DOME_STATE_DIR", "NOUMENT_STATE_DIR"):
        env = os.environ.get(var)
        if env:
            return Path(env)

    if sys.platform == "win32":
        base = Path(os.environ.get(
            "LOCALAPPDATA", Path.home() / "AppData" / "Local"
        ))
        return base / _COMMUNITY / "state"
    elif sys.platform == "darwin":
        return (
            Path.home() / "Library" / "Application Support"
            / _COMMUNITY / "state"
        )
    else:
        base = Path(os.environ.get(
            "XDG_STATE_HOME", Path.home() / ".local" / "state"
        ))
        return base / _COMMUNITY


# =============================================================================
# SOLAR DIR RESOLUTION
# =============================================================================

def solar_dir() -> Optional[Path]:
    """Resolve the solar root directory (parent of all sister workspaces).

    Resolution chain:
        1. DOME_SOLAR_DIR or NOUMENT_SOLAR_DIR env var
        2. Package-relative: dome package (= doment workspace) -> parent

    Returns None if no solar root can be determined.
    For non-editable installs (site-packages), returns None --
    callers must set the env var.
    """
    for var in ("DOME_SOLAR_DIR", "NOUMENT_SOLAR_DIR"):
        env = os.environ.get(var)
        if env:
            p = Path(env).resolve()
            if p.is_dir():
                return p

    # Package-relative: ANCESTOR SCAN, not fixed depth (N159 surgery 2026-07-10:
    # the fixed parents[3] broke whenever the package re-homed — the old comment
    # even documented the fragile depth). The validation IS the identification:
    # the solar root is the ancestor that contains the doment workspace.
    # For site-packages installs no ancestor matches (returns None, correctly).
    # THE SOLAR ROOT IS THE PARENT OF THE MENTSPACE THIS PACKAGE LIVES IN — identified structurally, never by a
    # sister's NAME. This asked whether an ancestor contained a directory called "doment", which makes every ment's
    # runtime depend on one sister still existing at one place: exactly what J178 (mentspace relocatable) forbids,
    # and it fails silently — solar_dir() returns None and workspace resolution quietly loses its third step.
    # A mentspace is sol_common plus at least one other dimension folder; the dimension NAMES are canon's, and the
    # structural rule is the fallback when canon is unreachable (a name is what the rename showed we must not spell).
    here = Path(__file__).resolve()
    try:
        known = {f"sol_{d}" for d in dimensions(here)}
    except Exception:
        known = set()
    for candidate in here.parents:
        if not (candidate / "sol_common").is_dir():
            continue
        others = [p.name for p in candidate.iterdir()
                  if p.is_dir() and p.name.startswith("sol_") and p.name != "sol_common"
                  and (not known or p.name in known)]
        if others:
            return candidate.parent

    return None


# =============================================================================
# WORKSPACE RESOLUTION
# =============================================================================

def load_workspaces_config() -> Dict[str, str]:
    """Load workspace-to-path mappings from the config file.

    Looks for workspaces.yaml in the dome config directory.
    Returns dict mapping agent IDs to workspace paths, or empty dict.

    Example workspaces.yaml::

        sysent: /path/to/sysent
        channent: /path/to/channent
        doment: C:\\Users\\someone\\repos\\doment
    """
    config_file = dome_config_dir() / "workspaces.yaml"
    if not config_file.is_file():
        return {}

    try:
        import yaml
        data = yaml.safe_load(config_file.read_text()) or {}
        return {k: str(v) for k, v in data.items() if v}
    except Exception:
        return {}


def resolve_workspace(sister: str, root: Path = None) -> Path:
    """Resolve a sister's workspace directory.

    Platform-independent, topology-independent resolution. Searches:
        1. DOME_WORKSPACE_{SISTER} / NOUMENT_WORKSPACE_{SISTER} env var
        2. workspaces.yaml config file
        3. solar_dir() / sister (flat sibling convention)
        4. enrolled.yaml (declared external workspaces)

    This is the function all cross-sister code should use instead of
    hardcoded paths like ``Path.home() / "<workspace-root>" / "<sister>"``.

    Args:
        sister: Agent ID (e.g. "sysent", "channent", "doment").
        root: Explicit solar root override. Usually omitted.

    Returns:
        Path to the sister's workspace directory.

    Raises:
        FileNotFoundError: If no workspace found through any resolution step.
    """
    # 1. Explicit env var for this specific sister
    for prefix in ("DOME_WORKSPACE_", "NOUMENT_WORKSPACE_"):
        env_val = os.environ.get(f"{prefix}{sister.upper()}")
        if env_val:
            p = Path(env_val).expanduser()
            if p.is_dir():
                return p

    # 2. Config file (platform-appropriate location)
    config = load_workspaces_config()
    if sister in config:
        p = Path(config[sister]).expanduser()
        if p.is_dir():
            return p

    # 3. Solar root / sister (flat sibling convention)
    sd = Path(root).resolve() if root else solar_dir()
    if sd:
        candidate = sd / sister
        if candidate.is_dir():
            return candidate

        # 4. Enrolled external workspaces
        enrolled_path = sd / "noument" / "enrolled.yaml"
        if enrolled_path.is_file():
            try:
                import yaml
                enrolled = yaml.safe_load(enrolled_path.read_text()) or {}
                for agent_id, entry in enrolled.items():
                    if agent_id == sister:
                        ws_path = entry.get("workspace", "")
                        if ws_path:
                            ws = Path(ws_path).expanduser()
                            if ws.is_dir():
                                return ws
            except Exception:
                pass

    # 5. SELF-LOCATION (J178). Every step above asks a REGISTRY where she is:
    #    an env var, a config file, the flat-sibling convention, an enrolment
    #    list. All four assume she is registered or adjacent to a solar root. A
    #    mentspace that has been moved, cloned or published is neither, so she
    #    is unaddressable by construction — she cannot run her own domes.
    #
    #    But the caller is STANDING IN HER. Ask the filesystem instead of the
    #    registry: walk up from the mentspace root the launcher named, or from
    #    the working directory, and if a parent carries this sister's name and
    #    the shape of a mentspace, that is her.
    #
    #    LAST, deliberately. Every registry answer still wins, so nothing that
    #    resolves today resolves differently. This only reaches a sister who
    #    would otherwise have raised.
    for base in (os.environ.get("DOME_MENTSPACE_ROOT"), os.getcwd()):
        if not base:
            continue
        try:
            here = Path(base).resolve()
        except OSError:
            continue
        for cand in (here, *here.parents):
            if cand.name != sister:
                continue
            # the shape of a mentspace, not merely a matching directory name
            if (cand / "sol_common").is_dir() or (cand / "sol_mind").is_dir():
                return cand

    raise FileNotFoundError(
        f"Workspace for '{sister}' not found. "
        f"Set DOME_WORKSPACE_{sister.upper()} env var "
        f"or add '{sister}' to {dome_config_dir() / 'workspaces.yaml'}"
    )


# =============================================================================
# WORKSPACE-INTERNAL PATH RESOLUTION
# =============================================================================
#
# Every sister workspace has internal directories (memory, drafts, social).
# These functions provide the single source of truth for internal paths.
# Framework code MUST call these instead of hardcoding "memory/" etc.
#
# Convention defaults:
#     work substrate:  workspace / "sol_work"  (fallback: _work, work)
#     transport dir:   work / "messages" / "transport"
#     inbox:           transport / "inbox.jsonl"  (fallback: _mind / "inbox.jsonl")
#     inbox read mark: transport / "inbox.read"  (fallback: _mind / "inbox.read")
#     inbox ack log:   transport / "inbox_acks.jsonl"  (fallback: _mind / "inbox_acks.jsonl")
#     preamble:        _tmp / "preamble.md"  (fallback: _mind / "preamble.md")
#     episodes:        work / "notes"
#     working:         _tmp / "working"
#     drafts:          workspace / "drafts"
#     social drafts:   workspace / "social" / "drafts"
#     social outbox:   workspace / "social" / "outbox"
#     conversations:   workspace / "conversations"
#
# Future: per-workspace overrides via workspace.yaml at workspace root.
# =============================================================================

# Cache for per-workspace convention overrides (loaded lazily).
_ws_convention_cache: Dict[str, Dict[str, str]] = {}


def _load_ws_convention(workspace: Path) -> Dict[str, str]:
    """Load workspace-specific path convention overrides.

    Looks for workspace.yaml at the workspace root. Expected format::

        paths:
            memory: _learnings
            drafts: _data/drafts
            social: _data/social
            conversations: _data/conversations

    Returns dict mapping canonical names to relative paths, or empty dict.
    Cached per workspace path string.
    """
    key = str(workspace)
    if key in _ws_convention_cache:
        return _ws_convention_cache[key]

    overrides: Dict[str, str] = {}
    convention_file = workspace / "workspace.yaml"
    if convention_file.is_file():
        try:
            import yaml
            data = yaml.safe_load(convention_file.read_text()) or {}
            paths_section = data.get("paths", {})
            if isinstance(paths_section, dict):
                overrides = {k: str(v) for k, v in paths_section.items() if v}
        except Exception:
            pass

    _ws_convention_cache[key] = overrides
    return overrides


def ws_memory_dir(workspace: Path) -> Path:
    """Resolve the memory directory for a workspace.

    Default: workspace / "_mind".
    Override: workspace.yaml paths.memory.
    """
    conv = _load_ws_convention(workspace)
    subdir = conv.get("memory", "_mind")
    return workspace / subdir


def ws_work_dir(workspace: Path) -> Path:
    """Resolve the durable work substrate root for a workspace.

    Default: workspace / "sol_work".
    Transitional fallback: workspace / "_work", then workspace / "work".
    Override: workspace.yaml paths.work.
    """
    conv = _load_ws_convention(workspace)
    override = conv.get("work")
    if override:
        return workspace / override

    canonical = workspace / "sol_work"
    if canonical.exists():
        return canonical
    for legacy_name in ("_work", "work"):
        legacy = workspace / legacy_name
        if legacy.exists():
            return legacy
    return canonical


# ---------------------------------------------------------------------------
# THE records address of a dome (T2692/T2695, D162).
#
# One resolver for the whole fleet, derived from the canon matrix: the shape
# bound to a dome names its data facet and required records child; a presol
# dome answers `records`. The matrix is loaded from THIS framework's own
# mentspace (canon is fleet-identical: common logic is canon in every
# dimension, projected by symlink), never from the subject tree, so
# addressing a sister's dome costs nothing and a non-mentspace directory does
# not blow up the derivation -- it blows up at USE, with ENOENT, which is the
# fast exception the operator asked for.
#
# Measured 2026-08-29: the expression `<root> / "sol_work" / "sol_messages" /
# "records"` existed as fifteen copies across the domes of one mentspace and
# in 181 files fleet-wide; every copy kept working through a compatibility
# link in noument and forked in four sister trees that had none. There is
# NO fallback in this resolver and there must be none in any caller.
# ---------------------------------------------------------------------------
_CANON_RESOLVE = None


def _world_writable(path: Path) -> Optional[bool]:
    """True when every account may write `path`; None when it does not exist. A mode that exists but cannot be
    read is answered True: an unread mode earns no trust."""
    try:
        return bool(os.stat(path).st_mode & stat.S_IWOTH)
    except FileNotFoundError:
        return None
    except OSError:
        return True


def _unshared_ancestors(start: Path, include_start: bool = False):
    """The existing ancestors of `start`, nearest first, below the first world-writable one.

    A directory every account can write belongs to no tree in particular, and neither does anything above it: a
    canon file found at or above it is not this tree's canon, so the walk ends there (T7880). A directory that
    does not exist holds nothing and is stepped over."""
    for ancestor in ([start] if include_start else []) + list(start.parents):
        shared = _world_writable(ancestor)
        if shared is None:
            continue
        if shared:
            return
        yield ancestor


def _canon_candidate(ancestor: Path, rel) -> Optional[Path]:
    """`ancestor`/`rel` when it is a file reached through no world-writable directory and is not one itself."""
    candidate = ancestor.joinpath(*rel)
    if not candidate.is_file():
        return None
    node = ancestor
    for part in rel:
        node = node / part
        if _world_writable(node) is not False:
            return None
    return candidate


def _canon_resolve_module():
    global _CANON_RESOLVE
    if _CANON_RESOLVE is not None:
        return _CANON_RESOLVE
    here = Path(__file__).resolve()
    canon = None
    # CANON IS A DECLARED INPUT (J179 W3 4.4, DEC107): a runtime that lives outside any mentspace — a wheel, a bare
    # locus, a derived minimum package — has no ancestor carrying canon, and it must be able to
    # be TOLD where canon is rather than guess or fail forever. DOME_CANON_ROOT may name the matrix directory, the
    # canon dome, or a mentspace. Without it the ancestor walk stands, and without either the refusal stands: a
    # records address is never guessed (T2695).
    declared = os.environ.get("DOME_CANON_ROOT")
    if declared:
        base = Path(declared).expanduser()
        for candidate in (base / "resolve.py", base / "matrix" / "resolve.py",
                          base / "terra_logic" / "lib" / "matrix" / "resolve.py",
                          base / "sol_common" / "sol_canon" / "terra_logic" / "lib" / "matrix" / "resolve.py"):
            if candidate.is_file():
                canon = candidate
                break
    if canon is None:
        for ancestor in _unshared_ancestors(here):
            canon = _canon_candidate(
                ancestor, ("sol_common", "sol_canon", "terra_logic", "lib", "matrix", "resolve.py"))
            if canon is not None:
                break
    if canon is None:
        raise FileNotFoundError(
            "canon matrix resolver not found above %s and no DOME_CANON_ROOT declared; a records address cannot be "
            "derived without canon and will not be guessed (T2695)" % here)
    spec = importlib.util.spec_from_file_location("solar_canon_matrix_resolve", str(canon))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _CANON_RESOLVE = module
    return module


# --- mentspace self-location, asked of canon (T2784) -----------------------
#
# Same argument as the records address above, and the same measurement. The
# question "is this directory a mentspace root?" was written by hand 59 times
# across 41 files, almost always as an ENUMERATION of the dimensions the author
# happened to remember -- `(p / "sol_mind").is_dir() and (p / "sol_work")
# .is_dir()`. Each copy answers correctly only for the dimensions it names: it
# mis-answers for a mentspace shaped differently, and it goes silently stale
# the moment a dimension is added or renamed. bodig was invisible to
# dome-sourced discovery for exactly this reason.
#
# Canon owns the rule and now runs it (resolve.is_dimension_dir /
# mentspace_root_of / is_mentspace_root). These are the fleet-facing route to
# it. Bootstrap code that cannot yet import canon embeds canon's issued
# fragment instead; everything that CAN import calls through here. There is no
# fallback in the resolver and there must be none in any caller.


def mentspace_root_of(start) -> Path:
    """The mentspace root at or above `start`. RAISES when there is none."""
    return Path(_canon_resolve_module().mentspace_root_of(start))


def is_mentspace_root(path) -> bool:
    """True when `path` contains a dimension directory -- by rule, no name."""
    return bool(_canon_resolve_module().is_mentspace_root(path))


def is_dimension_dir(path) -> bool:
    """True when `path` IS a dimension directory -- by rule, no name."""
    return bool(_canon_resolve_module().is_dimension_dir(path))


def dome_records_dir(root: Path, dim: str, concept: str) -> Path:
    """`<root>/sol_<dim>/sol_<concept>/<records_rel>` -- the one data address.

    `records_rel` comes from the canon matrix profile bound to the dome
    (facet_folder_v4 -> terra_data/records; presol -> records). No existence
    check, no alternative: if the folder is absent the caller gets ENOENT."""
    dim = dim[4:] if dim.startswith("sol_") else dim
    concept = concept[4:] if concept.startswith("sol_") else concept
    rel = _canon_resolve_module().records_rel(dim, f"sol_{concept}")
    return Path(root) / f"sol_{dim}" / f"sol_{concept}" / rel


def messages_records_dir(root: Path) -> Path:
    """The messages transport/records address of a mentspace (inbox.jsonl,
    inbox.read, inbox_acks.jsonl, MSG-* records live here)."""
    return dome_records_dir(root, "work", "messages")


def tasks_records_dir(root: Path) -> Path:
    """The tasks records address of a mentspace (T*.yaml, _focus.json, _meta.json)."""
    return dome_records_dir(root, "work", "tasks")


def ws_transport_dir(workspace: Path) -> Path:
    """Resolve durable icomm/dcomm transport directory for a workspace.

    The address is the messages dome's ONE records address, derived from the
    canon matrix (T2695). An explicit per-ws convention override still wins.
    The pre-J070 `messages/transport` fallback is gone: a fallback is a shim,
    and a shim is how a stale writer keeps working while the substrate forks.
    """
    conv = _load_ws_convention(workspace)
    override = conv.get("transport")
    if override:
        return workspace / override
    return messages_records_dir(workspace)


def _transport_or_legacy(workspace: Path, filename: str) -> Path:
    """The transport file under the ONE messages records address (T2695).

    The `_mind/<file>` reader fallback this carried since D058 is gone: a
    fallback is a shim, and the name is kept only so existing callers keep
    resolving through one function."""
    return ws_transport_dir(workspace) / filename


def ws_inbox_path(workspace: Path) -> Path:
    """Resolve the inbox file path for a workspace.

    The messages dome's ONE records address / inbox.jsonl (via ws_transport_dir,
    matrix-derived, no fallback -- T2695).
    """
    return _transport_or_legacy(workspace, "inbox.jsonl")


def ws_inbox_read_path(workspace: Path) -> Path:
    """Resolve the inbox read-marker file path for a workspace.

    The messages dome's ONE records address / inbox.read (via ws_transport_dir,
    matrix-derived, no fallback -- T2695).
    """
    return _transport_or_legacy(workspace, "inbox.read")


def ws_inbox_acks_path(workspace: Path) -> Path:
    """Resolve the inbox ack log path for a workspace."""
    return _transport_or_legacy(workspace, "inbox_acks.jsonl")


# ws_consciousness_path RETIRED (T5819): sol_mind/consciousness.md is retired by U001 v9 (N6745); no caller in any
# mentspace remained. Live state comes from the structured orient sources.

def ws_preamble_path(workspace: Path) -> Optional[Path]:
    """Find the preamble/memory file in a workspace.

    Searches (first match wins):
        1. workspace / "_tmp" / "preamble.md"
        2. memory / "preamble.md"
        3. workspace / "MEMORY.md"

    Returns None if no preamble file exists.
    """
    candidates = [
        workspace / "_tmp" / "preamble.md",
        ws_memory_dir(workspace) / "preamble.md",
        workspace / "MEMORY.md",
    ]
    for c in candidates:
        if c.is_file():
            return c
    return None


def ws_episodes_dir(workspace: Path) -> Path:
    """Resolve the episodes directory for a workspace.

    Default: workspace / "sol_work" / "notes".
    """
    return ws_work_dir(workspace) / "notes"


def ws_working_dir(workspace: Path) -> Path:
    """Resolve the working-files directory for a workspace.

    Default: workspace / "_tmp" / "working".
    """
    return workspace / "_tmp" / "working"


def ws_tasks_path(workspace: Path) -> Path:
    """Resolve the active tasks file for a workspace.

    Default: workspace / "sol_work" / "tasks" / "tasks-active.md".
    """
    return ws_work_dir(workspace) / "tasks" / "tasks-active.md"


def ws_drafts_dir(workspace: Path) -> Path:
    """Resolve the drafts directory for a workspace.

    Default: workspace / "drafts".
    Override: workspace.yaml paths.drafts.
    """
    conv = _load_ws_convention(workspace)
    subdir = conv.get("drafts", "drafts")
    return workspace / subdir


def ws_social_dir(workspace: Path, subdir: str = "") -> Path:
    """Resolve a social subdirectory for a workspace.

    Default: workspace / "social" / subdir.
    Override: workspace.yaml paths.social.

    Args:
        workspace: Workspace root.
        subdir: Optional subdirectory (e.g. "drafts", "outbox").
    """
    conv = _load_ws_convention(workspace)
    social = conv.get("social", "social")
    base = workspace / social
    return base / subdir if subdir else base


def ws_conversations_dir(workspace: Path) -> Path:
    """Resolve the conversations directory for a workspace.

    Default: workspace / "conversations".
    Override: workspace.yaml paths.conversations.
    """
    conv = _load_ws_convention(workspace)
    subdir = conv.get("conversations", "conversations")
    return workspace / subdir


def ws_state_dir(workspace: Path, subdir: str = "") -> Path:
    """Resolve the operational state directory for a workspace.

    Default: workspace / "_state".
    Auto-creates the directory if it does not exist.

    This is workspace-local runtime state (gitignored). Daemon registries,
    gateway state, TAR state, dispatch data — anything that is operational
    state owned by a specific sister.

    D031 principle: state lives in the workspace of the sister who owns it.
    Cross-sister access goes through dome scenarios, not direct file reads.

    Previously this state lived in ~/.dome/ and ~/.dispatch/ (global,
    ownership unclear). ws_state_dir() is the indirection layer that
    enables migration without breaking consumers.

    Args:
        workspace: Workspace root.
        subdir: Optional subdirectory (e.g. "gateway", "daemons", "tars").
    """
    base = workspace / "_state"
    target = base / subdir if subdir else base
    target.mkdir(parents=True, exist_ok=True)
    return target


def ws_tmp_dir(workspace: Path, subdir: str = "") -> Path:
    """Resolve the ephemeral temp directory for a workspace.

    Default: workspace / "_tmp".
    Auto-creates the directory if it does not exist.

    This is workspace-local scratch space (gitignored). Domes should
    use this instead of system /tmp/ to avoid multi-user collisions
    and keep artifacts workspace-scoped.

    Args:
        workspace: Workspace root.
        subdir: Optional subdirectory (e.g. "screenshots", "hooks").
    """
    base = workspace / "_tmp"
    target = base / subdir if subdir else base
    target.mkdir(parents=True, exist_ok=True)
    return target


# ---- J179 W2 3.3 (contract A3/B3): the class knows no mentspace path; the resolver does ------------------------------
# THERE IS NO DIMENSION TABLE HERE (T3235, 2026-09-12). There was one, and it was the FIFTH copy of
# the same folder->dimension mapping in the runtime; a search by SHAPE rather than by remembered
# symbol names found a sixth the same day. Every copy had drifted identically -- each still carried
# the retired `basis`, none carried `bodig` (J164) -- so a bodig dome resolved to no dimension at all
# and was dropped from its own layer, silently, because "not in my table" and "not a dimension" are
# one answer to a caller.
#
# The removal that proves the references are gone also removes the marker: the sol_basis->sol_atmos
# rename left 46 of 47 mentspaces dark (2026-08-30). So the SET is canon's and is asked for, never
# remembered. The class already ruled exactly this in _addressable_dimensions -- "a fallback table is
# the second authority again, just later" -- and this file is where that sweep stopped one short.
#
# What is NOT delegated is the WALK. Canon's own dimension(path) returns the first match in MATRIX
# order anywhere in the string; this contract is the DEEPEST dimension segment plus the root above
# it, and for a nested path those differ. The set comes from canon; the walk stays here.


def entrypoint_dimension_for_path(source_path):
    """(mentspace root, dimension) for a dome source path, by the deepest dimension folder in it; (None, None) if none.

    Raises CanonUnavailable when the dimension set cannot be read. A locus that carries no canon
    declares one through DOME_CANON_ROOT; absent both, the caller hears the refusal rather than a
    remembered answer. There is no fallback here and there must be none in any caller -- canon states
    the same rule for mentspace_root_of, because a `<file>.parent` fallback turns a locatable failure
    into a confident wrong answer (L175). A guess is how a retired name keeps a valid address.
    """
    from pathlib import Path as _P
    parts = _P(source_path).resolve().parts
    known = addressable_dimensions()          # canon, asked ONCE -- not once per path segment
    for idx in range(len(parts) - 1, -1, -1):
        segment = parts[idx]
        if not segment.startswith("sol_"):
            continue
        name = segment[len("sol_"):]
        if name not in known:
            continue
        # J076 dual-path: `self` is an addressable SPELLING, never a dimension -- canon knows nothing
        # of it (measured: zero occurrences), and addressable_dimensions carries it precisely so the
        # alias window stays visible and removable. The fold belongs here: returning "self" would
        # silently change every address built from a legacy sol_self/ path.
        return _P(*parts[:idx]), ("mind" if name == "self" else name)
    return None, None


def source_file_candidates(cwd, source_file):
    """Where a flat dome source file may sit relative to a working directory (legacy introspection path drift)."""
    from pathlib import Path as _P
    cwd = _P(cwd)
    return [cwd / source_file, cwd / "sol_domain" / source_file, cwd.parent / source_file, cwd.parent / "sol_domain" / source_file]


# ======== coupling ========
# N083 coupling edge-ledger — record dome->dome edges at the mediators we own. Best-effort by design: nothing here may raise into the call/dispatch path. The source-dome identity is carried by a contextvar (in-process) and

import contextlib
import contextvars
import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

try:  # paths is a sibling subpackage; tolerate any import shape
    _solar_dir = solar_dir  # (sibling import folded: alias kept)
except Exception:  # pragma: no cover
    def _solar_dir():  # type: ignore
        return None

# Sources that are not domes (a human at a terminal, an unattributed agent) are
# never recorded — the target of this feature is *other domes*.
# ---- N083 coupling ledger: MOVED OUT 2026-09-05 (J179 W3 4.5, T3235) to its owner,
# ---- <ment>/sol_common/sol_projection/terra_logic/lib/dome_coupling.py. DEC107 rules this package to the
# ---- minimum every ment needs — class, resolver, launcher — and an observability ledger is not that; the
# ---- reader surfaces have been projection's since W2 3.1, and the launcher now writes call edges itself.
# ---- What stays here is the runtime saying WHO IS RUNNING (the DOME_CALLER export in the class), which is
# ---- identity, not coupling — the launcher's writer reads it and the ledger is dark without it. ----



































# ======== call ========
# dome.call -- Cross-sister dome invocation. Enables any sister to call any dome scenario programmatically: from dome import call result = call("pkg.health", script="dome_pkg/sol_dome_do.py") result = call("cron.parse", ex


import asyncio
import importlib
import importlib.util
import inspect
import json
import logging
import os
import re
import stat
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Optional

try:
    pass  # (sibling import folded: same module)
    pass  # (sibling import folded: same module)
except ImportError:
    # Allow direct self-tests from the doment workspace root.
    _workspace_root = Path(__file__).resolve().parents[2]
    if str(_workspace_root) not in sys.path:
        sys.path.insert(0, str(_workspace_root))
    pass  # (sibling import folded: same module)
    pass  # (sibling import folded: same module)

# (__all__ folded into the module's union below)



class DomeCallError(Exception):
    """Raised when a dome call fails.

    Attributes:
        scenario: The scenario that was called.
        exit_code: The subprocess exit code.
        stderr: The captured stderr output.
        result: Parsed result dict if JSON was parseable despite failure, else None.
    """

    def __init__(
        self,
        message: str,
        *,
        scenario: str = "",
        exit_code: int = -1,
        stderr: str = "",
        result: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message)
        self.scenario = scenario
        self.exit_code = exit_code
        self.stderr = stderr
        self.result = result


# ============================================================================
# SCRIPT RESOLUTION
# ============================================================================

def _unique(items):
    """Deduplicate while preserving order."""
    seen = set()
    for item in items:
        if item not in seen:
            seen.add(item)
            yield item


def _scan_roots(ws_dir: Path) -> list[Path]:
    """Return root and package-hosted dome script locations for a workspace."""
    roots = [ws_dir, ws_dir / "sol_domain", ws_dir / "sol_domain" / "dome_pkg", ws_dir / "dome_pkg"]
    sol_domain = ws_dir / "sol_domain"
    if sol_domain.is_dir():
        roots.extend(
            child for child in sorted(sol_domain.iterdir())
            if child.is_dir() and any(child.glob("sol_*_do.py"))
        )
    return [root for root in _unique(roots) if root.is_dir()]


_PREFIX_SCRIPT_ALIASES = {
    # Internal primitive scenarios are intentionally bare-action grouped, but
    # their executable host remains the icron dome.
    "cron": "icron",
    "tar": "icron",
    "trip": "icron",
}


def _workspace_root_for_script(script_path: Path) -> Optional[Path]:
    for candidate in [script_path.parent, *script_path.parents]:
        if (candidate / "sol_domain").is_dir():
            return candidate
    return None


def _domain_import_paths_for_script(script_path: Path) -> list[str]:
    paths: list[str] = []
    workspace_root = _workspace_root_for_script(script_path)
    if workspace_root is not None:
        target_domain = workspace_root / "sol_domain"
        if target_domain.is_dir():
            paths.append(str(target_domain))
    local_domain = Path(__file__).resolve().parent.parent
    if local_domain.is_dir():
        paths.append(str(local_domain))
    unique: list[str] = []
    for path in paths:
        if path not in unique:
            unique.append(path)
    return unique


def _execution_script_for_source(script_path: Path) -> Path:
    workspace_root = _workspace_root_for_script(script_path)
    if workspace_root is None:
        return script_path
    shim = compatibility_entrypoint_for_source(workspace_root, script_path)
    return shim if shim is not None else script_path


def _execution_cwd_for_source(script_path: Path) -> Path:
    workspace_root = _workspace_root_for_script(script_path)
    if workspace_root is None:
        return script_path.parent
    try:
        cwd = entrypoint_execution_cwd_for_source(workspace_root, script_path)
    except Exception:
        return script_path.parent
    return cwd if cwd is not None else script_path.parent


def _account_pycache_dir() -> Optional[Path]:
    """The account's own bytecode cache, or None (T7880, G3-7; DEC141).

    Python loads bytecode from its cache prefix as well as writing it there, so a child is never given a prefix in a
    mentspace, the solar root or the temp root. The account's cache directory is used only when this account owns it
    and no other account can write it; an absent one is created private."""
    base = os.environ.get("XDG_CACHE_HOME") or str(
        Path.home() / ("Library/Caches" if sys.platform == "darwin" else ".cache"))
    path = Path(base).expanduser() / "sol-pycache"
    try:
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
        st = os.lstat(path)
    except OSError:
        return None
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o022:
        return None
    return path


def _subprocess_env_for_script(script_path: Path) -> Dict[str, str]:
    env = os.environ.copy()
    paths = [p for p in env.get("PYTHONPATH", "").split(os.pathsep) if p]
    prefix = [path for path in _domain_import_paths_for_script(script_path) if path not in paths]
    if prefix:
        env["PYTHONPATH"] = os.pathsep.join([*prefix, *paths])
    if not env.get("PYTHONPYCACHEPREFIX"):
        cache = _account_pycache_dir()
        if cache is not None:
            env["PYTHONPYCACHEPREFIX"] = str(cache)
        else:
            env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _resolve_source_registers(text: str, scenario: Optional[str], prefix: str) -> bool:
    """Detect add_scenario registrations across single or multiline calls."""
    if scenario and re.search(rf'add_scenario\s*\(\s*["\']{re.escape(scenario)}["\']', text):
        return True
    return (
        re.search(rf'add_scenario\s*\(\s*["\']{re.escape(prefix)}\.', text) is not None
        or (
            "DOME_NAMESPACES" in text
            and re.search(
                rf'DOME_NAMESPACES\s*=\s*[\s\S]{{0,400}}["\']{re.escape(prefix)}["\']',
                text,
            ) is not None
        )
        or f'agent_id = "{prefix}"' in text
    )


@lru_cache(maxsize=256)
def _registered_scenario_names(script_path: str) -> frozenset[str]:
    """Return literal add_scenario registrations found in a dome script."""
    try:
        text = Path(script_path).read_text(errors="replace")
    except OSError:
        return frozenset()
    names = re.findall(r'add_scenario\s*\(\s*["\']([^"\']+)["\']', text)
    return frozenset(names)


def _resolve_invocation_scenario(
    requested: str,
    script_path: Path,
    *,
    workspace: Optional[str] = None,
    script_explicit: bool = False,
) -> str:
    """Map workspace+dome+action addressing onto a script's registered name.

    A caller may address a dome as ``call("sadtalker.info", workspace="animent")``
    while the target script registers the executable action as bare ``info``.
    Exact registrations win. Only explicit workspace/script calls strip the
    leading segment, which keeps historical dotted scenario calls stable.
    """
    if "." not in requested:
        return requested
    registered = _registered_scenario_names(str(script_path))
    if requested in registered:
        return requested
    action = requested.split(".", 1)[1]
    if (workspace or script_explicit) and action in registered:
        return action
    return requested


@lru_cache(maxsize=128)
def _resolve_script(prefix: str, workspace: Optional[str] = None, scenario: Optional[str] = None) -> Path:
    """Resolve a scenario prefix to a dome script path.

    Resolution order:
        1. sol_{prefix}_do.py in the workspace directory
        2. Any sol_*_do.py that registers scenarios starting with {prefix}.

    The workspace defaults to prefix (convention: prefix == workspace name).

    Args:
        prefix: The scenario prefix (e.g. "iserv", "noument", "dome").
        workspace: Explicit workspace override. If None, tries prefix as workspace.
        scenario: Optional full scenario name for exact-match resolution.

    Returns:
        Path to the dome script.

    Raises:
        DomeCallError: If no script found.
    """
    ws_name = workspace or prefix

    # Resolution order for workspace directory:
    #   1. Explicit workspace name → resolve_workspace()
    #   2. If that fails, THE RUNNING MENTSPACE — the caller's own, never a named sister's
    #   3. Then sibling mentspaces under the solar root
    #
    # This read `[ws_name, "doment"] + _siblings`, and the sibling list was computed from
    # `parents[3]` with the comment "dome_pkg -> sol_domain -> doment -> solar" — geography the package left long
    # ago, so parents[3] is now the dome's own folder and the sibling scan has been returning nothing (measured
    # 2026-09-05, J179 W3 4.3). What survived was a hardcoded reach into ONE sister's tree: any unresolvable prefix
    # landed in doment. Both halves are fixed here — the root comes from solar_dir(), which now identifies itself
    # structurally, and the privileged name is replaced by the running ment.
    ws_dir = None
    _dome_dir = Path(__file__).resolve().parent

    _solar = solar_dir()
    _siblings = sorted([
        d.name
        for d in (_solar.iterdir() if _solar else [])
        if d.is_dir() and ((d / "sol_common").is_dir() or (d / "spirit.md").is_file() or any(d.glob("sol_*_do.py")))
    ]) if _solar else []
    _running = None
    _root_env = os.environ.get("DOME_MENTSPACE_ROOT")
    if _root_env and Path(_root_env).is_dir():
        _running = Path(_root_env).name
    elif _solar:
        _running = next((p.name for p in [Path.cwd().resolve(), *Path.cwd().resolve().parents]
                         if p.parent == _solar), None)
    for candidate_ws in _unique([ws_name] + ([_running] if _running else []) + _siblings):
        try:
            ws_dir = resolve_workspace(candidate_ws)
        except FileNotFoundError:
            continue

        selection = select_executable_entrypoint(
            ws_dir,
            prefix,
            scenario=scenario,
            prefix_aliases=_PREFIX_SCRIPT_ALIASES,
            include_package_internal=True,
        )
        if selection.selected_path:
            return Path(selection.selected_path)
        if selection.reason == "authority_not_selectable":
            details = ", ".join(sorted({diag.code for diag in selection.diagnostics}))
            raise DomeCallError(
                f"Dome entrypoint for prefix '{prefix}' is not selectable ({details or selection.reason})",
                scenario=f"{prefix}.*",
                result=selection.to_dict(),
            )

    # 3. Final fallback: check dome package directory itself
    if _dome_dir != ws_dir:
        candidate = _dome_dir / f"sol_{prefix}_do.py"
        if candidate.is_file():
            return candidate

    raise DomeCallError(
        f"No dome script found for prefix '{prefix}' (tried workspace '{ws_name}')",
        scenario=f"{prefix}.*",
    )


# ============================================================================
# DOME ACCESS CONTROL
# ============================================================================

_DOME_TYPES = frozenset({"private", "common", "shared", "sharable", "visible"})
_DOME_TYPE_DEFAULT = "shared"


def _read_dome_type(script_path: Path) -> tuple:
    """Read dome type and owner from a script's source without importing.

    Reads both __dome_type__ dunder and dome:meta type: field.
    Resolution: dunder > dome:meta > infer from shareable > default.

    Returns (dome_type: str, dome_owner: str).
    """
    try:
        source = script_path.read_text(errors="replace")
    except OSError:
        return (_DOME_TYPE_DEFAULT, "")

    import re as _re

    # Read dunders
    m_type = _re.search(r'^__dome_type__\s*=\s*["\']([^"\']+)["\']', source, _re.MULTILINE)
    m_owner = _re.search(r'^__dome_owner__\s*=\s*["\']([^"\']+)["\']', source, _re.MULTILINE)

    dome_owner = m_owner.group(1) if m_owner else ""

    # Resolve type: dunder first
    if m_type:
        dtype = m_type.group(1).lower()
        if dtype in _DOME_TYPES:
            return (dtype, dome_owner)

    # Fall back to dome:meta block
    meta_match = _re.search(
        r'#\s*dome:meta\s*\n(.*?)#\s*dome:endmeta',
        source,
        _re.DOTALL,
    )
    if meta_match:
        block = meta_match.group(1)
        m_meta_type = _re.search(r'#\s*type:\s*(\S+)', block)
        if m_meta_type:
            dtype = m_meta_type.group(1).lower()
            if dtype in _DOME_TYPES:
                return (dtype, dome_owner)
        # Backward compat: shareable: false → private
        m_shareable = _re.search(r'#\s*shareable:\s*(\S+)', block)
        if m_shareable and m_shareable.group(1).lower() in ("false", "no", "0"):
            return ("private", dome_owner)

    return (_DOME_TYPE_DEFAULT, dome_owner)


def _load_consent(script_path: Path, dome_name: str) -> set:
    """Load approved callers for a 'sharable' dome.

    Looks for .dome_consent.json in the dome's directory:
        {
            "dome_name": ["agent1", "agent2"]
        }

    Returns set of approved agent names.
    """
    consent_file = _execution_cwd_for_source(script_path) / ".dome_consent.json"
    if not consent_file.is_file():
        return set()
    try:
        data = json.loads(consent_file.read_text())
        approved = data.get(dome_name, [])
        if isinstance(approved, list):
            return set(approved)
    except (OSError, json.JSONDecodeError):
        pass
    return set()


def _check_dome_access(
    scenario: str,
    script_path: Path,
    from_agent: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Check if a caller has access to invoke a dome scenario.

    Returns None if access is granted.
    Returns a Results-style error dict if access is denied.
    """
    dome_type, dome_owner = _read_dome_type(script_path)

    # common and shared: always allowed
    if dome_type in ("common", "shared"):
        return None

    # If no caller identity, we can't enforce owner-based types.
    # Allow the call but log a warning (backward compat for untagged callers).
    if not from_agent:
        if dome_type in ("private", "sharable", "visible"):
            logging.getLogger("dome.call").debug(
                "Access check skipped for %s (type=%s): no from_agent provided",
                scenario, dome_type,
            )
        return None

    # private: only the owner
    if dome_type == "private":
        if from_agent == dome_owner:
            return None
        return {
            "success": False,
            "message": (
                f"Access denied: '{scenario}' is private to '{dome_owner}'. "
                f"Caller '{from_agent}' is not the owner."
            ),
            "data": {
                "dome_type": dome_type,
                "dome_owner": dome_owner,
                "from_agent": from_agent,
                "denied": True,
            },
        }

    # sharable: owner + consented callers
    if dome_type == "sharable":
        if from_agent == dome_owner:
            return None
        prefix = scenario.split(".")[0]
        approved = _load_consent(script_path, prefix)
        if from_agent in approved:
            return None
        return {
            "success": False,
            "message": (
                f"Access denied: '{scenario}' requires consent from '{dome_owner}'. "
                f"Caller '{from_agent}' is not approved. "
                f"To request access, send: dome icomm.tell --agent={dome_owner} "
                f"--from_agent={from_agent} "
                f'--instruction="Request consent to use {scenario}"'
            ),
            "data": {
                "dome_type": dome_type,
                "dome_owner": dome_owner,
                "from_agent": from_agent,
                "denied": True,
                "consent_file": str(_execution_cwd_for_source(script_path) / ".dome_consent.json"),
            },
        }

    # visible: delegation only — refuse and teach the shape
    if dome_type == "visible":
        return {
            "success": False,
            "message": (
                f"Access denied: '{scenario}' is visible-only (delegation required). "
                f"Cannot invoke directly. Instead, ask the owner to run it: "
                f"dome icomm.tell --agent={dome_owner} "
                f"--from_agent={from_agent} "
                f'--instruction="Please run {scenario} and return the output"'
            ),
            "data": {
                "dome_type": dome_type,
                "dome_owner": dome_owner,
                "from_agent": from_agent,
                "denied": True,
                "delegation_target": dome_owner,
            },
        }

    return None  # Unknown type: allow (forward compat)


# ============================================================================
# CALL
# ============================================================================

def call(
    scenario: str,
    *,
    workspace: Optional[str] = None,
    timeout: int = 30,
    script: Optional[str] = None,
    inprocess: bool = False,
    from_agent: Optional[str] = None,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Call a dome scenario and return its result.

    This is the programmatic equivalent of:
        python sol_X_do.py -x scenario --format=json [--key=value ...]

    Args:
        scenario: Full scenario name (e.g. "health" with script override, "iserv.run").
        workspace: Explicit workspace override. If None, resolved from prefix.
        timeout: Subprocess timeout in seconds. Default 30. Ignored for inprocess.
        script: Explicit script path override. Bypasses resolution.
        inprocess: If True, import the dome module and call the handler directly
            instead of spawning a subprocess. ~5x faster (~54ms vs ~285ms).
            Returns live Python objects (no JSON serialization). Default False.
        from_agent: Caller agent identity for access control. When provided,
            the call is checked against the target dome's access type (private,
            common, shared, sharable, visible). Without this, access checks
            are skipped for backward compatibility.
        **kwargs: Additional arguments passed as --key=value to the dome CLI.

    Returns:
        Parsed result dict with keys: success (bool), message (str), data (dict).

    Raises:
        DomeCallError: On resolution failure, subprocess error, timeout, or JSON parse error.

    Examples:
        >>> call("pkg.health", script="dome_pkg/sol_dome_do.py")
        {"success": True, "message": "...", "data": {...}}

        >>> call("cron.parse", expr="*/5 * * * *")
        {"success": True, "message": "...", "data": {...}}

        >>> call("identity.whoami", workspace="noument")
        {"success": True, "message": "...", "data": {...}}

        >>> call("pkg.health", script="dome_pkg/sol_dome_do.py", inprocess=True)  # 5x faster
        {"success": True, "message": "...", "data": {...}}

        >>> call("self.project", from_agent="noument")  # Access-controlled
        {"success": False, "message": "Access denied: ...", "data": {...}}
    """
    prefix = scenario.split(".")[0] if "." in scenario else scenario

    # Resolve script
    if script:
        script_path = Path(script).expanduser()
        if not script_path.is_absolute():
            script_path = (Path.cwd() / script_path).resolve()
        else:
            script_path = script_path.resolve()
        if not script_path.is_file():
            raise DomeCallError(
                f"Script not found: {script}",
                scenario=scenario,
            )
    else:
        # Try compound prefixes for dotted agent IDs (archer.anti.identity
        # → try "archer" first, then "archer.anti" if that fails)
        script_path = None
        if workspace:
            script_path = _resolve_script(prefix, workspace, scenario)
        else:
            parts = scenario.split(".")
            for i in range(1, len(parts)):
                compound = ".".join(parts[:i])
                try:
                    script_path = _resolve_script(compound, None, scenario)
                    break
                except DomeCallError:
                    continue
            if script_path is None:
                # Re-raise with the original prefix for a clear error message
                script_path = _resolve_script(prefix, None, scenario)

    # Access control gate
    access_denied = _check_dome_access(scenario, script_path, from_agent)
    if access_denied is not None:
        return access_denied

    invocation_scenario = _resolve_invocation_scenario(
        scenario,
        script_path,
        workspace=workspace,
        script_explicit=script is not None,
    )

    # N083 coupling: this call's edge ENDS HERE (J179 W3 4.5, T3235). `call` spawns the dome file directly rather
    # than through `sol`, so the launcher — now the ledger's one writer — never sees it. Measured before cutting:
    # 22 call sites in the custodian's own source use dome.call, against every `sol` invocation in the fleet, which
    # is 6,348,965 of the ledger's 6,348,967 edges. Named in T3464 (route dome.call through the launcher, or accept
    # the blind spot) rather than absorbed in silence.

    if inprocess:
        return _call_inprocess(invocation_scenario, script_path, **kwargs)
    else:
        return _call_subprocess(invocation_scenario, script_path, timeout, **kwargs)


import contextlib as _contextlib_mod


def _qualified_dome_of(file_path) -> str:
    """'<ment>/<concept>' for a dome FILE — the identity a running dome exports as DOME_CALLER (J179 W3 4.5).

    The ment is the directory directly under the solar root; the concept is the dome folder (sol_<concept>) or the
    flat sol_<concept>_do.py stem. Same grammar the edge ledger keys on, stated in both places rather than shared,
    because the ledger belongs to common/projection and this package imports no dome (D008/J175).
    """
    path = Path(file_path).resolve()
    dome = path.stem
    if dome.startswith("sol_") and dome.endswith("_do"):
        dome = dome[4:-3]
    elif path.name in {"do.py", "_do.py"}:
        dome = next((p.name[len("sol_"):] for p in path.parents
                     if p.name.startswith("sol_") and not p.name.endswith("_es")), dome)
    root = solar_dir()
    ment = None
    if root:
        root = Path(root).resolve()
        ment = next((p.name for p in [path, *path.parents] if p.parent == root), None)
    return f"{ment}/{dome}" if ment and dome else dome


@_contextlib_mod.contextmanager
def _dome_caller_scope(name: str):
    """Export DOME_CALLER for the span, restoring whatever was there. Never raises."""
    previous = os.environ.get("DOME_CALLER")
    if name:
        os.environ["DOME_CALLER"] = str(name)
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop("DOME_CALLER", None)
        else:
            os.environ["DOME_CALLER"] = previous


# The caller's location, in ccomm's sender order (common/ccomm _sender_from_cwd), so the ment a message is SENT as
# and the ment an alert says CALLED are one answer, not two (L170).
_CALLER_AGENT_KEY = "NOUMENT_AGENT"
_CALLER_LOCATION_KEYS = ("SOL_CALLER_CWD", "CODEX_PROJECT_DIR", "CLAUDE_PROJECT_DIR", "PWD")
_CALLER_SESSION_KEYS = ("CLAUDE_CODE_SESSION_ID",)
class _GrammarPattern:
    """A pattern composed from one name of the canon grammar (ONT372), resolved on FIRST USE and never restated.

    Two facts shape it. (1) This router is also loaded as a single file with no `dome` package on the path (the short
    address route), so the reader is the sibling grammar.py loaded BY PATH. (2) The dome package must load when it is
    copied alone, outside any mentspace (dome/tests/test_minimum_runtime.py): there no grammar file exists, nothing
    of a mentspace can be parsed, and the pattern matches nothing. A grammar that EXISTS and cannot be read raises."""

    def __init__(self, prefix: str, key: str, suffix: str) -> None:
        self._parts, self._rx = (prefix, key, suffix), None

    def _compiled(self):
        if self._rx is None:
            spec = importlib.util.spec_from_file_location(
                "_dome_grammar_plain", Path(__file__).resolve().with_name("grammar.py"))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            try:
                mod.grammar_path()
            except RuntimeError:
                self._rx = re.compile(r"(?!)")
                return self._rx
            prefix, key, suffix = self._parts
            self._rx = re.compile(prefix + mod.plain_name(key) + suffix)
        return self._rx

    @property
    def pattern(self) -> str:
        return self._compiled().pattern

    def match(self, text):
        return self._compiled().match(text)

    def fullmatch(self, text):
        return self._compiled().fullmatch(text)


_CALLER_MENT_RE = _GrammarPattern("", "ment_parse", "")


def _ment_at(location, root: Path) -> Optional[str]:
    """The ment directory directly under the solar root that `location` sits in, or None.

    Symlinks INSIDE the path are not followed: a canon folder entangled into a sister's tree resolves to noument's
    copy, and the caller standing in channent/sol_common is channent, not noument. Only each candidate's parent is
    resolved, to meet the solar root however it was spelled.
    """
    try:
        path = Path(os.path.abspath(os.path.expanduser(str(location))))
    except Exception:  # noqa: BLE001
        return None
    for p in [path, *path.parents]:
        try:
            if p.parent != p and p.parent.resolve() == root:
                return p.name if (_CALLER_MENT_RE.fullmatch(p.name) and p.is_dir()) else None
        except OSError:
            return None
    return None


def caller_identity(environ=None) -> Dict[str, Any]:
    """WHO asked for this dome call. Never WHOSE substrate it runs in, and never WHOSE code it is.

    Three identities meet in one call and must not collapse (attribution truth):
      SUBJECT: the mentspace the launcher anchored the child to (DOME_MENTSPACE_ROOT; the dome's MENTSPACE_ROOT);
      CODE: the dome file that runs, exported as DOME_CALLER to the calls it makes;
      CALLER: the actor who asked. The child cannot see her; it has only what the launcher forwarded.
    Measured 2026-09-24 (T5606, the first behaviour seat, s007): a noument seat read channent's and dalent's
    service records through sol, and the wserv migration block told the custodian "channent called services.list".
    It had only the SUBJECT to hand and named her the caller.

    Precedence is ccomm's sender rule, so the sender of a message and the caller it names agree: NOUMENT_AGENT,
    then the caller's location -- SOL_CALLER_CWD (the launcher only setdefaults it, so a nested call keeps the
    ORIGIN's), CODEX_PROJECT_DIR, CLAUDE_PROJECT_DIR, PWD. The child's own cwd is NOT a candidate: the launcher sets
    it to the subject's tree (D163), and reading it would be the conflation itself.

    NOT THE IMMEDIATE DOME. DOME_CALLER cannot say which dome called this one: create_and_run overwrites it with
    the RUNNING dome's own name before any handler runs, so inside a handler it names the dome itself. This returns
    the ORIGIN actor; a dome-to-dome hop in between is not recoverable here and is not guessed.

    Returns {ment, source, session, session_source}. Unresolved is said (ment None, source "unresolved"); it is
    never filled in with the subject. Never raises.
    """
    env = os.environ if environ is None else environ
    out: Dict[str, Any] = {"ment": None, "source": "unresolved", "session": None, "session_source": None}
    try:
        for key in _CALLER_SESSION_KEYS:
            sid = str(env.get(key) or "").strip()
            if sid:
                out["session"], out["session_source"] = sid, key
                break
        agent = str(env.get(_CALLER_AGENT_KEY) or "").strip()
        if _CALLER_MENT_RE.fullmatch(agent):
            out["ment"], out["source"] = agent, _CALLER_AGENT_KEY
            return out
        root = solar_dir()
        if root is None:
            out["source"] = "unresolved:no_solar_root"
            return out
        root = Path(root).resolve()
        for key in _CALLER_LOCATION_KEYS:
            raw = str(env.get(key) or "").strip()
            ment = _ment_at(raw, root) if raw else None
            if ment:
                out["ment"], out["source"] = ment, key
                return out
    except Exception as exc:  # noqa: BLE001 -- an attribution failure must never fail the call it describes
        out["source"] = f"unresolved:{exc.__class__.__name__}"
    return out


def _call_subprocess(
    scenario: str,
    script_path: Path,
    timeout: int,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Execute a dome scenario via subprocess with --format=json."""
    execution_script = _execution_script_for_source(script_path)
    execution_cwd = _execution_cwd_for_source(script_path)

    # Build command
    cmd = [sys.executable, str(execution_script), "-x", scenario, "--format=json"]
    for key, value in kwargs.items():
        if value is True:
            cmd.append(f"--{key}")
        elif value is not False and value is not None:
            cmd.append(f"--{key}={value}")

    # Execute
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=str(execution_cwd),
            env=_subprocess_env_for_script(script_path),
        )
    except subprocess.TimeoutExpired:
        raise DomeCallError(
            f"Timeout after {timeout}s calling {scenario}",
            scenario=scenario,
            exit_code=-1,
        )
    except OSError as e:
        raise DomeCallError(
            f"Failed to execute {script_path.name}: {e}",
            scenario=scenario,
            exit_code=-1,
        )

    # Parse JSON from stdout
    # Some domes emit log lines to stdout before --format=json redirect
    # activates (module-level logging, init-time prints). Extract JSON
    # from the first '{' to the last '}' as a robust fallback.
    stdout = proc.stdout.strip()
    if not stdout:
        # No JSON output — likely a dome that doesn't return data
        if proc.returncode == 0:
            return {"success": True, "message": "", "data": {}}
        raise DomeCallError(
            f"{scenario} failed (exit {proc.returncode}) with no output",
            scenario=scenario,
            exit_code=proc.returncode,
            stderr=proc.stderr,
        )

    result = None
    # Fast path: clean JSON on stdout
    try:
        result = json.loads(stdout)
    except json.JSONDecodeError:
        # Fallback: extract JSON block from contaminated stdout
        start = stdout.find("{")
        end = stdout.rfind("}")
        if start >= 0 and end > start:
            try:
                result = json.loads(stdout[start:end + 1])
            except json.JSONDecodeError:
                pass

    if result is None:
        raise DomeCallError(
            f"No valid JSON in output from {scenario}",
            scenario=scenario,
            exit_code=proc.returncode,
            stderr=proc.stderr,
        )

    # Check for dome-level failure
    if proc.returncode != 0 and not result.get("success", False):
        raise DomeCallError(
            result.get("message", f"{scenario} failed (exit {proc.returncode})"),
            scenario=scenario,
            exit_code=proc.returncode,
            stderr=proc.stderr,
            result=result,
        )

    return result


# ============================================================================
# IN-PROCESS CALL
# ============================================================================

# Module cache: script path → (module, dome_class)
# Avoids re-importing + re-scanning for repeated calls to the same dome.
_inprocess_cache: Dict[str, tuple] = {}


def _import_dome_module(script_path: Path):
    """Import a dome script and find its Dome subclass.

    Returns (module, dome_class). Cached per script path.
    """
    cache_key = str(script_path)
    if cache_key in _inprocess_cache:
        return _inprocess_cache[cache_key]
    execution_script = _execution_script_for_source(script_path)

    # Dynamic import of the dome script.
    # Use the script's natural stem as module name so that:
    #   1. cls.__module__ matches the sys.modules key (dataclass compat)
    #   2. Intra-module imports (from sol_dome_do import Dome) resolve
    natural_name = execution_script.stem
    spec = importlib.util.spec_from_file_location(natural_name, str(execution_script))
    if spec is None or spec.loader is None:
        raise DomeCallError(
            f"Cannot create import spec for {script_path}",
            scenario="*",
        )

    # Ensure the script's directory and owning sol_domain are on sys.path so
    # nested authority files can import sibling domain modules.
    import_paths = [str(execution_script.parent), str(script_path.parent), *_domain_import_paths_for_script(script_path)]
    added_paths: list[str] = []
    for path in reversed(import_paths):
        if path not in sys.path:
            sys.path.insert(0, path)
            added_paths.append(path)

    try:
        module = importlib.util.module_from_spec(spec)
        # Register in sys.modules BEFORE exec so @dataclass and other
        # decorators that inspect cls.__module__ can find the module.
        old_module = sys.modules.get(natural_name)
        sys.modules[natural_name] = module
        try:
            spec.loader.exec_module(module)
        except Exception:
            # On import failure, restore sys.modules and don't cache
            if old_module is not None:
                sys.modules[natural_name] = old_module
            elif natural_name in sys.modules:
                del sys.modules[natural_name]
            raise
        # Leave in sys.modules — needed for the dome's classes to remain
        # functional (dataclass field resolution, isinstance checks, etc).
    finally:
        for path in added_paths:
            if path in sys.path:
                sys.path.remove(path)

    # Find the most-derived Dome subclass.
    # Can't use issubclass(obj, BaseDome) because dynamic imports create
    # separate class objects. Use name-based MRO walking instead.
    # Prefer the class named after the script (sol_icron_do.py -> IcronDome),
    # then fall back to the longest MRO.
    _base_names = {"Dome", "Kernel"}
    candidates = []
    for _, obj in inspect.getmembers(module, inspect.isclass):
        if obj.__module__ != module.__name__:
            continue
        if obj.__name__ in _base_names:
            continue  # Skip base classes themselves
        # Walk MRO: if any ancestor is named "Dome" or "Kernel", candidate.
        mro_names = {c.__name__ for c in type.mro(obj)[1:]}
        if mro_names & _base_names:
            candidates.append((len(type.mro(obj)), obj))

    script_suffix = script_path.stem.removeprefix("sol_").removesuffix("_do")
    expected_class = "".join(part.capitalize() for part in script_suffix.split("_")) + "Dome"
    preferred = [item for item in candidates if item[1].__name__.lower() == expected_class.lower()]
    if preferred:
        candidates = preferred
    # Most-derived first (longest MRO)
    candidates.sort(reverse=True, key=lambda x: x[0])
    dome_class = candidates[0][1] if candidates else None

    if dome_class is None:
        raise DomeCallError(
            f"No Dome subclass found in {script_path.name}",
            scenario="*",
        )

    _inprocess_cache[cache_key] = (module, dome_class)
    return module, dome_class


def _call_inprocess(
    scenario: str,
    script_path: Path,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Call a dome scenario in-process by importing the module and invoking
    the handler directly. No subprocess, no JSON serialization.

    ~5x faster than subprocess path (~54ms vs ~285ms). Returns live Python
    objects. Suitable for hot paths (qmodel resolution, realtime voice, etc).

    The caller's process shares state with the dome — use subprocess path
    when isolation is needed (untrusted domes, side-effect-heavy handlers).
    """
    _, dome_class = _import_dome_module(script_path)

    # Instantiate dome with a quiet logger to avoid log noise in caller's output
    quiet_logger = logging.getLogger(f"dome.inprocess.{scenario}")
    quiet_logger.setLevel(logging.WARNING)
    if not quiet_logger.handlers:
        quiet_logger.addHandler(logging.NullHandler())

    dome_instance = dome_class(logger=quiet_logger)

    # Registration pass: populate _scenes dict
    # We create a minimal Argumenter that accepts but ignores args
    try:
        from .sol_dome_do import Argumenter
    except ImportError:
        from sol_dome_do import Argumenter

    argx = Argumenter(f"{dome_instance.name} (inprocess)", logger=quiet_logger)
    dome_instance._current_argx = argx
    dome_instance.register_scenarios(argx)
    dome_instance._register_builtins()
    dome_instance.register_args(argx)
    dome_instance.register_stages(argx)
    dome_instance._flush_pending_stages(argx)

    # Push declared args into Argumenter
    for name, params in dome_instance._args.items():
        dome_instance._register_arg_with_argx(name, params, argx)

    dome_instance._current_argx = None

    # Lookup handler
    scene = dome_instance._scenes.get(scenario)
    if scene is None:
        raise DomeCallError(
            f"Unknown scenario '{scenario}' in {script_path.name}",
            scenario=scenario,
        )

    # Build synthetic config from kwargs (same shape as create_and_run builds)
    config = type("Config", (), kwargs)()
    app = type("App", (), {
        "config": config,
        "initialize": lambda self: None,
    })()
    app.initialize = lambda: asyncio.sleep(0)

    # T10427 (channent c6fd; POL041, T5625): this path calls the handler directly, so it runs the CLI's own consent gate.
    # yapply=False was only a kwarg, and ledger.record wrote a false row. Nothing has run when this refuses.
    _refused = dome_instance._mutation_gate(scene, app)
    if _refused is not None:
        raise DomeCallError(str(_refused.get("message") or f"{scenario} refused"), scenario=scenario, exit_code=1)

    # Ensure script's workspace is on sys.path for deferred imports.
    # _import_dome_module adds script_dir during module import then removes it.
    # Handlers with runtime imports (e.g. from qmodels.providers import embedding
    # inside an async body) need it back at execution time.
    script_dir = str(script_path.parent)
    path_needs_script_dir = script_dir not in sys.path
    if path_needs_script_dir:
        sys.path.insert(0, script_dir)

    # Execute handler with stdout redirected to suppress print noise.
    # Handlers may print() directly (list, health progress).
    # In-process callers want the return dict, not stdout side effects.
    import io as _io
    # ATTRIBUTE NESTED IN-PROCESS CALLS TO THIS DOME, not the outer caller's CWD: export DOME_CALLER for the span of
    # the handler and restore it after. This used the coupling module's dome_scope; the ledger left the runtime in
    # J179 W3 4.5 (T3235) but the export must not — a child `sol` reads DOME_CALLER to attribute its edge, and the
    # env is also what carries attribution across the async ThreadPoolExecutor below (contextvars do not cross
    # threads; the env does). The qualifier is the same grammar the ledger uses: <ment>/<concept> from the file.
    import contextlib as _contextlib
    try:
        _src_scope = _dome_caller_scope(_qualified_dome_of(script_path))
    except Exception:
        _src_scope = _contextlib.nullcontext()

    _saved_stdout = sys.stdout
    sys.stdout = _io.StringIO()
    try:
        with _src_scope:
            handler = scene.handler
            if inspect.iscoroutinefunction(handler):
                try:
                    loop = asyncio.get_running_loop()
                except RuntimeError:
                    loop = None
                if loop and loop.is_running():
                    import concurrent.futures
                    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                        result = pool.submit(asyncio.run, handler(app)).result()
                else:
                    result = asyncio.run(handler(app))
            else:
                result = handler(app)
    except Exception as exc:
        raise DomeCallError(
            f"Handler error in {scenario}: {exc}",
            scenario=scenario,
            exit_code=1,
        )
    finally:
        sys.stdout = _saved_stdout
        if path_needs_script_dir and script_dir in sys.path:
            sys.path.remove(script_dir)

    # Normalize result
    if isinstance(result, dict):
        success = result.get("success", True)
        if not success:
            raise DomeCallError(
                result.get("message", f"{scenario} failed"),
                scenario=scenario,
                exit_code=1,
                result=result,
            )
        return result

    # Non-dict result (handler returned int or None)
    return {"success": True, "message": "", "data": {}}


# ============================================================================
# CLI SELF-TEST
# ============================================================================

if __name__ == "__main__":
    """Quick self-test: call dome health via both subprocess and in-process."""
    import sys as _sys
    import time as _time

    passed = 0
    failed = 0

    def _test(label, fn):
        global passed, failed
        try:
            fn()
            passed += 1
        except Exception as e:
            print(f"  FAIL {label}: {e}")
            failed += 1

    # --- Subprocess tests ---
    print("Subprocess tests:")

    def t1():
        r = call("pkg.health", script="dome_pkg/sol_dome_do.py")
        assert r["success"], f"Expected success, got {r}"
        print(f"  pkg.health: success, msg={r['message']}")
    _test("pkg.health subprocess", t1)

    def t2():
        r = call("cron.parse", expr="*/5 * * * *")
        assert r["success"], f"Expected success, got {r}"
        print(f"  cron.parse subprocess: success")
    _test("cron.parse subprocess", t2)

    def t3():
        try:
            call("nonexistent.scenario")
            assert False, "Should have raised"
        except DomeCallError:
            print("  nonexistent.scenario: DomeCallError (expected)")
    _test("nonexistent raises", t3)

    def t4():
        # the RUNNING ment's own domepack dome, addressed at its facet home (J179 W3 4.3: a self-test that names
        # one sister tests that sister's tree, not this runtime)
        r = call("pkg.health", script="sol_atmos/sol_dome/terra_logic/do.py", workspace=_running_ment_name())
        assert r["success"]
        print(f"  explicit workspace: success")
    _test("explicit workspace", t4)

    # --- In-process tests ---
    print("\nIn-process tests:")

    def t5():
        t0 = _time.time()
        r = call("cron.parse", expr="0 9 * * 1-5", inprocess=True)
        elapsed = (_time.time() - t0) * 1000
        assert r["success"], f"Expected success, got {r}"
        assert "fields" in r.get("data", {}), "Expected fields in data"
        print(f"  cron.parse inprocess: {elapsed:.0f}ms, success")
    _test("cron.parse inprocess", t5)

    def t6():
        t0 = _time.time()
        r = call("identity.whoami", workspace=_running_ment_name(), inprocess=True)
        elapsed = (_time.time() - t0) * 1000
        assert r["success"]
        print(f"  identity.whoami inprocess: {elapsed:.0f}ms, success")
    _test("identity.whoami inprocess", t6)

    def t7():
        t0 = _time.time()
        r = call("pkg.health", script="dome_pkg/sol_dome_do.py", inprocess=True)
        elapsed = (_time.time() - t0) * 1000
        assert r["success"]
        print(f"  pkg.health inprocess: {elapsed:.0f}ms, msg={r['message']}")
    _test("pkg.health inprocess", t7)

    def t8():
        """In-process: unknown scenario raises DomeCallError."""
        try:
            call("cron.nonexistent", inprocess=True)
            assert False, "Should have raised"
        except DomeCallError:
            print("  cron.nonexistent: DomeCallError (expected)")
    _test("inprocess unknown scenario", t8)

    def t9():
        """In-process: dome with class in if-main raises DomeCallError."""
        try:
            call("colorian.config", inprocess=True)
            assert False, "Should have raised"
        except DomeCallError:
            print("  colorian (if-main): DomeCallError (expected)")
    _test("inprocess if-main dome", t9)

    def t10():
        """Cached in-process call is sub-millisecond."""
        # Warm up
        call("cron.parse", expr="*/5 * * * *", inprocess=True)
        t0 = _time.time()
        r = call("cron.parse", expr="*/5 * * * *", inprocess=True)
        elapsed = (_time.time() - t0) * 1000
        assert r["success"]
        print(f"  cached cron.parse: {elapsed:.1f}ms")
    _test("cached inprocess", t10)

    # --- Summary ---
    print(f"\n{passed} passed, {failed} failed.")
    _sys.exit(0 if failed == 0 else 1)


# (__all__ folded into the module's union below)


# ======== shape_contracts ========
# Mechanics-only readers for canon-authored dome shape bindings. The dome package must not infer which nested folder is authoritative. During the bounded v3/v4 compatibility window it reads the target workspace's canon mat


import hashlib
from pathlib import Path
from typing import Any, Dict

try:  # pragma: no cover - availability depends on the embedding runtime
    import yaml  # type: ignore
except Exception:  # pragma: no cover
    yaml = None  # type: ignore


FACET_FOLDER_V4 = "facet_folder_v4"


#: Where the canon matrix may live, by CANON VERSION, later version first.
#:
#: PRESOLAR is canon 1 and SOLAR is canon 2 -- two versions of the same
#: authority, not a before and an after. A dome sitting at presolar is not
#: "unmigrated" or "legacy"; it is at canon 1, which was fully canon and whose
#: matrix is fully authoritative for it.
#:
#: The versions are why J162 has an F1 and an F2: F1 produces the canon 1 tree
#: and F2 produces the canon 2 tree, so the migrator is a two-version pipeline
#: rather than a single move. (Operator ruling 2026-08-27: presolar replaces the
#: earlier spellings foresol/firesol, which are hard to say and easy to
#: mistype -- I mistyped the project's own slug twice the day this was agreed.)
#:
#: The canon dome is itself a subject of the migration whose authority it
#: carries, so its matrix moves between versions, and this resolver must keep
#: finding it across that move.
_MATRIX_CANDIDATES = (
    # canon 2 (solar): facet folders -- the matrix travels inside the logic facet.
    ("sol_common", "sol_canon", "terra_logic", "lib", "matrix", "canon_matrix.yaml"),
    # canon 1 (presolar): flat -- equally authoritative for a mentspace at canon 1.
    ("sol_common", "sol_canon", "matrix", "canon_matrix.yaml"),
)



# --- launcher floor: parse the canon matrix ONCE per process (measured: 102
# --- identical parses, 11.7s of a 14.6s no-op call) -------------------------
_MATRIX_PARSE_CACHE: "Dict[str, Any]" = {}


def _load_yaml_cached(raw: bytes, digest: str):
    """Parse ``raw`` once per process, keyed by its own content digest.

    Correct by construction: the key IS the content, so a changed file cannot
    hit a stale entry. Uses libyaml when present -- identical grammar, C speed.
    """
    hit = _MATRIX_PARSE_CACHE.get(digest)
    if hit is not None:
        return hit
    try:
        loader = yaml.CSafeLoader  # libyaml: same SafeLoader grammar, in C
    except AttributeError:
        loader = yaml.SafeLoader   # absent libyaml costs speed, never meaning
    parsed = yaml.load(raw.decode("utf-8"), Loader=loader) or {}
    _MATRIX_PARSE_CACHE[digest] = parsed
    return parsed

def _matrix_path(workspace_root: Path) -> Path:
    """Locate the canon matrix, whichever shape the canon dome is currently in.

    THE AUTHORITY LIVED INSIDE THE THING IT AUTHORISES. This function hardcoded
    the canon 1 (presolar) path. When the canon dome moved to canon 2 (solar)
    its matrix moved to terra_logic/lib/matrix/, so the binder reported
    canon_matrix_missing -> authority_unavailable -> facet_binding_not_authorized,
    and EVERY facet-folder dome became unaddressable. Measured 2026-08-27:
    5 of 5 terra domes failed to resolve (noument common/canon, common/policies,
    common/resol, work/sign; sysent domain/signature) while 2 of 2 flat controls
    resolved. Two mentspaces, including the canon dome that is the authority for
    the migration, and a shared-canon test broken by the fallout.

    The circularity is the point: canon carries the authority that admits the
    new shape, and canon adopting the new shape is what hid that authority. A
    single hardcoded path cannot survive its own subject moving, so this asks
    the filesystem which shape is present instead of asserting one.

    Returns the first candidate that exists. When neither does, it returns the
    LATER-version path so the resulting canon_matrix_missing names where the
    matrix is expected to be today, not where it used to be.

    NOTE ON THE CLASS, not just the instance (L167): the broken expression was
    `workspace_root / "sol_common" / "sol_canon" / "matrix" / ...` -- pure `/`
    composition with no .parent climb, which is precisely the form the J162
    reference inventory cannot see. It is the fifth such root found in one day,
    after canon's _PKG_HOME, _CANONIZE_HOME and _AUDITS_HOME. Enumerating them
    one at a time is not the fix; T2504 carries it.
    """
    root = Path(workspace_root)
    for parts in _MATRIX_CANDIDATES:
        candidate = root.joinpath(*parts)
        if candidate.is_file():
            return candidate
    return root.joinpath(*_MATRIX_CANDIDATES[0])


def resolve_facet_folder_binding(
    workspace_root: Path | str,
    *,
    dimension: str,
    dome_folder: str,
) -> Dict[str, Any]:
    """Read one exact v4 binding from the target workspace canon matrix.

    Status is ``bound`` only when the matrix is readable and the exact
    ``<dimension>/<sol_folder>`` row declares ``facet_folder_v4``.  Missing,
    malformed, or differently shaped rows remain distinguishable so callers
    can emit precise diagnostics while refusing authority.
    """
    root = Path(workspace_root).resolve()
    matrix_path = _matrix_path(root)
    address = f"{dimension}/{dome_folder}"
    provenance: Dict[str, Any] = {
        "provider": "dome.shape_contracts.resolve_facet_folder_binding",
        "workspace_root": str(root),
        "matrix_path": str(matrix_path),
        "address": address,
    }
    if yaml is None:
        return {
            "status": "authority_unavailable",
            "binding": None,
            "reason": "yaml_parser_unavailable",
            "provenance": provenance,
        }
    if not matrix_path.is_file():
        return {
            "status": "authority_unavailable",
            "binding": None,
            "reason": "canon_matrix_missing",
            "provenance": provenance,
        }
    try:
        raw = matrix_path.read_bytes()
        _digest = hashlib.sha256(raw).hexdigest()
        payload = _load_yaml_cached(raw, _digest)
    except Exception as exc:
        return {
            "status": "authority_invalid",
            "binding": None,
            "reason": f"canon_matrix_unparseable:{exc}",
            "provenance": provenance,
        }
    provenance["matrix_sha256"] = _digest
    if not isinstance(payload, dict):
        return {
            "status": "authority_invalid",
            "binding": None,
            "reason": "canon_matrix_not_object",
            "provenance": provenance,
        }
    domes = ((payload.get("canon_control_terms") or {}).get("domes") or {})
    bindings = domes.get("bindings") or {}
    if not isinstance(bindings, dict):
        return {
            "status": "authority_invalid",
            "binding": None,
            "reason": "dome_bindings_not_object",
            "provenance": provenance,
        }
    binding = bindings.get(address)
    if binding is None:
        # OPERATOR RULING 2026-08-31: the matrix is agnostic to individual
        # domes; shape is a property OF THE DOME. We already know where this
        # dome is -- workspace_root, dimension and folder were all supplied --
        # so OBSERVE it rather than requiring a row to vouch for it.
        #
        # Measured before this was written: across the fleet the authored row
        # and the observed shape agree 2884 times and disagree 4, and in all
        # four the row is the false one (archer.pro/sol_ag, channent/sol_work,
        # clawent/sol_docs, sysent/sol_webrtc each declare facet_folder_v4
        # while carrying no terra_logic at all).
        observed = root / f"sol_{dimension}" / dome_folder / "terra_logic" / "do.py"
        if not observed.is_file() and dome_folder == f"sol_{dimension}":
            # T3111: a DIMENSION UMBRELLA dome is not nested. Its entrypoint is
            # sol_<dimension>/terra_logic/do.py -- the dimension directory IS
            # the dome -- so the two-level observation above computes
            # sol_common/sol_common/terra_logic/do.py, finds nothing, and every
            # umbrella dome is refused facet_binding_not_authorized. Measured:
            # all SIX (common, mind, work, domain, atmos, bodig) are
            # unaddressable, which is why sol noument/common/common/... fails
            # while sol noument/common/canon/... resolves.
            #
            # Same root as T3108, where tosolar.conform requires <dim>/<concept>
            # to be a DIRECTORY and so cannot reach these six either. One shape
            # assumption, two tools, six domes nobody could address or audit --
            # which is why work rots there unobserved.
            observed = root / f"sol_{dimension}" / "terra_logic" / "do.py"
        if observed.is_file():
            return {
                "status": "bound",
                "binding": {"shape_version": FACET_FOLDER_V4, "status": "observed"},
                "reason": "observed_facet_shape",
                "provenance": dict(provenance, observed_entrypoint=str(observed)),
            }
        return {
            "status": "unbound",
            "binding": None,
            "reason": "exact_binding_absent",
            "provenance": provenance,
        }
    if not isinstance(binding, dict):
        return {
            "status": "authority_invalid",
            "binding": None,
            "reason": "exact_binding_not_object",
            "provenance": provenance,
        }
    if binding.get("shape_version") != FACET_FOLDER_V4:
        return {
            "status": "shape_mismatch",
            "binding": dict(binding),
            "reason": "exact_binding_does_not_declare_facet_folder_v4",
            "provenance": provenance,
        }
    return {
        "status": "bound",
        "binding": dict(binding),
        "reason": "exact_canon_binding",
        "provenance": provenance,
    }


# ======== entrypoints ========
# Dome entrypoint inventory and executable-selection adapter. The resolver keeps shape authority explicit. During the bounded compatibility window it accepts the established ``source_folder_v3`` profile and the ``facet_fol


import ast
import hashlib
import json
from functools import lru_cache
import os
import re
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path, PurePosixPath
from typing import Any, Dict, Iterable, List, Optional, Tuple


try:  # pragma: no cover - import availability depends on caller environment
    import yaml  # type: ignore
except Exception:  # pragma: no cover - fallback keeps module importable
    yaml = None  # type: ignore


DOME_ENTRYPOINT_SCHEMA_VERSION = "dome.entrypoint.v1"
DOME_EXECUTABLE_SELECTION_SCHEMA_VERSION = "dome.executable_selection.v1"

SHAPE_FLAT_V1 = "flat_v1"
SHAPE_NESTED_CANDIDATE_V2 = "nested_candidate_v2"
SHAPE_SINGLE_FOLDER_V2 = "single_folder_v2"
SHAPE_SOURCE_FOLDER_V3 = "source_folder_v3"
SHAPE_FACET_FOLDER_V4 = "facet_folder_v4"
SHAPE_SHIM = "shim"
SHAPE_UNKNOWN = "unknown"

STATUS_CANONICAL = "canonical"
STATUS_CANDIDATE = "candidate"
STATUS_ALIAS = "alias"
STATUS_LEGACY = "legacy"
STATUS_DUPLICATE_CONFLICT = "duplicate_conflict"
STATUS_INVALID = "invalid"

ROLE_PRIMARY = "primary"
ROLE_SUPPORT_ONLY = "support_only"
ROLE_SHIM_TO = "shim_to"

_DO_RE = _GrammarPattern(r"^sol_(?P<id>", "dome_parse", r")_do\.py$")
_ES_RE = _GrammarPattern(r"^sol_(?P<id>", "dome_parse", r")_es$")
_ADD_SCENARIO_RE = re.compile(r"add_scenario\s*\(\s*f?['\"]([^'\"]+)['\"]")
_DOME_OWNS_RE = re.compile(r"DOME_OWNS\s*=\s*(\[[\s\S]{0,600}?\])", re.MULTILINE)
_DOME_NAMESPACES_RE = re.compile(r"DOME_NAMESPACES\s*=\s*(\[[\s\S]{0,600}?\])", re.MULTILINE)
# J076 accept-both: DOME_SURFACE_NAMESPACES declares the surface aliases a dome answers to BY NAME
# (the now-'mind' umbrella declares ['mind','self'] so legacy 'self' addressing keeps resolving through
# the rename window). Tolerates the `: ClassVar[List[str]] =` annotated form as well as the plain form.
_DOME_SURFACE_NS_RE = re.compile(r"DOME_SURFACE_NAMESPACES\b[^=\n]*=\s*(\[[\s\S]{0,300}?\])", re.MULTILINE)
_J050_SHIM_FLAG_RE = re.compile(r"J050_DOME_ENTRYPOINT_SHIM\s*=\s*True\b")
_J050_SHIM_TARGET_RE = re.compile(r"J050_SHIM_TARGET\s*=\s*['\"]([^'\"]+)['\"]")
_J050_SHAPE_VERSION_RE = re.compile(r"J050_SHAPE_VERSION\s*=\s*['\"]([^'\"]+)['\"]")
_J050_SUPPORT_ONLY_ENTRYPOINT_RE = re.compile(r"J050_SUPPORT_ONLY_ENTRYPOINT\s*=\s*True\b")
_SKIP_PARTS = {".git", "__pycache__", ".mypy_cache", ".pytest_cache"}
_PRUNE_WALK_DIRS = {
    "_tmp",
    "node_modules",
    "__pycache__",
    ".git",
    ".mypy_cache",
    ".pytest_cache",
    "payload.expanded",
    "expanded_payloads",
    # Build products and environments never hold a dome entrypoint; without these prunes the
    # recursive discovery walked 420k entries under lib/ios/build/, 109k under DerivedData
    # and three venvs per call (measured 2026-09-03, T3180: a LaunchAgent's `sol` call spent
    # 9+ minutes in os.walk before the dome ran; S016's "health takes 15-150 s" was this walk).
    "build",
    "Build",
    "DerivedData",
    "Pods",
    "_env",
    "_state",
    "venv",
    ".venv",
    # T13428 (adament's T13424/N10517, checked on noument's tree 2026-11-28): a facet's data tree holds records, never
    # a dome entrypoint (its logic is under terra_logic). Pruned here, the same 1,969 real entrypoints are found; the
    # one candidate lost is an archived artifact under sol_notes/terra_data/records/_archive that read as a dome
    # named ontology. On adament's tree the walk fell from 6.6 s to 0.26 s (80,792 data directories); on noument's,
    # where T13324 already made it one walk, the whole discovery fell from 16.4 s to 12.2 s.
    "terra_data",
}
_PRUNE_WALK_SUFFIXES = (".xcresult", ".app", ".xctest", ".framework")


DOME_ENTRYPOINT_JSON_SCHEMA: Dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "DomeEntrypoint",
    "type": "object",
    "required": [
        "schema_version",
        "dome_id",
        "primary_namespace",
        "namespaces",
        "shape_version",
        "source_path",
        "source_relpath",
        "es_path",
        "es_relpath",
        "layer",
        "owner_surface",
        "status",
        "authority_role",
        "execution_address",
        "direct_python_ok",
        "scenario_count",
        "scenario_names_sample",
        "scenario_names_hash",
        "has_meta",
        "meta_path",
        "meta_pattern_policy",
        "meta_allows_nested_do",
        "discovery_method",
        "evidence",
        "diagnostics",
    ],
    "properties": {
        "schema_version": {"const": DOME_ENTRYPOINT_SCHEMA_VERSION},
        "dome_id": {"type": "string"},
        "primary_namespace": {"type": "string"},
        "namespaces": {"type": "array", "items": {"type": "string"}},
        "shape_version": {
            "enum": [SHAPE_FLAT_V1, SHAPE_NESTED_CANDIDATE_V2, SHAPE_SINGLE_FOLDER_V2, SHAPE_SOURCE_FOLDER_V3, SHAPE_FACET_FOLDER_V4, SHAPE_SHIM, "legacy_alias", SHAPE_UNKNOWN]
        },
        "source_path": {"type": ["string", "null"]},
        "source_relpath": {"type": ["string", "null"]},
        "es_path": {"type": ["string", "null"]},
        "es_relpath": {"type": ["string", "null"]},
        "layer": {"enum": ["self", "mind", "work", "domain", "common", "package", "unknown"]},
        "owner_surface": {"type": "string"},
        "status": {
            "enum": [STATUS_CANONICAL, STATUS_CANDIDATE, STATUS_LEGACY, STATUS_ALIAS, STATUS_DUPLICATE_CONFLICT, STATUS_INVALID]
        },
        "authority_role": {"enum": [ROLE_PRIMARY, ROLE_SHIM_TO, "delegated_to", ROLE_SUPPORT_ONLY]},
        "execution_address": {"type": ["string", "null"]},
        "direct_python_ok": {"type": "boolean"},
        "scenario_count": {"type": "integer"},
        "scenario_names_sample": {"type": "array", "items": {"type": "string"}},
        "scenario_names_hash": {"type": "string"},
        "has_meta": {"type": "boolean"},
        "meta_path": {"type": ["string", "null"]},
        "meta_pattern_policy": {"type": ["string", "null"]},
        "meta_allows_nested_do": {"type": "boolean"},
        "discovery_method": {"type": "string"},
        "evidence": {"type": "array", "items": {"type": "object"}},
        "diagnostics": {"type": "array", "items": {"type": "object"}},
    },
    "additionalProperties": False,
}


@dataclass(frozen=True)
class DomeEntrypointDiagnostic:
    severity: str
    code: str
    detail: str


@dataclass(frozen=True)
class DomeEntrypointEvidence:
    kind: str
    path: str
    detail: str = ""


@dataclass(frozen=True)
class DomeEntrypoint:
    schema_version: str
    dome_id: str
    primary_namespace: str
    namespaces: List[str]
    shape_version: str
    source_path: Optional[str]
    source_relpath: Optional[str]
    es_path: Optional[str]
    es_relpath: Optional[str]
    layer: str
    owner_surface: str
    status: str
    authority_role: str
    execution_address: Optional[str]
    direct_python_ok: bool
    scenario_count: int
    scenario_names_sample: List[str]
    scenario_names_hash: str
    has_meta: bool
    meta_path: Optional[str]
    meta_pattern_policy: Optional[str]
    meta_allows_nested_do: bool
    discovery_method: str
    evidence: List[DomeEntrypointEvidence] = field(default_factory=list)
    diagnostics: List[DomeEntrypointDiagnostic] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class DomeExecutableSelection:
    schema_version: str
    requested_dome_id: str
    requested_scenario: Optional[str]
    workspace_root: str
    dimension: Optional[str]
    selected_path: Optional[str]
    selected_relpath: Optional[str]
    selected_dome_id: Optional[str]
    selected_layer: Optional[str]
    selected_shape_version: Optional[str]
    selected_status: Optional[str]
    selected_authority_role: Optional[str]
    source_authority_path: Optional[str]
    source_authority_relpath: Optional[str]
    compatibility_entrypoint_path: Optional[str]
    compatibility_entrypoint_relpath: Optional[str]
    execution_cwd_path: Optional[str]
    execution_cwd_relpath: Optional[str]
    status: str
    reason: str
    diagnostics: List[DomeEntrypointDiagnostic] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _rel(path: Optional[Path], root: Path) -> Optional[str]:
    if path is None:
        return None
    # Prefer the LOGICAL (lexical, non-symlink-resolved) relpath so a symlinked-canon dome keeps the
    # ment's LOCAL path (sister/sol_mind/do.py -> 'sol_mind/do.py') instead of the canon TARGET's path
    # (noument/sol_mind/do.py — outside the ment root, which dropped the symlinked umbrella from scope-
    # matching: J076 sister-umbrella discovery gap). path.resolve() is the FALLBACK for paths that are
    # not lexically under root. Identical to the old result for non-symlinked paths.
    try:
        return str(Path(os.path.abspath(os.fspath(path))).relative_to(Path(os.path.abspath(os.fspath(root)))))
    except ValueError:
        pass
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except (OSError, ValueError):
        return str(path)


def _logical_abs(path: Path) -> str:
    """Absolute path without resolving symlinks.

    Symlinked canon controllers must keep the addressed ment's local path as
    the executable path. Resolving here changes the runtime identity for shared
    self/mind controllers because those controllers derive local substrate from
    their logical __file__ path.
    """
    return str(Path(os.path.abspath(os.fspath(path))))


def _is_hidden_or_cache(path: Path) -> bool:
    return any(part in _SKIP_PARTS or (part.startswith(".") and part != ".") for part in path.parts)


def _is_archived(path: Path) -> bool:
    return any(
        part.startswith("_archive")
        or part == "archive"
        or part == "archives"
        or part == "original-do-archives"
        for part in path.parts
    )


def _is_package_payload_expansion(path: Path) -> bool:
    parts = path.parts
    return "expanded_payloads" in parts or "payload.expanded" in parts


# Point-in-time evidence captures inside work-container trees (plans/audits/
# projects). A {snapshots, evidence, patches} segment under an id-first work
# container (e.g. P035-..., U030-p023, J029-...) holds copied bytes of OTHER
# domes captured as audit/migration evidence, NOT a dome authority. Without
# this guard such copies are minted as PRIMARY authorities — breaking real
# domes via duplicate_authority and creating phantom domes. Same support class
# as package payload expansions, so discovery skips them.
_EVIDENCE_CAPTURE_SEGMENTS = {"snapshots", "evidence", "patches"}
# id-first work-container grammar: 1-5 leading letters then >=2 digits
# (P035-..., U030-p023, J029-..., AU016-...). Does not match sol_* dirs,
# date stamps, or descriptive slugs like removed-domain-*.
_WORK_CONTAINER_ID_RE = re.compile(r"^[A-Za-z]{1,5}\d{2,}(?:[-_].*)?$")


def _is_container_evidence_capture(path: Path) -> bool:
    parts = path.parts
    if not any(part in _EVIDENCE_CAPTURE_SEGMENTS for part in parts):
        return False
    return any(_WORK_CONTAINER_ID_RE.match(part) for part in parts)


def _is_package_internal(path: Path, root: Path) -> bool:
    rel = _rel(path, root) or ""
    return rel.startswith("sol_domain/dome_pkg/")


def _layer_for(path: Path, root: Path) -> str:
    rel = _rel(path, root) or ""
    parts = rel.split("/")
    if _is_package_internal(path, root):
        return "package"
    first = parts[0] if parts else ""
    # J076 dual-path: the legacy sol_self dir resolves to the canonical "mind"
    # dimension during the self->mind rename window (sol_mind / sol_mind_do.py are
    # carried by the J068 generic branch below -> first[len("sol_"):] == "mind").
    # Removed post-cut once all 44 verify -> final: sol_mind -> mind only.
    if first in {"sol_mind", "sol_mind_do.py"}:
        return "mind"
    if first in {"sol_work", "sol_work_do.py"}:
        return "work"
    if first in {"sol_domain", "sol_domain_do.py"}:
        return "domain"
    if first in {"sol_common", "sol_common_do.py"}:
        return "common"
    # J068: derive any OTHER top-level dimension from the first segment
    # (dome-is-source-of-truth, mirrors roots.dimensions): co-located sol_<X>/_do.py
    # -> first="sol_<X>"; flat sol_<X>_do.py -> first="sol_<X>_do.py". Non-_es only
    # (concept domes live under a dimension, so their first segment is the dimension).
    if first.startswith("sol_") and not first.endswith("_es"):
        return first[len("sol_"):-len("_do.py")] if first.endswith("_do.py") else first[len("sol_"):]
    # J077: a symlinked dimension (e.g. sol_common -> shared canon source) makes `path`
    # resolve outside `root`, so the ment-root-relative `first` segment is lost and the dome
    # would mis-layer to "unknown" and be dropped from its dimension. Recover the dimension
    # from the innermost known sol_<dim> segment in the path itself -- robust whether the path
    # is logical (<ment>/sol_common/...) or symlink-resolved (<canon-source>/sol_common/...).
    # THE DIMENSION SET IS CANON'S (J179 W3 4.3). This was a literal table that still carried the retired `basis`
    # and never carried `bodig`, so a bodig dome reached by a symlink-resolved path mis-layered to "unknown" and was
    # dropped from its dimension. Canon is asked about the tree being discovered; a locus without canon declares one
    # through DOME_CANON_ROOT, and if neither exists the caller hears CanonUnavailable rather than a guess.
    for seg in reversed(path.parts):
        if seg.startswith("sol_") and seg[len("sol_"):] in addressable_dimensions(root):
            return seg[len("sol_"):]
    return "unknown"


class CanonUnavailable(RuntimeError):
    """The dimension set was asked for and canon could not be read. Declared input: DOME_CANON_ROOT.

    J179 W3 4.3 (T3235): the runtime carried its own dimension tables — five of them, and they had already drifted
    (each still listed the retired `basis`, none listed `bodig`, so a bodig dome mis-layered to "unknown" and dropped
    out of its dimension). A table in the runtime is a SECOND AUTHORITY beside canon_matrix.yaml, and the
    sol_basis->sol_atmos rename showed the bill: the removal that proves the references are gone also removes the
    marker (46 of 47 mentspaces dark, 2026-08-30). So the runtime asks canon, and when canon cannot be reached it
    says so instead of guessing — a guess is how a retired name keeps a valid address.
    """


_CANON_MATREL = ("sol_common", "sol_canon", "terra_logic", "lib", "matrix", "canon_matrix.yaml")
_CANON_MATREL_PRESOL = ("sol_common", "sol_canon", "matrix", "canon_matrix.yaml")


def canon_matrix_file(root: Optional[Path] = None) -> Optional[Path]:
    """The canon matrix to read: the DECLARED input first (DOME_CANON_ROOT), then the tree being addressed.

    DOME_CANON_ROOT may name the matrix file, the directory holding it, the canon dome, or a mentspace — each is
    tried, so a locus that carries canon anywhere can declare it in one variable (W3 4.4).
    """
    declared = os.environ.get("DOME_CANON_ROOT")
    if declared:
        base = Path(declared).expanduser()
        for candidate in (base, base / "canon_matrix.yaml", base / "matrix" / "canon_matrix.yaml",
                          base.joinpath(*_CANON_MATREL[2:]), base.joinpath(*_CANON_MATREL)):
            if candidate.is_file():
                return candidate
        return None
    starts = [Path(root)] if root is not None else []
    starts.append(Path(__file__).resolve())
    for start in starts:
        for ancestor in _unshared_ancestors(start, include_start=start.exists()):
            for rel in (_CANON_MATREL, _CANON_MATREL_PRESOL):
                candidate = _canon_candidate(ancestor, rel)
                if candidate is not None:
                    return candidate
    return None


def dimensions(root: Optional[Path] = None) -> "frozenset[str]":
    """The LIVE dimension set, from canon. Raises CanonUnavailable when canon cannot be read.

    live = canon_matrix.dimensions - canon_matrix.retired_dimensions. `root` is a tree to look in; without one the
    package's own location is used. Parsing goes through the content-keyed cache, so a hot path pays one parse.
    """
    matrix = canon_matrix_file(root)
    if matrix is None:
        raise CanonUnavailable(
            "the dimension set comes from canon (sol_common/sol_canon/.../canon_matrix.yaml) and no canon was found"
            + (f" under {root}" if root is not None else "")
            + "; declare one with DOME_CANON_ROOT")
    try:
        raw = matrix.read_bytes()
        doc = _load_yaml_cached(raw, hashlib.sha256(raw).hexdigest())
    except Exception as exc:                       # unreadable, unparseable: the same answer, with the reason
        raise CanonUnavailable(f"canon matrix at {matrix} could not be read: {exc}") from exc
    if not isinstance(doc, dict):
        raise CanonUnavailable(f"canon matrix at {matrix} is not a mapping")
    live = {str(n) for n in (doc.get("dimensions") or []) if isinstance(n, str) and n and n != "root"}
    retired = {str(n) for n in (doc.get("retired_dimensions") or []) if isinstance(n, str) and n}
    if not live:
        raise CanonUnavailable(f"canon matrix at {matrix} declares no dimensions")
    return frozenset(live - retired)


def addressable_dimensions(root: Optional[Path] = None) -> "frozenset[str]":
    """The live set PLUS the accept-both aliases the fleet still addresses by (J076: `self` for the mind umbrella).

    Kept separate from `dimensions()` so the ALIAS window is visible and removable: canon declares what exists, this
    names what an address may still spell during a rename window.
    """
    live = dimensions(root)
    return live | ({"self"} if "mind" in live else set())


def _running_ment_name() -> Optional[str]:
    """The mentspace this process is running in, by name — for self-tests and last-resort resolution."""
    root = os.environ.get("DOME_MENTSPACE_ROOT")
    if root and Path(root).is_dir():
        return Path(root).name
    solar = solar_dir()
    if solar:
        cwd = Path.cwd().resolve()
        return next((p.name for p in [cwd, *cwd.parents] if p.parent == solar), None)
    return None


def _dome_id_from_do(path: Path) -> Optional[str]:
    match = _DO_RE.match(path.name)
    if match:
        return match.group("id")
    # Co-located forms sol_<id>/_do.py and sol_<id>/do.py derive the id from
    # the parent dir (non-_es) — mirrors roots.dimensions()' id-from-parent.
    if path.name in {"_do.py", "do.py"}:
        parent = path.parent.name
        if parent.startswith("sol_") and not parent.endswith("_es"):
            return parent[len("sol_"):]
    return None


def _dome_id_from_es(path: Path) -> Optional[str]:
    match = _ES_RE.match(path.name)
    return match.group("id") if match else None


def _paired_es_path(source_path: Path, root: Path) -> Optional[Path]:
    dome_id = _dome_id_from_do(source_path)
    if not dome_id:
        return None
    candidate = source_path.with_name(f"sol_{dome_id}_es")
    if candidate.is_dir():
        return candidate
    if source_path.parent == root:
        candidate = root / f"sol_{dome_id}_es"
        if candidate.is_dir():
            return candidate
    return None


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _literal_string_list(source: str, pattern: re.Pattern[str]) -> List[str]:
    match = pattern.search(source)
    if not match:
        return []
    try:
        value = ast.literal_eval(match.group(1))
    except (SyntaxError, ValueError):
        return []
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def _scenario_names(source: str) -> List[str]:
    return sorted(set(_ADD_SCENARIO_RE.findall(source)))


def _namespaces(source: str, dome_id: str) -> List[str]:
    declared = _literal_string_list(source, _DOME_NAMESPACES_RE)
    scenario_prefixes = [
        name.split(".", 1)[0]
        for name in _scenario_names(source)
        if "." in name and name.split(".", 1)[0]
    ]
    values = declared + scenario_prefixes
    seen = set()
    unique = []
    for value in values:
        if value not in seen:
            seen.add(value)
            unique.append(value)
    return unique or [dome_id]


def _surface_aliases(source: str, dome_id: str) -> List[str]:
    """J076 accept-both: the surface NAME aliases this dome answers to, read from its declared
    DOME_SURFACE_NAMESPACES. GUARD: only a list that CONTAINS the dome's own dome_id is the dome's
    genuine self-declaration -> avoids matching an EMBEDDED template literal (e.g. the conception-writer
    sol_common/do.py carries DOME_SURFACE_NAMESPACES=['self'] as the text it WRITES into new ments, which
    must NOT make 'self' resolve to sol_common). Empty unless the dome is a real surface/umbrella dome."""
    if not dome_id:
        return []
    for match in _DOME_SURFACE_NS_RE.finditer(source):
        try:
            value = ast.literal_eval(match.group(1))
        except (SyntaxError, ValueError):
            continue
        if isinstance(value, list):
            names = [item for item in value if isinstance(item, str)]
            if dome_id in names:
                return names
    return []


def _hash_names(names: Iterable[str]) -> str:
    payload = json.dumps(sorted(names), separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _meta_info(es_path: Optional[Path], root: Path) -> Tuple[bool, Optional[str], Optional[str], bool, List[DomeEntrypointDiagnostic]]:
    if es_path is None:
        return False, None, None, False, []
    meta_path = es_path / "_meta.yaml"
    if not meta_path.is_file():
        return False, None, None, False, []

    diagnostics: List[DomeEntrypointDiagnostic] = []
    pattern_policy: Optional[str] = None
    allows_nested_do = False
    text = _read_text(meta_path)
    if yaml is not None:
        try:
            data = yaml.safe_load(text) or {}
            if isinstance(data, dict):
                pattern = data.get("pattern")
                if isinstance(pattern, str):
                    pattern_policy = pattern
                    allows_nested_do = "_do.py" in pattern or r"\.py" in pattern or ".py" in pattern
                # J050: honor an explicitly declared top-level meta_allows_nested_do
                # field as authoritative (A038 substance-over-shape: the meta's
                # declared intent wins over the value inferred from `pattern`).
                declared_nested = data.get("meta_allows_nested_do")
                if isinstance(declared_nested, bool):
                    allows_nested_do = declared_nested
        except Exception as exc:
            diagnostics.append(DomeEntrypointDiagnostic(
                "error",
                "malformed_meta",
                f"{_rel(meta_path, root)}: {exc}",
            ))
    else:
        diagnostics.append(DomeEntrypointDiagnostic(
            "warning",
            "meta_parser_unavailable",
            f"{_rel(meta_path, root)}: PyYAML unavailable",
        ))
    return True, str(meta_path.resolve()), pattern_policy, allows_nested_do, diagnostics


def _meta_payload(es_path: Optional[Path]) -> Dict[str, Any]:
    if es_path is None or yaml is None:
        return {}
    meta_path = es_path / "_meta.yaml"
    if not meta_path.is_file():
        return {}
    try:
        data = yaml.safe_load(_read_text(meta_path)) or {}
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _meta_entrypoint_shape(es_path: Optional[Path]) -> Dict[str, Any]:
    data = _meta_payload(es_path)
    raw = data.get("entrypoint_shape")
    return raw if isinstance(raw, dict) else {}


def _safe_relative_posix_path(value: Any) -> Optional[PurePosixPath]:
    """Return one normalized relative path, refusing absolute/traversal forms."""
    if not isinstance(value, str) or not value.strip():
        return None
    path = PurePosixPath(value.strip())
    if path.is_absolute() or ".." in path.parts or "." in path.parts:
        return None
    return path


def _facet_folder_manifest(
    source_path: Path,
    dome_dir: Path,
    root: Path,
) -> Tuple[
    Optional[Dict[str, Any]],
    Optional[Path],
    List[DomeEntrypointDiagnostic],
    bool,
    Optional[Path],
]:
    """Load and validate the facet-local ``facet_folder_v4`` declaration.

    The v4 canary contract keeps protected metadata beside its logic entrypoint,
    not at the outer dome root. Discovery therefore considers only the sibling
    ``meta.json`` of a nested ``do.py`` and accepts it only when the declaration
    binds that exact entrypoint, the outer ``sol_<concept>`` identity, and two
    existing direct-child logic/data facets. Arbitrary nested ``do.py`` files do
    not become domes. ``declared`` is true when the manifest explicitly claims
    v4, including malformed claims, so callers can fail closed instead of
    falling back to a simultaneous legacy authority.
    """
    manifest_path = source_path.parent / "meta.json"
    if not manifest_path.is_file():
        return None, None, [], False, None

    text = _read_text(manifest_path)
    try:
        data = json.loads(text)
    except (ValueError, OSError) as exc:
        if SHAPE_FACET_FOLDER_V4 not in text:
            return None, None, [], False, None
        return None, manifest_path, [DomeEntrypointDiagnostic(
            "error",
            "facet_manifest_malformed",
            f"{_rel(manifest_path, root)}: {exc}",
        )], True, None

    if not isinstance(data, dict) or data.get("shape_version") != SHAPE_FACET_FOLDER_V4:
        return None, None, [], False, None

    diagnostics: List[DomeEntrypointDiagnostic] = []

    def reject(code: str, detail: str) -> None:
        diagnostics.append(DomeEntrypointDiagnostic(
            "error", code, f"{_rel(manifest_path, root)}: {detail}"
        ))

    outer_id = dome_dir.name[len("sol_"):] if dome_dir.name.startswith("sol_") else ""
    # A DOME MID-RENAME MAY DECLARE ITS PRIOR FOLDER, and only such a dome is
    # tolerated (J181, 2026-09-05). A fleet dome's terra_logic is one inode
    # symlinked into every mentspace, so a rename lands in the custodian's tree
    # first and the sisters' folders keep the old name until each is migrated.
    # This check is strict equality on the folder, so during that window the
    # manifest can satisfy the custodian OR the 46 sisters and never both --
    # measured the hard way: setting folder=sol_flows fixed noument and broke
    # every sister on BOTH addresses at once.
    #
    # OPT-IN BY DECLARATION. A dome that declares nothing behaves exactly as
    # before; the tolerance exists only where a `renamed_from` is written down,
    # and removing that line is the retirement gate. Same contract as the compat
    # symlink and the executor-surface window: named, narrow, and removable.
    prior = data.get("renamed_from")
    accepted_folders = {data.get("folder")}
    accepted_concepts = {data.get("concept")}
    if isinstance(prior, str) and prior:
        accepted_folders.add(prior)
        accepted_concepts.add(prior[len("sol_"):] if prior.startswith("sol_") else prior)
    if dome_dir.name not in accepted_folders:
        reject("facet_manifest_folder_mismatch", f"folder must be {dome_dir.name!r}")
    if outer_id not in accepted_concepts:
        reject("facet_manifest_concept_mismatch", f"concept must be {outer_id!r}")
    expected_dimension = _layer_for(source_path, root)
    if data.get("dimension") != expected_dimension:
        reject(
            "facet_manifest_dimension_mismatch",
            f"dimension must be {expected_dimension!r}",
        )

    facets = data.get("facets")
    if not isinstance(facets, dict):
        reject("facet_manifest_facets_missing", "facets must declare logic and data")
        facets = {}
    logic = _safe_relative_posix_path(facets.get("logic"))
    data_facet = _safe_relative_posix_path(facets.get("data"))
    if (
        logic is None
        or len(logic.parts) != 1
        or re.fullmatch(r"[a-z][a-z0-9_]*", logic.name) is None
    ):
        reject("facet_manifest_logic_invalid", "facets.logic must be one direct-child name")
    if (
        data_facet is None
        or len(data_facet.parts) != 1
        or re.fullmatch(r"[a-z][a-z0-9_]*", data_facet.name) is None
    ):
        reject("facet_manifest_data_invalid", "facets.data must be one direct-child name")
    if logic is not None and data_facet is not None and logic == data_facet:
        reject("facet_manifest_roles_collide", "logic and data facets must differ")

    declared_entrypoint = _safe_relative_posix_path(data.get("entrypoint"))
    if declared_entrypoint is None:
        reject("facet_manifest_entrypoint_invalid", "entrypoint must be a safe relative path")
    if logic is not None:
        expected_entrypoint = logic / "do.py"
        if declared_entrypoint != expected_entrypoint:
            reject(
                "facet_manifest_entrypoint_mismatch",
                f"entrypoint must be {expected_entrypoint.as_posix()!r}",
            )
        expected_manifest = dome_dir / logic.as_posix() / "meta.json"
        if _logical_abs(expected_manifest) != _logical_abs(manifest_path):
            reject(
                "facet_manifest_location_mismatch",
                "meta.json must live inside the declared logic facet",
            )
        if not (dome_dir / logic.as_posix()).is_dir():
            reject("facet_manifest_logic_missing", "declared logic facet is absent")
    if data_facet is not None and not (dome_dir / data_facet.as_posix()).is_dir():
        reject("facet_manifest_data_missing", "declared data facet is absent")
    if declared_entrypoint is not None:
        declared_path = dome_dir / declared_entrypoint.as_posix()
        if _logical_abs(declared_path) != _logical_abs(source_path):
            reject(
                "facet_manifest_selected_entrypoint_mismatch",
                "manifest does not bind this nested do.py",
            )

    binding_result = resolve_facet_folder_binding(
        root,
        dimension=expected_dimension,
        dome_folder=dome_dir.name,
    )
    binding = binding_result.get("binding")
    binding_status = str(binding_result.get("status") or "authority_invalid")
    binding_provenance = binding_result.get("provenance") or {}
    binding_path_raw = binding_provenance.get("matrix_path")
    binding_path = Path(binding_path_raw) if isinstance(binding_path_raw, str) else None
    if binding_status != "bound" or not isinstance(binding, dict):
        reject(
            "facet_binding_not_authorized",
            f"{binding_status}: {binding_result.get('reason') or 'binding unavailable'}",
        )
    else:
        # The binding is an AUTHORIZATION, not a second copy of the manifest
        # (operator ruling 2026-08-29: don't hardcode what the format declares).
        # shape_version is the one required fact; entrypoint/manifest/facets are
        # DERIVED from the manifest on disk. A binding MAY still declare them
        # (legacy rows), and then they must agree — a declared-but-diverging
        # value stays a refusal, silence is not.
        expected_binding = {
            "shape_version": SHAPE_FACET_FOLDER_V4,
            "entrypoint": declared_entrypoint.as_posix() if declared_entrypoint else None,
            "manifest": _rel(manifest_path, dome_dir),
            "facets": {
                "logic": logic.name if logic is not None else None,
                "data": data_facet.name if data_facet is not None else None,
            },
        }
        for field, value in expected_binding.items():
            if field != "shape_version" and field not in binding:
                continue  # derived from the manifest; nothing to cross-check
            if binding.get(field) != value:
                reject(
                    "facet_binding_mismatch",
                    f"canon binding field {field!r} must equal manifest/placement value {value!r}",
                )

    root_manifest = dome_dir / "meta.json"
    _logic_entangled = (logic is not None
                        and (dome_dir / logic.as_posix()).is_symlink())
    if root_manifest.exists() and _logic_entangled:
        # CONSUMER SIDE (2026-08-29, measured on ada's sol_tasks; 96 domes
        # fleet-wide): the logic facet is ENTANGLED (symlink to the custodian)
        # and the root meta.json is the ment's OWN state (allocator ledgers).
        # Not a second manifest — the entangled facet's manifest governs.
        pass
    elif root_manifest.exists():
        # Content rule (2026-08-28, work-umbrella Solar migration): a DIMENSION
        # umbrella dome's dome_dir IS the dimension root (sol_<dim>/), where the
        # dimension's constitutional meta.json legitimately lives. That file is
        # not a dome manifest — a manifest declares dome content keys. Reject a
        # duplicate only when the root file actually reads as a dome manifest;
        # never classify by position alone (the same by-order defect measured as
        # w.list=0 during the workflows migration).
        _root_is_manifest = False
        try:
            with open(root_manifest, "r", encoding="utf-8") as fh:
                _root_doc = json.load(fh)
            if isinstance(_root_doc, dict) and any(
                key in _root_doc
                for key in ("scenarios", "RECORDS_REL_PATH", "entrypoint", "facets")
            ):
                _root_is_manifest = True
        except (OSError, ValueError):
            # unreadable at the root: fail CLOSED toward the historical strict rule
            _root_is_manifest = True
        if _root_is_manifest:
            reject(
                "facet_manifest_duplicate_location",
                "facet_folder_v4 keeps its only manifest in the logic facet",
            )

    return data, manifest_path, diagnostics, True, binding_path


def _owner_surface(source: str) -> str:
    values = _literal_string_list(source, _DOME_OWNS_RE)
    return ",".join(values)


def _shim_target(source: str) -> Optional[str]:
    if not _J050_SHIM_FLAG_RE.search(source):
        return None
    match = _J050_SHIM_TARGET_RE.search(source)
    if match:
        return match.group(1)
    return ""


def _shim_shape_marker(source: str) -> str:
    match = _J050_SHAPE_VERSION_RE.search(source)
    return match.group(1) if match else ""


def _execution_address(layer: str, namespaces: List[str]) -> Optional[str]:
    if layer == "package" or not namespaces:
        return None
    namespace = namespaces[0]
    if layer == "self":
        return f"self/{namespace}"
    # J068: emit for ANY real dimension layer (basis + future), which _layer_for now
    # derives. self handled above; package/unknown/empty get no address (no bogus leak).
    if layer and layer not in {"package", "self", "unknown"}:
        return f"{layer}/{namespace}"
    return None


def _make_entry_for_source(
    source_path: Path,
    root: Path,
    *,
    shape_version: str,
    discovery_method: str,
    nested_es_path: Optional[Path] = None,
    dome_id_override: Optional[str] = None,
    manifest_path_override: Optional[Path] = None,
    canon_binding_path_override: Optional[Path] = None,
    extra_diagnostics: Optional[List[DomeEntrypointDiagnostic]] = None,
) -> DomeEntrypoint:
    source = _read_text(source_path)
    if shape_version == SHAPE_NESTED_CANDIDATE_V2 and nested_es_path is not None:
        dome_id = _dome_id_from_es(nested_es_path) or "unknown"
        es_path = nested_es_path
    elif dome_id_override:
        # FACET-FOLDER: dome_id comes from the sol_<concept> dir, not the do.py
        # parent (which is the facet folder, e.g. "logic"); no paired _es dome.
        dome_id = dome_id_override
        es_path = _paired_es_path(source_path, root)
    else:
        dome_id = _dome_id_from_do(source_path) or "unknown"
        es_path = _paired_es_path(source_path, root)
    layer = _layer_for(source_path, root)
    names = _scenario_names(source)
    namespaces = _namespaces(source, dome_id)
    has_meta, meta_path, meta_policy, allows_nested_do, meta_diagnostics = _meta_info(es_path, root)
    if manifest_path_override is not None:
        has_meta = manifest_path_override.is_file()
        meta_path = _logical_abs(manifest_path_override)
        meta_policy = None
        allows_nested_do = False
    entrypoint_shape = _meta_entrypoint_shape(es_path)
    if (
        shape_version == SHAPE_NESTED_CANDIDATE_V2
        and entrypoint_shape.get("version") == SHAPE_SINGLE_FOLDER_V2
    ):
        shape_version = SHAPE_SINGLE_FOLDER_V2
    diagnostics = list(meta_diagnostics) + list(extra_diagnostics or [])
    evidence = [DomeEntrypointEvidence("file_exists", _rel(source_path, root) or str(source_path))]
    if manifest_path_override is not None:
        evidence.append(DomeEntrypointEvidence(
            "facet_manifest",
            _rel(manifest_path_override, root) or str(manifest_path_override),
            SHAPE_FACET_FOLDER_V4,
        ))
    if canon_binding_path_override is not None:
        evidence.append(DomeEntrypointEvidence(
            "canon_shape_binding",
            _rel(canon_binding_path_override, root) or str(canon_binding_path_override),
            f"{layer}/sol_{dome_id}",
        ))
    shim_target = _shim_target(source)
    status = STATUS_CANDIDATE if shape_version in {SHAPE_NESTED_CANDIDATE_V2, SHAPE_SINGLE_FOLDER_V2} else STATUS_CANONICAL
    authority_role = ROLE_PRIMARY
    if shape_version == SHAPE_FLAT_V1 and shim_target is not None:
        shape_version = SHAPE_SHIM
        status = STATUS_ALIAS
        authority_role = ROLE_SHIM_TO
        evidence.append(DomeEntrypointEvidence(
            "shim_target",
            shim_target,
            _shim_shape_marker(source),
        ))
        diagnostics.append(DomeEntrypointDiagnostic(
            "info",
            "transitional_flat_shim",
            f"{_rel(source_path, root)} shims to {shim_target}",
        ))
    if _is_archived(source_path):
        status = STATUS_LEGACY
        authority_role = ROLE_SUPPORT_ONLY
        diagnostics.append(DomeEntrypointDiagnostic(
            "warning", "archived_path", f"{_rel(source_path, root)} is under archive"
        ))
    if _is_package_internal(source_path, root):
        authority_role = ROLE_SUPPORT_ONLY
        diagnostics.append(DomeEntrypointDiagnostic(
            "warning",
            "package_internal",
            f"{_rel(source_path, root)} is package-internal support, not active dome authority",
        ))
    if _J050_SUPPORT_ONLY_ENTRYPOINT_RE.search(source):
        authority_role = ROLE_SUPPORT_ONLY
        diagnostics.append(DomeEntrypointDiagnostic(
            "warning",
            "support_only_entrypoint",
            f"{_rel(source_path, root)} is explicitly marked as support-only, not active dome authority",
        ))
    if any(diagnostic.severity == "error" for diagnostic in diagnostics):
        status = STATUS_INVALID
    return DomeEntrypoint(
        schema_version=DOME_ENTRYPOINT_SCHEMA_VERSION,
        dome_id=dome_id,
        primary_namespace=namespaces[0] if namespaces else dome_id,
        namespaces=namespaces,
        shape_version=shape_version,
        source_path=_logical_abs(source_path),
        source_relpath=_rel(source_path, root),
        es_path=_logical_abs(es_path) if es_path is not None else None,
        es_relpath=_rel(es_path, root),
        layer=layer,
        owner_surface=_owner_surface(source),
        status=status,
        authority_role=authority_role,
        execution_address=_execution_address(layer, namespaces),
        direct_python_ok=True,
        scenario_count=len(names),
        scenario_names_sample=names[:20],
        scenario_names_hash=_hash_names(names),
        has_meta=has_meta,
        meta_path=meta_path,
        meta_pattern_policy=meta_policy,
        meta_allows_nested_do=allows_nested_do,
        discovery_method=discovery_method,
        evidence=evidence,
        diagnostics=diagnostics,
    )


def _make_support_entry(es_path: Path, root: Path) -> DomeEntrypoint:
    dome_id = _dome_id_from_es(es_path) or "unknown"
    layer = _layer_for(es_path, root)
    has_meta, meta_path, meta_policy, allows_nested_do, diagnostics = _meta_info(es_path, root)
    status = STATUS_CANONICAL
    if any(d.code == "malformed_meta" for d in diagnostics):
        status = STATUS_INVALID
    if _is_archived(es_path):
        status = STATUS_LEGACY
        diagnostics.append(DomeEntrypointDiagnostic(
            "warning", "archived_path", f"{_rel(es_path, root)} is under archive"
        ))
    if _is_package_internal(es_path, root):
        diagnostics.append(DomeEntrypointDiagnostic(
            "warning",
            "package_internal",
            f"{_rel(es_path, root)} is package-internal support",
        ))
    return DomeEntrypoint(
        schema_version=DOME_ENTRYPOINT_SCHEMA_VERSION,
        dome_id=dome_id,
        primary_namespace=dome_id,
        namespaces=[dome_id],
        shape_version=SHAPE_UNKNOWN,
        source_path=None,
        source_relpath=None,
        es_path=_logical_abs(es_path),
        es_relpath=_rel(es_path, root),
        layer=layer,
        owner_surface="",
        status=status,
        authority_role=ROLE_SUPPORT_ONLY,
        execution_address=None,
        direct_python_ok=False,
        scenario_count=0,
        scenario_names_sample=[],
        scenario_names_hash=_hash_names([]),
        has_meta=has_meta,
        meta_path=meta_path,
        meta_pattern_policy=meta_policy,
        meta_allows_nested_do=allows_nested_do,
        discovery_method="es_only_support",
        evidence=[DomeEntrypointEvidence("dir_exists", _rel(es_path, root) or str(es_path))],
        diagnostics=diagnostics,
    )


def _normalise_search_roots(
    root_path: Path,
    search_roots: Optional[List[Tuple[Path | str, bool]]],
) -> List[Tuple[Path, bool]]:
    if search_roots is None:
        return [(root_path, True)]
    normalised = []
    seen = set()
    for base, recursive in search_roots:
        path = Path(base)
        if not path.is_absolute():
            path = root_path / path
        # T1960 / _rel's own law: keep the LOGICAL (lexical) root so paths
        # discovered under a symlinked facet stay the RUNNING ment's paths.
        # resolve() here rewrote ada/sol_work/terra_logic into the custodian's
        # tree, and the launcher then EXECUTED the custodian's do.py — identity
        # substitution measured 2026-08-29 (ada work/health.check reported
        # agent=noument). resolve() is kept for DEDUP ONLY.
        logical = Path(os.path.abspath(os.fspath(path)))
        try:
            resolved = path.resolve()
        except OSError:
            resolved = logical
        key = (str(resolved), recursive)
        if key in seen or not logical.exists():
            continue
        seen.add(key)
        normalised.append((logical, recursive))
    return normalised


def _iter_search_paths(search_roots: List[Tuple[Path, bool]], pattern: str,
                       walked: Optional[Dict[str, Dict[str, List[Path]]]] = None) -> List[Path]:
    """The candidates for one pattern under the search roots, sorted. `walked` is the discovery's own memo of the
    walks it has made, keyed by root: with it, a recursive root is walked ONCE for all four patterns (T13324)."""
    paths: List[Path] = []
    seen = set()
    for base, recursive in search_roots:
        if recursive:
            if walked is None:
                found = _iter_recursive_search_paths(base, pattern)
            else:
                key = os.fspath(base)
                if key not in walked:
                    walked[key] = _walk_search_paths(base)
                found = walked[key][pattern]
            for path in found:
                try:
                    resolved = path.resolve()
                except OSError:
                    resolved = path
                if resolved in seen:
                    continue
                seen.add(resolved)
                paths.append(path)
        else:
            for path in base.glob(pattern):
                try:
                    resolved = path.resolve()
                except OSError:
                    resolved = path
                if resolved in seen:
                    continue
                seen.add(resolved)
                paths.append(path)
    return sorted(paths)


_WALK_PATTERNS = ("sol_*_do.py", "_do.py", "do.py", "sol_*_es")


def _walk_search_paths(base: Path) -> Dict[str, List[Path]]:
    """ONE walk of `base`, answering every entrypoint pattern: {pattern: its candidates, in walk order}.

    T13324, measured 2026-11-26: discovery asked for four patterns and walked the tree once for each. On noument's
    mentspace that was 24,636 directories four times over -- 98,548 scandirs, 24 of the 25 seconds a call to the work
    umbrella dome took before it did anything (its 90 canonical domes sit in 657 of those directories). The four
    walks pruned identically and differed only in what they matched, so one walk matches all four.
    """
    found: Dict[str, List[Path]] = {pattern: [] for pattern in _WALK_PATTERNS}
    for current, dirnames, filenames in os.walk(base, topdown=True, followlinks=False):
        dirnames[:] = [
            dirname for dirname in dirnames
            if dirname not in _PRUNE_WALK_DIRS
            and not dirname.startswith(".")
            and not dirname.endswith(_PRUNE_WALK_SUFFIXES)
        ]
        current_path = Path(current)
        # Solar logic facets are canon-entangled into each sister by a
        # symlinked direct child such as ``sol_sign/terra_logic``.  ``os.walk``
        # correctly refuses to follow directory symlinks, but before this
        # bounded check that also made the DOME entrypoint invisible in every
        # receiver while it remained visible in the source mentspace.  Inspect
        # only a direct symlink child of a ``sol_*`` dome and yield only its
        # declared entrypoint candidate; _facet_folder_manifest still proves
        # the manifest, facet placement, and matrix binding.  Never recurse
        # through the link and never widen general symlink traversal.
        if current_path.name.startswith("sol_"):
            for dirname in dirnames:
                facet = current_path / dirname
                candidate = facet / "do.py"
                if facet.is_symlink() and candidate.is_file():
                    found["do.py"].append(candidate)
        for dirname in dirnames:
            if _ES_RE.match(dirname):
                found["sol_*_es"].append(current_path / dirname)
        for filename in filenames:
            if filename.startswith(".") or filename in _SKIP_PARTS:
                continue
            if filename == "_do.py":
                found["_do.py"].append(current_path / filename)
            elif filename == "do.py":
                found["do.py"].append(current_path / filename)
            elif _DO_RE.match(filename):
                found["sol_*_do.py"].append(current_path / filename)
    return found


def _iter_recursive_search_paths(base: Path, pattern: str) -> Iterable[Path]:
    """One pattern's candidates under `base` (a walk of its own; discovery shares one through _iter_search_paths)."""
    return iter(_walk_search_paths(base).get(pattern, []))


def _search_roots_cache_key(search_roots: List[Tuple[Path, bool]]) -> Tuple[Tuple[str, bool], ...]:
    # LOGICAL paths (T1960): the cached discovery REBUILDS its roots from this
    # key, so resolve() here rewrote a symlinked facet root into the custodian's
    # tree and every discovered entry inherited the custodian's identity —
    # measured 2026-08-29 (ada work/health.check reported agent=noument).
    return tuple((os.path.abspath(os.fspath(base)), recursive) for base, recursive in search_roots)


@lru_cache(maxsize=64)
def _discover_dome_entrypoints_cached(
    root_path_str: str,
    search_roots_key: Tuple[Tuple[str, bool], ...],
) -> Tuple[DomeEntrypoint, ...]:
    root_path = Path(root_path_str)
    scoped_roots = [(Path(base), recursive) for base, recursive in search_roots_key]
    source_entries: List[DomeEntrypoint] = []
    seen_es: set[Path] = set()
    walked: Dict[str, Dict[str, List[Path]]] = {}  # one walk per recursive root, shared by the four passes (T13324)

    for source_path in _iter_search_paths(scoped_roots, "sol_*_do.py", walked):
        if (
            _is_hidden_or_cache(source_path)
            or _is_package_payload_expansion(source_path)
            or _is_container_evidence_capture(source_path)
        ):
            continue
        entry = _make_entry_for_source(
            source_path,
            root_path,
            shape_version=SHAPE_FLAT_V1,
            discovery_method="direct_stem",
        )
        source_entries.append(entry)
        if entry.es_path:
            seen_es.add(Path(entry.es_path).resolve())

    for nested_path in _iter_search_paths(scoped_roots, "_do.py", walked):
        if (
            _is_hidden_or_cache(nested_path)
            or _is_package_payload_expansion(nested_path)
            or _is_container_evidence_capture(nested_path)
        ):
            continue
        parent = nested_path.parent
        if _dome_id_from_es(parent):
            entry = _make_entry_for_source(
                nested_path,
                root_path,
                shape_version=SHAPE_NESTED_CANDIDATE_V2,
                discovery_method="nested_candidate",
                nested_es_path=parent,
            )
            source_entries.append(entry)
            seen_es.add(parent.resolve())
        elif parent.name.startswith("sol_") and not parent.name.endswith("_es"):
            # J068 co-located dimension/dome controller: sol_<X>/_do.py (the J050-to-L1
            # folder form of a flat sol_<X>_do.py). id/layer derive from the parent dir
            # via _dome_id_from_do / _layer_for; _es concept domes are handled above.
            # Shape = FLAT_V1 (CANONICAL): this is the folder form of a flat dimension
            # controller, NOT a single-folder CONCEPT dome — it must NOT be subjected to
            # the single_folder_v2 es-pairing validation (its _meta is in its own dir,
            # there is no paired sol_<id>_es), which would mark it invalid + unselectable.
            entry = _make_entry_for_source(
                nested_path,
                root_path,
                shape_version=SHAPE_FLAT_V1,
                discovery_method="colocated_controller",
            )
            source_entries.append(entry)
            if entry.es_path:
                seen_es.add(Path(entry.es_path).resolve())

    for plain_path in _iter_search_paths(scoped_roots, "do.py", walked):
        if (
            _is_hidden_or_cache(plain_path)
            or _is_package_payload_expansion(plain_path)
            or _is_container_evidence_capture(plain_path)
        ):
            continue
        parent = plain_path.parent
        if parent.name.startswith("sol_") and not parent.name.endswith("_es"):
            entry = _make_entry_for_source(
                plain_path,
                root_path,
                shape_version=SHAPE_SOURCE_FOLDER_V3,
                discovery_method="source_folder",
            )
            source_entries.append(entry)
            if entry.es_path:
                seen_es.add(Path(entry.es_path).resolve())
        else:
            # FACET-FOLDER shape (J149): sol_<concept>/<logic-facet>/do.py with
            # its protected manifest beside the entrypoint. The manifest binds
            # the outer dome identity plus exact logic/data facet names.
            dome_dir = parent.parent
            if dome_dir.name.startswith("sol_") and not dome_dir.name.endswith("_es"):
                _, manifest_path, diagnostics, declared, binding_path = _facet_folder_manifest(
                    plain_path,
                    dome_dir,
                    root_path,
                )
                if declared:
                    entry = _make_entry_for_source(
                        plain_path,
                        root_path,
                        shape_version=SHAPE_FACET_FOLDER_V4,
                        discovery_method="facet_folder_manifest",
                        dome_id_override=dome_dir.name[len("sol_"):],
                        manifest_path_override=manifest_path,
                        canon_binding_path_override=binding_path,
                        extra_diagnostics=diagnostics,
                    )
                    source_entries.append(entry)
                    if entry.es_path:
                        seen_es.add(Path(entry.es_path).resolve())

    support_entries: List[DomeEntrypoint] = []
    for es_path in _iter_search_paths(scoped_roots, "sol_*_es", walked):
        if (
            not es_path.is_dir()
            or _is_hidden_or_cache(es_path)
            or _is_package_payload_expansion(es_path)
            or _is_container_evidence_capture(es_path)
        ):
            continue
        if es_path.resolve() not in seen_es:
            support_entries.append(_make_support_entry(es_path, root_path))

    entries = source_entries + support_entries
    return tuple(
        _with_single_folder_requirements(
            _with_nested_candidate_requirements(
                _with_declared_shape_conflicts(
                    _with_duplicate_diagnostics(entries)
                ),
                root_path,
            ),
            root_path,
        )
    )


def discover_dome_entrypoints(
    root: Path | str,
    *,
    search_roots: Optional[List[Tuple[Path | str, bool]]] = None,
) -> List[DomeEntrypoint]:
    """Return read-only dome entrypoint records for a mentspace root.

    The resolver reports current facts only. It does not import target domes,
    alter call resolution, or infer canon rows.
    """
    root_path = Path(root).resolve()
    scoped_roots = _normalise_search_roots(root_path, search_roots)
    cached = _discover_dome_entrypoints_cached(
        str(root_path),
        _search_roots_cache_key(scoped_roots),
    )
    return list(cached)


def _with_duplicate_diagnostics(entries: List[DomeEntrypoint]) -> List[DomeEntrypoint]:
    active: Dict[Tuple[str, str], List[DomeEntrypoint]] = {}
    for entry in entries:
        if entry.authority_role != ROLE_PRIMARY:
            continue
        if entry.status in {STATUS_LEGACY, STATUS_INVALID}:
            continue
        active.setdefault((entry.layer, entry.dome_id), []).append(entry)

    duplicates = {
        key
        for key, group in active.items()
        if len(group) > 1
    }
    if not duplicates:
        return entries

    adjusted: List[DomeEntrypoint] = []
    for entry in entries:
        key = (entry.layer, entry.dome_id)
        if key not in duplicates or entry.authority_role != ROLE_PRIMARY:
            adjusted.append(entry)
            continue
        diagnostics = list(entry.diagnostics) + [
            DomeEntrypointDiagnostic(
                "error",
                "duplicate_authority",
                f"multiple active entrypoints for {entry.layer}/{entry.dome_id}",
            )
        ]
        adjusted.append(replace(
            entry,
            status=STATUS_DUPLICATE_CONFLICT,
            diagnostics=diagnostics,
        ))
    return adjusted


def _with_declared_shape_conflicts(entries: List[DomeEntrypoint]) -> List[DomeEntrypoint]:
    """Reject ambiguous v4 authority, including invalid competing claims.

    A legacy entrypoint may coexist elsewhere in the workspace during the
    compatibility window, but one ``(dimension, dome)`` cannot declare both
    profiles. Invalid v4 declarations also participate so resolution cannot
    silently fall back to a legacy root entrypoint.
    """
    primary: Dict[Tuple[str, str], List[DomeEntrypoint]] = {}
    for entry in entries:
        if entry.authority_role == ROLE_PRIMARY and entry.status != STATUS_LEGACY:
            primary.setdefault((entry.layer, entry.dome_id), []).append(entry)

    conflicts: Dict[Tuple[str, str], str] = {}
    for key, group in primary.items():
        v4 = [entry for entry in group if entry.shape_version == SHAPE_FACET_FOLDER_V4]
        if not v4:
            continue
        non_v4 = [entry for entry in group if entry.shape_version != SHAPE_FACET_FOLDER_V4]
        if non_v4:
            conflicts[key] = "mixed_shape_authority"
        elif len(v4) > 1:
            conflicts[key] = "duplicate_facet_authority"

    if not conflicts:
        return entries

    adjusted: List[DomeEntrypoint] = []
    for entry in entries:
        key = (entry.layer, entry.dome_id)
        code = conflicts.get(key)
        if code is None or entry.authority_role != ROLE_PRIMARY:
            adjusted.append(entry)
            continue
        detail = (
            f"{entry.layer}/{entry.dome_id} declares both legacy and facet-folder authority"
            if code == "mixed_shape_authority"
            else f"{entry.layer}/{entry.dome_id} declares multiple facet-folder authorities"
        )
        diagnostics = list(entry.diagnostics)
        if not any(diagnostic.code == code for diagnostic in diagnostics):
            diagnostics.append(DomeEntrypointDiagnostic("error", code, detail))
        adjusted.append(replace(
            entry,
            status=STATUS_DUPLICATE_CONFLICT,
            diagnostics=diagnostics,
        ))
    return adjusted


def _shim_target_relpath(entry: DomeEntrypoint, root: Path) -> Optional[str]:
    if entry.source_path is None:
        return None
    for evidence in entry.evidence:
        if evidence.kind != "shim_target":
            continue
        target = Path(evidence.path)
        if not target.is_absolute():
            target = Path(entry.source_path).parent / target
        return _rel(target, root)
    return None


def _with_nested_candidate_requirements(entries: List[DomeEntrypoint], root: Path) -> List[DomeEntrypoint]:
    shim_targets = {
        (entry.layer, entry.dome_id, _shim_target_relpath(entry, root))
        for entry in entries
        if entry.authority_role == ROLE_SHIM_TO and entry.source_path
    }
    adjusted: List[DomeEntrypoint] = []
    for entry in entries:
        if entry.shape_version != SHAPE_NESTED_CANDIDATE_V2:
            adjusted.append(entry)
            continue
        if entry.authority_role == ROLE_SUPPORT_ONLY:
            adjusted.append(entry)
            continue
        if entry.status == STATUS_DUPLICATE_CONFLICT:
            adjusted.append(entry)
            continue
        diagnostics = list(entry.diagnostics)
        status = entry.status
        if not entry.meta_allows_nested_do:
            status = STATUS_INVALID
            diagnostics.append(DomeEntrypointDiagnostic(
                "error",
                "nested_meta_does_not_allow_do",
                f"{entry.es_relpath or entry.source_relpath}: _meta.yaml does not reserve _do.py",
            ))
        shim_key = (entry.layer, entry.dome_id, entry.source_relpath)
        if shim_key not in shim_targets:
            status = STATUS_INVALID
            diagnostics.append(DomeEntrypointDiagnostic(
                "error",
                "missing_transitional_flat_shim",
                f"{entry.source_relpath}: nested candidate requires explicit transitional flat shim",
            ))
        adjusted.append(replace(entry, status=status, diagnostics=diagnostics))
    return adjusted


def _with_single_folder_requirements(entries: List[DomeEntrypoint], root: Path) -> List[DomeEntrypoint]:
    adjusted: List[DomeEntrypoint] = []
    for entry in entries:
        if entry.shape_version != SHAPE_SINGLE_FOLDER_V2:
            adjusted.append(entry)
            continue
        if entry.authority_role == ROLE_SUPPORT_ONLY:
            adjusted.append(entry)
            continue
        if entry.status == STATUS_DUPLICATE_CONFLICT:
            adjusted.append(entry)
            continue
        diagnostics = list(entry.diagnostics)
        status = entry.status
        es_path = Path(entry.es_path) if entry.es_path else None
        meta_shape = _meta_entrypoint_shape(es_path)
        # J050 single_folder_v2 is a GENERIC shape. A dome opts in by declaring
        # shape_version: single_folder_v2 and is validated purely on FORMAT
        # (shimless meta, no compatibility entrypoint, reserved _do.py, meta
        # admits nested _do.py) below. Per A038 (substance-over-shape) the
        # former per-layer / per-dome_id pilot allowlist that gated this is
        # removed: validity is set by content delta against the format
        # contract, not by an identity match.
        reserved = meta_shape.get("reserved_files") or []
        if meta_shape.get("shim_required") is not False:
            status = STATUS_INVALID
            diagnostics.append(DomeEntrypointDiagnostic(
                "error",
                "single_folder_v2_requires_shimless_meta",
                f"{entry.source_relpath}: single_folder_v2 requires shim_required=false",
            ))
        if meta_shape.get("compatibility_entrypoint"):
            status = STATUS_INVALID
            diagnostics.append(DomeEntrypointDiagnostic(
                "error",
                "single_folder_v2_has_compatibility_entrypoint",
                f"{entry.source_relpath}: single_folder_v2 must not declare compatibility_entrypoint",
            ))
        if "_do.py" not in reserved:
            status = STATUS_INVALID
            diagnostics.append(DomeEntrypointDiagnostic(
                "error",
                "single_folder_v2_missing_reserved_do",
                f"{entry.source_relpath}: single_folder_v2 must reserve _do.py",
            ))
        if not entry.meta_allows_nested_do:
            status = STATUS_INVALID
            diagnostics.append(DomeEntrypointDiagnostic(
                "error",
                "single_folder_v2_meta_does_not_allow_do",
                f"{entry.es_relpath or entry.source_relpath}: _meta.yaml does not reserve _do.py",
            ))
        adjusted.append(replace(entry, status=status, diagnostics=diagnostics))
    return adjusted


def inventory_summary(entries: List[DomeEntrypoint]) -> Dict[str, Any]:
    active_primary = [
        entry for entry in entries
        if entry.authority_role == ROLE_PRIMARY and entry.layer != "package"
        and entry.status in {STATUS_CANONICAL, STATUS_CANDIDATE}
    ]
    active_flat = [
        entry for entry in active_primary
        if entry.shape_version == SHAPE_FLAT_V1 and entry.status == STATUS_CANONICAL
    ]
    support_dirs = [
        entry for entry in entries
        if entry.es_path and entry.layer != "package" and entry.status != STATUS_LEGACY
    ]
    nested = [entry for entry in entries if entry.shape_version == SHAPE_NESTED_CANDIDATE_V2]
    single_folder = [entry for entry in entries if entry.shape_version == SHAPE_SINGLE_FOLDER_V2]
    source_folder = [entry for entry in entries if entry.shape_version == SHAPE_SOURCE_FOLDER_V3]
    facet_folder = [entry for entry in entries if entry.shape_version == SHAPE_FACET_FOLDER_V4]
    duplicates = [entry for entry in entries if entry.status == STATUS_DUPLICATE_CONFLICT]
    package_internal = [entry for entry in entries if entry.layer == "package"]
    diagnostics = [
        diagnostic
        for entry in entries
        for diagnostic in entry.diagnostics
    ]
    return {
        "schema_version": DOME_ENTRYPOINT_SCHEMA_VERSION,
        "entry_count": len(entries),
        "active_primary_entrypoints": len(active_primary),
        "active_flat_entrypoints": len(active_flat),
        "nested_candidate_entrypoints": len(nested),
        "single_folder_entrypoints": len(single_folder),
        "source_folder_entrypoints": len(source_folder),
        "facet_folder_entrypoints": len(facet_folder),
        "support_dirs": len({entry.es_relpath for entry in support_dirs if entry.es_relpath}),
        "nested_do_count": len(nested),
        "duplicate_authority_count": len({(entry.layer, entry.dome_id) for entry in duplicates}),
        "package_internal_entrypoints": len(package_internal),
        "diagnostic_count": len(diagnostics),
    }


def inventory_report(root: Path | str) -> Dict[str, Any]:
    entries = discover_dome_entrypoints(root)
    return {
        "schema_version": DOME_ENTRYPOINT_SCHEMA_VERSION,
        "root": str(Path(root).resolve()),
        "summary": inventory_summary(entries),
        "entries": [entry.to_dict() for entry in entries],
    }


def _entrypoints_source_registers(source: str, scenario: Optional[str], prefix: str) -> bool:
    if scenario and re.search(rf'add_scenario\s*\(\s*["\']{re.escape(scenario)}["\']', source):
        return True
    return (
        re.search(rf'add_scenario\s*\(\s*["\']{re.escape(prefix)}\.', source) is not None
        or (
            "DOME_NAMESPACES" in source
            and re.search(
                rf'DOME_NAMESPACES\s*=\s*[\s\S]{{0,400}}["\']{re.escape(prefix)}["\']',
                source,
            ) is not None
        )
        or f'agent_id = "{prefix}"' in source
    )


def _selection_scope_matches(entry: DomeEntrypoint, dimension: Optional[str]) -> bool:
    if not entry.source_relpath:
        return False
    if dimension is not None:
        if entry.layer == dimension:
            return True
        # J076 accept-both window (round-4 DEFECT C fix): sol_mind/ domes carry layer "mind"
        # (see _layer_for), so a selection scoped to dimension="self" must accept entry.layer
        # =="mind" (and the reverse). self<->mind are equivalent until the hard-switch collapses
        # the layer to "mind" only. Without this, _layer_for's self->mind remap made every
        # dimension="self" selection (4-part `sol <ment>/self/...`) fail to match.
        if {dimension, entry.layer} <= {"self", "mind"}:
            return True
        return dimension == "domain" and entry.layer == "package"

    parts = entry.source_relpath.split("/")
    if len(parts) == 1:
        return True
    # J068: a root-level co-located dimension controller sol_<X>/_do.py (the J050
    # folder form of a flat top-level sol_<X>_do.py) is in dimension scope just like
    # the flat top-level form. Non-_es only (concept domes live under sol_domain/).
    if (
        len(parts) == 2
        and parts[1] in {"_do.py", "do.py"}
        and parts[0].startswith("sol_")
        and not parts[0].endswith("_es")
    ):
        return True
    # FACET-FOLDER dimension umbrella (2026-08-28, work-umbrella Solar migration):
    # the same root-level controller in J149 facet form sol_<X>/<logic-facet>/do.py.
    # Only a manifest-validated facet_folder_v4 entry qualifies — the manifest and
    # matrix binding were already proven during discovery, so scope mirrors the
    # 2-part co-located rule one facet deeper. Child domes (sol_<X>/sol_<Y>/...)
    # never match: their parts[1] is sol_-prefixed.
    # Judge the LAST three segments: on a consumer ment the entanglement
    # symlink makes entry paths resolve into the custodian's tree (absolute
    # relpath), exactly as the dimensional route tolerates via layer matching —
    # the tail shape is the identity either way.
    tail = parts[-3:]
    if (
        len(tail) == 3
        and tail[2] == "do.py"
        and tail[0].startswith("sol_")
        and not tail[0].endswith("_es")
        and not tail[1].startswith(("sol_", "_", "."))
        and entry.shape_version == SHAPE_FACET_FOLDER_V4
    ):
        return True
    if entry.source_relpath.startswith("dome_pkg/"):
        return True
    return entry.source_relpath.startswith("sol_domain/")


def _selectable_entry(entry: DomeEntrypoint, *, include_package_internal: bool) -> bool:
    if not entry.source_path:
        return False
    if entry.status not in {STATUS_CANONICAL, STATUS_CANDIDATE}:
        return False
    if entry.authority_role == ROLE_PRIMARY:
        return True
    return include_package_internal and entry.layer == "package" and entry.authority_role == ROLE_SUPPORT_ONLY


def _selection_priority(entry: DomeEntrypoint) -> Tuple[int, str]:
    if entry.shape_version == SHAPE_FACET_FOLDER_V4 and entry.status == STATUS_CANONICAL:
        return (0, entry.source_relpath or "")
    if entry.shape_version == SHAPE_SOURCE_FOLDER_V3 and entry.status == STATUS_CANDIDATE:
        return (0, entry.source_relpath or "")
    if entry.shape_version == SHAPE_SINGLE_FOLDER_V2 and entry.status == STATUS_CANDIDATE:
        return (0, entry.source_relpath or "")
    if entry.shape_version == SHAPE_NESTED_CANDIDATE_V2 and entry.status == STATUS_CANDIDATE:
        return (0, entry.source_relpath or "")
    if entry.shape_version == SHAPE_FLAT_V1 and entry.status == STATUS_CANONICAL:
        return (1, entry.source_relpath or "")
    if entry.layer == "package":
        return (2, entry.source_relpath or "")
    return (3, entry.source_relpath or "")


def _shim_for_authority(entries: List[DomeEntrypoint], authority: DomeEntrypoint, root: Path) -> Optional[DomeEntrypoint]:
    for entry in entries:
        if entry.authority_role != ROLE_SHIM_TO:
            continue
        if entry.layer != authority.layer or entry.dome_id != authority.dome_id:
            continue
        if _shim_target_relpath(entry, root) == authority.source_relpath:
            return entry
    return None


def _selection_from_entry(
    root: Path,
    entries: List[DomeEntrypoint],
    requested_dome_id: str,
    requested_scenario: Optional[str],
    dimension: Optional[str],
    entry: DomeEntrypoint,
    *,
    reason: str,
) -> DomeExecutableSelection:
    shim = _shim_for_authority(entries, entry, root)
    execution_cwd = _execution_cwd_for_entry(entry)
    return DomeExecutableSelection(
        schema_version=DOME_EXECUTABLE_SELECTION_SCHEMA_VERSION,
        requested_dome_id=requested_dome_id,
        requested_scenario=requested_scenario,
        workspace_root=str(root.resolve()),
        dimension=dimension,
        selected_path=entry.source_path,
        selected_relpath=entry.source_relpath,
        selected_dome_id=entry.dome_id,
        selected_layer=entry.layer,
        selected_shape_version=entry.shape_version,
        selected_status=entry.status,
        selected_authority_role=entry.authority_role,
        source_authority_path=entry.source_path,
        source_authority_relpath=entry.source_relpath,
        compatibility_entrypoint_path=shim.source_path if shim else None,
        compatibility_entrypoint_relpath=shim.source_relpath if shim else None,
        execution_cwd_path=str(execution_cwd) if execution_cwd else None,
        execution_cwd_relpath=_rel(execution_cwd, root) if execution_cwd else None,
        status="selected",
        reason=reason,
        diagnostics=list(entry.diagnostics),
    )


def _failure_selection(
    root: Path,
    requested_dome_id: str,
    requested_scenario: Optional[str],
    dimension: Optional[str],
    *,
    reason: str,
    diagnostics: List[DomeEntrypointDiagnostic],
) -> DomeExecutableSelection:
    return DomeExecutableSelection(
        schema_version=DOME_EXECUTABLE_SELECTION_SCHEMA_VERSION,
        requested_dome_id=requested_dome_id,
        requested_scenario=requested_scenario,
        workspace_root=str(root.resolve()),
        dimension=dimension,
        selected_path=None,
        selected_relpath=None,
        selected_dome_id=None,
        selected_layer=None,
        selected_shape_version=None,
        selected_status=None,
        selected_authority_role=None,
        source_authority_path=None,
        source_authority_relpath=None,
        compatibility_entrypoint_path=None,
        compatibility_entrypoint_relpath=None,
        execution_cwd_path=None,
        execution_cwd_relpath=None,
        status="unresolved",
        reason=reason,
        diagnostics=diagnostics,
    )


def _script_ids(requested_dome_id: str, prefix_aliases: Optional[Dict[str, str]]) -> List[str]:
    values = [requested_dome_id]
    if prefix_aliases:
        alias = prefix_aliases.get(requested_dome_id)
        if alias:
            values.append(alias)
    seen = set()
    unique = []
    for value in values:
        if value not in seen:
            seen.add(value)
            unique.append(value)
    return unique


def _selection_search_roots(root_path: Path, dimension: Optional[str]) -> List[Tuple[Path, bool]]:
    if dimension is not None:
        roots = [(root_path / f"sol_{dimension}", True)]
        # J076 dual-path: domes under the legacy sol_self/ dir resolve to layer
        # "mind" (see _layer_for), so a selection scoped to dimension="mind" must
        # also scan sol_self/ to keep legacy paths selectable during the rename
        # window. Removed post-cut once sol_mind/ is gone (sol_mind/ only).
        if dimension == "mind":
            roots.append((root_path / "sol_mind", True))
        elif dimension == "self":
            # J076 accept-both MIRROR (round-4 DEFECT C fix): a selection scoped to
            # dimension="self" (4-part `sol <ment>/self/...`) must ALSO scan sol_mind/ so it
            # resolves whether the dir is still sol_mind/ (pre/compat) or already sol_mind/
            # (post-rename). Symmetric to the "mind" branch above; the prior asymmetry (mind
            # dual-path with no self mirror) left self/ addressing unresolvable. Removed
            # post-cut once self/ addressing is retired.
            roots.append((root_path / "sol_mind", True))
        return roots
    roots: List[Tuple[Path, bool]] = [
        (root_path, False),
        (root_path / "sol_domain", True),
        (root_path / "dome_pkg", True),
    ]
    # J068: the non-recursive root scan above finds FLAT root controllers
    # (sol_<X>_do.py top-level files) but NOT the J050 co-located folder form
    # sol_<X>/_do.py (a dir at root). Add each non-_es sol_<X>/ dir that carries a
    # _do.py as its own (non-recursive) search root so co-located dimension domes
    # (e.g. sol_atmos/_do.py) are selectable. _es concept domes keep their own path.
    try:
        for child in sorted(root_path.glob("sol_*")):
            if not child.is_dir() or child.name.endswith("_es"):
                continue
            if (child / "_do.py").is_file() or (child / "do.py").is_file():
                roots.append((child, False))
                continue
            # FACET-FOLDER dimension umbrella (2026-08-28, work-umbrella Solar
            # migration): a root-level sol_<X>/ whose controller moved to the
            # J149 facet form <logic-facet>/do.py with the manifest beside it.
            # Admit the facet dir itself as a non-recursive root; the do.py
            # scan's facet branch then validates manifest + matrix binding
            # (dome_dir = facet parent). Direct subdirs only, never sol_*-
            # or underscore-led ones — child domes and runtime dirs keep
            # their own paths.
            try:
                for facet in sorted(child.iterdir()):
                    if (
                        facet.is_dir()
                        and not facet.name.startswith(("sol_", "_", "."))
                        and (facet / "do.py").is_file()
                        and (facet / "meta.json").is_file()
                    ):
                        roots.append((facet, False))
            except OSError:
                pass
    except OSError:
        pass
    return roots


def select_executable_entrypoint(
    root: Path | str,
    dome_id: str,
    *,
    scenario: Optional[str] = None,
    dimension: Optional[str] = None,
    prefix_aliases: Optional[Dict[str, str]] = None,
    include_package_internal: bool = True,
) -> DomeExecutableSelection:
    """Select the executable source authority for a dome address.

    This is the resolver-consumption adapter for J050/J012. It preserves
    flat-v1 behavior for canonical flat domes, selects a valid nested candidate
    over its transitional flat shim, and reports invalid/duplicate authority as
    unresolved instead of treating the shim as primary authority.
    """
    root_path = Path(root).resolve()
    entries = [
        entry for entry in discover_dome_entrypoints(
            root_path,
            search_roots=_selection_search_roots(root_path, dimension),
        )
        if _selection_scope_matches(entry, dimension)
    ]
    script_ids = _script_ids(dome_id, prefix_aliases)

    direct_candidates = [
        entry for entry in entries
        if entry.dome_id in script_ids and _selectable_entry(entry, include_package_internal=include_package_internal)
    ]
    if direct_candidates:
        selected = sorted(direct_candidates, key=_selection_priority)[0]
        return _selection_from_entry(
            root_path,
            entries,
            dome_id,
            scenario,
            dimension,
            selected,
            reason="direct_dome_id",
        )

    scenario_candidates: List[DomeEntrypoint] = []
    for entry in entries:
        if not _selectable_entry(entry, include_package_internal=include_package_internal):
            continue
        source = _read_text(Path(entry.source_path)) if entry.source_path else ""
        if any(_entrypoints_source_registers(source, scenario, script_id) for script_id in script_ids):
            scenario_candidates.append(entry)
    if scenario_candidates:
        selected = sorted(scenario_candidates, key=_selection_priority)[0]
        return _selection_from_entry(
            root_path,
            entries,
            dome_id,
            scenario,
            dimension,
            selected,
            reason="scenario_registration",
        )

    relevant = [
        diagnostic
        for entry in entries
        if entry.dome_id in script_ids
        for diagnostic in entry.diagnostics
    ]
    if relevant:
        return _failure_selection(
            root_path,
            dome_id,
            scenario,
            dimension,
            reason="authority_not_selectable",
            diagnostics=relevant,
        )
    return _failure_selection(
        root_path,
        dome_id,
        scenario,
        dimension,
        reason="not_found",
        diagnostics=[],
    )


def executable_entrypoint_map(
    root: Path | str,
    *,
    dimension: Optional[str] = None,
    include_package_internal: bool = True,
) -> Dict[str, DomeExecutableSelection]:
    """Return selectable dome ids to executable source authorities."""
    root_path = Path(root).resolve()
    entries = [
        entry for entry in discover_dome_entrypoints(
            root_path,
            search_roots=_selection_search_roots(root_path, dimension),
        )
        if _selection_scope_matches(entry, dimension)
    ]
    dome_ids = sorted({
        entry.dome_id for entry in entries
        if _selectable_entry(entry, include_package_internal=include_package_internal)
    })
    selections: Dict[str, DomeExecutableSelection] = {}
    for dome_id in dome_ids:
        selection = select_executable_entrypoint(
            root_path,
            dome_id,
            dimension=dimension,
            include_package_internal=include_package_internal,
        )
        if selection.selected_path:
            selections[dome_id] = selection
    # J076 accept-both window (round-4 single-NAME-vs-list, surfaced post-apply on the 3-part umbrella CLI
    # `sol <ment>/self/<scenario>`): also register each dome under any DOME_SURFACE_NAMESPACES it declares,
    # so a surface ALIAS resolves to the same entrypoint by NAME (legacy 'self' -> the now-'mind' umbrella).
    # setdefault: the real dome_id always wins; aliases only fill names not already taken. No-op off-window
    # (alias == dome_id for un-renamed sisters). Removed at hard-switch when 'self' addressing retires.
    for _sel in list(selections.values()):
        if not _sel.selected_path:
            continue
        try:
            _aliases = _surface_aliases(_read_text(Path(_sel.selected_path)), _sel.selected_dome_id or "")
        except Exception:
            _aliases = []
        for _alias in _aliases:
            selections.setdefault(_alias, _sel)
    return selections


def _dimension_for_source_relpath(source_relpath: str) -> Optional[str]:
    first = source_relpath.split("/", 1)[0]
    if first in {"sol_mind", "sol_self"}:
        return "mind"
    if first.startswith("sol_") and not first.endswith("_do.py"):
        return first[len("sol_"):]
    return None


def compatibility_entrypoint_for_source(
    root: Path | str,
    source_path: Path | str,
    *,
    dimension: Optional[str] = None,
) -> Optional[Path]:
    """Return the declared shim for a selected source authority, if any."""
    root_path = Path(root).resolve()
    source_relpath = _rel(Path(source_path), root_path)
    if source_relpath is None:
        return None
    dimension = dimension or _dimension_for_source_relpath(source_relpath)
    entries = discover_dome_entrypoints(
        root_path,
        search_roots=_selection_search_roots(root_path, dimension),
    )
    for entry in entries:
        if entry.source_relpath != source_relpath:
            continue
        shim = _shim_for_authority(entries, entry, root_path)
        if shim and shim.source_path:
            return Path(shim.source_path)
    return None


def _execution_cwd_for_entry(entry: DomeEntrypoint) -> Optional[Path]:
    if not entry.source_path:
        return None
    source_path = Path(entry.source_path)
    if entry.shape_version == SHAPE_FACET_FOLDER_V4:
        return source_path.parent.parent
    return source_path.parent


def execution_cwd_for_source(
    root: Path | str,
    source_path: Path | str,
    *,
    dimension: Optional[str] = None,
) -> Optional[Path]:
    """Return the profile-defined execution root for a source authority."""
    root_path = Path(root).resolve()
    source_relpath = _rel(Path(source_path), root_path)
    if source_relpath is None:
        return None
    dimension = dimension or _dimension_for_source_relpath(source_relpath)
    entries = discover_dome_entrypoints(
        root_path,
        search_roots=_selection_search_roots(root_path, dimension),
    )
    for entry in entries:
        if entry.source_relpath == source_relpath:
            return _execution_cwd_for_entry(entry)
    return None


# ======== aliases bound by sibling imports (after every definition) ========
# resolve: (folded; the names are defined above or below)
entrypoint_execution_cwd_for_source = execution_cwd_for_source
entrypoint_execution_cwd_for_source = execution_cwd_for_source


__all__ = ['DomeCallError', 'call', 'dome_config_dir', 'dome_data_dir', 'dome_log_dir', 'dome_records_dir', 'dome_state_dir', 'load_workspaces_config', 'messages_records_dir', 'resolve_workspace', 'solar_dir', 'tasks_records_dir', 'ws_conversations_dir', 'ws_drafts_dir', 'ws_episodes_dir', 'ws_inbox_path', 'ws_inbox_read_path', 'ws_memory_dir', 'ws_preamble_path', 'ws_social_dir', 'ws_state_dir', 'ws_tasks_path', 'ws_tmp_dir', 'ws_work_dir', 'ws_working_dir']

"""umbrella — re-homed from the dome runtime package (J179 A6, 2026-09-06).

W3 4.2 folded this module into dome/__init__.py to reach the contract's three-module count. That satisfied A1 and
broke A6 (class at most 3,000 lines; the fold took it to 5,294). The class does not depend on this block — measured,
not assumed: nothing here is referenced by the class body outside the block itself. So it lives with its owner, the
module count is unchanged, and the class gets its lines back.

The spelling `dome.umbrella` still resolves: the package registers this file under that name through its transitional
loader, and the binding is removed when the fleet walk of the old spelling is zero.
"""
"""umbrella.py — discovery-based umbrella for partitioned substrate domes (J040).

Canonical J040 promotion landed at doment library-ment per J043 P1 DOM-D4
(2026-05-14). This module replaces noument-local sol_umbrella_do.py as the
fleet-shared canonical helper. Sisters import via
``from dome.umbrella import discover_concepts, ConceptDescriptor,
UmbrellaDomeMixin``.

Per J040 ratifications:
  d1: per-concept metadata lives in <substrate>/sol_<X>_es/_meta.yaml
      (static grammar); _meta.json remains for allocator state (mutable).
  d2: direct discovery on every umbrella init; no caching.
  d3: convention pairing — sol_<X>_es ↔ sol_<X>_do.py:Sol<X>.
  d4: noument-local first; doment promotion landed J043 P1 DOM-D4 (this file).
  d5: simple subclass — domain-specific verbs added in subclass.register_scenarios
      after super().register_scenarios(argx).

Architecture:
  UmbrellaDomeMixin is a mixin (not a base inheriting from Dome) so subclasses
  can keep their existing inheritance shape (SelfDome from Dome; WorkDome from
  DomainDome; UmbrellaDome covers any composition). The mixin contributes
  discovery + per-concept allocator wiring.

  Discovery walks <ment_root>/<SUBSTRATE_ROOT>/sol_*_es/_meta.yaml, parses
  each, and yields a ConceptDescriptor. The umbrella keeps a registry keyed
  by concept name and (optionally) instantiates each paired sub-dome by D058
  convention via resolve_dome_class.

Source: ported from noument:sol_domain/sol_umbrella_do.py (307L) authored
2026-05-13. The mirror is intentional: the only canonical change is the
canonical home, not the semantics.
"""

import importlib
import importlib.util
import json
import re
import sys as _sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import yaml
except ImportError:  # pragma: no cover - yaml is widely available
    yaml = None  # type: ignore


@dataclass(frozen=True)
class ConceptDescriptor:
    """Per-concept descriptor discovered from sol_<X>_es/_meta.yaml.

    Frozen for safety: descriptors are read-only after discovery; mutating
    state (allocator) lives in _meta.json next to the YAML.
    """
    concept: str
    prefix: str
    folder: str
    pattern: Any
    template: str
    description: str
    extension: str
    frontmatter_required: Tuple[str, ...]
    substrate_path: Path
    meta_path: Path

    @property
    def allocator_state_path(self) -> Path:
        return self.substrate_path / "_meta.json"


def _read_meta_yaml(meta_path: Path) -> Optional[Dict[str, Any]]:
    """Load and validate a single _meta.yaml. Returns None on parse/validation failure."""
    if yaml is None:
        return None
    try:
        with open(meta_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except (OSError, yaml.YAMLError):
        return None
    if not isinstance(data, dict):
        return None
    if "concept" not in data:
        return None
    return data


def _read_meta_json(meta_path: Path) -> Optional[Dict[str, Any]]:
    """Load a new-shape (J070) dome's meta.json. Returns None on parse failure or
    non-dict content. Unlike _meta.yaml (concept descriptor), meta.json is a
    dome-shape/path-contract descriptor; discover_concepts derives the minimal
    concept fields it needs and leaves record-gen fields empty (allocator-skipped)."""
    try:
        with open(meta_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def discover_concepts(substrate_root: Path) -> Dict[str, ConceptDescriptor]:
    """Return this dimension's MEMBER concepts, resolved through the one resolver.

    WHY THIS DELEGATES INSTEAD OF SCANNING (T3164, measured 2026-09-03).

    This function used to glob two layouts of its own: `sol_*_es/_meta.yaml`
    (the legacy _es shape) and `sol_*/meta.json` beside a sibling `do.py`
    (the J070 shape). Canonical shape is facet form, where BOTH files live
    under `terra_logic/`. Neither glob matched it. Measured the day this was
    written: discover_concepts returned 0 for all six dimensions against 86
    facet domes on disk, and mind/work/common each answered
    `<dim>.list.domes` with success=true and zero members. sol_work's own
    comment had predicted it -- WORK_CONCEPTS is purely discovery-driven and
    "a failure here empties WORK_CONCEPTS and kills every write/allocate
    scenario" -- and that was the live state, reporting success.

    The defect was never the glob. It was that TWO discovery systems existed
    and nothing compared them: `discover_dome_entrypoints` saw facet form and
    answered 93; this one did not and answered 0. Writing a better glob here
    would have produced the same class of bug at the next layout change, so
    this no longer scans at all -- it asks the resolver, which is the
    classifier every other conformance judgement in the fleet is already
    measured by. One source, so divergence becomes impossible rather than
    merely detectable.

    MEMBERSHIP IS DECIDED BY IDENTITY, NOT DEPTH. The dimension's own node
    carries dome_id == layer (`work` at sol_work/terra_logic/do.py); every
    member's dome_id differs. Nothing counts path separators.

    The legacy `_es` pass is gone: measured across all 47 mentspaces, the one
    surviving `sol_*_es` directory (ntent's orphan sol_trading_es) carries no
    `_meta.yaml`, so that pass had zero live subjects.

    A BAD SUBSTRATE ROOT NOW RAISES. Returning {} for "I could not look"
    is what made the original failure invisible: empty was indistinguishable
    from broken, and every caller read it as "no members". Empty must mean
    genuinely no members.

    Per-descriptor isolation is PRESERVED (sekker-anti red-team HIGH-2): one
    malformed meta.json skips that concept only. Those skips are still silent,
    which is a narrower version of the same blindness -- carried as owed work
    rather than fixed here, because changing a red-teamed property belongs in
    its own unit.
    """
    substrate_root = Path(substrate_root)
    if not substrate_root.is_dir():
        raise NotADirectoryError(
            f"discover_concepts: substrate root {substrate_root} is not a directory; "
            "refusing to return an empty registry that would read as 'no members'"
        )

    name = substrate_root.name
    layer = name[len("sol_"):] if name.startswith("sol_") else name
    mentspace_root = substrate_root.parent

    from .resolve import discover_dome_entrypoints

    # T13428 (2026-11-28, measured while checking adament's T13424 patches on noument's tree): a dimension's members
    # live under the dimension's own folder, so the resolver is asked for THAT folder, not for the whole mentspace.
    #   * Speed: the work umbrella spent 11.0 of 11.7 s here, discovering 1,969 entrypoints over 15,045 directories
    #     to keep 16. Scoped, the same 16 are found in about 0.1 s. Measured on noument, adament, clawent and sysent:
    #     identical members for work, mind, domain and bodig.
    #   * Correctness: a sister's sol_common and sol_atmos are links into the custodian's tree, and the mentspace walk
    #     does not follow links. So this function found ZERO members for her common and atmos dimensions (measured
    #     on adament, clawent and sysent: 0 and 0, against 28 and 4 scoped) -- T3164's defect, alive for every linked
    #     dimension. The scoped walk starts AT the link and finds them. NOT fixed here: `<dim>.list.domes` asks the
    #     resolver for the whole mentspace on its own, and clawent's common.list.domes still answers "Domes: 0".
    # The resolver keeps the logical path of a root (T1960), so the members stay the running ment's paths.
    registry: Dict[str, ConceptDescriptor] = {}
    for entry in discover_dome_entrypoints(mentspace_root, search_roots=[(substrate_root, True)]):
        if entry.status != "canonical":
            continue
        if entry.layer != layer:
            continue
        if entry.dome_id == layer:
            continue  # the dimension's own node -- container, not member
        if not entry.meta_path:
            continue
        meta = _read_meta_json(Path(entry.meta_path))
        if meta is None:
            continue
        try:
            concept = str(meta.get("concept") or entry.dome_id)
            fm_raw = meta.get("frontmatter_required", ()) or ()
            if not hasattr(fm_raw, "__iter__") or isinstance(fm_raw, (str, bytes, dict)):
                fm_required: tuple = ()
            else:
                fm_required = tuple(fm_raw)
            substrate_path = Path(entry.meta_path).parent.parent
            d = ConceptDescriptor(
                concept=concept,
                prefix=str(meta.get("prefix", "")),
                folder=str(meta.get("folder", "") or substrate_path.name),
                pattern=re.compile(str(meta.get("pattern", "")) or "(?!)"),
                template=str(meta.get("template", "")),
                description=str(meta.get("description", "")),
                extension=str(meta.get("extension", "")),
                frontmatter_required=fm_required,
                substrate_path=substrate_path,
                meta_path=Path(entry.meta_path),
            )
        except (TypeError, ValueError, KeyError, re.error):
            continue
        registry[concept] = d
    return registry


def resolve_dome_class(folder_name: str, substrate_path: "Optional[Path]" = None):
    """Resolve a dome's Sol<X> class from its folder.

    Legacy (d3 convention): sol_<X>_es folder → sol_<X>_do module → Sol<X> class,
    imported via sys.path (caller sets up sys.path).

    New-shape (J070): sol_<X> folder (no _es) → sol_<X>/do.py loaded by FILE PATH
    → Sol<X> class. do.py is a bare module (no package __init__), so substrate_path
    (the dome folder) must be provided; without it new-shape returns None. The
    legacy path is unchanged and substrate_path is ignored for it, so existing
    folder-name-only callers keep their exact behavior.

    Returns the dome class or None if not found.
    """
    if not folder_name.startswith("sol_"):
        return None
    # Legacy shape: sol_<X>_es → module sol_<X>_do via sys.path.
    if folder_name.endswith("_es"):
        base = folder_name[len("sol_"):-len("_es")]
        module_name = f"sol_{base}_do"
        expected_class = "Sol" + base.replace("_", " ").title().replace(" ", "")
        try:
            mod = importlib.import_module(module_name)
        except ImportError:
            return None
        cls = getattr(mod, expected_class, None)
        if cls is not None:
            return cls
        for attr in dir(mod):
            candidate = getattr(mod, attr, None)
            if (
                isinstance(candidate, type)
                and candidate.__name__.startswith("Sol")
                and candidate.__module__ == module_name
            ):
                return candidate
        return None
    # New-shape: sol_<X>/do.py loaded by file path (bare module, needs the folder).
    if substrate_path is None:
        return None
    base = folder_name[len("sol_"):]
    do_py = Path(substrate_path) / "do.py"
    if not do_py.is_file():
        return None
    expected_class = "Sol" + base.replace("_", " ").title().replace(" ", "")
    unique_mod = f"_j071_newshape_{base}"
    try:
        spec = importlib.util.spec_from_file_location(unique_mod, str(do_py))
        if spec is None or spec.loader is None:
            return None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception:
        return None
    cls = getattr(mod, expected_class, None)
    if cls is not None:
        return cls
    for attr in dir(mod):
        candidate = getattr(mod, attr, None)
        if (
            isinstance(candidate, type)
            and candidate.__name__.startswith("Sol")
            and getattr(candidate, "__module__", "") == unique_mod
        ):
            return candidate
    return None


class UmbrellaDomeMixin:
    """Mixin providing discovery + per-concept allocator wiring.

    Subclasses (SelfDome, WorkDome, custom umbrellas) call
    ``self._umbrella_init()`` from __init__ and
    ``self._umbrella_register_allocator_loop(...)`` from register_scenarios.

    Attributes set by _umbrella_init:
      self._umbrella_root: workspace root path
      self._substrate_root: substrate folder path (workspace_root / SUBSTRATE_ROOT)
      self._concepts: Dict[str, ConceptDescriptor]
    """

    SUBSTRATE_ROOT: str = ""

    def _umbrella_init(self, workspace_root: Optional[Path] = None) -> None:
        if not self.SUBSTRATE_ROOT:
            raise ValueError(
                f"{type(self).__name__} must set SUBSTRATE_ROOT (e.g. 'sol_work')"
            )
        self._umbrella_root = (workspace_root or self._resolve_workspace_root()).resolve()
        self._substrate_root = self._umbrella_root / self.SUBSTRATE_ROOT
        substrate_root_str = str(self._substrate_root)
        if substrate_root_str not in _sys.path:
            _sys.path.insert(0, substrate_root_str)
        self._concepts = discover_concepts(self._substrate_root)

    @classmethod
    def _resolve_workspace_root(cls) -> Path:
        """Default workspace root resolver from subclass module's __file__.

        T9545 s3: os.path.abspath, never resolve() -- canon logic reaches each ment through symlinks, so resolving the
        module's path named the custodian's tree for every invoker. The common/collective copy already did this."""
        import os as _os
        try:
            mod = _sys.modules[cls.__module__]
            return Path(_os.path.abspath(mod.__file__)).parent
        except (KeyError, TypeError, AttributeError):
            return Path.cwd().resolve()

    def umbrella_concepts(self) -> List[ConceptDescriptor]:
        return list(self._concepts.values())

    def umbrella_concept(self, name: str) -> Optional[ConceptDescriptor]:
        return self._concepts.get(name)

    @staticmethod
    def _umbrella_existing_max_id(desc: ConceptDescriptor) -> int:
        """Return max numeric id already present for a concept descriptor.

        Allocator state is advisory until reconciled against substrate bytes.
        This scan is the safety floor: do not report or allocate below the
        records already present in the sister's individual es.work data.
        """
        max_seen = 0
        if not desc.substrate_path.is_dir() or not desc.prefix:
            return max_seen
        token = re.compile(rf"{re.escape(desc.prefix)}(\d+)")
        for path in desc.substrate_path.iterdir():
            if not desc.pattern.match(path.name):
                continue
            match = token.search(path.name)
            if not match:
                continue
            try:
                max_seen = max(max_seen, int(match.group(1)))
            except ValueError:
                continue
        return max_seen

    @staticmethod
    def _umbrella_state_next_id(desc: ConceptDescriptor) -> int:
        """Read mutable allocator state; malformed or missing state is 1."""
        meta = desc.allocator_state_path
        if not meta.exists():
            return 1
        try:
            data = json.loads(meta.read_text(encoding="utf-8"))
            return max(1, int(data.get("next_id", 1)))
        except (OSError, TypeError, ValueError, json.JSONDecodeError):
            return 1

    def _umbrella_peek_next_id(self, desc: ConceptDescriptor) -> int:
        """Peek next safe id, reconciled against existing substrate records."""
        return max(
            self._umbrella_state_next_id(desc),
            self._umbrella_existing_max_id(desc) + 1,
            1,
        )

    def _umbrella_bump_id(self, desc: ConceptDescriptor) -> int:
        """Allocate next safe id and persist the following state."""
        allocated = self._umbrella_peek_next_id(desc)
        meta = desc.allocator_state_path
        data: Dict[str, Any] = {}
        if meta.exists():
            try:
                data = json.loads(meta.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                data = {}
        data["next_id"] = allocated + 1
        meta.parent.mkdir(parents=True, exist_ok=True)
        meta.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        return allocated

    def _umbrella_register_allocator_loop(self, handle_next_id, handle_bump_id) -> None:
        """Register <concept>.next and <concept>.bump for each discovered concept."""
        for desc in self.umbrella_concepts():
            cname = desc.concept

            def _make_next(c=desc):
                def _h(app):
                    cfg = getattr(app, "config", app)
                    try:
                        setattr(cfg, "concept", c.concept)
                    except Exception:
                        pass
                    return handle_next_id(app)
                return _h

            def _make_bump(c=desc):
                def _h(app):
                    cfg = getattr(app, "config", app)
                    try:
                        setattr(cfg, "concept", c.concept)
                    except Exception:
                        pass
                    return handle_bump_id(app)
                return _h

            self.add_scenario(
                f"{cname}.next", _make_next(desc),
                f"Next monotonic id for {cname} (peek)", read_only=True,
            )
            self.add_scenario(
                f"{cname}.bump", _make_bump(desc),
                f"Atomically allocate next {cname} id",
            )


def resolve_concept_path(workspace: Path, layer: str, concept: str) -> Optional[Path]:
    """Resolve <workspace>/<layer>/<concept> substrate path with canonical+legacy fallback.

    Per J043 (2026-05-13 operator decision): canonical sol_<concept>_es/ shape is
    fleet-shared. During fleet-wide migration both shapes coexist briefly per
    ment. This helper lets cross-sister scanners read sister substrate regardless
    of which migration step the sister has reached.

    T9545 (doment 02b0, her T076): the CURRENT layout comes first -- sol_<concept>/terra_data/records, where every
    dome keeps its records since the facet migration. Without it this returned None for 82 of 83 domes on noument's
    tree (measured 2026-10-25), while the common/collective copy, which sol_directives reads through, returned the
    records path. The older shapes stay as fallbacks.
    """
    current = workspace / layer / f"sol_{concept}" / "terra_data" / "records"
    canonical = workspace / layer / f"sol_{concept}_es"
    legacy = workspace / layer / concept
    if current.is_dir():
        return current
    if canonical.is_dir():
        return canonical
    if legacy.is_dir():
        return legacy
    return None


def is_concept_substrate_path(path_str: str, layer: str, concept: str) -> bool:
    """Test whether a path string refers to a <layer>/<concept> substrate.

    Recognizes both legacy (.../<layer>/<concept>/...) and canonical
    (.../<layer>/sol_<concept>_es/...) shapes. Used by filters/skip-checks
    that need to recognize substrate regardless of restructure state.

    T9545: also the current layout (.../<layer>/sol_<concept>/terra_data/records/...) and the pre-facet source folder
    (.../<layer>/sol_<concept>/records/...) the common/collective copy recognises, so delegating to this one narrows
    nothing.
    """
    markers = (
        f"/{layer}/sol_{concept}/terra_data/records/",
        f"/{layer}/sol_{concept}/records/",
        f"/{layer}/sol_{concept}_es/",
        f"/{layer}/{concept}/",
    )
    return any(m in path_str for m in markers)


def concepts_legacy_view(concept_dataclass, registry: Dict[str, ConceptDescriptor]):
    """Build a back-compat tuple matching legacy WORK_CONCEPTS / SELF_CONCEPTS shape.

    concept_dataclass is the existing dataclass (e.g. WorkConcept). Returns
    a tuple of instances populated from the discovery registry so consumers
    that imported `from sol_work_do import WORK_CONCEPTS` continue working
    without code changes during migration.
    """
    out = []
    for desc in registry.values():
        try:
            out.append(concept_dataclass(
                prefix=desc.prefix,
                concept=desc.concept,
                folder=desc.folder,
                pattern=desc.pattern,
                template=desc.template,
                description=desc.description,
                extension=desc.extension,
                frontmatter_required=desc.frontmatter_required,
            ))
        except TypeError:
            continue
    return tuple(out)

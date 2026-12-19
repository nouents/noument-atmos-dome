"""errors — re-homed from the dome runtime package (J179 A6, 2026-09-06).

W3 4.2 folded this module into dome/__init__.py to reach the contract's three-module count. That satisfied A1 and
broke A6 (class at most 3,000 lines; the fold took it to 5,294). The class does not depend on this block — measured,
not assumed: nothing here is referenced by the class body outside the block itself. So it lives with its owner, the
module count is unchanged, and the class gets its lines back.

The spelling `dome.errors` still resolves: the package registers this file under that name through its transitional
loader, and the binding is removed when the fleet walk of the old spelling is zero.
"""
"""dome.errors -- shared exception types for the dome inbox primitives.

T784: the external-origin transport guard lives in BOTH dome.inbox and
dome.watcher (self-contained for the dual by-value import contexts: `import
dome` via the bootstrap shim AND `import sol_domain.dome_pkg`). Each module
previously defined its OWN ExternalOriginInboxWriteError, so a caller catching
one module's class would miss the other's. This leaf module defines the class
ONCE so both modules import the SAME type (identity holds across them) without
coupling inbox<->watcher to each other.

Pure leaf: no imports from dome_pkg, no third-party deps -> safe under
`python -S` (the domepack by-value self-containment verify).
"""


class ExternalOriginInboxWriteError(PermissionError):
    """Raised when external-origin content attempts to write to a working-camera inbox.

    sekker C10: external-origin messages must never reach a working-camera
    (tool-capable) inbox. Writing there would let untrusted content be consumed
    by a full-tools session -- the core P047 invariant this guard protects.

    Attributes:
        agent_id: the recipient agent
        inbox_path: the resolved inbox path that was blocked
        working_camera_ids: list of working camera IDs found (evidence)
    """

    def __init__(self, agent_id: str, inbox_path: str, working_camera_ids: list):
        self.agent_id = agent_id
        self.inbox_path = inbox_path
        self.working_camera_ids = working_camera_ids
        super().__init__(
            f"C10: external-origin write blocked for agent '{agent_id}' "
            f"(inbox: {inbox_path}): agent has {len(working_camera_ids)} "
            f"working camera(s) registered -- external content must go to a "
            f"type:presence inbox only. Camera IDs: {working_camera_ids}"
        )

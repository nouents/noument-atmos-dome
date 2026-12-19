"""handlers — re-homed from the dome runtime package (J179 A6, 2026-09-06).

W3 4.2 folded this module into dome/__init__.py to reach the contract's three-module count. That satisfied A1 and
broke A6 (class at most 3,000 lines; the fold took it to 5,294). The class does not depend on this block — measured,
not assumed: nothing here is referenced by the class body outside the block itself. So it lives with its owner, the
module count is unchanged, and the class gets its lines back.

The spelling `dome.handlers` still resolves: the package registers this file under that name through its transitional
loader, and the binding is removed when the fleet walk of the old spelling is zero.
"""
"""DomeHandlers — the one canonical definition of the handlers->dome bridge.

Why this exists (2026-07-10, operator ruling during the N4977/T1042 session):
the fleet's domes carried TWO folk conventions for how a separate handlers
class references its owning dome (``self._dome`` in ~8 domes, ``self.dome``
in others), defined NOWHERE — pure copy-paste lineage. That unwritten rule
produced a live defect (an author guessed the wrong attribute; only the
scenario test caught it). An imitated convention with two variants is a
standing trap; the fix is a rule IN CODE, so the convention becomes
unnecessary rather than documented.

Contract:
- ``DomeHandlers.__init__(dome)`` stores the owning dome as ``self._dome``.
- The read-only ``dome`` property aliases it, so BOTH live access styles
  resolve on inheritors — existing code migrates without breakage.
- New handler classes SHOULD inherit this instead of hand-rolling
  ``__init__``; hand-rolled bridges are legacy the moment this landed.

First adopter: sol_work/sol_workflows SolWorkflowsHandlers.
Fleet adoption rides the domepack pack cut (single source, per-ment copies).
"""

from typing import Any


class DomeHandlers:
    """Base class for a dome's scenario-handlers object.

    Stores the owning dome instance once, under one canonical name, and
    serves it through both historical access styles.
    """

    def __init__(self, dome: Any) -> None:
        self._dome = dome

    @property
    def dome(self) -> Any:
        """The owning dome instance (alias of ``self._dome``)."""
        return self._dome

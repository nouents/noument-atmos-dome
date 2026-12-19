"""animent b610 (2026-10-12): validate_namespace_contract counted the framework's own "do" namespace as undeclared, so
namespace_contract.ok was false in every dome that declares its namespaces, and a real gap read as the same noise."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from dome import FRAMEWORK_NAMESPACES, Kernel  # noqa: E402


class _K(Kernel):
    def __init__(self, declared):
        super().__init__(name="b610")
        self._declared = declared

    def declared_dome_namespaces(self):
        return self._declared


def _k(declared, names):
    k = _K(declared)
    for n in names:
        k.add_scenario(n, lambda app: {"success": True}, n, read_only=True)
    return k


def test_b610_the_framework_namespace_alone_is_not_undeclared():
    c = _k(["anim"], ["anim.run", "do.scenarios", "do.list"]).validate_namespace_contract()
    assert c["ok"] is True and c["undeclared_scenario_namespaces"] == [] and "do" in FRAMEWORK_NAMESPACES


def test_b610_a_real_gap_still_reads_red():
    c = _k(["anim"], ["anim.run", "avatar.make", "do.scenarios"]).validate_namespace_contract()
    assert c["ok"] is False and c["undeclared_scenario_namespaces"] == ["avatar"]

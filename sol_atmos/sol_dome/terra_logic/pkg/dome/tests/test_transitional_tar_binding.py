"""J179 W2 3.2 transitional: a dome that still calls the tar surface WITHOUT subclassing TarDomeMixin keeps working.

The class carries no daemon (contract A5). channent's, gwent's and sysent's domes set tar_specs / call
ensure_tar_endpoints on the class today; until they add the mixin on their own signal, Dome.__getattr__ binds the
member from the owner's lib and says so once on stderr. A name that is not a tar member is a plain AttributeError
(the control: the transitional path must not turn every typo into a bound method).
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PKG))
from dome import DomainDome  # noqa: E402


class _LegacyTar:
    def __init__(self, **kwargs):
        self.kwargs = kwargs


class _LegacyDome(DomainDome):
    """The pre-3.2 consumer shape: class vars and calls on the class, no mixin."""
    dome_owner = "noument"
    tar_schedule_specs = {"legacy": {"seconds": 30}}

    def __init__(self):
        DomainDome.__init__(self, component_name="legacy")

    def get_tar_specs(self):
        return {"legacy": _LegacyTar}

    def register_scenarios(self, argx=None):
        self.register_tars()
        self.ensure_tar_endpoints()


def test_legacy_consumer_keeps_working_and_is_told(monkeypatch):
    err = io.StringIO()
    monkeypatch.setattr(sys, "stderr", err)
    d = _LegacyDome()
    d.register_scenarios()
    assert d.list_tars() == ["legacy"]
    assert "tar.list" in d._scenes and "legacy" in d._scenes
    assert d.tar_specs == {}                       # the class-var default, transitional
    assert "TarDomeMixin" in err.getvalue() and "_LegacyDome" in err.getvalue()


def test_a_foreign_missing_name_is_still_a_plain_attribute_error():
    d = _LegacyDome()
    with pytest.raises(AttributeError):
        d.no_such_member_anywhere
    assert not hasattr(d, "no_such_member_anywhere")

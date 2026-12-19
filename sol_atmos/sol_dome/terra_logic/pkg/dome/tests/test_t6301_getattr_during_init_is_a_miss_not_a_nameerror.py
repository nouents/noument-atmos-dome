"""T6301 (sysent c1e6, 2026-09-29): the dome package is re-import safe.

With 'dome' evicted from sys.modules and imported again in the same process, an attribute miss during the re-import's
own initialization reaches the module-level __getattr__ (dome/__init__.py:198) before _a6_name (defined further down)
exists, and raised NameError('_a6_name') instead of AttributeError (sysent's test_host_audit, 2026-09-29). Pinned:
while _a6_name is not yet defined, an unknown attribute is a plain miss -- AttributeError, which hasattr and getattr
with a default understand.
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest

_PKG = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_PKG))
dome = importlib.import_module("dome")


def test_an_unknown_attribute_while_a6_is_undefined_raises_attribute_error(monkeypatch):
    monkeypatch.delitem(dome.__dict__, "_a6_name")          # the module as it stands mid-initialization
    with pytest.raises(AttributeError):
        dome.__getattr__("no_such_name_t6301")
    assert getattr(dome, "no_such_name_t6301", "default") == "default"


def test_an_unknown_attribute_once_initialized_is_still_an_attribute_error():
    with pytest.raises(AttributeError):
        dome.__getattr__("no_such_name_t6301")

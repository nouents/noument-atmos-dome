"""The canon grammar (ONT372), read for every dome outside canon: canon_grammar.yaml, asked and never restated.

A site that parses a dimension or a dome name composes `name("dimension")` or `name("dome_parse")` into its own
pattern. This module reads the file as data and imports no canon code, so a dome that uses it gains no import
across a dome boundary. The file is found from this package's own mentspace (every ment's sol_common is canon).
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Dict

_REL = ("sol_common", "sol_canon", "terra_logic", "lib", "grammar", "canon_grammar.yaml")


def grammar_path() -> Path:
    here = Path(__file__).resolve()
    for base in here.parents:
        candidate = base.joinpath(*_REL)
        if candidate.is_file():
            return candidate
    raise RuntimeError("canon grammar not found above " + str(here) + ": " + "/".join(_REL))


@lru_cache(maxsize=1)
def statement() -> Dict[str, Any]:
    import yaml
    data = yaml.safe_load(grammar_path().read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema") != "canon.grammar.v1":
        raise RuntimeError(f"{grammar_path()} is not a canon.grammar.v1 statement")
    return data


def name(key: str) -> str:
    """One name's pattern fragment or literal. Raises KeyError naming the key the grammar does not hold."""
    row = (statement().get("names") or {}).get(key)
    value = (row or {}).get("pattern", (row or {}).get("literal")) if isinstance(row, dict) else None
    if not isinstance(value, str) or not value:
        raise KeyError(f"canon grammar holds no name {key!r}")
    return value


@lru_cache(maxsize=1)
def dimensions() -> tuple:
    """The dimensions that exist, from the canon matrix's `dimensions` key: the grammar says a dimension's members
    are the matrix's (names.dimension.members_from) and holds no list of its own."""
    import yaml
    source = str((statement().get("names") or {}).get("dimension", {}).get("members_from") or "")
    if source != "matrix.dimensions":
        raise RuntimeError(f"canon grammar names.dimension.members_from is {source!r}, not matrix.dimensions")
    path = grammar_path().parents[1] / "matrix" / "canon_matrix.yaml"
    dims = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("dimensions")
    if not isinstance(dims, list) or not dims:
        raise RuntimeError(f"{path} declares no dimensions")
    return tuple(sorted(str(d) for d in dims if str(d) != "root"))


def dimension_alternation() -> str:
    """The existing dimensions as one regex alternation without its group, e.g. to compose `(?:...)/<dome>`."""
    return "|".join(dimensions())


# --- the plain reading (T14174): for a site that runs with no YAML parser ------------------------------------
# A guard hook runs on every tool use under an interpreter that may hold no yaml module. It still READS the
# statement: these two functions read the same two files with the standard library alone. They understand exactly
# the shape the files hold (a name's `pattern:` or `literal:` line under its key; the matrix's top-level
# `dimensions:` block list) and raise on anything else. tests/test_canon_formalized.py holds each equal to the
# YAML reading for every name, so a file whose shape outgrows this reader is red there, not silently misread.

def plain_name(key: str) -> str:
    inside_names, inside_key = False, False
    for raw in grammar_path().read_text(encoding="utf-8").splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if indent == 0:
            inside_names, inside_key = raw.rstrip() == "names:", False
            continue
        if not inside_names:
            continue
        if indent == 2:
            inside_key = raw.strip() == key + ":"
            continue
        if inside_key and indent == 4:
            field, _, value = raw.strip().partition(":")
            if field in ("pattern", "literal"):
                value = value.strip()
                if len(value) >= 2 and value[0] == value[-1] == "'":
                    value = value[1:-1].replace("''", "'")
                if value:
                    return value
    raise KeyError(f"canon grammar holds no name {key!r} (plain reading)")


def plain_dimensions() -> tuple:
    path = grammar_path().parents[1] / "matrix" / "canon_matrix.yaml"
    out, inside = [], False
    for raw in path.read_text(encoding="utf-8").splitlines():
        if raw.rstrip() == "dimensions:":
            inside = True
            continue
        if inside:
            if raw.startswith("- "):
                out.append(raw[2:].strip())
                continue
            if raw.strip() and not raw.lstrip().startswith("#"):
                break
    if not out:
        raise RuntimeError(f"{path} declares no dimensions (plain reading)")
    return tuple(sorted(d for d in out if d != "root"))

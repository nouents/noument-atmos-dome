"""Transitional home for runtime modules that were never the minimum runtime (J179 W3 4.2).

The dome package appends this directory to its own __path__, so `from dome.<name> import X` still resolves
while consumers repoint. Each file here is a candidate for its real owner; bootstrap serves this dome's own lib.

Retired 2026-09-26 (T5826 s004, register class T8): sol_tars, sol_platformer and sol_scenier_mcp_adapter. Their
consumers had repointed -- no import, and no reference by name, anywhere in the fleet's live code -- and their sol_
prefix is reserved for dome names (operator ruling 2026-09-03, T3110 Class B). git history keeps them.
"""

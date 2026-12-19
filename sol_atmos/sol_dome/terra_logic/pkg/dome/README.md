# `dome` framework product

Purpose: fixed-name source product for the shared `dome` Python package. The
source lives at `sol_atmos/sol_domepack/terra_logic/pkg/dome/`; sealed DOME-PKG payloads
preserve that import-name layout as `dome/`.

## Writers

- Doment framework maintainers.
- Explicit J010/P010 framework migration tasks.

## Readers

- Dome scripts that import `dome`.
- `sol_atmos/sol_domepack/terra_logic/do.py`, which composes the product into DOME-PKG.
- The xsol packager, which bundles the same product into a self-contained
  launcher instance.

## Canonical Route

`sol_domain/dome_pkg/` and the `_dome_bootstrap` finder shim are retired.
Per-member deployment materializes
`_runtime/domepack/<DOME-PKG-id>/dome/`; its parent directory is the Python
import root. The canonical source product remains
`sol_atmos/sol_domepack/terra_logic/pkg/dome/`.

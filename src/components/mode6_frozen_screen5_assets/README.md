# Frozen SCREEN 5 / plasma legacy assets

This directory contains **canonical build inputs**, not disposable build output.

The current v2.98 ROM still uses the preserved SCREEN 5 base/delta payload and the
64 KiB physical plasma source. The old extraction scripts reconstructed these files
from a historical v2.52G ROM; because that ROM is not a current clean-source input,
those scripts are not accepted as part of the current deterministic build.

The extraction scripts and their historical report are preserved under:

`history/msx_source_variants/mode6_legacy_extractors/`

The current builder consumes the files in this directory directly and the final ROM
SHA-256 protects them. If these assets are later normalized into a true source-level
generator, move this frozen payload to `history/` and make that generator the current
owner.

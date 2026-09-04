# WebMSX compatibility notes

The current branch includes fixes for artifacts that did not reproduce the same way in openMSX. These are source fixes, not emulator-specific ROM patches.

## v2.94 — checkerboard/diamond family

The transition path was hardened against stale sprite-table interpretation that manifested as vertical artifacts in WebMSX during later SCREEN 5 / SCREEN 2 scene changes.

## v2.95 → v2.96 — devil/head transition

v2.95 attempted to terminate the sprite list but wrote the terminator to the wrong physical VRAM address. With the active R#5=`$3E` and R#11=`$02`, WebMSX's SCREEN 2 sprite path reads the sprite attribute table at:

```text
physical VRAM $11F00
```

v2.96 writes `$D0` at `$11F00`, then restores CPU VRAM page 5 before the head-only renderer continues. Writing `$15F00` merely moved the visible artifact and is rejected.

## Current rule

Do not remove these writes because openMSX appears tolerant. The accepted branch must remain valid in both emulator behaviors and, where possible, on real V9938 hardware.

Historical handovers and validation reports for these fixes are in:

```text
history/handovers/HANDOVER_V294_WEBMSX_G2_SAT.md
history/handovers/HANDOVER_V295_WEBMSX_DEVIL_G2_SAT.md
history/handovers/HANDOVER_V296_WEBMSX_DEVIL_G2_SAT_ADDRFIX.md
history/reports/
```

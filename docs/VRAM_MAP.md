# VRAM ownership and transition rules

VRAM bugs are especially easy to hide in openMSX and expose in WebMSX, so treat VRAM state as an explicit scene contract.

## General principles

- A scene must not assume the previous scene left sprite tables, VDP page selection or R#14 in a harmless state.
- If a following mode can interpret stale VRAM as sprite metadata, explicitly terminate/clear the relevant table.
- Restore the CPU VRAM page/register state expected by the renderer after compatibility writes.
- Hidden-page preloads must not overlap the visible page or high-VRAM data still being consumed by the current scene.

## Current late-sequence use

### SCREEN 5 ball/devil → SCREEN 2 head transition

The accepted WebMSX fix explicitly writes the sprite-list terminator at physical VRAM `$11F00` for the SCREEN 2 sprite-mode path, then restores the expected CPU VRAM page before continuing. The earlier wrong `$15F00` write only moved the artifact.

### SCREEN 2 head-only zoom → SCREEN 8 colour wave

The SCREEN 8 image is staged at physical VRAM `$00000`–`$0FFFF` while the unchanged head-only zoom continues using its high SCREEN 2 VRAM data. The transition to SCREEN 8 happens only after the head zoom reaches its established synchronization point.

### Late SCREEN 5 3D Sinus/Jelly

The two source pictures are normal 256×212 SCREEN 5 images. v2.98 uses page 0 as an immutable Jellypic source and rebuilds page 1 with clipped HMMM bands for the elastic settle. The work page is cleared with HMMV to prevent wrap/smear.

### SCREEN 1 city

The city renderer owns the display after the late SCREEN 5 bridge. Do not leave SCREEN 5-specific page-flip/sprite assumptions active across the handoff.

## WebMSX discipline

When a problem appears only in WebMSX, first inspect:

1. R#2 / display page;
2. R#5 and R#11 sprite attribute table address;
3. R#14 CPU VRAM page;
4. stale sprite terminators/data;
5. mode-switch timing relative to VBlank;
6. whether a hidden-page preload really lies outside all currently interpreted tables.

See `docs/WEBMSX_COMPAT.md` for the accepted fixes already in the current branch.

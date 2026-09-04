# PANIC v2.51C source recovery

Banks 22-26 are rebuilt from source assets, not copied from any historical ROM.

Inputs:
- `input/screen2_static_blob.bin` — legal GRAPHIC2 pattern/colour dictionary.
- `input/screen2_palette.bin` — 16-colour MSX palette used to score dictionary matches.
- `input/logical_frames_256x192.bin` — retained logical source frames from the accepted Phase-J/TROLL source pipeline; only the final frame is used as the full ape source.
- `source/SHUTDOWN.C` — original Second Reality PANIC source reference for the squash recurrence.

`generate_panic251c.py` implements the PANIC portion of the retained v2.51C builder without reading a base ROM. It creates ten squash frames, 34 shrinking-line frames and the final dot as 768-byte GRAPHIC2 name tables, then packs them ten-per-bank into banks 22-26 with FF padding.

Every generated full bank is checked indirectly by the final clean-ROM SHA gate. During recovery they were additionally compared byte-for-byte with v2.52ZS/v0.6; all five matched exactly.

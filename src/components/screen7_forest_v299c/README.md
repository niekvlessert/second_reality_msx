# v2.99C SCREEN 7 forest integration

This component contains the accepted SCREEN 7 forest integration for the v2.99C line.

## Behaviour

- readable 4x2 full-text forest scroller;
- original PC scroll rate;
- 20 fps visual scheduler;
- SCREEN 7 bitmap page 1, leaving the next SCREEN 5 scene page intact;
- normal MUSIC1 cadence (`R#9=$80`);
- `R#15=0` restored before interrupts;
- canonical 32 KiB ball/devil SCREEN 5 page preserved/preloaded before the forest;
- exact SCREEN 5 register contract restored at the transition;
- physical bank 765 remains untouched.

## Source composition

The forest stream and the small controller/transition changes are stored as deterministic source-side component slices under `overlay_slices/`. `buildsys/rom_builder.py` composes them only after the normal v2.98 semantic components have been built. Every slice has a SHA-256 preimage assertion in `manifest.json`; if any earlier component grows into or changes an owned range, the build fails instead of silently corrupting another scene.

This is **not** a post-build ROM patcher and does not read the v2.98 known-good ROM as an input. The known-good ROMs under `reference/known_good/` are validation references only.

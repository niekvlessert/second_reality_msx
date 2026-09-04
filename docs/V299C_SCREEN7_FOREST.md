# v2.99C SCREEN 7 forest

The accepted forest implementation uses SCREEN 7 bitmap page 1. Page 0 is deliberately not used for the forest because the following SCREEN 5 bouncing-ball/devil effect requires its canonical 32 KiB physical VRAM page to survive the transition.

Runtime contracts:

- NEO-8 mapper;
- forest reveal only after the complete seed has been prepared;
- 20 displayed updates/s;
- original PC source-column scroll rate;
- VDP `R#9=$80` to preserve the demo MUSIC1 interrupt cadence;
- VDP `R#15=0` before `EI`;
- canonical SCREEN 5 transition registers restored before entering the existing ball/devil controller;
- bank 765 is not an allocation target.

`src/components/screen7_forest_v299c/manifest.json` records every ROM range owned by this integration and the expected preimage hash. This makes later source growth fail loudly on collision.

## v2.99D late-scene interaction

The forest storage allocator reused bank 766 offsets `$0001..$0919` because the v2.98 ROM bytes there are all `$FF`. They are nevertheless semantically live: they encode black pixels in rows 64..82 of the later SCREEN 5 3D Sinus source bitmap. v2.99D therefore keeps the accepted forest bytes unchanged and restores that exact black VRAM area while SCREEN 5 is blanked before the sinus page is displayed. Do not treat visually-black bitmap payload as reclaimable solely because its stored bytes equal the ROM blank-fill value.

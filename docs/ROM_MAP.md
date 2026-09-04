# ROM / mapper map

## Format

- Total image: **8 MiB**.
- Physical banks: **1024**.
- Bank size: **8192 bytes**.
- Unowned bytes begin as `$FF`.
- The top-level composer writes only source-owned regions and performs explicit collision/blank-space checks at many overlays.

The complete physical layout is intentionally generated from source rather than maintained as a second hand-edited linker map. `buildsys/rom_builder.py`, component manifests and generated manifests are authoritative.

## High-value fixed ownership

| Bank(s) | Owner / purpose |
|---:|---|
| 0 | `core_kernel` fixed kernel; hard-checked against later modification. |
| 1 | Current ending controller. Historically blank after the obsolete cold-start checkerboard was retired. |
| 6 | Kernel VDP literal preload. |
| 20 | Shared runtime/dispatcher fragments. |
| 27 | Scene controller. |
| 28 | Lens controller plus other composed ownership. |
| 40–41 | SCREEN 2 lens dictionaries; bank 41 also has controller/data tail ownership. |
| 42–43 | Current late-sequence transition/head runtime. |
| 46–47 | DOTS dictionaries/runtime/tables. |
| 140–142 | SCREEN 8 colour-wave: 128 independent PackBits chunks + records; three physical banks. |
| 144–147 | Reclaimed late-effect banks holding the first SCREEN 2 plasma ZX0 frame fragments. |
| 220 | Resident scene runtime plus late-sequence gate. |
| 239 | Scene resources. |
| 245 | Resident runtime/hook composition. |
| 251–252 | Final preload stream. |
| 255 | Final/opening resources. |
| 256 | Resident runtime, compact stream selectors and ending music-loop patch. |
| 379 | Current SCREEN 1 city controller. |
| 394–411 | Late Skaven/MoonSound PCM/header material. |
| 427–432 | Late Skaven city-synchronized stream banks. |
| 669–686 | **Released in v2.99K** by SCREEN 1 city compaction; kept `$FF` and available for future source-owned effects. |
| 695 | Shared late sequence controller: RAYS audio preload, SCREEN 2 plasma, Jellypic and city handoff. Forest overlay begins at the certified later offset. |
| 765–768 | Reclaimed late-effect space holding remaining SCREEN 2 plasma ZX0 frame fragments; bank 766/768 have protected forest slices/capacity limits. |
| 769–771 | Jellypic PackBits chunks; unused tails in 769/770 also hold the plasma SCREEN 2 pattern/colour dictionaries. |
| 953–1007 | Current devil/head tail delta banks. |

Many other banks are owned by compacted streams, intro/U2A/PAM, city data, ending fragments and reclaimed historical regions. Do not select a “visually empty” bank by inspection alone.

## How to claim ROM space safely

1. Identify the component that logically owns the new resource.
2. Inspect its source manifest and the current composer placement.
3. Prefer a component-owned/reclaimed range instead of adding an unrelated global bank.
4. Keep the composer's `$FF` collision assertion for the new placement.
5. Run a strict full build and current validator.
6. Re-run scene ownership/audit tooling if the change materially alters bank liveness.

Historical bank audits are retained under `history/design_notes/`; they are useful evidence but not a substitute for the current source build.

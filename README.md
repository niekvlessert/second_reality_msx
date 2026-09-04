# Second Reality MSX2 / V9938 — v2.99K

Source tree for the MSX2/V9938 port of **Second Reality**. The current reference build is **v2.99K** and emits both an 8 MiB **NEO-8** ROM and an 8 KiB-bank **ASCII-EX8 / ASCII-X8** export from the same source build.

v2.99K keeps the mapper-safe v2.99J late sequence and compacts the 901-frame **SCREEN 1 wireframe city** without dropping frames: compact delta4 run headers, record deduplication and 3-byte packed frame pointers reduce the city from 152 to 134 data banks.

The project is intentionally organized so that a new MSX/Z80 programmer can separate **current code**, **build infrastructure**, **reference material**, and **historical experiments** immediately.

## Start here

1. Read [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).
2. Use [`docs/SCENES.md`](docs/SCENES.md) to locate the effect you want to modify.
3. Read [`docs/BUILDING.md`](docs/BUILDING.md) before changing generated assets.
4. Check [`docs/ROM_MAP.md`](docs/ROM_MAP.md), [`docs/RAM_MAP.md`](docs/RAM_MAP.md) and [`docs/VRAM_MAP.md`](docs/VRAM_MAP.md) before claiming new storage.
5. For emulator-specific work, read [`docs/WEBMSX_COMPAT.md`](docs/WEBMSX_COMPAT.md).

## Build

```sh
./build.sh
```

`build.sh` creates `build/`, `.buildcache/` and `dist/` locally, builds the ROM, then runs the current validator. Those directories are deliberately not part of the source package.

For a strict regeneration of all current generators:

```sh
python3 build.py --rebuild-all
python3 tests/validate_current.py
```

The expected ROMs are:

```text
SECOND_REALITY_V9938_v2.99K_NEO8.rom
SHA-256 3cbbe0647d2f00c517be10e62928e3c55a17b64586c6c2f0c0f936762384f7ac

SECOND_REALITY_V9938_v2.99K_ASCIIEX8_8KB.rom
SHA-256 8154cc3ff8174bbecb9e423006e577684442fe73859dc400369a79ce21eaaa6d
```

A known-good copy is retained under `reference/known_good/` **only for byte-for-byte verification**. It is never an input to `build.py`.



## v2.99K compact SCREEN 1 city

- Keeps all **901** precomputed SCREEN 1 frames and the existing city/music cadence.
- Changes the delta merge gap from 4 to 2 bytes, reducing unnecessary VRAM payload.
- Replaces the two-byte `gap + length` run header with a compact nibble header plus extensions only when required.
- Deduplicates byte-identical frame records before bank packing.
- Packs each frame pointer into **3 bytes** (`bank10 + offset13`) instead of 4.
- City record payload is **1,088,934 bytes** after deduplication; offline reconstruction is **901/901 byte-exact**.
- City data allocation drops from **152 to 134 × 8 KiB banks**, releasing banks **669–686**: **18 banks / 144 KiB**.
- Inherits the v2.99J colour-wave → RAYS → SCREEN 2 plasma → woman/beast → city fixes unchanged.

## v2.99J mapper-safe colour-wave and SCREEN 2 plasma

- Fixes the compressed SCREEN 8 colour-wave preload by using 128 bounded 512-byte chunks and a RAM helper outside live scene state.
- Replaces the late SCREEN 5 sinus effect with the PC-like SCREEN 2 plasma: 164 selected 32x24 name-table frames, independently ZX0-compressed and presented at MUSIC1 cadence.
- Hidden-preloads the plasma SCREEN 2 dictionaries during RAYS so the visible transition does not perform a large VRAM burst.
- Makes all nested mapped-ROM/VRAM RAM helpers return with IRQs disabled; the outer runtime alone re-enables interrupts, preventing scene-dispatch re-entrancy.
- Keeps woman/beast as a bounded 14-chunk PackBits preload followed by R#23 spring + palette fade.
- Runtime-verified through colour-wave → RAYS → plasma → woman/beast → SCREEN 1 city with normal MUSIC1 cadence.
- Adds generated `docs/SCENE_IMPLEMENTATION_MAP.md` with rendering strategy, SCREEN mode and ROM footprint per scene.

## v2.99F smooth woman/beast entrance

- Replaces the low-FPS full-page HMMM jelly deformation with a 32-frame V9938 R#23 vertical spring. The bitmap remains static in VRAM; only the display origin moves once per MUSIC1/VBlank tick.
- Starts 30 pixels below the final position, overshoots 6 pixels upward, then damps to R#23=0 in about 0.6 seconds.
- Adds an 8-step palette fade during the first 14 animation ticks.
- Clears only SCREEN 5 page-0 rows 212..255 before display so vertical wrap is guaranteed black.
- Runtime verified on openMSX 21.0 with a Philips NMS8250/V9938; source-only build, no ROM patching.

## v2.99E late SCREEN 5 fix

- Preserves the validated 0..15 woman/beast animation phase across the page-1 clear. v2.99D accidentally reused the HMMV command byte `$C0` as a phase index after `clear_page1`, causing out-of-range reads from the jelly run table and the tiled/black-block corruption seen on hardware.
- Retains the v2.99D plasma-black repair and bounded 16-phase entrance unchanged.

## v2.99D late SCREEN 5 fixes

- Restores the black SCREEN 5 rows that overlap the v2.99C forest storage in ROM bank 766 before the 3D Sinus/plasma page is enabled.
- Uses 16 sampled woman/beast jelly phases across the same ~64 MUSIC1 ticks. If a VDP redraw runs late, the controller renders the current phase directly rather than replaying stale intermediate phases.
- The resulting ROM differs from v2.99C only in physical bank 695 (the source-generated late SCREEN 5 controller).

## v2.99C SCREEN 7 forest

The forest scroller is now SCREEN 7 on bitmap page 1, with the accepted readable 4x2 full-text rendering at the original scroll rate and 20 fps. The following SCREEN 5 bouncing-ball/devil scene keeps its canonical 32 KiB VRAM page and register state. See `src/components/screen7_forest_v299c/README.md`.

### Incremental build cache

The build uses `.buildcache/` with content hashes. Component signatures include semantic source/tool inputs only; accepted output SHA values and output filenames in `config/build_config.json` do **not** invalidate scene generators. Re-running `./build.sh` therefore reuses unchanged generators even after final ROM hashes are pinned. Use `python3 build.py --rebuild-all` only when a full regeneration is explicitly required.

## Directory layout

```text
.
├── build.py                 developer build entry point
├── build.sh                 build + current validation
├── buildsys/                ROM composition/linking code
├── config/                  current build/component metadata
├── docs/                    programmer-facing architecture documentation
├── src/
│   ├── components/          current canonical MSX implementation
│   └── lineage/             historical fragments still required by current build
├── tests/                   current validation only
├── tools/                   current build/development tools
├── reference/
│   ├── original_pc_source/  extracted Future Crew source/reference tree
│   └── known_good/          current verification ROMs
└── history/
    ├── msx_source_variants/ retired MSX implementations
    ├── lineage/             complete older source lineage
    ├── tools/               historical validators/audits
    ├── handovers/           version handover notes
    ├── reports/             historical validation reports
    └── design_notes/        earlier cleanup/recovery documentation
```

## Important rules

- **No ROM patching.** Changes belong in source/generators and are composed by `build.py`.
- `build/`, `dist/`, `.buildcache/`, `generated/`, logs and Python caches are disposable products and are ignored.
- `src/components/u2e/frozen_payload/` is the one intentional exception: it is a named **canonical legacy input**, not a build-output directory. See its `FROZEN_PAYLOAD.md`.
- Current component directory names do not encode old release numbers. Versioned experiments live in `history/`.
- Programmer-facing MSX display documentation uses normal **SCREEN n** terminology.

See [`CHANGELOG.md`](CHANGELOG.md) for recent accepted changes and `history/` for the deeper development lineage.

## Dual mapper export (v2.99I)

`python3 build.py` now emits both the canonical 8 MiB NEO-8 ROM and an 8 KiB extended-ASCII export (`ASCII-EX8`, project alias `ASCII-X8`). The runtime already uses the compatible 16-bit register pairs `$6000/$6001` and `$6800/$6801`, so no scene data is relocated and no mapper hot path is made slower. The ASCII-EX8 image differs only in the non-executed 8-byte mapper identity at ROM offset `$0010`.

Grauw's published ASCII-X hardware is currently ASCII16-X; the 8 KiB format used by this export follows the established ASCII-EX8 16-bit-register convention. openMSX 21 does not emulate ASCII-EX8 directly.

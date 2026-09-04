# Changelog

This file records only the recent accepted/current line. Detailed intermediate experiments are preserved under `history/handovers/`, `history/reports/`, and `history/msx_source_variants/`.

## v2.99K — current

- Compacted the 901-frame SCREEN 1 Future Crew city without removing or resampling frames.
- `MERGE_GAP` reduced from 4 to 2; compact delta4 nibble headers replace the old gap8/len8 pair.
- Byte-identical city records are stored once; frame 0/1 and the repeated no-change record share ROM locations.
- Frame table is packed from 4 bytes/frame to 3 bytes/frame (`bank10 + offset13`).
- Offline reconstruction remains **901/901 byte-exact**.
- City data banks drop from **152 to 134**, releasing **18 × 8 KiB = 144 KiB** (physical banks 669–686) for future effects.
- City unique record data: **1,088,934 bytes**; pointer table: **2,703 bytes**.
- Final NEO-8 SHA-256: `3cbbe0647d2f00c517be10e62928e3c55a17b64586c6c2f0c0f936762384f7ac`.
- Final ASCII-EX8 SHA-256: `8154cc3ff8174bbecb9e423006e577684442fe73859dc400369a79ce21eaaa6d`.

## v2.99J

- Fixed mapper/interrupt re-entrancy in the compressed late-sequence RAM helpers; nested helpers now return with IRQs disabled and the outer runtime owns the final `EI`.
- SCREEN 8 colour-wave preload is split into 128 independent 512-byte chunks and uses a RAM helper outside live scene state.
- Replaced the retired late SCREEN 5 sinus with the PC-like SCREEN 2 precomputed/ZX0 plasma: 164 selected frames, 56,031 bytes compressed frame stream, hidden dictionary preload during RAYS.
- Woman/beast uses 14 bounded ~2 KiB PackBits chunks into hidden SCREEN 5 page 1, followed by the existing R#23 spring and palette fade.
- Verified the critical route in openMSX: colour-wave → RAYS → plasma → woman/beast → SCREEN 1 city; MUSIC1 remains at normal cadence through plasma.
- Added generated `docs/SCENE_IMPLEMENTATION_MAP.md` with per-scene rendering approach, SCREEN mode, code/assets size and physical ROM allocation.
- Build cache no longer hashes post-build output metadata from `config/build_config.json`; pinning accepted ROM hashes no longer rebuilds U2E or other unchanged semantic generators.
- Final NEO-8 SHA-256: `5568777ba9ae09d5b5a331a3d995f32b275987dd99524dde8e1aa99ca821febb`.
- Final ASCII-EX8 SHA-256: `b14f7945d0e61cc24f84bbd033d56c186f8242958553e34756f616b61860eb2d`.

## v2.99I
- Build now emits NEO-8 and 8 KiB extended-ASCII (ASCII-EX8 / ASCII-X8) ROMs from one source build.
- Added `tools/export_ascii_ex8.py` with deterministic identity-only conversion and mapper-register audit.
- NEO-8 runtime bytes remain unchanged from v2.99H.

## v2.99G

- Replaces the woman/beast full-page HMMM deformation with a 32-frame V9938 R#23 spring, updated once per MUSIC1/VBlank tick.
- Adds an 8-stage palette fade and clears page-0 rows 212..255 once to make vertical wrap black.
- Removes the obsolete jelly HMMM redraw engine/table; late controller shrinks from 5194 to 4883 bytes.
- Runtime-verified on openMSX 21.0 / Philips NMS8250 V9938.
- Source-only build; no ROM post-patching.
- Expected ROM SHA-256: `0276bc69b74648b8219f44e3c0c1250f6678ad1d9b4347393f3aeeb37233c568`.

## v2.99E

- Fixes the woman/beast animation table index corruption: `render_jelly_phase_a` now preserves the phase in `A` across `clear_page1`; previously the clear returned `$C0`, indexing far beyond `jelly_run_table` and feeding arbitrary controller bytes to the VDP command engine.
- Retains v2.99D plasma repair and animation timing.
- Source-only build; no ROM post-patching.
- Expected ROM SHA-256: `30d4ca41a284551edbfc92f0ee59e82e7294566949cde7c1a11c1cec2d3fb3b7`.

## v2.99D

- Fixes coloured dots above the late 3D Sinus/plasma field after the SCREEN 7 forest integration. The forest stores data in an all-`FF` ROM prefix that is semantically black SCREEN 5 bitmap data; the late controller now restores those rows in VRAM while SCREEN 5 is blanked.
- Reworks the woman/beast elastic entrance to 16 sampled phases over the same ~64 MUSIC1 ticks and skips directly to the current phase when VDP work runs late. This prevents stale animation frames from consuming the scene dwell window.
- Source-only build; no ROM post-patching.
- Expected ROM SHA-256: `cc12763d704ceee5fcbf0c53cbc60dd7c3f6e057067ce0d11a929b45e5f98610`.

## v2.99C

- Replaced the old forest effect with the accepted SCREEN 7 page-1 scroller.
- Full original text, readable 4x2 rendering, original PC scroll speed and 20 fps target.
- Restored normal MUSIC1 cadence (`R#9=$80`) and safe `R#15=0` interrupt acknowledgement.
- Preserved the canonical 32 KiB SCREEN 5 bouncing-ball/devil VRAM page across the forest.
- Restored the exact SCREEN 5 VDP register contract at the handoff.
- Bank 765 remains protected.
- Expected ROM SHA-256: `0f0c39bd8098870adb4ae1d3e4bc65c97afd4b07e5cf639dd34ba1c79eba58da`.

## v2.98


- Removed the visible white left border from the late woman/beast picture by changing the source crop to X=72.
- Replaced the rigid picture motion with an 8-band, 32-phase damped elastic settle on SCREEN 5.
- Retains all v2.97/v2.96/v2.94 fixes.
- Expected ROM SHA-256: `d3e82f79746dacaab563556db56a7819e08bf0955e5a371f19cabd20eec45c6f`.

## v2.97

- Fixed the intro `Additional Design / Abyss / Gore` final-credit latch so the text cannot fade back in after being hidden.

## v2.96

- Corrected the WebMSX devil/head SCREEN 2 sprite attribute table terminator address to physical VRAM `$11F00`.

## v2.95

- Initial WebMSX devil/head sprite-table workaround; superseded by v2.96.

## v2.94

- Added the WebMSX-safe sprite-table handling for the checkerboard/diamond transition path.

# Scene map

This is the programmer-facing map from visible effects to current source. The **Video mode** column intentionally uses only normal MSX `SCREEN n` terminology. For rendering strategy and measured code/assets/physical-ROM sizes, see the generated [`SCENE_IMPLEMENTATION_MAP.md`](SCENE_IMPLEMENTATION_MAP.md).

| Sequence / effect | Video mode | Current source | Important ROM ownership / notes |
|---|---|---|---|
| ALKU intro, text/floor and U2A spaceship | SCREEN 5 | `src/components/intro_alku_u2a/` | Runtime/assets span reclaimed and high NEO-8 banks; generated manifest is authoritative after build. |
| PAM/Future Crew intro material | SCREEN 5 | `src/components/intro_alku_u2a/` | Integrated with the intro runtime; do not treat it as a separate old intro branch. |
| Forest effect | SCREEN 2 | `src/components/forest_screen2/` | Static dictionaries plus stream banks. |
| Lens/head dictionaries and controller | SCREEN 2 | `src/components/lens_static_screen2/`, `src/components/lens_bounce_palette_screen2/`, `src/components/bank28_lens_controller/` | Shared with the late ball/devil → head-only transition. |
| Checkerboard / diamond / bouncing ball + devil | SCREEN 5 | `src/components/mode6_frozen_screen5_assets/`, `src/components/runtime_late_sequence/` | WebMSX sprite-table handling is part of this transition family. |
| Devil/head tail and head-only zoom | SCREEN 2 | `src/components/deviltail/`, `src/components/runtime_late_sequence/` | Head-only zoom remains unchanged by the SCREEN 8 colour-wave conversion. |
| Colour wave | SCREEN 8 | `src/components/screen8_colorwave/`, `src/components/runtime_late_sequence/` | Canonical V9938 path. 64 KiB logical raster stored as 128 bounded 512-byte PackBits chunks in banks 140–142; hidden preload is one chunk per MUSIC1 tick. |
| Cube | SCREEN 2 | `src/components/cube_screen2_controller/`, `src/components/cube_screen2_delta/` | Static dictionaries plus logical delta stream. |
| DOTS / MINV area | SCREEN 2 | `src/components/dots/`, `src/components/minv_shared_dots/` | Extended descriptor/tail placement is composed late and protected by FF ownership checks. |
| Rays | SCREEN 2 | `src/components/rays_screen2_delta/` | Late-sequence dispatcher enters this before the PC-like SCREEN 2 plasma and Jellypic. Plasma dictionaries and frame 0 are hidden-preloaded during RAYS. |
| PC-like 3D sinus/plasma | SCREEN 2 | `src/components/late_screen5_restore/` | 164 independently ZX0-compressed 768-byte name-table frames. No realtime voxel/raymarch calculation; frame fragments occupy reclaimed parts of banks 144–147 and 765–768. |
| Woman/beast / Jellypic | SCREEN 5 | `src/components/late_screen5_restore/` | 27,136-byte logical still stored as 14 bounded PackBits chunks in banks 769–771, preloaded to hidden SCREEN5 page 1 during plasma; visible motion is a 32-frame R#23 spring + 8-stage palette fade. |
| Wireframe Future Crew city / spaceship | SCREEN 1 | `src/components/u2e_screen1_city/` | 901-frame current city; controller bank 379. |
| Coloured Future Crew/MSX2 hold | SCREEN 5 | `src/components/u2e_screen1_city/` and late bridge | Presented after the SCREEN 1 city sequence. |
| Ending credit cards / end sequence | SCREEN 5 | `src/components/ending_credits/` | Controller bank 1 plus reclaimed sparse resource placements. |

## Late-sequence timing landmarks

The current late-sequence runtime uses the MUSIC1 tick clock. The source constants are in `src/components/runtime_late_sequence/generate_runtime_late_sequence.py` and `src/components/late_screen5_restore/generate.py`.

Key accepted landmarks include:

```text
BALL_ENTRY      7852
DEVIL_START     8716
colour-wave    10288
CUBE_PRE       12228
MINV_PRE       13716
RAYS_PRE       15638
PLASMA_VISIBLE 17192
JEL_VISIBLE    18694
CITY_VISIBLE   19318
```

Treat these as synchronization contracts, not arbitrary delays. Music, preload time, VBlank behavior and scene ownership are coupled around these boundaries.

## Locating less-obvious code

Some components are infrastructure rather than visible effects:

- `core_kernel/` — fixed bank 0 kernel.
- `bank220_resident_runtime/`, `bank245_resident_runtime/`, `bank256_resident_runtime/` — RAM-copied/shared runtimes.
- `screen2_stream_controllers_41_47_61/` — shared mapped stream controllers.
- `vdp_cmdstream_384_411/` and `vdp_literal_stream_412_444/` — compacted VDP stream transport.
- `phase_a_records/`, `phase_abcde_records/`, `techno_frame_streams/`, `runtime_phase_aj/` — recovered source-owned phase data/runtime.
- `music/`, `music_preload_pm/`, `music_skaven_citysync/` — soundtrack compilation/preload/synchronization.

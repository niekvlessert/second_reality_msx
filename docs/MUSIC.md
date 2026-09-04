# Music and synchronization

## Audio path

The project contains an offline S3M → MoonSound/YMF278B compiler under `src/components/music/`. It builds compact event streams and a MoonSound RAM image. The standard working window used by the compiler is 1 MiB of sample RAM.

Current relevant components:

- `src/components/music/` — source music/compiler and canonical stream assets.
- `src/components/music0_preload_legacy/` — retained first soundtrack preload representation.
- `src/components/music_preload_pm/` — `2nd_pm` MoonSound PCM/header preload regeneration.
- `src/components/music_skaven_citysync/` — late Skaven stream aligned with the city/late visual sequence.

## MUSIC1 tick clock

The late scene chain uses the MUSIC1 tick counter at `$D3FA` as its master clock. Scene constants such as `BALL_ENTRY`, `DEVIL_START`, `RAYS_PRE`, `SIN_VISIBLE`, `JEL_VISIBLE`, and `CITY_VISIBLE` are therefore part of the audio/visual synchronization contract.

Do not “fix” a visual transition by changing tick constants until you understand whether the preload, tracker position, VBlank scheduling or visual runtime is actually wrong.

## City lead-in

The accepted late music path starts the city-synchronized Skaven stream before the SCREEN 1 city becomes visible. The current late bridge source documents the normalized stream position and preload timing directly; keep that coupling intact when changing the city or preceding SCREEN 5 scenes.

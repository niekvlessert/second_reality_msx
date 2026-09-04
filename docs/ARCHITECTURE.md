# Architecture

## Target

- MSX2-class machine with **V9938** compatibility as the canonical graphics target.
- 8 MiB / 1024 × 8 KiB **NEO-8** ROM image.
- Z80 runtime with mapper-switched ROM windows and scene-specific RAM helpers.
- MoonSound/OPL4 is used by the port's compiled soundtrack path.
- The V9938-compatible **SCREEN 8 colour-wave** is canonical; there is no separate V9958/SCREEN 12 branch in the current tree.

## Design model

The project is not one monolithic hand-written ROM. It is a deterministic composition of scene/runtime modules:

1. `src/components/` contains current canonical source, source assets and generators.
2. Individual generators produce bank images, compact streams, tables or RAM-resident helpers under `build/`.
3. `buildsys/rom_builder.py` acts as the ROM composer/linker. It starts with an all-`$FF` 8 MiB image and places each component only into its owned ranges.
4. Ownership checks deliberately fail when two components try to claim the same space.
5. The final SHA-256 is checked against `config/build_config.json`.
6. `tests/validate_current.py` checks the current v2.98 source contracts and byte equality against the known-good reference ROM.

The final ROM is therefore a source build. No post-build ROM patch step is part of the accepted workflow.

## Why `src/components/` is deliberately flat

Many current components are not cleanly “one scene = one directory”. Some are cross-scene resident runtimes, physical-bank resources, mapper helpers or shared stream engines. Keeping every canonical component at the same directory depth also preserves the project-root assumptions used by the recovered generators.

Use `docs/SCENES.md` as the human scene-oriented index. The flat component layout is the build-oriented view.

## Current vs historical source

`history/` is never supposed to be a current build dependency. Retired component versions, old validators and full source lineage are kept there for archaeology and regression research.

One subset of recovered v2.52-era lineage is still genuinely required by the current late-sequence generator. That subset lives under:

```text
src/lineage/runtime_late_sequence_inputs/
```

The complete older lineage remains preserved separately under `history/lineage/`.

## Frozen legacy input

The current ROM still consumes reachable payload from the retired U2E implementation. The v2.98 top-level build does not deterministically regenerate those payload banks from normalized inputs. Instead of hiding them in a directory called `generated`, they are explicitly stored as:

```text
src/components/u2e/frozen_payload/
```

They are canonical input data and are protected by the final ROM hash. See `src/components/u2e/FROZEN_PAYLOAD.md`.

## Build-system boundaries

- `build.py`: public CLI entry point.
- `buildsys/rom_builder.py`: bank composition/linker and hard ownership gates.
- `tools/build_cache.py`: dependency hashing and incremental generator cache.
- `tools/legacy/z80asm.py`: project-contained assembler used by recovered/current runtime sources.
- `tools/build_component.py`: quick entry point for a single standard component generator.
- `tests/validate_current.py`: current release validation.

Old version-specific validators are intentionally not mixed into `tests/`; they are under `history/tools/`.

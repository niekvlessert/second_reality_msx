# Fixed kernel bank 0 — canonical source (v0.40)

This module replaces the last `source/compat` payload. It owns the complete fixed
MSX ROM bank at `$4000-$5FFF` and builds it from `kernel.asm`; no base ROM is read.

## Recovery method

The executable regions were recovered with control-flow-aware Z80 disassembly and
validated against all known callers from the already recovered resident runtimes.
A single linear disassembly was deliberately **not** accepted as source, because
bank 0 mixes code and tables and contains two historical overlapping entrypoints.

The embedded data is represented semantically in `kernel.asm`:

- startup V9958 palette and 40-word timing/phase table;
- 5 scene-family descriptors and their 382 `{bank,pointer}` records;
- palette and four-way lookup tables;
- three later palettes, mapper preload lists and the 48-entry preload pointer table;
- duplicated 32-word mapped-address tables retained as two logical tables;
- 32-, 128- and 64-entry `{bank,pointer}` tables;
- 16 scene-duration thresholds;
- explicit alignment/padding bytes.

Four bank IDs left behind by the earlier mode6 count cleanup are documented as
inactive tails rather than being mistaken for live preload entries.

## Historical overlaps

Two fixed addresses are intentionally valid alternate entries inside the primary
instruction encoding:

- `$4403`: the operand byte of `OUT ($AA),A` executes as `XOR D` when entered there;
- `$4427`: the address operand of `LD ($C004),A` executes as `INC B`, followed by
  `RET NZ`, when entered there.

The primary encodings are assembled normally, preserving those exact bytes and
therefore preserving both alternate entrypoints.

## Exactness

`generate.py` assembles exactly 8192 bytes and requires SHA-256:

`47c831617c5395abfd349d589184da698f97da504f4289554889012bde9a69f1`

The labels such as `sub_5d90h` are reconstructed names where the original MSX
symbol names no longer exist in the retained source lineage. They are source
labels, not evidence that the original historical naming was recovered.

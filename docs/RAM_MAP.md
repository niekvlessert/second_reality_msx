# RAM map

The runtime uses several scene-specific helpers copied from ROM into RAM. This document lists the important areas visible in current source; it is not intended to replace symbol maps produced by individual generators.

| Address/range | Current use |
|---|---|
| `$81D0`–`$81EF` | Late SCREEN 5 / city bridge state: stage, preload chunks, animation state, audio preload state and related variables. |
| `$8400` | Late music-switch helper area. |
| `$8500` | Late SCREEN 5 mapper/VRAM upload helper. |
| `$8600` | Late audio-preload helper. |
| `$8740`+ | Ending-credit state. |
| `$8800`+ | Intro/ending RAM runtime area; ending deliberately reuses the established intro runtime region after the intro is dead. |
| `$C100`+ | Common copied scene/frame runtime area in several recovered engines. |
| `$C8F2` | Shared SCREEN 2 delta-stream helper entry area. |
| `$CA00`+ | Late-sequence / mapper-safe helper and state area. |
| `$D3FA` | MUSIC1 tick clock used as the master synchronization source by the late sequence. |

## Rules

- RAM is heavily reused **between** non-overlapping scenes. Reuse is intentional; simultaneous ownership is not.
- A free-looking address in one scene can be live in another ISR or mapper helper.
- Before adding state, search the whole current `src/` tree for the address and inspect the owning scene's lifetime.
- Keep RAM helper code mapper-safe: once a ROM window is switched, code executing from that same window cannot safely continue unless explicitly designed for it.
- Interrupt behavior is part of the memory contract. Several scene transitions intentionally copy a helper to RAM before remapping ROM or accessing long VRAM/PCM payloads.

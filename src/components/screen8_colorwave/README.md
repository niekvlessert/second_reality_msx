# SCREEN8 color-wave source — v0.47 smooth reconstruction

The accepted v0.43 SCREEN12 payload is first reconstructed from its physical
V9958 preload mapping, then converted offline to V9938 SCREEN8 (`GGGRRRBB`).

The legacy physical mapping is `P=(A>>1)|((A&1)<<16)`. Logical
`00000h..07FFFh` and `10000h..17FFFh` are two 256x128 strips. They are joined
horizontally per scanline into the original smooth 512x128 YJK texture.

v0.46 incorrectly interleaved the packed physical regions directly, creating
an artificial colour discontinuity around source row 63/64. v0.47 removes it.

Runtime motion stays source-compatible on V9938: only R#23 vertical scrolling
is retained. V9958-only R#26/R#27 horizontal scrolling is deliberately omitted.
The head-only zoom before the color-wave is unchanged.

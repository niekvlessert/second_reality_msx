# v2.99F woman/beast R#23 spring

The v2.99E woman/beast image was correct, but deforming and reconstructing most of a 256x212 SCREEN 5 page per animation phase could not sustain visually smooth motion on V9938 hardware.

v2.99F leaves the 27,136-byte bitmap static on SCREEN 5 page 0. It animates only VDP register R#23, which changes the vertical display origin inside the 256-line bitmap page. The 32-entry spring starts +30 pixels low, overshoots to -6 pixels, and settles at zero. One entry is selected per MUSIC1 tick, matching the demo VBlank cadence.

Eight precomputed palette stages fade the final 16-colour palette from black during the first 14 ticks. Page-0 rows 212..255 are cleared to colour 0 before display so R#23 wraparound never exposes old Sinus data.

Runtime verification on openMSX 21.0 / Philips NMS8250 showed R#23 progressing through 231 (phase 3), 6 (phase 15), and 0 (final phase), with palette stage reaching 7. Direct VRAM reconstruction confirmed the image is shifted down during entry, overshoots upward, and ends byte-identical to the static woman/beast source image.

Only physical ROM bank 695 differs from v2.99E.

ROM SHA-256: `0276bc69b74648b8219f44e3c0c1250f6678ad1d9b4347393f3aeeb37233c568`

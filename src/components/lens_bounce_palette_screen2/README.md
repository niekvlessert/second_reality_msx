# Head-only zoom: bounce-scene palette refit

This semantic asset keeps the existing GRAPHIC2 name-table/delta animation unchanged.
Only the 3 x 256 shared GRAPHIC2 tile dictionaries (pattern + colour rows) are refitted
to the 16-colour palette used by the preceding SCREEN5 bouncing-ball/devil scene.

The refit was scored against original Second Reality reference frames for source frames
432..1213 (782 frames, 26 fps equivalent). Saturated yellow source pixels are weighted
24x during descriptor fitting so the devil's yellow eyes survive the shared-tile
quantisation. The V9938 GRAPHIC2 restriction remains two colours per 8-pixel row.

Build integration writes only the first 6144 bytes of banks 40 and 41; the code/data tail
of bank 41 is preserved. `screen2_palette.bin` is loaded by the existing v252m head-zoom
controller. Timing, name frames and delta streams are unchanged.

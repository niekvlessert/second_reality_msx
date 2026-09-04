# Validation report — v2m stable dictionary + n-2 delta

## Visual correctness

The stabiliser reconstructs the exact rendered SCREEN 1 tile signature (8-byte pattern + colour byte) for every tile of all 601 frames. Offline validation: 601 / 601 exact.

At 11 seconds, a fresh openMSX NMS8250 screenshot was compared to the v2l reference: 0 differing pixels.

## Timing on Philips NMS 8250

v2m remains at the same frame counter as v2l/v2k:

- 7 s: remaining 577
- 11 s: remaining 497
- 15 s: remaining 417
- 25 s: remaining 216

This confirms the 20 fps cadence is maintained on the 3.58 MHz MSX2 target.

## Compression / traffic

Before dictionary stabilisation, average n-2 byte differences were 1598.63 bytes/frame. After stabilisation this falls to 942.49 bytes/frame.

Delta stream with merge gap 4:

- stream bytes: 914,329
- average stored delta record: 1,516.91 bytes
- average VRAM writes: 1,229.70 bytes/frame
- average runs: 95.07/frame
- maximum runs: 149

Despite the increased number of short runs, the NMS8250 timing test remains at full cadence.

## ROM footprint

- code + pointer table in bank 0: 2,283 bytes
- raw delta data before bank-local packing: 914,329 bytes
- bank-local packed delta area: 925,696 bytes (113 banks)
- complete compact ROM: 933,888 bytes = 114 x 8 KiB = 912 KiB

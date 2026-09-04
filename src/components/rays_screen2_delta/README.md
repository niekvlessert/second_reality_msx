# RAYS semantic GRAPHIC2 stream

The current Phase-J dispatcher enters `raysblob` in bank 61. Its runtime helper uses the same logical GRAPHIC2 name-table delta grammar as the current cube, but its continuation table stores full 16-bit NEO-8 bank numbers.

This source object retains:

- 770 bank-independent logical frames (`RAY1`), physical continuation bit removed;
- eight 1536-byte static VRAM-preload chunks, independent of mapper-bank placement;
- an explicit 14-bank stream sequence: 62..67 then 687..694.

`generate.py` regenerates the physical stream banks, the 16-bit controller bank table and the two 6-KiB preload regions. The upper 2 KiB of bank 61 still contains the historical controller and remains compatibility-owned for now.

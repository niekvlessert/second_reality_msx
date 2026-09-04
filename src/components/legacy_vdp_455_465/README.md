# Legacy VDP resources 455..465 — semantic source

This module replaces the remaining physical-bank inheritance in banks 455..465.

- five preloads are source assets as raw 27,136-byte VDP images;
- build-time PackBits/RLE uses the recovered original rule: repeat runs from 3 bytes, maximum 127; literals maximum 128; `$FF` terminator;
- bank 459 contains four delta frames plus the historical empty terminal frame;
- bank 462 contains one delta frame;
- delta records are stored bank-independently as `skip:u16 + literal`, and terminators are regenerated;
- physical 8-KiB bank images are build output only.

The generator never reads a reference ROM. `manifest.json` carries expected bank hashes as a validation gate.

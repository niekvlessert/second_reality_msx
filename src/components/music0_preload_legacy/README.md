# MUSIC0 legacy MoonSound preload

This module preserves the accepted first-soundtrack MoonSound RAM preload as a logical sound-hardware asset, not as physical 8 KiB ROM banks. `wave_headers.bin` is the 384..511 custom-wave header area used by the older soundtrack preload; `sample_ram_body.bin` is the corresponding older PCM/sample-RAM prefix.

The exact historical S3M sample-layout compiler revision has not been recovered, so this module deliberately does **not** claim source regeneration from `2nd_reality.s3m`. The asset is kept at the logical MoonSound-RAM ABI boundary. The normal build never reads an older ROM.

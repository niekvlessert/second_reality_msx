# Current FOREST GRAPHIC2 semantic stream

The current accepted forest renderer uses the preserved FOREST helper ABI: each frame is either a full 768-byte GRAPHIC2 name table or a list of packed name-table runs. Physical bank continuation is only bit 7 of the record flags.

`logical_frames.fst1` removes that physical bank bit and stores 693 logical frame records. `generate.py` greedily repacks complete records into 8 KiB banks 29..38 and restores the continuation bit. The 6144-byte pattern and colour dictionaries are separate VDP assets. This removes the physical ROM-bank cache while preserving the exact current renderer input.

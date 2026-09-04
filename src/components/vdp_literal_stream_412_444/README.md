# v0.22 semantic VRAM literal stream (banks 412..444)

The RAM-resident renderer reads records `skip:u16, len:u8, literal[len]`, terminated by `FFFF,00`. Literal payload is copied with Z80 `OTIR`, so a literal must never cross an 8 KiB mapper boundary.

This directory stores the 27 logical frame streams bank-independently. `generate.py` repacks them on 256-byte boundaries while preserving each frame's historical number of bank crossings and ensuring every OTIR literal stays inside one physical bank. The selector replacement in bank 256 is exactly 17 bytes and 81 T-states, matching the original setup cost.

This removes physical banks 427..444 while preserving tick-locked CPU/VRAM/palette/VDP state.

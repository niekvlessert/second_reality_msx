; v2.52ZN: mode-15 initializer must not expose legacy VRAM during blocking audio load.
org 0x6607
    xor a
    ld (0xC86D),a
    ret

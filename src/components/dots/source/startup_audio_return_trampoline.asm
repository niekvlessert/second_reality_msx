; v2.52ZN fixed-ROM trampoline.
; Startup CALL at 4018 points here instead of directly to 42D8.
; When the blocking audio loader returns, enable VDP display via existing display-only helper.
org 0x4046
    call 0x42D8
    call 0x5B00
    ret

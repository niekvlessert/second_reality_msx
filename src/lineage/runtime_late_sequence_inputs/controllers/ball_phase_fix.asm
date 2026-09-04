; v2.52I mode-6 phase correction.
; The inherited scheduler increments C000 before rendering, so seed 47 wraps
; the first active render to frame index 0. This fixes the N-vs-N-2 parity.
        org 0x0100
        ld a,0x2F
        ld (0xC000),a

; v2.52ZK clean DOTS palette.
; Assembled with generic project tools/z80asm.py.
; V9958 palette pair: ((R << 4) | B), G. Components 0..7.
        org 0x0000
        db 0x00,0x00    ; 0 black / sky / floor level 0
        db 0x11,0x01    ; 1 dark gray
        db 0x22,0x02    ; 2 medium-dark gray
        db 0x33,0x03    ; 3 gray (spare)
        db 0x44,0x04    ; 4 gray (spare)
        db 0x55,0x05    ; 5 gray (spare)
        db 0x66,0x06    ; 6 light gray (spare)
        db 0x77,0x07    ; 7 white-gray (spare)
        db 0x04,0x03    ; 8 dim cyan
        db 0x06,0x05    ; 9 medium cyan
        db 0x07,0x07    ; 10 bright cyan - DOTS foreground
        db 0x47,0x07    ; 11 pale cyan
        db 0x03,0x02    ; 12 dark blue-cyan
        db 0x77,0x06    ; 13 pale white
        db 0x33,0x03    ; 14 gray
        db 0x77,0x07    ; 15 white

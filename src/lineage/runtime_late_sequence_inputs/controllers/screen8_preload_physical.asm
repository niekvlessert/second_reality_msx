; v0.45 audio-safe V9938 SCREEN8 physical preloader used while head zoom runs.
; Inputs: A=bank low, C=bank high, B=R14 physical page, D/E=VRAM address,
; H=source high byte. Restores bank43/high-selector0 and head-zoom R14=5.
; Returns with interrupts enabled, exactly like the proven v0.44 per-tick helper.
        org 0xCA00
screen8_preload_physical:
        di
        ld (0x6800),a
        ld a,c
        ld (0x6801),a
        ld a,b
        out (0x99),a
        ld a,0x8E
        out (0x99),a
        ld a,e
        out (0x99),a
        ld a,d
        and 0x3F
        or 0x40
        out (0x99),a
        ld l,0
        ld c,0x98
        ld b,0
        db 0xED,0xB3
        ld a,5
        out (0x99),a
        ld a,0x8E
        out (0x99),a
        xor a
        ld (0x6801),a
        ld a,43
        ld (0x6800),a
        ei
        ret

; v2.52M audio-safe physical SCREEN12 preloader.
; The source has already been pre-interleaved offline to the V9958 physical
; VRAM layout required by SCREEN12. Inputs:
;   A = NEO-8 bank low selector
;   C = NEO-8 bank high selector (0..3)
;   B = R14 physical VRAM page (0,2,4,6)
;   D = VRAM high byte within the selected 16 KiB page (00h..3Fh)
;   E = VRAM low byte (always 00h here)
; Source is always 256 bytes at 6000h + chunk*100h, selected by caller bank.
; H is supplied by caller as source high byte (60h..7Fh).
; Restores bank43/high-selector0 and devil R14=5 before EI/RET.
        org 0xCA00
plasma_preload_physical:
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
        db 0xED,0xB3       ; OTIR 256 bytes from H:00

        ; Devil G2 is deliberately resident at physical 14000h..177FFh.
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

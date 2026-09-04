; v2.52L audio-safe SCREEN12 preloader.
; Upload exactly 256 bytes to a VRAM region unused by the active high-G2 devil.
; Inputs: A=ROM bank, C=source high byte (60h..7Fh), B=R14, DE=VRAM addr in R14 page.
; Restores mapper bank 43 and R14=2, then re-enables interrupts.
        org 0xCA00
plasma_preload_256:
        di
        ld (0x6800),a
        xor a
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

        ld h,c
        ld l,0
        ld c,0x98
        ld b,0
        db 0xED,0xB3       ; OTIR 256 bytes

        ; Devil renderer lives under R14=2. Restore it explicitly so this
        ; background preload cannot leak VDP address state into the next frame.
        ld a,2
        out (0x99),a
        ld a,0x8E
        out (0x99),a

        xor a
        ld (0x6801),a
        ld a,43
        ld (0x6800),a
        ei
        ret

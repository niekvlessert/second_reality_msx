; v2.52K bank-28 RAM helper replacement.
; One 256-byte chunk of the mode-6 lens/head VRAM assets is uploaded per
; distinct MUSIC1 tick while the forest remains visible.  This replaces the
; obsolete high-G2 preloader that v2.52J redundantly repeated after the ball.
;
; State: CA7Bh = chunk 0..128.  Banks 136..139, 32 chunks per 8 KiB bank.
; Destination: logical VRAM 10000h..17FFFh, exactly the legacy sub_4EE4 layout.
        org 0x7A97
lens_preload_step:
        ld a,(0xCA7B)
        cp 0x80
        ret nc
        ld e,a

        ; source bank = 136 + chunk/32
        rrca
        rrca
        rrca
        rrca
        rrca
        and 0x03
        add a,0x88
        ld (0x6800),a
        xor a
        ld (0x6801),a

        ; source pointer = 6000h + (chunk & 31) * 0100h
        ld a,e
        and 0x1F
        add a,0x60
        ld h,a
        ld l,0

        ; R14 = 4 for chunks 0..63, 5 for 64..127.
        ld a,e
        and 0x40
        rlca
        rlca
        add a,0x04
        out (0x99),a
        ld a,0x8E
        out (0x99),a

        ; VRAM high address = ((chunk & 63) << 8), write mode.
        xor a
        out (0x99),a
        ld a,e
        and 0x3F
        or 0x40
        out (0x99),a

        ld c,0x98
        ld b,0
        db 0xED,0xB3       ; OTIR

        ; Restore bank-28 execution mapping and advance chunk state.
        xor a
        ld (0x6801),a
        ld a,0x1C
        ld (0x6800),a
        ld a,e
        inc a
        ld (0xCA7B),a
        ret

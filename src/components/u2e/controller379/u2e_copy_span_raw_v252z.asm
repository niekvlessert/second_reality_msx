; v2.52Z mapper-safe raw span fetcher.
; Source record: xbyte,yrel,out_count,payload[out_count].
; Output at SPANBUF C100h. SRC_PTR advanced.
        org 0x8280
BANK_HI         equ 0x81CC
BANK_LO         equ 0x81CD
SRC_PTR         equ 0x81CE
SPANBUF         equ 0xC100
copy_span_raw_v252z:
        di
        ld a,(BANK_HI)
        ld (0x6801),a
        ld a,(BANK_LO)
        ld (0x6800),a
        ld hl,(SRC_PTR)
        ld de,SPANBUF
        ld a,(hl)
        ld (de),a
        inc hl
        inc de
        ld a,(hl)
        ld (de),a
        inc hl
        inc de
        ld a,(hl)
        ld (de),a
        inc hl
        inc de
        ld c,a
        ld b,0
        ldir
        ld (SRC_PTR),hl
        ld a,1
        ld (0x6801),a
        ld a,0x7B
        ld (0x6800),a
        ei
        ret
copy_span_raw_v252z_end:

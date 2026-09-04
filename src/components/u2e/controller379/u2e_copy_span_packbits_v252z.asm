; v2.52Z mapper-safe PackBits midpoint span fetch/decode.
; Source: xbyte,yrel,out_count, token stream.
; token bit7=1: repeat ((token&127)+1), next byte is value.
; token bit7=0: literal (token+1), followed by bytes.
; Output: raw x,y,count,payload at C100h; SRC_PTR advanced.
        org 0x8300
BANK_HI         equ 0x81CC
BANK_LO         equ 0x81CD
SRC_PTR         equ 0x81CE
SPANBUF         equ 0xC100
REM             equ 0x81D3
TMP_LEN         equ 0x81D4
LEN_SAVE        equ 0x81D5
copy_span_packbits_v252z:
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
        ld (REM),a
        inc hl
        inc de
pb_next:
        ld a,(REM)
        or a
        jp z,pb_done
        ld a,(hl)
        inc hl
        bit 7,a
        jp nz,pb_repeat
        inc a
        ld (LEN_SAVE),a
        ld c,a
        ld b,0
        ldir
        ld a,(REM)
        ld c,a
        ld a,(LEN_SAVE)
        ld b,a
        ld a,c
        sub b
        ld (REM),a
        jp pb_next
pb_repeat:
        and 0x7F
        inc a
        ld (TMP_LEN),a
        ld (LEN_SAVE),a
        ld c,(hl)
        inc hl
pb_rep_loop:
        ld a,c
        ld (de),a
        inc de
        ld a,(TMP_LEN)
        dec a
        ld (TMP_LEN),a
        jp nz,pb_rep_loop
        ld a,(REM)
        ld c,a
        ld a,(LEN_SAVE)
        ld b,a
        ld a,c
        sub b
        ld (REM),a
        jp pb_next
pb_done:
        ld (SRC_PTR),hl
        ld a,1
        ld (0x6801),a
        ld a,0x7B
        ld (0x6800),a
        ei
        ret
copy_span_packbits_v252z_end:

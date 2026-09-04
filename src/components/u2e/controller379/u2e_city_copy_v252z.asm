; v2.52Z mapper -> CITYBUF bounded record copy.
; Inputs in RAM state: BANK_HI/BANK_LO, SRC_PTR, COPY_LEN.
        org 0x8200
BANK_HI         equ 0x81CC
BANK_LO         equ 0x81CD
SRC_PTR         equ 0x81CE
COPY_LEN        equ 0x81D0
CITYBUF         equ 0x8000
city_copy_v252z:
        di
        ld a,(BANK_HI)
        ld (0x6801),a
        ld a,(BANK_LO)
        ld (0x6800),a
        ld hl,(SRC_PTR)
        ld de,CITYBUF
        ld bc,(COPY_LEN)
        ldir
        ld a,1
        ld (0x6801),a
        ld a,0x7B
        ld (0x6800),a
        ei
        ret
city_copy_v252z_end:

; v2.52Z mapper-safe byte reader for span-list counts.
; Reads one byte at SRC_PTR into COUNT8 and advances SRC_PTR.
        org 0x8240
BANK_HI         equ 0x81CC
BANK_LO         equ 0x81CD
SRC_PTR         equ 0x81CE
COUNT8          equ 0x81D2
read_count_v252z:
        di
        ld a,(BANK_HI)
        ld (0x6801),a
        ld a,(BANK_LO)
        ld (0x6800),a
        ld hl,(SRC_PTR)
        ld a,(hl)
        inc hl
        ld (SRC_PTR),hl
        ld (COUNT8),a
        ld a,1
        ld (0x6801),a
        ld a,0x7B
        ld (0x6800),a
        ei
        ret
read_count_v252z_end:

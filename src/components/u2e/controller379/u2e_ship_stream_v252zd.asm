; Direct mapper-bank -> SCREEN5 VRAM anchor ship streamer.
; Input state:
;   BANK_HI/BANK_LO = NEO-8 physical bank
;   SRC_PTR = ship record pointer, first byte = span count
;   TARGET_PAGE = SCREEN5 page 0/1
; Record: count, then [xbyte,yrel,len,data...] spans.
; Maps the source bank once for the whole record and restores controller bank 379.
        org 0x8400
BANK_HI      equ 0x81CC
BANK_LO      equ 0x81CD
SRC_PTR      equ 0x81CE
TARGET_PAGE  equ 0x81CB
ss_start:
        di
        ld a,(BANK_HI)
        ld (0x6801),a
        ld a,(BANK_LO)
        ld (0x6800),a
        ei
        ld hl,(SRC_PTR)
        ld a,(hl)
        inc hl
        ld b,a
ss_next:
        ld a,b
        or a
        jp z,ss_done
        push bc
        ld e,(hl)              ; xbyte
        inc hl
        ld d,(hl)              ; yrel
        inc hl
        ld b,(hl)              ; length
        inc hl
        ld a,d
        add a,46
        ld d,a                 ; absolute y
        srl a
        ld c,a                 ; base high address bits
        ld a,0
        jp nc,ss_even
        ld a,0x80
ss_even:
        add a,e
        ld e,a                 ; low byte address
        ld a,(TARGET_PAGE)
        or a
        ld a,c
        jp z,ss_page0
        add a,0x80
ss_page0:
        ld d,a                 ; high byte address
        di
        ld a,d
        and 0xC0
        rlca
        rlca
        out (0x99),a
        ld a,0x8E
        out (0x99),a
        ld a,e
        out (0x99),a
        ld a,d
        and 0x3F
        or 0x40
        out (0x99),a
        ld c,0x98
        db 0xED,0xB3           ; OTIR: B bytes from HL -> port 98h
        ei
        pop bc
        djnz ss_next
ss_done:
        di
        ld a,1
        ld (0x6801),a
        ld a,0x7B              ; physical bank 379
        ld (0x6800),a
        ei
        ret
ss_end:

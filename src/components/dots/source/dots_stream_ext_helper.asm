; v2.91 extended DOTS stream helper in bank47 unused ROM tail.
; Runtime C8F2 calls next_chunk_helper when a stream chunk ends.
; bank47 is mapped at $6000-$7FFF at this point.

        org 07A67h
next_chunk_helper:
        ld a,(0CA7Bh)
        inc a
        ld (0CA7Bh),a
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl              ; descriptor index * 4
        ld de,07B80h
        add hl,de
        ld a,(hl)
        ld (0CAF5h),a          ; mapper low byte
        inc hl
        ld a,(hl)
        ld (0CAF4h),a          ; mapper high byte
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ex de,hl
        ld (0CAF6h),hl         ; arbitrary CPU start in $6000-$7FFF
        ret

; Same-size replacement target for controller CALL $C8F2.
; Decode first, then update the four palette indices actually used by DOTS
; during the original final white->black fade.
dots_frame_wrapper:
        call 0C8F2h
        ld hl,(0CA62h)         ; frame being committed
        ld de,006D9h           ; 1753: original frame 2360 mapped to 1820 frames
        or a
        sbc hl,de
        ret c
        ld a,h
        or a
        jr nz,fade_black_last
        ld a,l
        cp 31
        jr nc,fade_black
        srl a
        srl a                  ; 0..7 white-ramp step
        ld e,a
        jr fade_index_ready
fade_black:
        sub 31
        srl a
        srl a
        cp 8
        jr c,fade_black_ok
fade_black_last:
        ld a,7
fade_black_ok:
        add a,8                ; 8..15 black-ramp state
        ld e,a
fade_index_ready:
        ld a,e
        add a,a
        add a,a
        add a,a                ; *8 bytes/state
        ld e,a
        ld d,0
        ld hl,fade_table
        add hl,de
        push hl
        xor a                  ; palette entry 0
        out (099h),a
        ld a,090h
        out (099h),a
        pop hl
        ld b,6                 ; entries 0,1,2
        ld c,09Ah
        db 0EDh,0B3h          ; OTIR
        ld a,10                ; palette entry 10 (cyan dots)
        out (099h),a
        ld a,090h
        out (099h),a
        ld b,2
        db 0EDh,0B3h          ; OTIR
        ret

; Each state: entry0 pair, entry1 pair, entry2 pair, entry10 pair.
; VDP palette byte pair = ((R<<4)|B), G.
fade_table:
        ; toward white
        db 000h,000h, 011h,001h, 022h,002h, 007h,007h
        db 011h,001h, 022h,002h, 033h,003h, 017h,007h
        db 022h,002h, 033h,003h, 044h,004h, 027h,007h
        db 033h,003h, 044h,004h, 055h,005h, 037h,007h
        db 044h,004h, 055h,005h, 066h,006h, 047h,007h
        db 055h,005h, 066h,006h, 077h,007h, 057h,007h
        db 066h,006h, 077h,007h, 077h,007h, 067h,007h
        db 077h,007h, 077h,007h, 077h,007h, 077h,007h
        ; white to black, all used indices become the same gray
        db 077h,007h, 077h,007h, 077h,007h, 077h,007h
        db 066h,006h, 066h,006h, 066h,006h, 066h,006h
        db 055h,005h, 055h,005h, 055h,005h, 055h,005h
        db 044h,004h, 044h,004h, 044h,004h, 044h,004h
        db 033h,003h, 033h,003h, 033h,003h, 033h,003h
        db 022h,002h, 022h,002h, 022h,002h, 022h,002h
        db 011h,001h, 011h,001h, 011h,001h, 011h,001h
        db 000h,000h, 000h,000h, 000h,000h, 000h,000h

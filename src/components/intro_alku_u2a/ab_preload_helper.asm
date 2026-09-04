; v0.64 pre-monster Phase-AB static dictionary preloader.
; Executes from temporary resident RAM $C8F2 while the final U2A frame remains
; visible.  Source banks 7/8 contain the same 18 x 768 byte static chunks used
; by the original v250f Phase-AB uploader.  Transfers are six 128-byte atomic
; runs per block so H.TIMI/MoonSound can run between them.
org 0C8F2h

AB_BLOCK   equ 0CA70h
AB_BANK    equ 0CA71h
AB_SRC_HI  equ 0CA72h
AB_DST_HI  equ 0CA73h
AB_SUB     equ 0CA74h

ab_preload_helper:
    xor a
    ld (AB_BLOCK),a
abph_block_loop:
    ld a,(AB_BLOCK)
    cp 18
    jr nc,abph_done
    ld e,a
    ld d,0
    ld h,d
    ld l,e
    add hl,hl
    add hl,de
    ld de,abph_table
    add hl,de
    ld a,(hl)
    ld (AB_BANK),a
    inc hl
    ld a,(hl)
    ld (AB_SRC_HI),a
    inc hl
    ld a,(hl)
    ld (AB_DST_HI),a
    xor a
    ld (AB_SUB),a
abph_sub_loop:
    ; q=sub/2, low address is $00/$80.
    ld a,(AB_SUB)
    ld e,a
    srl a
    ld b,a
    ld a,e
    and 1
    jr z,abph_low_zero
    ld e,080h
    jr abph_low_ready
abph_low_zero:
    ld e,0
abph_low_ready:
    ld a,(AB_DST_HI)
    add a,b
    ld d,a

    di
    xor a
    ld (06801h),a
    ld a,(AB_BANK)
    ld (06800h),a

    ; R#14=4, then exact 14-bit destination address.
    ld a,4
    out (099h),a
    ld a,08Eh
    out (099h),a
    ld a,e
    out (099h),a
    ld a,d
    and 03Fh
    or 040h
    out (099h),a

    ld a,(AB_SRC_HI)
    add a,b
    ld h,a
    ld l,e
    ld b,128
    ld c,098h
    otir
    ei
    nop

    ld a,(AB_SUB)
    inc a
    ld (AB_SUB),a
    cp 6
    jr c,abph_sub_loop
    ld a,(AB_BLOCK)
    inc a
    ld (AB_BLOCK),a
    jr abph_block_loop
abph_done:
    ; Return in the resident controller mapping used by the inherited hooks.
    di
    ld a,1
    ld (06801h),a
    ld a,198
    ld (06800h),a
    ei
    ret

abph_table:
    db 7,060h,000h, 7,063h,003h, 7,066h,006h, 7,069h,009h
    db 7,06Ch,00Ch, 7,06Fh,00Fh, 7,072h,012h, 7,075h,015h
    db 7,078h,020h, 7,07Bh,023h
    db 8,060h,026h, 8,063h,029h, 8,066h,02Ch, 8,069h,02Fh
    db 8,06Ch,032h, 8,06Fh,035h, 8,072h,018h, 8,075h,01Ch

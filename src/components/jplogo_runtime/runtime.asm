; Reconstructed readable Z80 source for current MSX JP-logo controller.
; Bank 696 is mapped at $6000-$7FFF; entry is $7800.
        org 0x7800

DRAWP           equ 0xC003
JP_STATE        equ 0xCA7C
FRAME_LAST      equ 0xCA60
FRAME_WANTED    equ 0xCA62
RUN_COUNT       equ 0xCA6B
MUSIC_TICK      equ 0xD3FA
FRAME_DIRTY     equ 0xD3FF
RAM_HELPER      equ 0xC8F2
RAM_RENDER      equ 0xC93C
MAPPER_LO       equ 0x6800
MAPPER_HI       equ 0x6801
VDP_DATA        equ 0x98
VDP_CTRL        equ 0x99
VDP_PAL         equ 0x9A

entry:
        ld a,(JP_STATE)
        cp 0x14
        db 0x30, update-$-1
        di
        ld hl,ram_blob
        ld de,RAM_HELPER
        ld bc,0x00AF
        ldir
        xor a
        ld (FRAME_DIRTY),a
        ld (DRAWP),a
        ld hl,0
        ld (FRAME_WANTED),hl
        call RAM_HELPER
        ld hl,0
        ld (FRAME_LAST),hl
        ld a,0x03
        out (VDP_CTRL),a
        ld a,0x84
        out (VDP_CTRL),a
        ld a,0x00
        out (VDP_CTRL),a
        ld a,0x8A
        out (VDP_CTRL),a
        ld a,0xFF
        out (VDP_CTRL),a
        ld a,0x83
        out (VDP_CTRL),a
        ld a,0x06
        out (VDP_CTRL),a
        ld a,0x82
        out (VDP_CTRL),a
        ld hl,palette
        call upload_palette
        ld a,1
        ld (DRAWP),a
        ld a,0x14
        ld (JP_STATE),a
        ret

update:
        ld a,(FRAME_DIRTY)
        or a
        ret nz
        ld hl,(MUSIC_TICK)
        ld de,0x47D2
        or a
        sbc hl,de
        ret c
        srl h
        rr l
        ld (FRAME_WANTED),hl
        ld de,0x012F
        or a
        sbc hl,de
        db 0x38, update_clamped-$-1
        ld hl,0x012E
        ld (FRAME_WANTED),hl
update_clamped:
        ld hl,(FRAME_LAST)
        ex de,hl
        ld hl,(FRAME_WANTED)
        or a
        sbc hl,de
        ret z
        call RAM_HELPER
        ld hl,(FRAME_WANTED)
        ld (FRAME_LAST),hl
        ld a,1
        ld (FRAME_DIRTY),a
        ret

upload_palette:
        xor a
        out (VDP_CTRL),a
        ld a,0x90
        out (VDP_CTRL),a
        ld b,0x20
        ld c,VDP_PAL
        db 0xED,0xB3
        ret

; This 175-byte block is copied from ROM $78A6 to RAM $C8F2.
; The leading JP makes CALL $C8F2 enter the relocated renderer at $C93C.
ram_blob:
        jp RAM_RENDER

ram_show_page:
        di
        ld a,(DRAWP)
        or a
        ld a,0x06
        db 0x28, show_page_selected-$-1
        ld a,0x07
show_page_selected:
        out (VDP_CTRL),a
        ld a,0x82
        out (VDP_CTRL),a
        ret

ram_set_write_address:
        xor a
        out (VDP_CTRL),a
        ld a,0x8E
        out (VDP_CTRL),a
        ld a,l
        out (VDP_CTRL),a
        ld a,h
        and 0x3F
        or 0x40
        out (VDP_CTRL),a
        ret

ram_copy_8_tiles:
        ld a,8
        ld (RUN_COUNT),a
copy_tiles_loop:
        ld a,(de)
        inc de
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,h
        or 0x60
        ld h,a
        ld b,0x20
        ld c,VDP_DATA
        db 0xED,0xB3
        ld a,(RUN_COUNT)
        dec a
        ld (RUN_COUNT),a
        db 0x20, copy_tiles_loop-$-1
        ret

; Relocated at RAM_RENDER ($C93C).  Absolute calls below deliberately use
; the RAM addresses of ram_set_write_address ($C907) and ram_copy_8_tiles
; ($C919), not the ROM addresses.
ram_render_source:
        di
        ld a,0
        ld (MAPPER_HI),a
        ld a,0x36             ; relocated legacy bank 1014 -> bank 54
        ld (MAPPER_LO),a
        ld hl,(FRAME_WANTED)
        ld d,h
        ld e,l
        add hl,hl             ; *2
        add hl,de             ; *3
        add hl,hl             ; *6
        add hl,hl             ; *12
        add hl,hl             ; *24
        ld de,0x6000
        add hl,de
        ld de,0xCA40
        ld bc,0x0018
        ldir
        ld a,(DRAWP)
        or a
        ld hl,0x1800
        db 0x28, render_dst-$-1
        ld hl,0x1C00
render_dst:
        call 0xC907
        ld de,0xCA40

        ld a,2
        ld (MAPPER_HI),a
        ld a,0xB9             ; bank 697
        ld (MAPPER_LO),a
        call 0xC919

        ld a,2
        ld (MAPPER_HI),a
        ld a,0xBA             ; bank 698
        ld (MAPPER_LO),a
        call 0xC919

        ld a,0
        ld (MAPPER_HI),a
        ld a,0x35             ; relocated legacy bank 1013 -> bank 53
        ld (MAPPER_LO),a
        call 0xC919

        ld a,2
        ld (MAPPER_HI),a
        ld a,0xB8             ; restore bank 696
        ld (MAPPER_LO),a
        ret

palette:
        db 0x00,0x00,0x11,0x01,0x22,0x02,0x31,0x02
        db 0x33,0x03,0x52,0x03,0x44,0x04,0x63,0x04
        db 0x55,0x05,0x66,0x06,0x77,0x07,0x41,0x02
        db 0x61,0x04,0x72,0x05,0x30,0x01,0x13,0x02

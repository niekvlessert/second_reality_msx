; Second Reality ALKU -> U2A standalone v0.8
; MSX2 / V9938, SCREEN 5 throughout, no music, NO ship sprites.
;
; ALKU:
; - upper sky: 12 moving star-cluster sprites (~24 visible stars) while credits are active
; - lower 72 lines move together as one layer; no foreground/background split
; - coarse +4 SCREEN5 HMMM pages are prepared ahead; V9938 R#18 fine-adjust
;   at a line interrupt supplies 0..3 pixel steps between coarse pages
; - signed R#18 shifts each prepared coarse page RIGHT by 3/2/1/0 pixels
; - only the actually missing 0..3 LEFT pixels are synthesized from exact
;   panorama columns using sprite-mode-2 EC; no permanent black side bars
; - original FONA-derived bitmap credits, fixed landscape palette
;
; U2A:
; - transition freezes the exact final ALKU landscape but starts U2A with a clean black sky
; - ALKU star sprites are disabled before the first ship frame; stars are not baked into U2A
; - original U2A polygon animation is pre-rasterized to the same SCREEN5 palette
; - page0/page1 are updated by packed-byte deltas against the frame two steps ago
; - no sprites are used for any spaceship
;
; Integrated v0.57 RAM player. It is copied from NEO-8 physical bank 2 to
; $8800; generated assets/frames are read through the $6000-$7FFF data window.

org 08800h

CHGMOD      equ 0005Fh
VDP_DATA    equ 098h
VDP_CTRL    equ 099h
VDP_PAL     equ 09Ah
VDP_IND     equ 09Bh


SPR_COL_VRAM equ 07400h
SPR_ATT_VRAM equ 07600h
SPR_PAT_VRAM equ 07800h

; v0.70: intro-private mutable RAM is deliberately above the assembled
; $8800 player/data image. The image currently ends at about $A3B5; the old
; $A000/$A100/$A200 scratch layout overlapped star_patterns, sat_template and
; star_state_init, producing the blue striped sprite artifacts seen in ALKU.
; $A400..$A6EF is private for this replacement intro and does not overlap code.
FRAME          equ 0A400h
FRONT_PAGE     equ 0A401h
TARGET_X_LO    equ 0A402h
TARGET_X_HI    equ 0A403h    ; 0..256, high byte is only 0/1
LAND_STATE     equ 0A404h    ; 0 idle, 1 first HMMM, 2 second/full HMMM
LAND_PAUSE     equ 0A405h
LAND_READY     equ 0A406h
LAND_DONE      equ 0A407h
TEXT_TIMER     equ 0A408h
CREDIT_INDEX   equ 0A409h
TEXT_PENDING   equ 0A40Ah
TEXT_FINISHED  equ 0A40Bh
LINE_X         equ 0A40Ch
LINE_Y         equ 0A40Dh
ALKU_COUNT_LO  equ 0A410h
ALKU_COUNT_HI  equ 0A411h
U2A_FRAME_LO   equ 0A412h
U2A_FRAME_HI   equ 0A413h
U2A_DISP_LO    equ 0A414h    ; benchmark: frames actually shown
U2A_DISP_HI    equ 0A415h
U2A_STARTED    equ 0A416h    ; benchmark marker
U2A_DONE       equ 0A417h
RUNS_LEFT      equ 0A418h
RUN_X          equ 0A419h
RUN_Y          equ 0A41Ah
RUN_LEN         equ 0A41Bh
BASE_PAGE       equ 0A41Ch
VBL_FLAG        equ 0A41Dh
FINE_PHASE      equ 0A41Eh    ; 0..7, two VBlanks per 1-pixel fine step
FINE_ADJ        equ 0A41Fh    ; V9938 R#18 low nibble for lower split
U2A_BANK        equ 0A42Fh    ; logical U2A packet bank, remapped for every IRQ-safe run
SCROLL_ACC      equ 0A430h    ; 5/31 cadence accumulator: 513 steps in 3180 VBlanks
NEXT_CREDIT     equ 0A431h    ; 0..4: Graphics, Music, Code, Additional, final hide
TEXT_FADE_LEVEL equ 0A432h    ; 0..7
PAM_BANK        equ 0A433h    ; logical 8 KiB bank within generated PAM stream
PAM_FRAME       equ 0A434h    ; prepared/next bitmap frame 0..34
PAM_STEP        equ 0A435h    ; completed OUTTAA presentation steps 0..45
PAM_START_TICK  equ 0A436h    ; word: inherited 50 Hz scene tick at PAM entry
PAM_RUNS_LO     equ 0A438h    ; word: 16-bit run counter
PAM_RUNS_HI     equ 0A439h
LAND_LOOPS      equ 0A43Ah    ; completed seamless 512-pixel panorama loops (target 3)
CMDBUF         equ 0A420h    ; 15 bytes, VDP R32..R46
SATBUF         equ 0A500h    ; all 32 sprite entries = 128 bytes
STARSTATE      equ 0A580h    ; 12 pairs: x, frame-mask
EDGE_INDEX     equ 0A5ACh    ; current visible coarse viewport index 0..64
FINE_GAP       equ 0A5ADh    ; right-shift amount 0..3 used for edge correction
OLD_KEYI       equ 0A5B0h    ; saved 5-byte BIOS H.KEYI hook
OLD_TIMI       equ 0A5B5h    ; saved 5-byte BIOS H.TIMI hook
EDGECOLBUF     equ 0A600h    ; 15 exact left-edge sprite colour records = 240 bytes
H_KEYI         equ 0FD9Ah
H_TIMI         equ 0FD9Fh

include "generated/text_data.inc"
include "generated/u2a_data.inc"
include "u2a_physical_bank_table.inc"
include "generated/pam_data.inc"
include "pam_physical_bank_table.inc"
include "generated/asset_upload_integrated.inc"

start:
    ; v0.60 post-Dolby splice enters while the inherited intro is already in
    ; SCREEN5. Do NOT call BIOS CHGMOD here: CHGMOD exposes its default palette
    ; and was the source of the long grey flash. Blank the display immediately,
    ; keep border colour 0, prepare both pages/assets, then reveal the new scene.
    di
    ld a,022h           ; SCREEN5 + VBlank IRQ + 16x16 sprites, display OFF
    ld c,1
    call vdp_reg
    ld a,01Fh
    ld c,2
    call vdp_reg
    ld a,0EFh           ; SAT $7600, sprite colour table $7400 (mode 2)
    ld c,5
    call vdp_reg
    ld a,00Fh           ; sprite patterns $7800
    ld c,6
    call vdp_reg
    ld a,002h           ; force 192-line display, not 212-line mode
    ld c,9
    call vdp_reg
    xor a
    ld c,7
    call vdp_reg
    ; CHGMOD is intentionally not used here (it caused the grey post-Dolby
    ; flash), so explicitly restore the SCREEN5 sprite/display policy that
    ; CHGMOD would otherwise have established.  This keeps the moving star
    ; pattern visible behind all four credit cards.
    ; R#8 bit1 is SPD (sprite disable).  The old post-Dolby path left R#8=$08,
    ; which is the sprite-enabled SCREEN5 policy used by the version with the
    ; visible star pattern.  Do not use $2A here: that sets SPD and hides stars.
    ld a,008h
    ld c,8
    call vdp_reg
    ei

    call load_palette_all
    call set_alku_mask_black
    call upload_generated_assets

    call init_sprites

    ; Build both display pages before turning the loop loose.
    xor a
    call clear_full_page_sync
    ld a,1
    call clear_full_page_sync
    xor a
    call render_landscape_zero_sync
    ld a,1
    call render_landscape_zero_sync

    ; v0.60: after the Dolby line, start with only stars + planet surface.
    ; Credits enter later on the original music cues (5:30,6:30,7:30,8:30).
    xor a
    call set_text_level
    ld (CREDIT_INDEX),a
    ld (NEXT_CREDIT),a
    ld (TEXT_FADE_LEVEL),a

    xor a
    ld (FRAME),a
    ld (FRONT_PAGE),a
    ld (LAND_STATE),a
    ld (LAND_PAUSE),a
    ld (LAND_READY),a
    ld (LAND_DONE),a
    ld (TEXT_TIMER),a
    ld (TEXT_PENDING),a
    ld (TEXT_FINISHED),a
    ld (ALKU_COUNT_LO),a
    ld (ALKU_COUNT_HI),a
    ld (TARGET_X_HI),a
    ; Full-height fine/coarse scroll starts at visual x=0.  The hidden page
    ; is prepared four pixels ahead while R#18 supplies the 0..3 fine steps
    ; only below the horizon via a V9938 line interrupt.
    ld a,2
    ld (TARGET_X_LO),a
    xor a
    ld (TARGET_X_HI),a
    ld (VBL_FLAG),a
    ld (FINE_ADJ),a
    ld (FINE_GAP),a
    ld (EDGE_INDEX),a
    ld (LAND_LOOPS),a
    ld a,0FFh             ; initial page x=0; first fine step flips to prepared x=2
    ld (FINE_PHASE),a
    xor a
    ld (SCROLL_ACC),a      ; retained ABI scratch; fast loop uses every VBlank
    ld (U2A_BANK),a
    call update_edge_guard_patterns
    call install_raster_hooks

    ; Show page 0 and prepare coarse panorama offset 2 on hidden page 1.
    di
    ld a,01Fh
    ld c,2
    call vdp_reg
    ld a,062h             ; reveal only after both initial pages/assets are valid
    ld c,1
    call vdp_reg
    ei
    call start_land_render

main_loop:
    call wait_real_vblank
    ; Service a just-finished hidden-page HMMM before deciding whether the
    ; +2 coarse page can flip on this VBlank. This removes a one-frame false
    ; late condition that would otherwise make every other scroll step judder.
    call land_render_service
    call fine_scroll_service
    ld a,(FRAME)
    inc a
    ld (FRAME),a
    ld hl,ALKU_COUNT_LO
    inc (hl)
    jr nz,alku_count_ok
    inc hl
    inc (hl)
alku_count_ok:

    ; Update through frame 3180 ($0C6C) inclusive, then freeze. build_assets.py
    ; bakes exactly those updates into the U2A baseline star patch.
    ld a,(ALKU_COUNT_HI)
    cp 00Ch
    jr c,alku_update_stars
    jr nz,alku_stars_frozen
    ld a,(ALKU_COUNT_LO)
    cp 06Dh
    jr nc,alku_stars_frozen
alku_update_stars:
    call update_star_positions
alku_stars_frozen:
    call update_edge_guard_patterns
    call upload_sat
    call land_render_service
    call text_tick

    ; v0.63 transition contract: keep the original fast 25-position/s motion
    ; for three complete seamless 512-pixel panorama loops (1536 pixels), then
    ; hold the aligned x=0 frame briefly until the baked-star/music cue at
    ; 3180 VBlanks / order $0B row $2F.
    call alku_target_reached
    jr nc,main_loop
    ld a,(LAND_DONE)
    or a
    jr z,main_loop
    ld b,00Bh
    ld c,02Fh
    call music_position_reached
    jr nc,main_loop
    jp transition_to_u2a

; ---------------------------------------------------------------------------
; V9938 raster fine-scroll support for the complete 72-line landscape.
; H.KEYI sees every VDP interrupt. H.TIMI remains the full-demo music/timeline
; path: the intro wrapper marks VBlank and then CALLs the saved original hook.
; ---------------------------------------------------------------------------
install_raster_hooks:
    di
    ld hl,H_KEYI
    ld de,OLD_KEYI
    ld bc,5
    ldir
    ld hl,H_TIMI
    ld de,OLD_TIMI
    ld bc,5
    ldir

    ld a,0C3h
    ld (H_KEYI),a
    ld hl,line_irq_hook
    ld (H_KEYI+1),hl
    xor a
    ld (H_KEYI+3),a
    ld (H_KEYI+4),a

    ; Chain rather than replace the existing full-demo H.TIMI path.
    ld a,0C3h
    ld (H_TIMI),a
    ld hl,vblank_irq_hook
    ld (H_TIMI+1),hl
    xor a
    ld (H_TIMI+3),a
    ld (H_TIMI+4),a

    ; Horizontal line interrupt at the first landscape scanline.
    ld a,119
    ld c,19
    call vdp_reg
    ld a,016h             ; SCREEN5 R#0 base 06h + IE1 line interrupt bit
    ld c,0
    call vdp_reg
    xor a
    ld c,18
    call vdp_reg
    ei
    ret

disable_alku_line_irq:
    di
    ld a,006h             ; disable IE1, keep SCREEN5 mode bits
    ld c,0
    call vdp_reg
    xor a
    ld c,18
    call vdp_reg
    ei
    ret

restore_raster_hooks:
    di
    ld a,006h             ; disable IE1, keep SCREEN5 mode bits
    ld c,0
    call vdp_reg
    xor a
    ld c,18
    call vdp_reg
    ld hl,OLD_KEYI
    ld de,H_KEYI
    ld bc,5
    ldir
    ld hl,OLD_TIMI
    ld de,H_TIMI
    ld bc,5
    ldir
    ei
    ret

line_irq_hook:
    push af
    push bc
    ; Reading S#1 clears FH. Restore R#15=0 for the BIOS before returning.
    ld a,1
    ld c,15
    call vdp_reg
    in a,(VDP_CTRL)
    ld b,a
    xor a
    ld c,15
    call vdp_reg
    ld a,b
    and 1
    jr z,line_irq_done
    ld a,(FINE_ADJ)
    and 0Fh
    ld c,18
    call vdp_reg
line_irq_done:
    pop bc
    pop af
    ret

vblank_irq_hook:
    push af
    push bc
    xor a
    ld c,18
    call vdp_reg
    ld a,1
    ld (VBL_FLAG),a
    pop bc
    pop af
    ; Preserve the demo's MoonSound/timeline IRQ path. OLD_TIMI is the
    ; five-byte hook image that was present before the intro started.
    call OLD_TIMI
    ret

wait_real_vblank:
    ; Consume an already-latched VBlank first. Heavy U2A frames are allowed to
    ; cross a VBlank without forcing an extra HALT afterwards.
    ld a,(VBL_FLAG)
    or a
    jr nz,wait_real_vblank_consume
wait_real_vblank_loop:
    halt
    ld a,(VBL_FLAG)
    or a
    jr z,wait_real_vblank_loop
wait_real_vblank_consume:
    xor a
    ld (VBL_FLAG),a
    ret

alku_target_reached:
    ; Carry set at/after 3180 = $0C6C ALKU loop iterations.
    ld a,(ALKU_COUNT_HI)
    cp 00Ch
    jr c,alku_target_not_yet
    jr nz,alku_target_yes
    ld a,(ALKU_COUNT_LO)
    cp 06Ch
    jr c,alku_target_not_yet
alku_target_yes:
    scf
    ret
alku_target_not_yet:
    or a
    ret

music_position_reached:
    ; B=tracker order, C=row. C03A/B are the soundtrack timeline latch.
    ld a,(0C03Ch)
    or a
    jr z,music_position_not_yet
    ld a,(0C03Ah)
    cp b
    jr c,music_position_not_yet
    jr nz,music_position_yes
    ld a,(0C03Bh)
    cp c
    jr c,music_position_not_yet
music_position_yes:
    scf
    ret
music_position_not_yet:
    or a
    ret

scroll_cadence_tick:
    ; Compatibility entry retained for older probes. v0.63 restores the fast
    ; v0.59 cadence: one fine-scroll service on every PAL VBlank.
    jp fine_scroll_service

; ---------------------------------------------------------------------------
; ASCII8 data-bank loader + generated startup asset uploader.
; Runtime code never leaves bank 0.
; ---------------------------------------------------------------------------
map_data_bank:
    ; A = logical standalone U2A bank 10..63. Preserve HL: the caller uses it
    ; as the frame-index pointer. NEO-8 requires HIGH before LOW.
    push hl
    sub 10
    add a,a
    ld l,a
    ld h,0
    ld de,u2a_physical_bank_table
    add hl,de
    ld a,(hl)
    ld (06801h),a
    inc hl
    ld a,(hl)
    ld (06800h),a
    pop hl
    ret

upload_generated_assets:
    ld hl,asset_upload_integrated_table
upload_asset_next:
    ld a,(hl)              ; physical bank high, FF terminates
    cp 0FFh
    ret z
    ld (06801h),a          ; NEO-8 HIGH FIRST
    inc hl
    ld a,(hl)              ; physical bank low
    ld (06800h),a
    inc hl
    ld e,(hl)              ; ROM offset lo
    inc hl
    ld d,(hl)              ; ROM offset hi
    inc hl
    push hl
    ld hl,06000h
    add hl,de
    ex de,hl               ; DE = ROM source pointer for now
    pop hl
    ld a,(hl)              ; R14
    inc hl
    ld c,(hl)              ; VRAM address lo
    inc hl
    ld b,(hl)              ; VRAM address hi
    inc hl
    push hl
    push de
    ld d,b
    ld e,c
    call vram_set_write
    pop hl                 ; HL = ROM source
    pop de                 ; DE = table pointer at blocks
    ld a,(de)              ; 256-byte blocks
    inc de
    ld b,a
    ld a,b
    or a
    jr z,upload_asset_tail
    di
    ld c,VDP_DATA
upload_asset_blocks:
    push bc
    ld b,0
    otir
    pop bc
    djnz upload_asset_blocks
    ei
upload_asset_tail:
    ld a,(de)
    inc de
    or a
    jr z,upload_asset_advance
    ld b,a
    di
    ld c,VDP_DATA
    otir
    ei
upload_asset_advance:
    ex de,hl               ; HL = next table record
    jr upload_asset_next

; ---------------------------------------------------------------------------
; VDP basic helpers
; ---------------------------------------------------------------------------
vdp_reg:
    ; A=value, C=register. Caller owns interrupt state.
    out (VDP_CTRL),a
    ld a,c
    or 080h
    out (VDP_CTRL),a
    ret

vram_set_write:
    ; A=R14 upper VRAM bits, DE=14-bit address inside that 16 KiB bank.
    ld c,14
    call vdp_reg
    ld a,e
    out (VDP_CTRL),a
    ld a,d
    and 03Fh
    or 040h
    out (VDP_CTRL),a
    ret

upload_256_blocks:
    ; interrupts must already be disabled. A=count, HL=ROM source.
    ld d,a
    ld c,VDP_DATA
upload_block_loop:
    ld b,0
    otir
    dec d
    jr nz,upload_block_loop
    ret

load_palette_all:
    di
    xor a
    ld c,16
    call vdp_reg
    ld hl,palette_data
    ld b,32
load_palette_loop:
    ld a,(hl)
    out (VDP_PAL),a
    inc hl
    djnz load_palette_loop
    ei
    ret

; Palette entry 13 is unused by the ALKU landscape (LAND only uses 0..12).
; Make it opaque black so sprite colour 13 can mask only the few pixels that
; R#18 shifts into the left border.  Restore the generated U2A colour before
; the first spaceship frame.
set_alku_mask_black:
    di
    ld a,13
    ld c,16
    call vdp_reg
    xor a
    out (VDP_PAL),a
    out (VDP_PAL),a
    ei
    ret

restore_palette13:
    di
    ld a,13
    ld c,16
    call vdp_reg
    ld hl,palette_data+26
    ld a,(hl)
    out (VDP_PAL),a
    inc hl
    ld a,(hl)
    out (VDP_PAL),a
    ei
    ret

cmd_submit:
    di
    ld a,32
    ld c,17
    call vdp_reg
    ld hl,CMDBUF
    ld b,15
    ld c,VDP_IND
    otir
    ei
    ret

cmd_busy:
    ; returns NZ while CE bit is set, Z when command engine is idle.
    di
    ld a,2
    ld c,15
    call vdp_reg
    in a,(VDP_CTRL)
    and 1
    ld b,a
    xor a
    ld c,15
    call vdp_reg
    ei
    ld a,b
    or a
    ret

cmd_wait:
cmd_wait_loop:
    call cmd_busy
    jr nz,cmd_wait_loop
    ret

; ---------------------------------------------------------------------------
; Command constructors
; ---------------------------------------------------------------------------
clear_full_page_sync:
    ; A=page 0/1. HMMV 256x192 black.
    ld b,a
    xor a
    ld (CMDBUF+0),a
    ld (CMDBUF+1),a
    ld (CMDBUF+2),a
    ld (CMDBUF+3),a
    ld (CMDBUF+4),a
    ld (CMDBUF+5),a
    ld (CMDBUF+6),a
    ld a,b
    ld (CMDBUF+7),a
    xor a
    ld (CMDBUF+8),a
    ld a,1
    ld (CMDBUF+9),a       ; NX=256
    ld a,192
    ld (CMDBUF+10),a
    xor a
    ld (CMDBUF+11),a
    ld (CMDBUF+12),a      ; colour 0
    ld (CMDBUF+13),a
    ld a,0C0h             ; HMMV
    ld (CMDBUF+14),a
    call cmd_submit
    call cmd_wait
    ret

render_landscape_zero_sync:
    ; A=dest page 0/1.
    ; v0.6: the complete 72-line landscape scrolls as one visual layer.
    ; Initial viewport x=0 comes from phase0 left half, source y=0.
    ld b,a
    xor a
    ld (CMDBUF+0),a
    ld (CMDBUF+1),a
    ld (CMDBUF+2),a
    ld a,2
    ld (CMDBUF+3),a
    xor a
    ld (CMDBUF+4),a
    ld (CMDBUF+5),a
    ld a,120
    ld (CMDBUF+6),a
    ld a,b
    ld (CMDBUF+7),a
    xor a
    ld (CMDBUF+8),a
    ld a,1
    ld (CMDBUF+9),a
    ld a,72
    ld (CMDBUF+10),a
    xor a
    ld (CMDBUF+11),a
    ld (CMDBUF+12),a
    ld (CMDBUF+13),a
    ld a,0D0h
    ld (CMDBUF+14),a
    call cmd_submit
    call cmd_wait
    ret

start_land_render:
    ; Render circular TARGET_X (0..511) to the hidden display page.  The two
    ; 256-pixel halves stored on source pages 2/3 form one 512-pixel panorama.
    ; For x>=256 the first HMMM comes from the right half and the second wraps
    ; into the left half, so 511 -> 0 has no framebuffer jump.  Odd offsets use
    ; the one-pixel pre-shifted source page exactly as before.
    ld a,(TARGET_X_HI)
    or a
    jp nz,start_land_right_half

    ; x=0..255: left half first, then right half.
    ld a,(TARGET_X_LO)
    ld b,a
    and 0FEh
    ld d,a
    ld a,b
    and 1
    add a,2
    ld e,a
    ld a,d
    ld (CMDBUF+0),a
    xor a
    ld (CMDBUF+1),a
    ld (CMDBUF+2),a
    ld a,e
    ld (CMDBUF+3),a
    xor a
    ld (CMDBUF+4),a
    ld (CMDBUF+5),a
    ld a,120
    ld (CMDBUF+6),a
    ld a,(FRONT_PAGE)
    xor 1
    ld (CMDBUF+7),a
    ld a,d
    or a
    jr z,start_land_full_left
    cpl
    inc a
    ld (CMDBUF+8),a
    xor a
    ld (CMDBUF+9),a
    ld a,72
    ld (CMDBUF+10),a
    xor a
    ld (CMDBUF+11),a
    ld (CMDBUF+12),a
    ld (CMDBUF+13),a
    ld a,0D0h
    ld (CMDBUF+14),a
    call cmd_submit
    ld a,1
    ld (LAND_STATE),a
    ret

start_land_full_left:
    xor a
    ld (CMDBUF+8),a
    ld a,1
    ld (CMDBUF+9),a
    ld a,72
    ld (CMDBUF+10),a
    xor a
    ld (CMDBUF+11),a
    ld (CMDBUF+12),a
    ld (CMDBUF+13),a
    ld a,0D0h
    ld (CMDBUF+14),a
    call cmd_submit
    ld a,2
    ld (LAND_STATE),a
    ret

start_land_right_half:
    ; x=256..511.  x=256 is the complete right half.  Larger offsets copy
    ; right[offset..255] first and then wrap left[0..offset-1].
    ld a,(TARGET_X_LO)
    or a
    jp z,start_land_256
    ld b,a
    and 0FEh
    ld d,a
    ld a,b
    and 1
    add a,2
    ld e,a
    ld a,d
    ld (CMDBUF+0),a
    xor a
    ld (CMDBUF+1),a
    ld a,72
    ld (CMDBUF+2),a
    ld a,e
    ld (CMDBUF+3),a
    xor a
    ld (CMDBUF+4),a
    ld (CMDBUF+5),a
    ld a,120
    ld (CMDBUF+6),a
    ld a,(FRONT_PAGE)
    xor 1
    ld (CMDBUF+7),a
    ld a,d
    cpl
    inc a
    ld (CMDBUF+8),a
    xor a
    ld (CMDBUF+9),a
    ld a,72
    ld (CMDBUF+10),a
    xor a
    ld (CMDBUF+11),a
    ld (CMDBUF+12),a
    ld (CMDBUF+13),a
    ld a,0D0h
    ld (CMDBUF+14),a
    call cmd_submit
    ld a,1
    ld (LAND_STATE),a
    ret

start_land_256:
    xor a
    ld (CMDBUF+0),a
    ld (CMDBUF+1),a
    ld a,72
    ld (CMDBUF+2),a
    ld a,2
    ld (CMDBUF+3),a
    xor a
    ld (CMDBUF+4),a
    ld (CMDBUF+5),a
    ld a,120
    ld (CMDBUF+6),a
    ld a,(FRONT_PAGE)
    xor 1
    ld (CMDBUF+7),a
    xor a
    ld (CMDBUF+8),a
    ld a,1
    ld (CMDBUF+9),a
    ld a,72
    ld (CMDBUF+10),a
    xor a
    ld (CMDBUF+11),a
    ld (CMDBUF+12),a
    ld (CMDBUF+13),a
    ld a,0D0h
    ld (CMDBUF+14),a
    call cmd_submit
    ld a,2
    ld (LAND_STATE),a
    ret

start_land_second:
    ; Finish a split viewport.  Low half targets wrap into the right source
    ; half; high half targets wrap back into the left source half.
    ld a,(TARGET_X_LO)
    and 0FEh
    ld b,a
    xor a
    ld (CMDBUF+0),a
    ld (CMDBUF+1),a
    ld a,(TARGET_X_HI)
    or a
    jr z,start_land_second_from_right
    xor a
    jr start_land_second_sy_ready
start_land_second_from_right:
    ld a,72
start_land_second_sy_ready:
    ld (CMDBUF+2),a
    ld a,(TARGET_X_LO)
    and 1
    add a,2
    ld (CMDBUF+3),a
    xor a
    sub b
    ld (CMDBUF+4),a
    xor a
    ld (CMDBUF+5),a
    ld a,120
    ld (CMDBUF+6),a
    ld a,(FRONT_PAGE)
    xor 1
    ld (CMDBUF+7),a
    ld a,b
    ld (CMDBUF+8),a
    xor a
    ld (CMDBUF+9),a
    ld a,72
    ld (CMDBUF+10),a
    xor a
    ld (CMDBUF+11),a
    ld (CMDBUF+12),a
    ld (CMDBUF+13),a
    ld a,0D0h
    ld (CMDBUF+14),a
    call cmd_submit
    ld a,2
    ld (LAND_STATE),a
    ret

land_render_service:
    ; Hidden-page renderer only.  A full 72-line SCREEN5 viewport takes about
    ; 3 PAL frames on V9938, but we have 8 VBlanks (160 ms) before the next
    ; coarse +4 page flip.  Fine motion is handled by R#18 at the raster split.
    ld a,(LAND_READY)
    or a
    ret nz
    ld a,(LAND_STATE)
    or a
    ret z
    call cmd_busy
    ret nz
    ld a,(LAND_STATE)
    cp 1
    jr nz,land_full_done
    call start_land_second
    ret
land_full_done:
    xor a
    ld (LAND_STATE),a
    ld a,1
    ld (LAND_READY),a
    ret

fine_scroll_service:
    ; v0.10 keeps the v0.9 2-pixel coarse HMMM step. R#18 therefore
    ; only needs signed values 15,0 (RIGHT by 1,0 pixel). This preserves the
    ; 25 unique positions/s cadence but reduces the unavoidable V9938 left
    ; border exposure from 3 pixels to a maximum of ONE pixel. v0.10 makes that
    ; one-pixel crop permanent: at gap=1 the V9938 hardware exposes x=0; at
    ; gap=0 sprite group #17..#21 paints exactly x=0 black. The physical left
    ; boundary therefore no longer alternates between panorama data and border.
    ; The right spill remains masked exactly as in v0.8.
    ld a,(LAND_DONE)
    or a
    ret nz

    ld a,(FINE_PHASE)
    cp 0FFh
    jr nz,fine_normal_phase

    ; Initial visible page is source x=0. Wait until hidden x=2 is complete,
    ; then make visual position x=1 by flipping and right-shifting it 1 px.
    ld a,(LAND_READY)
    or a
    ret z
    call fine_flip_to_next_coarse
    ld a,0
    ld (FINE_PHASE),a
    ld a,1
    ld (FINE_GAP),a
    ld a,15
    ld (FINE_ADJ),a
    ret

fine_normal_phase:
    inc a
    cp 4
    jr nc,fine_phase_wrap
    ld (FINE_PHASE),a
    call fine_apply_phase
    ; After the third circular wrap, let the new x=0 page reach its fully
    ; aligned gap=0 phase before freezing.  There is no direction change and
    ; no teleport frame at the seam.
    ld a,(LAND_PAUSE)
    or a
    ret z
    ld a,(FINE_PHASE)
    cp 2
    ret c
    xor a
    ld (LAND_PAUSE),a
    ld (FINE_GAP),a
    ld (FINE_ADJ),a
    ld a,1
    ld (LAND_DONE),a
    ret

fine_phase_wrap:
    ; Expose the next circular coarse page only after its HMMM is complete.
    ld a,(LAND_READY)
    or a
    jr z,fine_hold_last
    call fine_flip_to_next_coarse
    xor a
    ld (FINE_PHASE),a
    ld a,1
    ld (FINE_GAP),a
    ld a,15
    ld (FINE_ADJ),a
    ret

fine_hold_last:
    ; Hidden page unexpectedly late: hold the fully aligned coarse frame.
    ld a,7
    ld (FINE_PHASE),a
    xor a
    ld (FINE_GAP),a
    ld (FINE_ADJ),a
    ret

fine_apply_phase:
    ; coarse step is only 2 pixels in v0.9:
    ; phase 0,1 -> gap1 / R18=15
    ; phase 2,3 -> gap0 / R18=0
    ld a,(FINE_PHASE)
    srl a                 ; 0,0,1,1,2,2,3,3
    ld e,a
    ld d,0
    ld hl,fine_gap_by_pair
    add hl,de
    ld a,(hl)
    ld (FINE_GAP),a
    ld e,a
    ld d,0
    ld hl,fine_adj_by_gap
    add hl,de
    ld a,(hl)
    ld (FINE_ADJ),a
    ret

fine_flip_to_next_coarse:
    call flip_display_page
    ld a,(EDGE_INDEX)
    inc a
    ld (EDGE_INDEX),a
    xor a
    ld (LAND_READY),a

    ; TARGET_X is the coarse page just exposed.  Seeing x=0 here can only be
    ; the circular 512->0 seam (the initial hidden target is x=2).  Count three
    ; complete loops, then stop only after the x=0 page reaches gap=0.
    ld a,(TARGET_X_HI)
    or a
    jr nz,fine_advance_high_half
    ld a,(TARGET_X_LO)
    or a
    jr nz,fine_advance_low_half
    ld a,(LAND_LOOPS)
    inc a
    ld (LAND_LOOPS),a
    cp 3
    jr c,fine_advance_low_half
    ld a,1
    ld (LAND_PAUSE),a
    ret

fine_advance_low_half:
    ld a,(TARGET_X_LO)
    cp 0FEh
    jr z,fine_next_target_256
    add a,2
    ld (TARGET_X_LO),a
    call start_land_render
    ret
fine_next_target_256:
    xor a
    ld (TARGET_X_LO),a
    ld a,1
    ld (TARGET_X_HI),a
    call start_land_render
    ret

fine_advance_high_half:
    ld a,(TARGET_X_LO)
    cp 0FEh
    jr z,fine_next_target_wrap0
    add a,2
    ld (TARGET_X_LO),a
    call start_land_render
    ret
fine_next_target_wrap0:
    xor a
    ld (TARGET_X_LO),a
    ld (TARGET_X_HI),a
    call start_land_render
    ret

flip_display_page:
    ld a,(FRONT_PAGE)
    xor 1
    ld (FRONT_PAGE),a
    or a
    jr z,flip_page0
    di
    ld a,03Fh
    ld c,2
    call vdp_reg
    ei
    ret
flip_page0:
    di
    ld a,01Fh
    ld c,2
    call vdp_reg
    ei
    ret

advance_target:
    ld a,(TARGET_X_HI)
    or a
    jr z,advance_target_low
    ld a,1
    ld (LAND_DONE),a       ; the just-flipped frame was offset 256
    ret
advance_target_low:
    ld a,(TARGET_X_LO)
    cp 255
    jr z,advance_target_256
    inc a
    ld (TARGET_X_LO),a
    ret
advance_target_256:
    xor a
    ld (TARGET_X_LO),a
    ld a,1
    ld (TARGET_X_HI),a
    ret

; ---------------------------------------------------------------------------
; FONA bitmap text. Atlas is in SCREEN5 source page 2 at y=80..119.
; Only palette entry 15 fades; terrain and stars are never recoloured.
; ---------------------------------------------------------------------------
set_text_level:
    ; A=0..7
    add a,a
    ld l,a
    ld h,0
    ld de,text_fade_table
    add hl,de
    di
    ld a,15
    ld c,16
    call vdp_reg
    ld a,(hl)
    out (VDP_PAL),a
    inc hl
    ld a,(hl)
    out (VDP_PAL),a
    ei
    ret

text_tick:
    ; Once the final credit has been hidden, keep it hidden.  The previous
    ; ordering faded palette entry 15 back in on the very next VBlank because
    ; TEXT_FINISHED was only checked *after* the fade-in step.
    ld a,(TEXT_FINISHED)
    or a
    ret nz

    ; Fade the currently active credit in over eight PAL frames.
    ld a,(TEXT_FADE_LEVEL)
    cp 7
    jr nc,text_check_music_cue
    inc a
    ld (TEXT_FADE_LEVEL),a
    call set_text_level

text_check_music_cue:
    ld a,(TEXT_FINISHED)
    or a
    ret nz
    ld a,(TEXT_PENDING)
    or a
    jp nz,text_pending_service

    ld a,(NEXT_CREDIT)
    cp 4
    jr z,text_check_final_hide

    ; Cue table is the original scene timing: 5:$30, 6:$30, 7:$30, 8:$30.
    add a,a
    ld e,a
    ld d,0
    ld hl,text_music_cues
    add hl,de
    ld b,(hl)
    inc hl
    ld c,(hl)
    call music_position_reached
    ret nc

    ld a,(NEXT_CREDIT)
    ld (CREDIT_INDEX),a
    inc a
    ld (NEXT_CREDIT),a
    ld a,1
    ld (TEXT_PENDING),a
    jp text_pending_service

text_check_final_hide:
    ld b,009h
    ld c,001h
    call music_position_reached
    ret nc
    xor a
    call set_text_level
    ld (TEXT_FADE_LEVEL),a
    ld a,1
    ld (TEXT_FINISHED),a
    ret

text_pending_service:
    ; Never collide with the asynchronous hidden-page landscape HMMM.
    ld a,(LAND_STATE)
    or a
    ret nz
    xor a
    call set_text_level
    call clear_text_both_sync
    ld a,(CREDIT_INDEX)
    call draw_scene_both_sync
    xor a
    ld (TEXT_PENDING),a
    ld (TEXT_FADE_LEVEL),a
    ; If a completed landscape frame is already waiting for its cadence slot,
    ; do not overwrite it by launching another render.
    ld a,(LAND_READY)
    or a
    ret nz
    ld a,(LAND_DONE)
    or a
    ret nz
    call start_land_render
    ret

text_music_cues:
    db 005h,030h, 006h,030h, 007h,030h, 008h,030h

clear_text_both_sync:
    xor a
    call clear_text_page_sync
    ld a,1
    call clear_text_page_sync
    ret

clear_text_page_sync:
    ; A=page, clear y0..119 only.
    ld b,a
    xor a
    ld (CMDBUF+0),a
    ld (CMDBUF+1),a
    ld (CMDBUF+2),a
    ld (CMDBUF+3),a
    ld (CMDBUF+4),a
    ld (CMDBUF+5),a
    ld (CMDBUF+6),a
    ld a,b
    ld (CMDBUF+7),a
    xor a
    ld (CMDBUF+8),a
    ld a,1
    ld (CMDBUF+9),a
    ld a,120
    ld (CMDBUF+10),a
    xor a
    ld (CMDBUF+11),a
    ld (CMDBUF+12),a
    ld (CMDBUF+13),a
    ld a,0C0h
    ld (CMDBUF+14),a
    call cmd_submit
    call cmd_wait
    ret

draw_scene_both_sync:
    ; A=scene index 0..3.
    add a,a
    ld l,a
    ld h,0
    ld de,scene_ptrs
    add hl,de
    ld e,(hl)
    inc hl
    ld d,(hl)
    ex de,hl
    ld b,(hl)             ; line count
    inc hl
draw_scene_line:
    ld a,(hl)
    ld (LINE_Y),a
    inc hl
    ld a,(hl)
    ld (LINE_X),a
    inc hl
    ld c,(hl)             ; glyph count
    inc hl
draw_scene_glyph:
    ld a,(hl)             ; glyph id
    inc hl
    push hl
    push bc
    call draw_glyph_both_sync
    pop bc
    pop hl
    ld a,(hl)             ; proportional FONA advance generated per glyph
    inc hl
    ld d,a
    ld a,(LINE_X)
    add a,d
    ld (LINE_X),a
    dec c
    jr nz,draw_scene_glyph
    djnz draw_scene_line
    ret

draw_glyph_both_sync:
    ; A=glyph id. Copy 14x20 cell from page2 atlas to both display pages.
    add a,a
    ld l,a
    ld h,0
    ld de,glyph_src_xy
    add hl,de
    ld a,(hl)
    ld (CMDBUF+0),a       ; SX
    inc hl
    ld a,(hl)
    ld (CMDBUF+2),a       ; SY low (80 or 100)
    xor a
    ld (CMDBUF+1),a
    ld a,2
    ld (CMDBUF+3),a
    ld a,(LINE_X)
    ld (CMDBUF+4),a
    xor a
    ld (CMDBUF+5),a
    ld a,(LINE_Y)
    ld (CMDBUF+6),a
    xor a
    ld (CMDBUF+7),a       ; page0
    ld a,GLYPH_CELL_W
    ld (CMDBUF+8),a
    xor a
    ld (CMDBUF+9),a
    ld a,GLYPH_CELL_H
    ld (CMDBUF+10),a
    xor a
    ld (CMDBUF+11),a
    ld (CMDBUF+12),a
    ld (CMDBUF+13),a
    ld a,0D0h
    ld (CMDBUF+14),a
    call cmd_submit
    call cmd_wait
    ld a,1
    ld (CMDBUF+7),a       ; same glyph to page1
    call cmd_submit
    call cmd_wait
    ret

; ---------------------------------------------------------------------------
; Code-driven starfield + phase-aware R#18 edge correction in sprite mode 2.
; The spaceships never use sprites.
;
; Sprite allocation during ALKU:
;   0..11  : moving star clusters (two visible stars per sprite pattern)
;   12..16 : five 16-line RIGHT spill masks
;   17..21 : v0.10 fixed one-pixel LEFT crop; 22..31 blank
;
; Fine motion in v0.9 uses only signed R#18 values 15,0 (right shift 1,0).
; The unavoidable exposed left edge is therefore at most one pixel wide.
; v0.10 does not try to fill the post-adjust hardware pixel. Instead it keeps
; that single pixel permanently black: hardware border when g=1, sprite x=0
; when g=0. This removes the black/data/black alternation. Right spill remains.
; ---------------------------------------------------------------------------
init_sprites:
    ; Pattern table uses pattern sets through #31, exactly 256 bytes.
    di
    ld a,1
    ld de,03800h
    call vram_set_write
    ld hl,star_patterns
    ld a,1
    call upload_256_blocks

    ; Mode-2 colour table: all 32 records = 512 bytes.
    ld a,1
    ld de,03400h
    call vram_set_write
    ld hl,star_colors
    ld a,2
    call upload_256_blocks
    ei

    ld hl,sat_template
    ld de,SATBUF
    ld bc,128
    ldir
    ld hl,star_state_init
    ld de,STARSTATE
    ld bc,24
    ldir
    call upload_sat
    ret

update_star_positions:
    ld hl,STARSTATE
    ld de,SATBUF+1
    ld b,12
star_update_loop:
    ; state pair = x, frame-mask. SAT X is at +1 of every 4-byte entry.
    ld a,(hl)
    ld (de),a
    inc hl
    ld c,(hl)
    inc hl
    ld a,(FRAME)
    and c
    jr nz,star_no_move
    ld a,(de)
    dec a
    ld (de),a
    ; mirror new X back into state byte at HL-2 without indexed addressing.
    push hl
    dec hl
    dec hl
    ld (hl),a
    pop hl
star_no_move:
    inc de
    inc de
    inc de
    inc de
    djnz star_update_loop
    ret

update_edge_guard_patterns:
    ; FINE_GAP is the physical right shift g=0..3.
    ld a,(FINE_GAP)
    and 3
    ld e,a
    ld d,0
    ld hl,right_mask_pattern_by_gap
    add hl,de
    ld a,(hl)
    ld hl,SATBUF+50       ; sprite #12 pattern byte
    call fill5_sprite_patterns

    ld a,(FINE_GAP)
    and 3
    ld e,a
    ld d,0
    ld hl,left0_pattern_by_gap
    add hl,de
    ld a,(hl)
    ld hl,SATBUF+70       ; sprite #17: source C-3
    call fill5_sprite_patterns

    ld a,(FINE_GAP)
    and 3
    ld e,a
    ld d,0
    ld hl,left1_pattern_by_gap
    add hl,de
    ld a,(hl)
    ld hl,SATBUF+90       ; sprite #22: source C-2
    call fill5_sprite_patterns

    ld a,(FINE_GAP)
    and 3
    ld e,a
    ld d,0
    ld hl,left2_pattern_by_gap
    add hl,de
    ld a,(hl)
    ld hl,SATBUF+110      ; sprite #27: source C-1
    call fill5_sprite_patterns
    ret

fill5_sprite_patterns:
    ld b,5
    ld de,4
fill5_sprite_patterns_loop:
    ld (hl),a
    add hl,de
    djnz fill5_sprite_patterns_loop
    ret

upload_sat:
    di
    ld a,1
    ld de,03600h
    call vram_set_write
    ld hl,SATBUF
    ld b,128
    ld c,VDP_DATA
    otir
    ei
    ret

; Decode exact panorama columns C-3,C-2,C-1 for the currently visible coarse
; page. The ROM table contains 3 x 72 nibbles = 108 bytes per position.
; Colours are uploaded to sprite records #17..#31 and ORed with EC so these
; sprites can originate at logical X=-3,-2,-1.
update_edge_guard_colors:
    ld a,EDGE_GUARD_BANK
    call map_data_bank

    ld a,(EDGE_INDEX)
    or a
    jr z,edge_index_zero
    ld b,a
    ld hl,0
    ld de,108
edge_index_mul_loop:
    add hl,de
    djnz edge_index_mul_loop
    jr edge_index_ready
edge_index_zero:
    ld hl,0
edge_index_ready:
    ld de,06000h+EDGE_GUARD_OFF
    add hl,de

    ld de,EDGECOLBUF
    call edge_decode_column72
    call edge_decode_column72
    call edge_decode_column72

    ; Upload records #17..#31: $7400 + 17*16 = $7510 (R14=1 -> $3510).
    di
    ld a,1
    ld de,03510h
    call vram_set_write
    ld hl,EDGECOLBUF
    ld b,240
    ld c,VDP_DATA
    otir
    ei
    ret

edge_decode_column72:
    ; 36 packed bytes -> 72 colour bytes, then 8 transparent padding rows.
    ld b,36
edge_decode_pairs:
    ld a,(hl)
    inc hl
    ld c,a
    rrca
    rrca
    rrca
    rrca
    and 0Fh
    or 080h
    ld (de),a
    inc de
    ld a,c
    and 0Fh
    or 080h
    ld (de),a
    inc de
    djnz edge_decode_pairs
    xor a
    ld b,8
edge_decode_tail:
    ld (de),a
    inc de
    djnz edge_decode_tail
    ret

; ---------------------------------------------------------------------------
; ALKU -> U2A transition and U2A SCREEN5 delta player.
; ---------------------------------------------------------------------------
transition_to_u2a:
    ; Keep the safe intro hooks installed until U2A/explosion is completely done.
    ; Only the ALKU line IRQ/R#18 effect is disabled here.
    call disable_alku_line_irq
    ; Text colour to black first, so clearing the two sky buffers cannot flash.
    xor a
    call set_text_level
    call cmd_wait

    ; Build the static U2A baseline on the hidden page while final ALKU remains
    ; visible with sprite stars.  v0.71 deliberately keeps the U2A sky black.
    ld a,(FRONT_PAGE)
    xor 1
    call build_u2a_baseline_page_sync

    ; At VBlank switch from the ALKU sprite-star presentation to the starless
    ; U2A baseline, then permanently disable sprites for U2A.  This restores the
    ; intended spaceship entry from the top of a clean black sky.
    call wait_real_vblank
    call restore_palette13
    call disable_all_sprites
    call flip_display_page

    ; Make the second display page identical as well; page deltas depend on it.
    ld a,(FRONT_PAGE)
    xor 1
    call build_u2a_baseline_page_sync

    ; Palette entry 15 becomes normal white again for U2A polygon shading.
    ld a,7
    call set_text_level

    xor a
    ld (U2A_FRAME_LO),a
    ld (U2A_FRAME_HI),a
    ld (U2A_DISP_LO),a
    ld (U2A_DISP_HI),a
    ld (U2A_DONE),a
    ld a,1
    ld (U2A_STARTED),a

    ; Prepare U2A frame 0 on the hidden page. Its packet is relative to the
    ; static baseline. Every later packet is relative to frame i-2, exactly
    ; matching the page that becomes hidden after a page flip.
    call u2a_apply_current_frame

u2a_main_loop:
    call wait_real_vblank
    call flip_display_page

    ld hl,U2A_DISP_LO
    inc (hl)
    jr nz,u2a_disp_count_ok
    inc hl
    inc (hl)
u2a_disp_count_ok:

    ; Next source frame index.
    ld hl,(U2A_FRAME_LO)
    inc hl
    ld (U2A_FRAME_LO),hl
    ld a,h
    cp 2
    jr nz,u2a_more_frames
    ld a,l
    cp 0Bh                 ; 523 = 0x020B
    jr nz,u2a_more_frames

    ld a,1
    ld (U2A_DONE),a

    ; v0.67: do NOT preload the later Phase-AB dictionary here.  Scene-13
    ; setup below still owns/overwrites the same upper GRAPHIC2 VRAM region.
    ; The late controller now performs the IRQ-friendly preload only after
    ; scene-13 has finished its high-VRAM work (MUSIC1 tick 328).

    ; The old route completed preload stages 3/4 before its mode12 explosion.
    ; Do the same immediately after the final U2A frame is visible, while the
    ; soundtrack still has its short 12:55 -> 13:00 hold.
    call prepare_post_pam_scene13

    ; v0.62: use the 12:55 -> 13:00 music hold to build PAM frame 0 on the
    ; hidden SCREEN5 page.  The final U2A frame remains visible while this
    ; relatively large full-frame delta is decoded.  At the cue itself the
    ; explosion can therefore start with only an atomic page/palette switch;
    ; no stale credits/landscape and no long blank/grey preparation frame.
    call pam_prepare_frame0_during_hold
    ; Some inherited preload helpers return with DI. The following hold uses
    ; HALT/VBlank, so make the required interrupt state explicit here.
    ei

    ; The final U2A frame remains visible until the original PAM cue 13:$00.
    ; This prevents the replacement intro from consuming/cutting the soundtrack
    ; before the source-derived explosion expects to start.
u2a_wait_explosion_cue:
    ld b,00Dh
    ld c,000h
    call music_position_reached
    jr c,u2a_explosion_cue_ready
    call wait_real_vblank
    jr u2a_wait_explosion_cue
u2a_explosion_cue_ready:
    ; v0.62: do not re-enter inherited mode12.  Its bitmap/palette animation
    ; depends on VRAM pages populated by the retired old post-Dolby scenes.
    ; Frame 0 of the source-derived Future Crew PAM/PRAX explosion is already
    ; complete on the hidden page, so the cue path itself is lightweight.
    jp pam_start_prepared

u2a_more_frames:
    call u2a_apply_current_frame
    jr u2a_main_loop

preload_phase_ab_static_irq_safe:
    ; The main RAM player/data now extends beyond $A000. Install the separately
    ; assembled 256-byte helper from the free tail of physical bank 2 into the
    ; phase-lifetime helper area $C8F2, then execute it there.
    di
    xor a
    ld (06801h),a
    ld a,2
    ld (06800h),a
    ld hl,07F00h
    ld de,0C8F2h
    ld bc,256
    ldir
    ei
    call 0C8F2h
    ret

prepare_post_pam_scene13:
    ; Source-equivalent of the retired mode9..11 preload path, without running
    ; any of those visuals.  Keep the active H.TIMI wrapper installed so music
    ; and the global tick continue during the legacy decoders.
    ld a,2
    ld (0C86Ch),a
    call 0C3A7h           ; load_final_preload_251 -> high VRAM
    ld a,3
    ld (0C86Ch),a
    call 0C18Eh           ; final VDP setup/copy
    call 0C3CEh           ; final packed resource setup
    ld a,4
    ld (0C86Ch),a
    ret

build_u2a_baseline_page_sync:
    ; A = display page 0/1. Sky black, final x=0 loop-aligned landscape.
    ; v0.71: no stars are baked into U2A; the ship enters against clean black.
    ld (BASE_PAGE),a
    call clear_text_page_sync
    ld a,(BASE_PAGE)
    call copy_final_landscape_page_sync
    ld a,(BASE_PAGE)
    call write_u2a_star_patch_page
    ret

copy_final_landscape_page_sync:
    ; A=dest page. v0.63 finishes three complete fast loops aligned at x=0,
    ; so the U2A baseline is the phase0 left half (original x=0..255).
    ld b,a
    xor a
    ld (CMDBUF+0),a
    ld (CMDBUF+1),a
    ld (CMDBUF+2),a
    ld a,2
    ld (CMDBUF+3),a       ; source page2 y72
    xor a
    ld (CMDBUF+4),a
    ld (CMDBUF+5),a
    ld a,120
    ld (CMDBUF+6),a
    ld a,b
    ld (CMDBUF+7),a
    xor a
    ld (CMDBUF+8),a
    ld a,1
    ld (CMDBUF+9),a       ; NX=256
    ld a,72
    ld (CMDBUF+10),a
    xor a
    ld (CMDBUF+11),a
    ld (CMDBUF+12),a
    ld (CMDBUF+13),a
    ld a,0D0h
    ld (CMDBUF+14),a
    call cmd_submit
    call cmd_wait
    ret

write_u2a_star_patch_page:
    ; A=page. ABI retained, but v0.71 generates a zero-entry table because
    ; ALKU stars must disappear before the U2A spaceship entry.
    ld (BASE_PAGE),a
    ld hl,u2a_star_patch
    ld a,(hl)
    inc hl
    ld (RUNS_LEFT),a
star_patch_loop:
    ld a,(RUNS_LEFT)
    or a
    ret z
    ld a,(hl)
    inc hl
    ld (RUN_Y),a
    ld a,(hl)
    inc hl
    ld (RUN_X),a
    ld a,(hl)
    inc hl
    ld (RUN_LEN),a        ; temporary byte value
    push hl
    call set_vram_run_address_base_page
    ld a,(RUN_LEN)
    out (VDP_DATA),a
    pop hl
    ld a,(RUNS_LEFT)
    dec a
    ld (RUNS_LEFT),a
    jr star_patch_loop

disable_all_sprites:
    ; Permanently disable sprite rendering after the ALKU starfield.  The old
    ; code only wrote the mode-2 SAT terminator.  Later scenes reuse the old SAT
    ; VRAM area, so WebMSX could reinterpret those bytes as live sprites if R#8
    ; remained at $08.  Set SPD explicitly before terminating the SAT as a
    ; belt-and-suspenders guard.  No later scene intentionally uses sprites.
    di
    ld a,02Ah
    ld (0FFE7h),a       ; REG8SAV: keep BIOS shadow consistent as well
    ld c,8
    call vdp_reg
    ld a,1
    ld de,03600h
    call vram_set_write
    ld a,216
    out (VDP_DATA),a
    ei
    ret

u2a_apply_current_frame:
    ; Locate 3-byte [bank,offset] entry for U2A_FRAME.
    ld hl,(U2A_FRAME_LO)
    ld d,h
    ld e,l
    add hl,hl
    add hl,de              ; index * 3
    ld de,u2a_frame_index
    add hl,de
    ld a,(hl)
    ld (U2A_BANK),a
    call map_data_bank
    inc hl
    ld e,(hl)
    inc hl
    ld d,(hl)
    ld hl,06000h
    add hl,de              ; complete packet is guaranteed to remain in bank

    ; The MoonSound H.TIMI path changes the $6000 mapper window. Therefore each
    ; short run remaps its packet bank under DI, writes <=128 bytes, then EI.
    ; Music can run between runs even on the largest spaceship packets.
    di
    ld a,(U2A_BANK)
    call map_data_bank
    ld a,(hl)
    inc hl
    ld (RUNS_LEFT),a
    ei
u2a_run_loop:
    ld a,(RUNS_LEFT)
    or a
    ret z
    di
    ld a,(U2A_BANK)
    call map_data_bank
    ld a,(hl)
    inc hl
    ld (RUN_X),a
    ld a,(hl)
    inc hl
    ld (RUN_Y),a
    ld a,(hl)
    inc hl
    or a
    jr nz,u2a_len_ok
    ld a,128
u2a_len_ok:
    ld (RUN_LEN),a
    push hl
    call set_vram_run_address_hidden
    pop hl
    ld a,(RUN_LEN)
    ld b,a
    ld c,VDP_DATA
    otir
    ld a,(RUNS_LEFT)
    dec a
    ld (RUNS_LEFT),a
    ei
    jr u2a_run_loop

pam_prepare_frame0_during_hold:
    ; Called after U2A frame 522 has become the visible FRONT_PAGE.  No further
    ; U2A deltas will use the other page, so it is safe to replace that hidden
    ; page with the first PAM bitmap while music continues through H.TIMI.
    call cmd_wait
    xor a
    ld (PAM_STEP),a
    ld (PAM_FRAME),a
    ld (PAM_BANK),a
    ld (PAM_RUNS_LO),a
    ld (PAM_RUNS_HI),a
    ld a,(FRONT_PAGE)
    xor 1
    call clear_full_page_sync
    call pam_apply_current_frame
    ret

pam_start_prepared:
    ; Future Crew PAM/OUTTAA.C timing contract: 45 presentation steps over the
    ; inherited mode12 lifetime ($009A = 154 PAL ticks).  PAM frame 0 was
    ; pre-rendered during the music hold, so the final U2A page stays untouched
    ; right up to the first due explosion step.  This also avoids exposing the
    ; original OUTTAA all-white setup palette on top of the U2A image.
    call cmd_wait
    call disable_alku_line_irq
    call disable_all_sprites
    xor a
    ld (PAM_STEP),a
    ld (PAM_FRAME),a
    ld hl,(0FC9Eh)
    ld (PAM_START_TICK),hl

pam_main_loop:
    ei                     ; wait_real_vblank requires interrupts regardless of helper exit state
    call wait_real_vblank
    call pam_step_due
    jr nc,pam_main_loop

    ; PAM_STEP is the number of steps already completed. For steps 1..35,
    ; expose the already-prepared bitmap first, then apply wfade[f]. Frame 0
    ; was prepared during the U2A hold; later frames are prepared below.
    ld a,(PAM_STEP)
    cp PAM_FRAME_COUNT
    jr nc,pam_no_bitmap_flip
    call flip_display_page
pam_no_bitmap_flip:
    call pam_set_current_step_palette

    ld a,(PAM_STEP)
    inc a
    ld (PAM_STEP),a
    cp 45
    jr nc,pam_done

    ; Prepare the next bitmap on the now-hidden page. Frame 1 is also encoded
    ; relative to zero (that page still contains the final U2A image), so clear
    ; it once. Frame 2+ deltas are relative to frame n-2 and can
    ; update the hidden page in-place.
    cp PAM_FRAME_COUNT
    jr nc,pam_main_loop
    ld a,(PAM_FRAME)
    inc a
    ld (PAM_FRAME),a
    cp 1
    jr nz,pam_prepare_no_clear
    ld a,(FRONT_PAGE)
    xor 1
    call clear_full_page_sync
pam_prepare_no_clear:
    call pam_apply_current_frame
    jr pam_main_loop

pam_done:
    ; OUTTAA ends at full white. Normalize R#9 before handing control back to
    ; the original mode13 monster/checkerboard route. The replacement SCREEN5
    ; intro used R#9=$02; leaving that active slowed MUSIC1/H.TIMI to ~43 Hz
    ; throughout the held white monster. R#9=$00 restores the original cadence
    ; before the monster appears without changing any earlier ALKU/U2A/PAM cue.
    call cmd_wait
    xor a
    ld c,9
    call vdp_reg
    call restore_raster_hooks
    ld a,00Dh
    jp 0C8BFh

pam_step_due:
    ; Carry set when (global_tick - PAM_START_TICK) >= threshold[PAM_STEP].
    ; The PAM lifetime is only 154 ticks, so 8-bit modulo subtraction of the
    ; inherited tick low byte is exact even when it wraps through $FF->$00.
    ld a,(PAM_STEP)
    ld e,a
    ld d,0
    ld hl,pam_step_ticks
    add hl,de
    ld c,(hl)
    ld a,(0FC9Eh)
    ld b,a
    ld a,(PAM_START_TICK)
    ld e,a
    ld a,b
    sub e
    cp c
    jr nc,pam_step_due_yes
    or a
    ret
pam_step_due_yes:
    scf
    ret

pam_set_current_step_palette:
    ld a,(PAM_STEP)
    ld e,a
    ld d,0
    ld hl,pam_step_palette_index
    add hl,de
    ld a,(hl)
    ; fall through
pam_set_palette_index:
    ; A = generated distinct-palette index.  16 V9938 entries = 32 bytes.
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    ld de,pam_fade_palettes
    add hl,de
    di
    xor a
    ld c,16
    call vdp_reg
    ld b,32
    ld c,VDP_PAL
    otir
    ei
    ret

map_pam_bank_idx:
    ; A = logical PAM stream bank index 0..13. NEO-8 HIGH must be written first.
    ; Preserve HL/DE because packet decoding keeps the stream pointer in HL.
    push hl
    push de
    add a,a
    ld l,a
    ld h,0
    ld de,pam_physical_bank_table
    add hl,de
    ld a,(hl)
    ld (06801h),a
    inc hl
    ld a,(hl)
    ld (06800h),a
    pop de
    pop hl
    ret

pam_select_current_frame:
    ; Return HL = mapped packet pointer for PAM_FRAME and initialise PAM_BANK.
    ld a,(PAM_FRAME)
    ld l,a
    ld h,0
    ld d,h
    ld e,l
    add hl,hl
    add hl,de
    ld de,pam_frame_index
    add hl,de
    ld a,(hl)
    ld (PAM_BANK),a
    call map_pam_bank_idx
    inc hl
    ld e,(hl)
    inc hl
    ld d,(hl)
    ld hl,06000h
    add hl,de
    ret

pam_read_byte:
    ; Interrupts are disabled. Read one stream byte and transparently advance
    ; to the next reclaimed physical PAM bank when HL reaches $8000.
    ld a,(hl)
    inc hl
    push af
    ld a,h
    cp 080h
    jr nz,pam_read_byte_same_bank
    ld h,060h
    ld a,(PAM_BANK)
    inc a
    ld (PAM_BANK),a
    call map_pam_bank_idx
pam_read_byte_same_bank:
    pop af
    ret

pam_advance_stream_bank:
    ; Called after an OTIR ended exactly at/crossed $8000. Preserve BC/DE.
    ld h,060h
    ld a,(PAM_BANK)
    inc a
    ld (PAM_BANK),a
    call map_pam_bank_idx
    ret

pam_copy_run:
    ; B=1..128 bytes, C=VDP_DATA, HL=ROM stream.  A run may cross one 8 KiB
    ; mapper boundary.  Split only in that rare case; otherwise use OTIR.
    ld a,h
    cp 07Fh
    jr nz,pam_copy_run_whole
    ld a,l
    add a,b
    jr c,pam_copy_run_cross
pam_copy_run_whole:
    otir
    ld a,h
    cp 080h
    ret nz
    call pam_advance_stream_bank
    ret

pam_copy_run_cross:
    ; Available bytes before $8000 = 256-L (1..127 in the crossing case).
    ld a,l
    cpl
    inc a
    ld d,a
    ld a,b
    sub d
    ld e,a
    ld b,d
    otir
    call pam_advance_stream_bank
    ld a,e
    or a
    ret z                  ; exact end-of-bank boundary: no second chunk
    ld b,e
    otir
    ret

pam_apply_current_frame:
    ; Packet format: 16-bit run count, then [xbyte,y,len,data...] runs.  The
    ; mapper is reasserted under DI for every short run because the inherited
    ; MoonSound H.TIMI path may use the same $6000 mapper window between runs.
    call pam_select_current_frame
    di
    ld a,(PAM_BANK)
    call map_pam_bank_idx
    call pam_read_byte
    ld (PAM_RUNS_LO),a
    call pam_read_byte
    ld (PAM_RUNS_HI),a
    ei
pam_run_loop:
    ld a,(PAM_RUNS_LO)
    ld b,a
    ld a,(PAM_RUNS_HI)
    or b
    ret z

    di
    ld a,(PAM_BANK)
    call map_pam_bank_idx
    call pam_read_byte
    ld (RUN_X),a
    call pam_read_byte
    ld (RUN_Y),a
    call pam_read_byte
    or a
    jr nz,pam_run_len_ok
    ld a,128
pam_run_len_ok:
    ld (RUN_LEN),a
    push hl
    call set_vram_run_address_hidden
    pop hl
    ld a,(RUN_LEN)
    ld b,a
    ld c,VDP_DATA
    call pam_copy_run

    push hl
    ld hl,(PAM_RUNS_LO)
    dec hl
    ld (PAM_RUNS_LO),hl
    pop hl
    ei
    jr pam_run_loop

set_vram_run_address_hidden:
    ld a,(FRONT_PAGE)
    xor 1
    ld (BASE_PAGE),a
    ; fall through
set_vram_run_address_base_page:
    ; RUN_Y 0..191, RUN_X is packed-byte x 0..127. BASE_PAGE 0/1.
    ; Within each 16 KiB R14 window: address=(y&127)*128+xbyte.
    ld a,(RUN_Y)
    ld b,a                 ; preserve original y bit7
    and 07Fh
    ld d,a                 ; y within 128-line half
    and 1
    rrca                    ; bit0 -> bit7
    ld e,a
    ld a,(RUN_X)
    add a,e
    ld e,a                 ; low address byte
    ld a,d
    srl a
    ld d,a                 ; high address byte = y/2

    ld a,b
    and 080h
    rlca                    ; y>=128 -> R14 half selector 1
    ld b,a
    ld a,(BASE_PAGE)
    add a,a                ; page0 ->0/1, page1 ->2/3
    add a,b
    call vram_set_write
    ret

; ---------------------------------------------------------------------------
; ROM-resident small data. Large generated assets start at $6000 externally.
; ---------------------------------------------------------------------------
text_fade_table:
    db 000h,0, 011h,1, 022h,2, 033h,3, 044h,4, 055h,5, 066h,6, 077h,7

star_patterns:
    ; 16x16 sprite mode uses four consecutive 8x8 patterns per sprite:
    ; top-left, bottom-left, top-right, bottom-right.
    ; Three star-cluster patterns keep roughly the former visible star count
    ; while using only twelve sprite entries.
    ; pattern set 0: two single stars
    db 0,0,020h,0,0,0,0,0
    db 0,0,0,008h,0,0,0,0
    ds 16,0
    ; pattern set 4: two short streaks
    db 0,0,0,030h,0,0,0,0
    db 0,0,0,0,0,018h,0,0
    ds 16,0
    ; pattern set 8: sparkle + distant point
    db 0,010h,038h,010h,0,0,0,0
    db 0,0,0,0,0,0,0,0
    db 0,0,0,0,008h,0,0,0
    ds 8,0

    ; pattern set 12: blank (edge correction disabled at gap 0).
    ds 32,0
    ; pattern sets 16/20/24: RIGHT black spill masks for g=1/2/3.
    ; Sprite X=253 and R#18 shifts right by g.  Only logical pixels <=255
    ; are drawn, so these patterns land exactly at physical x=256..255+g.
    db 020h,020h,020h,020h,020h,020h,020h,020h
    db 020h,020h,020h,020h,020h,020h,020h,020h
    ds 16,0
    db 060h,060h,060h,060h,060h,060h,060h,060h
    db 060h,060h,060h,060h,060h,060h,060h,060h
    ds 16,0
    db 0E0h,0E0h,0E0h,0E0h,0E0h,0E0h,0E0h,0E0h
    db 0E0h,0E0h,0E0h,0E0h,0E0h,0E0h,0E0h,0E0h
    ds 16,0
        ; pattern set 28: one-pixel vertical LEFT crop. In v0.10 it is active
    ; only when R#18=0; when R#18 exposes the hardware pixel it is blank.
    db 080h,080h,080h,080h,080h,080h,080h,080h
    db 080h,080h,080h,080h,080h,080h,080h,080h
    ds 16,0

right_mask_pattern_by_gap:
    db 12,16,20,24
left0_pattern_by_gap:
    db 28,12,12,12
left1_pattern_by_gap:
    db 12,12,12,12
left2_pattern_by_gap:
    db 12,12,12,12
fine_gap_by_pair:
    db 1,0
fine_adj_by_gap:
    db 0,15,14,13

sat_template:
    ; Twelve moving cluster sprites (~24 visible stars).
    db 2,17,0,0,    11,61,4,0,   20,109,8,0,  29,157,0,0
    db 38,205,4,0,  47,249,8,0,  56,33,0,0,   65,81,4,0
    db 74,129,8,0,  83,177,0,0,  92,225,4,0,  101,13,8,0

    ; #12..#16: right spill masks at logical X=253, opaque black colour 13.
    db 119,253,12,0, 135,253,12,0, 151,253,12,0, 167,253,12,0, 183,253,12,0
        ; #17..#21: fixed one-pixel left crop at logical X=0. Pattern selection
    ; toggles 28/blank so the physical border is always exactly one pixel.
    db 119,0,28,0, 135,0,28,0, 151,0,28,0, 167,0,28,0, 183,0,28,0
    ; legacy group 2.
    db 119,30,12,0, 135,30,12,0, 151,30,12,0, 167,30,12,0, 183,30,12,0
    ; legacy group 3.
    db 119,31,12,0, 135,31,12,0, 151,31,12,0, 167,31,12,0, 183,31,12,0

star_state_init:
    ; x, movement mask: 0=1px/frame, 1=1px/2f, 3=1px/4f.
    db 17,3, 61,1, 109,3, 157,0, 205,3, 249,1
    db 33,3, 81,0, 129,3, 177,1, 225,3, 13,0

include "generated/runtime_data.inc"

; Static mapper signature for emulator auto-detection. These instructions are
; unreachable; the runtime mapper code above remains the only executed mapper
; write. Multiple ASCII8-only register addresses prevent a 32 KiB image from
; being mistaken for a plain/Generic ROM when no -romtype is supplied.
mapper_detector_signature:
    ld (06800h),a
    ld (07800h),a
    ld (06800h),a
    ld (07800h),a
    ld (06800h),a
    ld (07800h),a

code_end:

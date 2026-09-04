; Second Reality V9958 current resident visual-resource runtime
; Recovered once from the v2.52ZS/v0.30 executable layout, then made standalone source.
; Runtime is stored at bank245 offset $0100 and copied to RAM $C100..$C871.
; Build-time assembly does NOT read any historical/base ROM.
;
; Three ranges are intentionally reserved as FF here because their canonical source
; already exists elsewhere and is composed later by build_clean.py:
;   $C4BC..$C4C8  v252m delayed-display tail (13 bytes)
;   $C607..$C60B  mode15 black init (5 bytes)
;   $C71F..$C74C  v250f resident track gate (46 bytes)
;

	org	0c100h

	jp lc5c9h
	jp lc6b6h
	jp lc61ch
sub_c109h:
	push bc
lc10ah:
	di
	ld a,002h
	out (099h),a
	ld a,08fh
	out (099h),a
	in a,(099h)
	and 001h
	ld b,a
	xor a
	out (099h),a
	ld a,08fh
	out (099h),a
	ld a,b
	or a
	jr z,lc127h
	ei
	nop
	jr lc10ah
lc127h:
	pop bc
	ei
	ret
sub_c12ah:
	call sub_c109h
	di
	call 04078h
	xor a
	out (09bh),a
	out (09bh),a
	out (09bh),a
	ld a,002h
	out (09bh),a
	xor a
	out (09bh),a
	inc a
	out (09bh),a
	ld a,0d4h
	out (09bh),a
	xor a
	out (09bh),a
	out (09bh),a
	out (09bh),a
	ld a,0c0h
	out (09bh),a
	ei
	call sub_c109h
	ret
sub_c156h:
	call sub_c109h
	di
	call 0432ah
	xor a
	out (09bh),a
	out (09bh),a
	out (09bh),a
	ld a,002h
	out (09bh),a
	xor a
	out (09bh),a
	out (09bh),a
	out (09bh),a
	ld a,(0c003h)
	out (09bh),a
	xor a
	out (09bh),a
	inc a
	out (09bh),a
	ld a,0d4h
	out (09bh),a
	xor a
	out (09bh),a
	out (09bh),a
	out (09bh),a
	ld a,0d0h
	out (09bh),a
	ei
	call sub_c109h
	ret
sub_c18eh:
	call sub_c109h
	di
	call 0432ah
	xor a
	out (09bh),a
	out (09bh),a
	out (09bh),a
	ld a,003h
	out (09bh),a
	xor a
	out (09bh),a
	out (09bh),a
	out (09bh),a
	ld a,002h
	out (09bh),a
	xor a
	out (09bh),a
	inc a
	out (09bh),a
	ld a,0d4h
	out (09bh),a
	xor a
	out (09bh),a
	out (09bh),a
	out (09bh),a
	ld a,0d0h
	out (09bh),a
	ei
	call sub_c109h
	ret
stream_read_byte:
	ld hl,(stream_ptr)
	ld a,(hl)
	inc hl
	push af
	ld a,h
	cp 080h
	jr nz,lc1dch
	ld h,060h
	ld a,(stream_bank)
	inc a
	ld (stream_bank),a
	ld (06800h),a
lc1dch:
	ld (stream_ptr),hl
	pop af
	ret
sub_c1e1h:
	ld a,h
	and 040h
	ld a,004h
	jr z,lc1e9h
	inc a
lc1e9h:
	out (099h),a
	ld a,08eh
	out (099h),a
	ld a,l
	out (099h),a
	ld a,h
	and 03fh
	or 040h
	out (099h),a
	ret
sub_c1fah:
	ld a,(hl)
	inc hl
	push af
	ld a,h
	cp 080h
	jr nz,lc20eh
	ld h,060h
	ld a,(stream_bank)
	inc a
	ld (stream_bank),a
	ld (06800h),a
lc20eh:
	pop af
	ret
packbits_vdp_decode:
	di
	ld a,(vdp_page)
	out (099h),a
	ld a,08eh
	out (099h),a
	xor a
	out (099h),a
	ld a,040h
	out (099h),a
	ei
	ld hl,(stream_ptr)
	ld de,04000h
	ld c,098h
lc22ah:
	call sub_c1fah
	cp 0ffh
	jr z,lc29bh
	bit 7,a
	jr z,lc264h
	and 07fh
	inc a
	ld b,a
	call sub_c1fah
	ld (stream_spare),a
lc23fh:
	ld a,(stream_spare)
	out (c),a
	dec de
	ld a,d
	or e
	jr nz,lc25fh
	di
	ld a,(vdp_page)
	inc a
	out (099h),a
	ld a,08eh
	out (099h),a
	xor a
	out (099h),a
	ld a,040h
	out (099h),a
	ei
	ld de,0ffffh
lc25fh:
	djnz lc23fh
	jp lc22ah
lc264h:
	inc a
	ld b,a
lc266h:
	outi
	ld a,h
	cp 080h
	jr nz,lc279h
	ld h,060h
	ld a,(stream_bank)
	inc a
	ld (stream_bank),a
	ld (06800h),a
lc279h:
	dec de
	ld a,d
	or e
	jr nz,lc294h
	di
	ld a,(vdp_page)
	inc a
	out (099h),a
	ld a,08eh
	out (099h),a
	xor a
	out (099h),a
	ld a,040h
	out (099h),a
	ei
	ld de,0ffffh
lc294h:
	ld a,b
	or a
	jr nz,lc266h
	jp lc22ah
lc29bh:
	ld (stream_ptr),hl
	ret
sparse_vdp_decode:
	ld hl,00000h
	ld (vdp_dest),hl
lc2a5h:
	call stream_read_byte
	ld e,a
	call stream_read_byte
	ld d,a
	call stream_read_byte
	ld b,a
	ld a,d
	cp 0ffh
	jr nz,lc2bfh
	ld a,e
	cp 0ffh
	jr nz,lc2bfh
	ld a,b
	or a
	jr z,lc2e6h
lc2bfh:
	ld hl,(vdp_dest)
	add hl,de
	ld (vdp_dest),hl
	ld a,b
	or a
	jr z,lc2a5h
	ld c,b
	ld hl,(vdp_dest)
	call sub_c1e1h
	ld b,c
lc2d2h:
	call stream_read_byte
	out (098h),a
	djnz lc2d2h
	ld e,c
	ld d,000h
	ld hl,(vdp_dest)
	add hl,de
	ld (vdp_dest),hl
	jp lc2a5h
lc2e6h:
	ret
sub_c2e7h:
	ld a,0ffh
	ld (stream_bank),a
	ld (06800h),a
	ld hl,068cdh
	ld (stream_ptr),hl
	jp sparse_vdp_decode
load_bank239_sparse:
	ld a,0efh
	ld (stream_bank),a
	ld (06800h),a
	ld hl,06600h
	ld (stream_ptr),hl
	jp sparse_vdp_decode
sub_c309h:
	jp 0c883h
	ld h,h
	ret z
	ld (06800h),a
	ld hl,07958h
	ld (stream_ptr),hl
	jp sparse_vdp_decode
sub_c31ah:
	jp 0c887h
	ld h,h
	ret z
	ld (06800h),a
	ld hl,06000h
	ld (stream_ptr),hl
	ld a,006h
	ld (vdp_page),a
	jp packbits_vdp_decode
	ld a,0ffh
	ld (stream_bank),a
	ld (06800h),a
	ld hl,06d7dh
	ld (stream_ptr),hl
	jp sparse_vdp_decode
	ld a,0ffh
	ld (stream_bank),a
	ld (06800h),a
	ld hl,06400h
	ld (stream_ptr),hl
	jp sparse_vdp_decode
	ld a,0feh
	ld (stream_bank),a
	ld (06800h),a
	ld hl,07a88h
	ld (stream_ptr),hl
	jp sparse_vdp_decode
	ld a,0ffh
	ld (stream_bank),a
	ld (06800h),a
	ld hl,07194h
	ld (stream_ptr),hl
	jp sparse_vdp_decode
	ld a,0efh
	ld (stream_bank),a
	ld (06800h),a
	ld hl,07068h
	ld (stream_ptr),hl
	jp sparse_vdp_decode
	ld a,0f5h
	ld (stream_bank),a
	ld (06800h),a
	ld hl,06900h
	ld (stream_ptr),hl
	jp sparse_vdp_decode
	ld a,0feh
	ld (stream_bank),a
	ld (06800h),a
	ld hl,06c20h
	ld (stream_ptr),hl
	jp sparse_vdp_decode
load_final_preload_251:
	ld a,0fbh
	ld (stream_bank),a
	ld (06800h),a
	ld hl,06a7ah
	ld (stream_ptr),hl
	ld a,006h
	ld (vdp_page),a
	jp packbits_vdp_decode
	ld a,0f5h
	ld (stream_bank),a
	ld (06800h),a
	ld hl,07613h
	ld (stream_ptr),hl
	jp sparse_vdp_decode
sub_c3ceh:
	jp 0c88bh
	; v0.67: unreachable bytes behind the JP are repurposed as a tiny NEO-8
	; lower-window helper.  It leaves the caller's AF below the CALL return
	; address, returns A=$FF, and explicitly clears HIGH before LOW=$FF.
neo8_palette_low255_prepare:
	pop hl
	push af
	push hl
	xor a
	ld (06801h),a
	dec a
	ret
	defs 10,0FFh
select_palette_bank255:
	call neo8_palette_low255_prepare
	ld (06800h),a
	pop af
	ld l,a
	ld h,000h
	add hl,hl
	add hl,hl
	add hl,hl
	add hl,hl
	add hl,hl
	ld de,07569h
	add hl,de
	di
	xor a
	out (099h),a
	ld a,090h
	out (099h),a
	ld b,020h
	ld c,09ah
	otir
	ei
	ret
sub_c407h:
	call elapsed_since_mode
	ld a,h
	or a
	jr nz,lc41ch
	ld a,l
	cp 037h
	jr nc,lc41ch
	srl a
	srl a
	srl a
	jp select_palette_bank255
lc41ch:
	ld de,00138h
	or a
	sbc hl,de
	jr c,lc43ah
	ld a,h
	or a
	jr nz,lc43fh
	ld a,l
	cp 037h
	jr nc,lc43fh
	srl a
	srl a
	srl a
	ld b,a
	ld a,007h
	sub b
	jp select_palette_bank255
lc43ah:
	ld a,007h
	jp select_palette_bank255
lc43fh:
	xor a
	jp select_palette_bank255
	call elapsed_since_mode
	ld a,h
	or a
	ret nz
	ld a,l
	cp 09ah
	ret nc
	ld e,a
	ld d,000h
	ld a,0ffh
	ld (06800h),a
	ld hl,07869h
	add hl,de
	ld a,(hl)
	add a,008h
	jp select_palette_bank255
dispatch_scene_resource:
	cp 001h
	jp z,lc4a1h
	cp 002h
	jp z,lc4a9h
	cp 003h
	jp z,lc4b1h
	cp 004h
	jp z,lc4b9h
	cp 005h
	jp z,lc4d2h
	cp 006h
	jp z,lc4d6h
	cp 007h
	jp z,lc4dah
	cp 008h
	jp z,lc4deh
	cp 009h
	jp z,lc4e2h
	cp 00ah
	jp z,lc4e6h
	cp 00bh
	jp z,lc4fdh
	cp 00ch
	jp z,lc501h
	cp 00dh
	jp z,lc511h
	ret
lc4a1h:
	xor a
	call select_palette_bank255
	call sub_c2e7h
	ret
lc4a9h:
	xor a
	call select_palette_bank255
	call load_bank239_sparse
	ret
lc4b1h:
	xor a
	call select_palette_bank255
	call sub_c309h
	ret
lc4b9h:
	jp 0c88fh
    defs 13,0FFh        ; v252m delayed-display tail
	nop
	nop
	nop
	nop
	nop
	nop
	nop
	nop
	nop
lc4d2h:
	jp 0c88fh
	nop
lc4d6h:
	jp 0c88fh
	nop
lc4dah:
	jp 0c88fh
	nop
lc4deh:
	jp 0c88fh
	nop
lc4e2h:
	jp 0c89fh
	nop
lc4e6h:
	ld hl,(0fc9eh)
	ld (mode_start_tick),hl
	ld a,0ffh
	ld (palette_anim_flag),a
	call sub_c6cbh
	ret
	nop
	nop
	nop
	nop
	nop
	nop
	nop
	nop
lc4fdh:
	jp 0c8a4h
	nop
lc501h:
	ld a,00fh
	call select_palette_bank255
	ld hl,(0fc9eh)
	ld (mode_start_tick),hl
	xor a
	ld (palette_anim_flag),a
	ret
lc511h:
	ld a,010h
	call select_palette_bank255
	call sub_c12ah
	ld hl,(0fc9eh)
	ld (mode_start_tick),hl
	xor a
	ld (palette_anim_flag),a
	ret
set_scene_resource:
	; v0.57: keep this resident layout byte-exact in size. The C8A9 shim lives
	; in bank256's pre-existing 73-byte resident gap and returns A unchanged
	; for normal modes, or A=13 after the integrated ALKU/U2A route.
	call 0c8a9h
	nop
	nop
	ld (scene_mode),a
	ld hl,(0fc9eh)
	ld (mode_start_tick),hl
	ld a,002h
	ld (redraw_countdown),a
	ret
scene_threshold_reached:
	add a,a
	add a,a
	ld e,a
	ld d,000h
	ld hl,scene_timing_table
	add hl,de
	ld c,(hl)
	inc hl
	ld b,(hl)
	inc hl
	ld e,(hl)
	inc hl
	ld d,(hl)
	ld a,(0c03ch)
	or a
	jr z,lc55eh
	ld a,(0c03ah)
	cp c
	jr c,lc56fh
	jr nz,lc55ch
	ld a,(0c03bh)
	cp b
	jr c,lc56fh
lc55ch:
	scf
	ret
lc55eh:
	ld hl,(0fc9eh)
	ld bc,(scene_start_tick)
	or a
	sbc hl,bc
	or a
	sbc hl,de
	jr c,lc56fh
	scf
	ret
lc56fh:
	or a
	ret
elapsed_since_mode:
	ld hl,(0fc9eh)
	ld de,(mode_start_tick)
	or a
	sbc hl,de
	ret
sub_c57ch:
	ld a,(scene_mode)
	cp 00ah
	jr c,lc58eh
	cp 00ch
	jr c,lc594h
	cp 00dh
	jr c,lc5b4h
	jp lc7a9h
lc58eh:
	ld a,00ah
	call set_scene_resource
	ret
lc594h:
	ld a,(preload_stage)
	cp 003h
	jr nc,lc5a3h
	call load_final_preload_251
	ld a,003h
	ld (preload_stage),a
lc5a3h:
	call sub_c18eh
	call sub_c3ceh
	ld a,004h
	ld (preload_stage),a
	ld a,00ch
	call set_scene_resource
	ret
lc5b4h:
	ld a,(preload_stage)
	cp 004h
	jr nc,lc5c3h
	call sub_c3ceh
	ld a,004h
	ld (preload_stage),a
lc5c3h:
	ld a,00dh
	call set_scene_resource
	ret
lc5c9h:
	xor a
	ld (scene_mode),a
	ld (palette_anim_flag),a
	ld (trigger_latch),a
	ld (preload_stage),a
	ld (0c03dh),a
	ld (0c03ch),a
	ld (0c03ah),a
	ld (0c03bh),a
	ld (0c038h),a
	ld (0c039h),a
	ld hl,(0fc9eh)
	ld (scene_start_tick),hl
	xor a
	call select_palette_bank255
	call sub_c12ah
	xor a
	ld (0c003h),a
	call sub_c156h
	call 040a9h
	ld a,001h
	ld (0c003h),a
	call sub_c156h
    defs 5,0FFh         ; src/components/dots mode15 black init
	ld a,(redraw_countdown)
	or a
	ret z
	call sub_c156h
	ld a,(redraw_countdown)
	dec a
	ld (redraw_countdown),a
	ret
lc61ch:
	call 04488h
	or a
	jr z,lc631h
	ld a,(trigger_latch)
	or a
	jr nz,lc635h
	ld a,001h
	ld (trigger_latch),a
	call sub_c57ch
	ret
lc631h:
	xor a
	ld (trigger_latch),a
lc635h:
	ld hl,(0c038h)
	inc hl
	ld (0c038h),hl
	ld a,(scene_mode)
	cp 00ah
	jr c,lc655h
	cp 00ah
	jp z,lc6aah
	cp 00bh
	jp z,lc6f5h
	cp 00ch
	jp z,lc71ch
	jp lc74fh
lc655h:
	ld a,(scene_mode)
	or a
	jr z,lc662h
	cp 004h
	jr nc,lc662h
	call sub_c407h
lc662h:
	ld a,(scene_mode)
	cp 003h
	jr nz,lc67dh
	ld a,(redraw_countdown)
	or a
	jr nz,lc67dh
	ld a,(preload_stage)
	or a
	jr nz,lc67dh
	call sub_c31ah
	ld a,001h
	ld (preload_stage),a
lc67dh:
	ld a,(scene_mode)
	cp 009h
	jr nz,lc699h
	ld a,(redraw_countdown)
	or a
	jr nz,lc699h
	ld a,(preload_stage)
	cp 002h
	jr nz,lc699h
	call load_final_preload_251
	ld a,003h
	ld (preload_stage),a
lc699h:
	ld a,(scene_mode)
	call scene_threshold_reached
	jp nc,lc7b1h
	ld a,(scene_mode)
	inc a
	call set_scene_resource
	ret
lc6aah:
	ld a,00ah
	call scene_threshold_reached
	ret nc
	ld a,00bh
	call set_scene_resource
	ret
lc6b6h:
	ld a,(scene_mode)
	cp 00ah
	jp nz,0c872h
	ld a,002h
	ld (0d3f0h),a
	ld a,001h
	ld (06001h),a
	jp 04403h
sub_c6cbh:
	ld a,002h
	ld (0d3f0h),a
	ld a,001h
	ld (06001h),a
	jp 04400h
	ld a,001h
	ld (0d3f0h),a
	xor a
	ld (06001h),a
	ld (06801h),a
	ld a,0f5h
	ld (06800h),a
	ret
	nop
	nop
	nop
	nop
	nop
	nop
	nop
	nop
	nop
	nop
	nop
lc6f5h:
	ld a,(preload_stage)
	cp 003h
	jr nz,lc70eh
	ld a,(redraw_countdown)
	or a
	jp nz,lc7b1h
	call sub_c18eh
	call sub_c3ceh
	ld a,004h
	ld (preload_stage),a
lc70eh:
	ld a,00bh
	call scene_threshold_reached
	jp nc,lc7b1h
	ld a,00ch
	call set_scene_resource
	ret
lc71ch:
	jp 0d352h
resident_track_gate:
    defs 46,0FFh        ; composed from runtime_phase_aj
	nop
lc74eh:
	nop
lc74fh:
	call elapsed_since_mode
	ld de,0001bh
	or a
	sbc hl,de
	jr c,lc76dh
	ld a,(palette_anim_flag)
	or a
	jr nz,lc76dh
	call sub_c18eh
	ld a,001h
	ld (palette_anim_flag),a
	ld a,002h
	ld (redraw_countdown),a
lc76dh:
	call elapsed_since_mode
	ld de,00102h
	or a
	sbc hl,de
	jr c,lc780h
	ld a,017h
	call select_palette_bank255
lc77dh:
	jp lc7a9h
lc780h:
	call elapsed_since_mode
	ld de,0001bh
	or a
	sbc hl,de
	jp c,lc7b1h
	ld a,h
	or a
	jr nz,lc795h
	ld a,l
lc791h:
	cp 058h
	jr c,lc799h
lc795h:
	ld a,007h
	jr lc7a1h
lc799h:
	srl a
	srl a
	srl a
	srl a
lc7a1h:
	add a,010h
	call select_palette_bank255
	jp lc7b1h
lc7a9h:
	jp resident_track_gate
	nop
	nop
	nop
	nop
	nop
lc7b1h:
	ret

scene_timing_table:
    ; 13 records x 4 bytes used by scene_threshold_reached.
    db 02h,01h,A1h,03h,03h,01h,6Eh,05h,03h,30h,C0h,06h,04h,30h,8Dh,08h
    db 05h,30h,5Ah,0Ah,06h,30h,26h,0Ch,07h,30h,F3h,0Dh,08h,30h,C0h,0Fh
    db 09h,01h,3Ah,10h,0Bh,2Fh,1Fh,15h,0Ch,37h,26h,17h,0Dh,00h,60h,18h
    db 00h,00h,45h,04h

scene_aux_table:
    ; Remaining resident scene parameter/table data.
    db 12h,01h,12h,01h,12h,01h,11h,01h,11h,01h,11h,01h,11h,01h,11h,01h
    db 01h,00h,00h,00h,00h,00h,00h,00h,00h,00h,00h,00h,00h,00h,56h,06h
    db 46h,05h,45h,04h,33h,02h,12h,01h,21h,01h,11h,01h,11h,01h,11h,01h
    db 00h,00h,00h,00h,60h,00h,60h,00h,10h,00h,00h,00h,00h,00h,22h,02h
    db 12h,01h,12h,01h,11h,01h,11h,01h,11h,01h,11h,01h,11h,01h,01h,00h
    db 01h,00h,00h,00h,01h,00h,00h,00h,00h,00h,00h,00h,77h,07h,56h,05h
    db 00h,00h,00h,00h,00h,00h,00h,00h,00h,00h,00h,00h,00h,00h,00h,00h
    db 00h,00h,00h,00h,00h,00h,00h,00h,00h,00h,00h,00h

; Resident mutable state copied with the runtime.
stream_ptr:         dw 0000h
stream_bank:        db 00h
stream_spare:       db 00h
vdp_page:           db 04h
vdp_dest:           dw 0000h
scene_mode:         db 00h
palette_anim_flag:  db 00h
trigger_latch:      db 00h
preload_stage:      db 00h
redraw_countdown:   db 00h
scene_start_tick:   dw 0000h
mode_start_tick:    dw 0000h

; Second Reality V9958 bank256 RAM-resident helper/runtime
; Stored at bank256 offset $0000 and copied by bank0 to RAM $D000..$D3E7.
; Native Z80 source; future builds do not read or patch a historical ROM.
;
; $D38E..$D39E is reserved for the existing v0.22 VLS selector source patch.
; That 17-byte range is emitted as FF here and composed later by build_clean.py.


	org	0d000h

moonsound_irq_handler:
	push af
	push bc
	push de
	push hl
	ld a,(0d3f0h)
	or a
	jr z,ld039h
	ld a,(0c03dh)
	or a
	jr z,ld017h
	xor a
	ld (0c03dh),a
	call reset_opl4_channels
ld017h:
	ld a,(0d3fdh)
	or a
	jr nz,ld039h
	ld hl,(0d3f2h)
	ld de,(0d3f4h)
	add hl,de
	ld de,0012ch
	or a
	sbc hl,de
	jr c,ld035h
	ld (0d3f2h),hl
	call runtime_tick
	jr ld039h
ld035h:
	add hl,de
	ld (0d3f2h),hl
ld039h:
	xor a
	ld (06000h),a
	ld a,(0d3f0h)
	dec a
	ld (06001h),a
	pop hl
	pop de
	pop bc
	pop af
	ret
moonsound_runtime_init:
	xor a
	ld (0c000h),a
	ld (0d3f0h),a
	ld (0d3f1h),a
	ld (0d3f2h),a
	ld (0d3f3h),a
	ld (0d3f6h),a
	ld (0d3fah),a
	ld (0d3fbh),a
	ld (0d3fch),a
	ld (0d3fdh),a
	ld a,005h
	out (0c6h),a
	ld a,003h
	out (0c7h),a
	ld a,002h
	out (07eh),a
	ld a,011h
	out (07fh),a
	ld a,003h
	out (07eh),a
	ld a,020h
	out (07fh),a
	ld a,004h
	out (07eh),a
	ld a,000h
	out (07fh),a
	ld a,005h
	out (07eh),a
	ld a,000h
	out (07fh),a
	ld a,006h
	out (07eh),a
	ld a,001h
	ld (06001h),a
	ld d,001h
	ld e,050h
ld09dh:
	ld a,d
	ld (06000h),a
	inc d
	ld hl,04000h
	ld bc,02000h
ld0a8h:
	ld a,(hl)
	out (07fh),a
	inc hl
	dec bc
	ld a,b
	or c
	jr nz,ld0a8h
	dec e
	jr nz,ld09dh
	xor a
	ld (06000h),a
	ld hl,04600h
	ld de,0c872h
	ld bc,00280h
	ldir
	xor a
	ld (06001h),a
	ld (06000h),a
	ld a,002h
	out (07eh),a
	ld a,010h
	out (07fh),a
	ld a,0f8h
	out (07eh),a
	ld a,000h
	out (07fh),a
	ld a,0f9h
	out (07eh),a
	ld a,000h
	out (07fh),a
	ld a,051h
	ld (0d3f9h),a
	ld hl,04010h
	ld (0d3f7h),hl
	ld hl,000f0h
	ld (0d3f4h),hl
	ld a,001h
	ld (0d3f0h),a
	ld hl,0fd9fh
	ld (hl),0c3h
	inc hl
	ld (hl),000h
	inc hl
	ld (hl),0d0h
	inc hl
	ld (hl),0c9h
	inc hl
	ld (hl),0c9h
	ret
runtime_tick:
	ld a,001h
	ld (06001h),a
	ld a,(0d3f9h)
	ld (06000h),a
	ld a,(0d3f6h)
	or a
	jr z,ld122h
	dec a
	ld (0d3f6h),a
	jp ld14ah
ld122h:
	call stream_read_byte
	or a
	jr z,ld144h
	bit 7,a
	jr z,ld134h
	and 07fh
	ld (0d3f6h),a
	jp ld14ah
ld134h:
	ld b,a
ld135h:
	call stream_read_byte
	out (07eh),a
	call stream_read_byte
	out (07fh),a
	djnz ld135h
	jp ld14ah
ld144h:
	ld a,001h
	ld (0d3fdh),a
	ret
ld14ah:
	ld hl,(0d3fah)
	inc hl
	ld (0d3fah),hl
	call timeline_event_check
	ret
stream_read_byte:
	ld hl,(0d3f7h)
	ld a,(hl)
	ld e,a
	inc hl
	ld a,h
	cp 060h
	jr nz,ld16ch
	ld h,040h
	ld a,(0d3f9h)
	inc a
	ld (0d3f9h),a
	ld (06000h),a
ld16ch:
	ld (0d3f7h),hl
	ld a,e
	ret
timeline_event_check:
	ld a,(0d3f1h)
	or a
	ret nz
	ld a,(0d3fch)
	cp 00ch
	ret nc
	add a,a
	add a,a
	ld e,a
	ld d,000h
	ld hl,ld240h
	add hl,de
	ld c,(hl)
	inc hl
	ld b,(hl)
	inc hl
	push hl
	ld hl,(0d3fah)
	or a
	sbc hl,bc
	pop hl
	jr c,ld1a8h
	ld a,(hl)
	ld (0c03ah),a
	inc hl
	ld a,(hl)
	ld (0c03bh),a
	ld a,001h
	ld (0c03ch),a
	ld a,(0d3fch)
	inc a
	ld (0d3fch),a
ld1a8h:
	ret
reset_opl4_channels:
	ld d,050h
	ld b,018h
ld1adh:
	ld a,d
	out (07eh),a
	ld a,0ffh
	out (07fh),a
	inc d
	djnz ld1adh
	ld d,068h
	ld b,018h
ld1bbh:
	ld a,d
	out (07eh),a
	ld a,040h
	out (07fh),a
	inc d
	djnz ld1bbh
	ld a,002h
	out (07eh),a
	ld a,011h
	out (07fh),a
	ld a,003h
	out (07eh),a
	ld a,020h
	out (07fh),a
	ld a,004h
	out (07eh),a
	ld a,000h
	out (07fh),a
	ld a,005h
	out (07eh),a
	ld a,000h
	out (07fh),a
	ld a,006h
	out (07eh),a
	ld a,001h
	ld (06001h),a
	ld a,054h
	ld (06000h),a
	ld hl,04000h
	ld bc,00600h
ld1f9h:
	ld a,(hl)
	out (07fh),a
	inc hl
	dec bc
	ld a,b
	or c
	jr nz,ld1f9h
	ld a,002h
	out (07eh),a
	ld a,010h
	out (07fh),a
	ld a,054h
	ld (0d3f9h),a
	ld hl,04610h
	ld (0d3f7h),hl
	ld hl,00104h
	ld (0d3f4h),hl
	xor a
	ld (0d3f2h),a
	ld (0d3f3h),a
	ld (0d3f6h),a
	ld (0d3fah),a
	ld (0d3fbh),a
	ld (0d3fch),a
	ld (0d3fdh),a
	ld (0c03ah),a
	ld (0c03bh),a
	ld (0c03ch),a
	ld a,001h
	ld (0d3f1h),a
	ret
ld240h:
	rst 20h
	ld (bc),a
	ld (bc),a
	ld bc,00458h
	inc bc
	ld bc,00566h
	inc bc
	jr nc,$-39
	ld b,004h
	jr nc,ld299h
	ex af,af'
	dec b
	jr nc,$-70
	add hl,bc
	ld b,030h
	add hl,hl
	dec bc
	rlca
	jr nc,$-100
	inc c
	ex af,af'
	jr nc,$-3
	inc c
	add hl,bc
	ld bc,010e6h
	dec bc
	cpl
	add a,l
	ld (de),a
	inc c
	scf
	add a,b
	inc de
	dec c
	nop
sub_d270h:
	call 04069h
ld273h:
	ld e,(hl)
	inc hl
	ld d,(hl)
	inc hl
	ld b,(hl)
	inc hl
	ld a,b
	or a
	jr z,ld2a3h
	di
	ld a,(0c003h)
	or a
	jr z,ld286h
	set 7,d
ld286h:
	ld a,d
	rlca
	rlca
	and 003h
	out (099h),a
	ld a,08eh
	out (099h),a
	ld a,e
	out (099h),a
	ld a,d
	and 03fh
	or 040h
ld299h:
	out (099h),a
	ld c,098h
	otir
	ei
	nop
	jr ld273h
ld2a3h:
	di
	call 04060h
	ret
ld2a8h:
	call sub_d270h
	ld a,(hl)
	cp 0feh
	ret nz
	inc hl
	ld a,(hl)
	ld (06800h),a
	ld hl,06000h
	jr ld2a8h
	ld a,(0c005h)
	or a
	jp nz,05d42h
	ld hl,(0d3fah)
	ld bc,0fffeh
	or a
	sbc hl,bc
	ret c
	nop
	nop
	jp 069bdh
sub_d2cfh:
	ld a,(hl)
	inc hl
	push af
	ld a,h
	cp 080h
	jr nz,ld2e3h
	ld h,060h
	ld a,(0d3feh)
	inc a
	ld (0d3feh),a
	ld (06800h),a
ld2e3h:
	pop af
	ret
sub_d2e5h:
	ld a,(0c003h)
	add a,a
	ld c,a
	ld a,h
	and 040h
	jr z,ld2f0h
	inc c
ld2f0h:
	ld a,c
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
stream_selector_helper:
	ld ix,00000h
ld306h:
	call sub_d2cfh
	ld e,a
	call sub_d2cfh
	ld d,a
	call sub_d2cfh
	ld b,a
	ld a,d
	cp 0ffh
	jr nz,ld320h
	ld a,e
	cp 0ffh
	jr nz,ld320h
	ld a,b
	or a
	jr z,ld351h
ld320h:
	add ix,de
	ld a,b
	or a
	jr z,ld306h
	ld a,b
	push af
	push hl
	push ix
	pop hl
	di
	call sub_d2e5h
	pop hl
	ld c,098h
	otir
	ld a,h
	cp 080h
	jr nz,ld346h
	ld h,060h
	ld a,(0d3feh)
	inc a
	ld (0d3feh),a
	ld (06800h),a
ld346h:
	ei
	nop
	pop af
	ld e,a
	ld d,000h
	add ix,de
	jp ld306h
ld351h:
	ret
	xor a
	ld (06801h),a
	call 0c443h
	ld a,(0c86dh)
	or a
	jr nz,ld3afh
	ld a,(0d3ffh)
	or a
	jr nz,ld3afh
	call 0c571h
	ld a,h
	or a
	jr nz,ld3b0h
	ld a,l
	cp 09ah
	jr nc,ld3b0h
	ld e,a
	ld a,(0c86ah)
	cp 01bh
	jr nc,ld3afh
	ld c,a
	ld b,000h
	ld a,001h
	ld (06801h),a
	ld a,09ch
	ld (06800h),a
	ld hl,06000h
	add hl,bc
	ld a,e
	cp (hl)
	jr c,ld3abh
    defs 17,0FFh        ; composed from vdp_literal_stream_412_444/runtime_patch.bin
	ld a,(0c86ah)
	inc a
	ld (0c86ah),a
	ld a,001h
	ld (0d3ffh),a
ld3abh:
	xor a
	ld (06801h),a
ld3afh:
	ret
ld3b0h:
	xor a
	ld (06801h),a
	ld a,00dh
	call 0c524h
	ret
	ld a,(0c869h)
	cp 00ch
	jr z,ld3c7h
	sub 004h
	cp 005h
	jr nc,ld3d6h
ld3c7h:
	ld a,(0c86dh)
	or a
	jr nz,ld3d6h
	ld a,(0d3ffh)
	or a
	ret z
	xor a
	ld (0d3ffh),a
ld3d6h:
	call 040a9h
	ld a,(0c003h)
	xor 001h
	ld (0c003h),a
	ret
	ld a,001h
	ld (0d3ffh),a
	ret

; -----------------------------------------------------------------------------
; Second resident section.  Bank0 leaves D3E8..D3FF as writable runtime state;
; executable helpers continue at D400.  The FF gaps are intentional reserved RAM
; slots / unused historical space and are kept explicit rather than opaque.
; -----------------------------------------------------------------------------
    defs 24,0FFh        ; D3E8..D3FF runtime variables, initialized to FF

	jp 0447ah
	jp 044d6h
	push bc
ld407h:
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
	jr z,ld424h
	ei
	nop
	jr ld407h
ld424h:
	pop bc
	ei
	ret
	ld a,(hl)
	inc hl
	push af
	ld a,h
	cp 080h
	jr nz,ld43bh
	ld h,060h
	ld a,(0c864h)
	inc a
	ld (0c864h),a
	ld (06800h),a
ld43bh:
	pop af
	ret
	call 04406h
	di
	ld a,020h
	out (099h),a
	ld a,091h
	out (099h),a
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
	call 04406h
	ret
	ld a,001h
	ld (06801h),a
	defs 2,0FFh        ; D47F..D480 v021_cmd_palette_bank388
	ld (06800h),a
	defs 3,0FFh        ; D484..D486 v021_cmd_palette_ptr_6A00
	di
	xor a
	out (099h),a
	ld a,090h
	out (099h),a
	ei
	ld b,020h
	ld c,09ah
	otir
	di
	ld a,004h
	out (099h),a
	ld a,08eh
	out (099h),a
	xor a
	out (099h),a
	ld a,040h
	out (099h),a
	ei
	ld d,081h
	ld e,003h
ld4abh:
	ld a,d
	ld (06800h),a
	inc d
	ld hl,06000h
	ld a,020h
ld4b5h:
	ld b,000h
	ld c,098h
	otir
	dec a
	jr nz,ld4b5h
	dec e
	jr nz,ld4abh
	ld a,d
	ld (06800h),a
	ld hl,06000h
	ld a,00ah
ld4cah:
	ld b,000h
	ld c,098h
	otir
	dec a
	jr nz,ld4cah
	jp 0c6d8h
	ld a,(0fc9eh)
	ld b,a
	ld a,(0c86ah)
	cp b
	jp z,0c6d8h
	ld a,b
	ld (0c86ah),a
	call 0443dh
	ld hl,(0fc9eh)
	ld de,(0c870h)
	or a
	sbc hl,de
	srl h
	rr l
	ld de,00104h
	or a
	sbc hl,de
	jr c,ld503h
	ld hl,00104h
	jr ld504h
ld503h:
	add hl,de
ld504h:
	ld d,h
	ld e,l
	add hl,hl
	add hl,de
	defs 3,0FFh        ; D508..D50A v021_cmd_table_ptr_6A20
	add hl,de
	ld a,001h
	ld (06801h),a
	defs 2,0FFh        ; D511..D512 v021_cmd_table_bank388
	ld (06800h),a
	ld a,(hl)
	ld (0c864h),a
	inc hl
	ld e,(hl)
	inc hl
	ld d,(hl)
	ex de,hl
	ld a,(0c864h)
	ld (06800h),a
	call 04427h
	ld e,a
	call 04427h
	ld d,a
	ld (0c867h),de
ld531h:
	ld bc,(0c867h)
	ld a,b
	or c
	jr z,ld58ah
	dec bc
	ld (0c867h),bc
	call 04427h
	ld b,a
	call 04427h
	ld c,a
	call 04427h
	ld d,a
	call 04427h
	ld e,a
	call 04427h
	push af
	call 04406h
	di
	ld a,024h
	out (099h),a
	ld a,091h
	out (099h),a
	ld a,b
	out (09bh),a
	xor a
	out (09bh),a
	ld a,c
	out (09bh),a
	ld a,(0c003h)
	out (09bh),a
	ld a,d
	out (09bh),a
	or a
	ld a,000h
	jr nz,ld575h
	inc a
ld575h:
	out (09bh),a
	ld a,e
	out (09bh),a
	xor a
	out (09bh),a
	pop af
	out (09bh),a
	xor a
	out (09bh),a
	ld a,080h
	out (09bh),a
	ei
	jr ld531h
ld58ah:
	call 04406h
	jp 0c6d8h

    defs 112,0FFh       ; D590..D5FF reserved/unused

	ld a,(0c869h)
	cp 004h
	jr c,ld60eh
	cp 009h
	jr nc,ld60eh
	xor a
	jr ld629h
ld60eh:
	jp 0c60ch
	ld a,001h
	jr ld629h
	ld a,002h
	jr ld629h
	ld a,003h
	jr ld629h
	ld (0d3ech),a
	push af
	ld a,007h
	call 0c3e4h
	pop af
	ld a,004h
ld629h:
	call 0c8f2h
	ret
	ld a,005h
	jp 0c89bh
	ld a,006h
	jp 0c89bh

    ; v0.57 integration shim. This 73-byte ROM block is copied by the existing
    ; D000 loader from bank256:$4637 to RAM $C8A9. Keep all internal branches
    ; relative because assembler labels here are D637-based while execution is
    ; relocated to C8A9. External calls/jumps use their real RAM addresses.
    ;
    ; Called from bank245 set_scene_resource with A=requested mode.
    ; Normal mode: dispatch as before and return A unchanged.
    ; Mode 4 is the exact post-Dolby boundary: modes 0..3 remain the original
    ; black-background letter intro; the old planet/underground credit route
    ; beginning at mode 4 is replaced by the integrated ALKU/U2A sequence.
    ; After the replacement PAM/PRAX explosion, resume here with A=13 so the
    ; inherited monster/checkerboard scene is dispatched after required preloads.
intro_v057_scene_shim_reloc_d637:
    cp 004h
    jr z,intro_v057_launch_rel
    push af
    call 0c45fh            ; dispatch_scene_resource
    pop af
    ret
intro_v057_launch_rel:
    xor a
    ld (06801h),a          ; NEO-8 HIGH FIRST
    ld a,002h
    ld (06800h),a
    jp 06000h              ; physical bank2 loader, never returns here directly
intro_v057_resume_rel:
    ; Relocated execution address is $C8BF (22 bytes after $C8A9).
    ; v0.60 never calls the retired mode4 visual dispatcher. Stage2 in that path
    ; was only a preload/timeline latch; establish it directly, then perform the
    ; real stage3/stage4 preload routines and dispatch the scene requested in A.
    push af                ; preserve requested A=12
    ld a,002h
    ld (0c86ch),a          ; preload_stage = 2, no old post-Dolby scene side effects
    ld a,(0c86ch)
    cp 003h
    jr nc,intro_v057_have_stage3_rel
    call 0c3a7h            ; load_final_preload_251
    ld a,003h
    ld (0c86ch),a
intro_v057_have_stage3_rel:
    ld a,(0c86ch)
    cp 004h
    jr nc,intro_v057_prepared_rel
    call 0c18eh            ; same final setup as old mode11/fast-forward path
    call 0c3ceh
    ld a,004h
    ld (0c86ch),a
intro_v057_prepared_rel:
    pop af                 ; restore requested scene (v0.62 PAM path uses A=13)
    push af
    call 0c45fh            ; dispatch inherited scene resource path
    pop af
    ret
    defs 5,0FFh            ; remainder of original D637..D67F 73-byte gap

	cp 000h
	jp z,0c9fah
	cp 001h
	jp z,0c91dh
	cp 002h
	jp z,0c951h
	cp 003h
	jp z,0c962h
	cp 005h
	jp z,0c96ch
	cp 006h
	jp z,0c976h
	jp 0c980h
	xor a
	ld (06801h),a
	ld a,0f5h
	ld (06800h),a
	ret
	ld a,001h
	ld (06801h),a
	ld a,0ceh
	ld (0c864h),a
	ld (06800h),a
	ld hl,06000h
	ld (0c862h),hl
	call 0c29fh
	jp 0c913h
	push af
	ld a,001h
	ld (06801h),a
	pop af
	ld (0c864h),a
	ld (06800h),a
	ld a,b
	ld (0c866h),a
	ld hl,06000h
	ld (0c862h),hl
	call 0c210h
	ret
	ld a,0c7h
	ld b,004h
	call 0c936h
	ld a,0c9h
	ld b,006h
	call 0c936h
	jp 0c913h
	ld a,0cch
	ld b,006h
	call 0c936h
	jp 0c913h
	ld a,0cfh
	ld b,004h
	call 0c936h
	jp 0c913h
	ld a,0d1h
	ld b,004h
	call 0c936h
	jp 0c913h
	ld a,(0d3ech)
	cp 004h
	jr nz,ld720h
	ld hl,(0fc9eh)
	ld (0d3eah),hl
	ld a,002h
	ld (0c86ch),a
ld720h:
	ld a,0ffh
	ld (0d3e8h),a
	ret
	push bc
ld727h:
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
	jr z,ld744h
	ei
	nop
	jr ld727h
ld744h:
	pop bc
	ei
	ret
	push af
	call 0c998h
	pop af
	ld h,a
	di
	ld a,020h
	out (099h),a
	ld a,091h
	out (099h),a
	ld a,b
	out (09bh),a
	xor a
	out (09bh),a
	out (09bh),a
	ld a,h
	out (09bh),a
	ld a,c
	out (09bh),a
	xor a
	out (09bh),a
	out (09bh),a
	ld a,(0c003h)
	out (09bh),a
	ld a,d
	out (09bh),a
	ld a,e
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
	call 0c998h
	ret
	ld hl,(0fc9eh)
	ld de,(0d3eah)
	or a
	sbc hl,de
	srl h
	rr l
	srl h
	rr l
	srl h
	rr l
	ld a,h
	or a
	jr z,ld7a6h
	ld a,0ffh
	jr ld7a7h
ld7a6h:
	ld a,l
ld7a7h:
	ld (0d3edh),a
	ld b,a
	ld a,(0d3e8h)
	cp b
	ret z
	ld a,b
	ld (0d3e8h),a
	ld a,(0d3edh)
	neg
	ld (0d3e9h),a
	ld a,(0d3edh)
	or a
	jr z,ld7e3h
	ld b,a
	ld c,000h
	ld a,(0d3e9h)
	ld d,a
	ld e,000h
	ld a,002h
	call 0c9b9h
	ld b,000h
	ld a,(0d3e9h)
	ld c,a
	ld a,(0d3edh)
	ld d,a
	ld e,000h
	ld a,003h
	call 0c9b9h
	jr ld7f0h
ld7e3h:
	ld b,000h
	ld c,000h
	ld d,000h
	ld e,001h
	ld a,002h
	call 0c9b9h
ld7f0h:
	ld a,(0c869h)
	sub 004h
	ld l,a
	ld h,000h
	add hl,hl
	ld de,0ca96h
	add hl,de
	ld e,(hl)
	inc hl
	ld d,(hl)
	ex de,hl
	ld a,001h
	ld (06801h),a
	ld a,0cbh
	ld (0d3feh),a
	ld (06800h),a
	call 0d302h
	xor a
	ld (06801h),a
	ld a,0f5h
	ld (06800h),a
	xor a
	ld (0c86dh),a
	ld a,001h
	ld (0d3ffh),a
	ret

; D824..D82D small threshold/pointer table consumed by the high resident hooks.
    db 000h,060h,004h,063h,009h,067h,0D3h,06Ah,086h,06Eh

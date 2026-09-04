; Bank28 292-byte stream runtime copied from ROM $79D1 to RAM $C8F2.
; $C9B8-$CA15 is independently canonical v252k lens_preload_helper source.

	org	0c8f2h

	jp stream_tick		;c8f2
	di			;c8f5
	ld a,(0c003h)		;c8f6
	or a			;c8f9
	ld a,026h		;c8fa
	jr z,lc900h		;c8fc
	ld a,027h		;c8fe
lc900h:
	out (099h),a		;c900
	ld a,082h		;c902
	out (099h),a		;c904
	ret			;c906
set_vram_write_address:
	ld a,002h		;c907
	out (099h),a		;c909
	ld a,08eh		;c90b
	out (099h),a		;c90d
	ld a,l			;c90f
	out (099h),a		;c910
	ld a,h			;c912
	and 03fh		;c913
	or 040h		;c915
	out (099h),a		;c917
	ret			;c919
map_stream_bank:
	xor a			;c91a
	ld (06801h),a		;c91b
	ld a,(0caf5h)		;c91e
	ld (06800h),a		;c921
	ret			;c924
restore_bank28:
	xor a			;c925
	ld (06801h),a		;c926
	ld a,01ch		;c929
	ld (06800h),a		;c92b
	ret			;c92e
decode_stream_record:
	di			;c92f
	call map_stream_bank		;c930
	ld a,(hl)			;c933
	inc hl			;c934
	ld (0ca6ch),a		;c935
	and 001h		;c938
	jp nz,lc977h		;c93a
	ld a,(hl)			;c93d
	inc hl			;c93e
	ld (0ca6bh),a		;c93f
	or a			;c942
	jp z,lc996h		;c943
lc946h:
	ld e,(hl)			;c946
	inc hl			;c947
	ld d,(hl)			;c948
	inc hl			;c949
	ld a,d			;c94a
	srl a		;c94b
	srl a		;c94d
	inc a			;c94f
	ld b,a			;c950
	ld a,d			;c951
	and 003h		;c952
	ld c,a			;c954
	push hl			;c955
	ld a,(0c003h)		;c956
	or a			;c959
	ld a,018h		;c95a
	jr z,lc960h		;c95c
	ld a,01ch		;c95e
lc960h:
	add a,c			;c960
	ld h,a			;c961
	ld l,e			;c962
	call set_vram_write_address		;c963
	pop hl			;c966
	ld c,098h		;c967
	otir		;c969
	ld a,(0ca6bh)		;c96b
	dec a			;c96e
	ld (0ca6bh),a		;c96f
	jr nz,lc946h		;c972
	jp lc996h		;c974
lc977h:
	push hl			;c977
	ld a,(0c003h)		;c978
	or a			;c97b
	ld hl,01800h		;c97c
	jr z,lc984h		;c97f
	ld hl,01c00h		;c981
lc984h:
	call set_vram_write_address		;c984
	pop hl			;c987
	ld c,098h		;c988
	ld b,000h		;c98a
	otir		;c98c
	ld b,000h		;c98e
	otir		;c990
	ld b,000h		;c992
	otir		;c994
lc996h:
	call restore_bank28		;c996
	ret			;c999
stream_tick:
	ld hl,(0caf6h)		;c99a
	call decode_stream_record		;c99d
	ld (0caf6h),hl		;c9a0
	ld a,(0ca6ch)		;c9a3
	and 080h		;c9a6
	jr z,lc9b7h		;c9a8
	ld a,(0caf5h)		;c9aa
	inc a			;c9ad
	ld (0caf5h),a		;c9ae
	ld hl,06000h		;c9b1
	ld (0caf6h),hl		;c9b4
lc9b7h:
	ret			;c9b7

; Existing canonical source is composed here after this template.
lens_preload_helper_hole:
    defs 94,0FFh

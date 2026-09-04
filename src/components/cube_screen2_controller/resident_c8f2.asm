; Cube 329-byte stream runtime copied to RAM $C8F2.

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
	ld a,(0caf4h)		;c91a
	ld (06801h),a		;c91d
	ld a,(0caf5h)		;c920
	ld (06800h),a		;c923
	ret			;c926
restore_bank45:
	xor a			;c927
	ld (06801h),a		;c928
	ld a,02dh		;c92b
	ld (06800h),a		;c92d
	ret			;c930
decode_name_record:
	di			;c931
	call map_stream_bank		;c932
	ld a,(hl)			;c935
	inc hl			;c936
	ld (0ca6ch),a		;c937
	and 001h		;c93a
	jp nz,lc979h		;c93c
	ld a,(hl)			;c93f
	inc hl			;c940
	ld (0ca6bh),a		;c941
	or a			;c944
	jp z,lc998h		;c945
lc948h:
	ld e,(hl)			;c948
	inc hl			;c949
	ld d,(hl)			;c94a
	inc hl			;c94b
	ld a,d			;c94c
	srl a		;c94d
	srl a		;c94f
	inc a			;c951
	ld b,a			;c952
	ld a,d			;c953
	and 003h		;c954
	ld c,a			;c956
	push hl			;c957
	ld a,(0c003h)		;c958
	or a			;c95b
	ld a,018h		;c95c
	jr z,lc962h		;c95e
	ld a,01ch		;c960
lc962h:
	add a,c			;c962
	ld h,a			;c963
	ld l,e			;c964
	call set_vram_write_address		;c965
	pop hl			;c968
	ld c,098h		;c969
	otir		;c96b
	ld a,(0ca6bh)		;c96d
	dec a			;c970
	ld (0ca6bh),a		;c971
	jr nz,lc948h		;c974
	jp lc998h		;c976
lc979h:
	push hl			;c979
	ld a,(0c003h)		;c97a
	or a			;c97d
	ld hl,01800h		;c97e
	jr z,lc986h		;c981
	ld hl,01c00h		;c983
lc986h:
	call set_vram_write_address		;c986
	pop hl			;c989
	ld c,098h		;c98a
	ld b,000h		;c98c
	otir		;c98e
	ld b,000h		;c990
	otir		;c992
	ld b,000h		;c994
	otir		;c996
lc998h:
	call restore_bank45		;c998
	ret			;c99b
stream_tick:
	ld hl,(0caf6h)		;c99c
	call decode_name_record		;c99f
	ld (0caf6h),hl		;c9a2
	ld a,(0ca6ch)		;c9a5
	and 080h		;c9a8
	jr z,lc9c9h		;c9aa
	ld a,(0ca7bh)		;c9ac
	inc a			;c9af
	ld (0ca7bh),a		;c9b0
	ld e,a			;c9b3
	ld d,000h		;c9b4
	ld hl,07f80h		;c9b6
	add hl,de			;c9b9
	ld a,(hl)			;c9ba
	ld (0caf5h),a		;c9bb
	ld a,001h		;c9be
	ld (0caf4h),a		;c9c0
	ld hl,06000h		;c9c3
	ld (0caf6h),hl		;c9c6
lc9c9h:
	ret			;c9c9
	ld a,(0ca7bh)		;c9ca
	cp 008h		;c9cd
	jr nc,lca3ah		;c9cf
	ld b,a			;c9d1
	cp 004h		;c9d2
	jr c,lc9ddh		;c9d4
	sub 004h		;c9d6
	ld b,a			;c9d8
	ld a,02dh		;c9d9
	jr lc9dfh		;c9db
lc9ddh:
	ld a,02ch		;c9dd
lc9dfh:
	ld c,a			;c9df
	xor a			;c9e0
	ld (06801h),a		;c9e1
	ld a,c			;c9e4
	ld (06800h),a		;c9e5
	ld a,b			;c9e8
	add a,a			;c9e9
	add a,b			;c9ea
	add a,a			;c9eb
	add a,060h		;c9ec
	ld h,a			;c9ee
	ld l,000h		;c9ef
	ld a,(0ca7bh)		;c9f1
	cp 004h		;c9f4
	jr c,lca03h		;c9f6
	sub 004h		;c9f8
	ld b,a			;c9fa
	ld a,b			;c9fb
	add a,a			;c9fc
	add a,b			;c9fd
	add a,a			;c9fe
	add a,020h		;c9ff
	jr lca08h		;ca01
lca03h:
	ld b,a			;ca03
	ld a,b			;ca04
	add a,a			;ca05
	add a,b			;ca06
	add a,a			;ca07
lca08h:
	ld d,a			;ca08
	ld e,000h		;ca09
	ex de,hl			;ca0b
	call set_vram_write_address		;ca0c
	ex de,hl			;ca0f
	ld c,098h		;ca10
	ld b,000h		;ca12
	otir		;ca14
	ld b,000h		;ca16
	otir		;ca18
	ld b,000h		;ca1a
	otir		;ca1c
	ld b,000h		;ca1e
	otir		;ca20
	ld b,000h		;ca22
	otir		;ca24
	ld b,000h		;ca26
	otir		;ca28
	xor a			;ca2a
	ld (06801h),a		;ca2b
	ld a,02dh		;ca2e
	ld (06800h),a		;ca30
	ld a,(0ca7bh)		;ca33
	inc a			;ca36
	ld (0ca7bh),a		;ca37
lca3ah:
	ret			;ca3a

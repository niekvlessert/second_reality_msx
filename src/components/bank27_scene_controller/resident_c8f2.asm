; 186-byte stream runtime copied from bank27 $619F to RAM $C8F2.

	org	0c8f2h

	jp lc91ah		;c8f2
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
lc91ah:
	di			;c91a
	ld a,(0caf4h)		;c91b
	ld (06801h),a		;c91e
	ld a,(0caf5h)		;c921
	ld (06800h),a		;c924
	ld hl,(0caf6h)		;c927
	push hl			;c92a
	ld a,(0c003h)		;c92b
	or a			;c92e
	ld hl,01800h		;c92f
	jr z,lc937h		;c932
	ld hl,01c00h		;c934
lc937h:
	call set_vram_write_address		;c937
	pop hl			;c93a
	ld c,098h		;c93b
	ld b,000h		;c93d
	otir		;c93f
	ld b,000h		;c941
	otir		;c943
	ld b,000h		;c945
	otir		;c947
	xor a			;c949
	ld (06801h),a		;c94a
	ld a,01bh		;c94d
	ld (06800h),a		;c94f
	ret			;c952
	di			;c953
	ld a,(0ca7bh)		;c954
	cp 010h		;c957
	jr nc,lc9abh		;c959
	ld b,a			;c95b
	cp 008h		;c95c
	jr c,lc967h		;c95e
	sub 008h		;c960
	ld b,a			;c962
	ld a,01ch		;c963
	jr lc969h		;c965
lc967h:
	ld a,015h		;c967
lc969h:
	ld (06800h),a		;c969
	ld a,b			;c96c
	add a,a			;c96d
	add a,b			;c96e
	add a,060h		;c96f
	ld h,a			;c971
	ld l,000h		;c972
	ld a,(0ca7bh)		;c974
	cp 008h		;c977
	jr c,lc983h		;c979
	sub 008h		;c97b
	add a,a			;c97d
	add a,b			;c97e
	add a,020h		;c97f
	jr lc985h		;c981
lc983h:
	add a,a			;c983
	add a,b			;c984
lc985h:
	ld d,a			;c985
	ld e,000h		;c986
	ex de,hl			;c988
	call set_vram_write_address		;c989
	ex de,hl			;c98c
	ld c,098h		;c98d
	ld b,000h		;c98f
	otir		;c991
	ld b,000h		;c993
	otir		;c995
	ld b,000h		;c997
	otir		;c999
	xor a			;c99b
	ld (06801h),a		;c99c
	ld a,01bh		;c99f
	ld (06800h),a		;c9a1
	ld a,(0ca7bh)		;c9a4
	inc a			;c9a7
	ld (0ca7bh),a		;c9a8
lc9abh:
	ret			;c9ab

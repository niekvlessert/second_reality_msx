; Cube mapped controller at $7800. Embedded runtime is stored at $78DD and copied to RAM $C8F2.
resident_rom_start equ 078DDh
palette_black equ 07A26h
palette_cube equ 07A46h


	org	07800h

	ld a,(0ca7ch)		;7800
	cp 008h		;7803
	jr nc,l782fh		;7805
	di			;7807
	ld hl,078ddh		;7808
	ld de,0c8f2h		;780b
	ld bc,00149h		;780e
	ldir		;7811
	ld hl,0ffffh		;7813
	ld (0ca7fh),hl		;7816
	ld (0ca60h),hl		;7819
	xor a			;781c
	ld (0ca7bh),a		;781d
	ld (0d3ffh),a		;7820
	ld hl,07a26h		;7823
	call write_palette32		;7826
	ld a,008h		;7829
	ld (0ca7ch),a		;782b
	ei			;782e
l782fh:
	ld a,(0ca7ch)		;782f
	cp 008h		;7832
	jr nz,l787ah		;7834
	ld hl,(0d3fah)		;7836
	ex de,hl			;7839
	ld hl,(0ca7fh)		;783a
	or a			;783d
	sbc hl,de		;783e
	jr z,l7849h		;7840
	ex de,hl			;7842
	ld (0ca7fh),hl		;7843
	call 0c9cah		;7846
l7849h:
	ld a,(0ca7bh)		;7849
	cp 008h		;784c
	ret c			;784e
	ld hl,06000h		;784f
	ld (0caf6h),hl		;7852
	xor a			;7855
	ld (0ca7bh),a		;7856
	ld (0d3ffh),a		;7859
	ld a,0deh		;785c
	ld (0caf5h),a		;785e
	ld a,001h		;7861
	ld (0caf4h),a		;7863
	call 0c8f2h		;7866
	ld hl,00000h		;7869
	ld (0ca60h),hl		;786c
	ld a,001h		;786f
	ld (0d3ffh),a		;7871
	ld a,009h		;7874
	ld (0ca7ch),a		;7876
	ret			;7879
l787ah:
	ld a,(0d3ffh)		;787a
	or a			;787d
	ret nz			;787e
	ld a,(0ca7ch)		;787f
	cp 009h		;7882
	jr nz,l789bh		;7884
	ld hl,(0d3fah)		;7886
	ld de,02e9eh		;7889
	or a			;788c
	sbc hl,de		;788d
	ret c			;788f
	ld hl,07a46h		;7890
	call write_palette32		;7893
	ld a,00ah		;7896
	ld (0ca7ch),a		;7898
l789bh:
	ld hl,(0d3fah)		;789b
	ld de,02e9eh		;789e
	or a			;78a1
	sbc hl,de		;78a2
	ret c			;78a4
	srl h		;78a5
	rr l		;78a7
	ex de,hl			;78a9
	ld hl,(0ca60h)		;78aa
	inc hl			;78ad
	ld (0ca62h),hl		;78ae
	ex de,hl			;78b1
	or a			;78b2
	sbc hl,de		;78b3
	ret c			;78b5
	ld hl,(0ca62h)		;78b6
	ld de,002e0h		;78b9
	or a			;78bc
	sbc hl,de		;78bd
	ret nc			;78bf
	call 0c8f2h		;78c0
	ld hl,(0ca62h)		;78c3
	ld (0ca60h),hl		;78c6
	ld a,001h		;78c9
	ld (0d3ffh),a		;78cb
	ret			;78ce
write_palette32:
	xor a			;78cf
	out (099h),a		;78d0
	ld a,090h		;78d2
	out (099h),a		;78d4
	ld b,020h		;78d6
	ld c,09ah		;78d8
	otir		;78da
	ret			;78dc

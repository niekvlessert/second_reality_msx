; Bank 41 mapped-ROM scene controller.
resident_rom_start equ 07899h
palette_primary equ 0796Bh


	org	07800h

	ld a,(0ca7ch)		;7800
	cp 003h		;7803
	jr nc,l7836h		;7805
	di			;7807
	ld hl,07899h		;7808
	ld de,0c8f2h		;780b
	ld bc,000d2h		;780e
	ldir		;7811
	ld hl,0ffffh		;7813
	ld (0ca60h),hl		;7816
	ld hl,06000h		;7819
	ld (0caf6h),hl		;781c
	xor a			;781f
	ld (0ca7bh),a		;7820
	ld (0d3ffh),a		;7823
	ld a,0b9h		;7826
	ld (0caf5h),a		;7828
	ld a,003h		;782b
	ld (0caf4h),a		;782d
	ld a,003h		;7830
	ld (0ca7ch),a		;7832
	ei			;7835
l7836h:
	ld a,(0ca7ch)		;7836
	cp 003h		;7839
	jr nz,l7853h		;783b
	ld hl,(0d3fah)		;783d
	ld de,01d7ch		;7840
	or a			;7843
	sbc hl,de		;7844
	jr c,l7853h		;7846
	ld hl,0796bh		;7848
	call write_palette32		;784b
	ld a,004h		;784e
	ld (0ca7ch),a		;7850
l7853h:
	ld a,(0d3ffh)		;7853
	or a			;7856
	ret nz			;7857
	ld hl,(0d3fah)		;7858
	ld de,01d78h		;785b
	or a			;785e
	sbc hl,de		;785f
	srl h		;7861
	rr l		;7863
	ex de,hl			;7865
	ld hl,(0ca60h)		;7866
	inc hl			;7869
	ld (0ca62h),hl		;786a
	ex de,hl			;786d
	or a			;786e
	sbc hl,de		;786f
	ret c			;7871
	ld hl,(0ca62h)		;7872
	ld de,004beh		;7875
	or a			;7878
	sbc hl,de		;7879
	ret nc			;787b
	call 0c8f2h		;787c
	ld hl,(0ca62h)		;787f
	ld (0ca60h),hl		;7882
	ld a,001h		;7885
	ld (0d3ffh),a		;7887
	ret			;788a
write_palette32:
	xor a			;788b
	out (099h),a		;788c
	ld a,090h		;788e
	out (099h),a		;7890
	ld b,020h		;7892
	ld c,09ah		;7894
	otir		;7896
	ret			;7898

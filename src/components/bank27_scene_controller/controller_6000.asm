; Bank27 mapped scene controller at $6000. Six timing operands are deliberate $FFFF composition placeholders.

	org	06000h

	ld a,(0ca7ah)		;6000
	or a			;6003
	jr nz,l602bh		;6004
	di			;6006
	ld hl,0619fh		;6007
	ld de,0c8f2h		;600a
	ld bc,000bah		;600d
	ldir		;6010
	ld hl,0ffffh		;6012
	ld (0ca60h),hl		;6015
	ld (0ca7fh),hl		;6018
	xor a			;601b
	ld (0d3ffh),a		;601c
	ld (0ca7bh),a		;601f
	ld (0ca7ch),a		;6022
	ld a,001h		;6025
	ld (0ca7ah),a		;6027
	ei			;602a
l602bh:
	ld hl,(0d3fah)		;602b
	ld de,0ffffh		;602e
	or a			;6031
	sbc hl,de		;6032
	jr c,l6049h		;6034
	ld a,(0ca7ch)		;6036
	cp 003h		;6039
	jp nc,l6128h		;603b
	ld a,(0ca7bh)		;603e
	cp 010h		;6041
	jp nc,l6128h		;6043
	jp l6116h		;6046
l6049h:
	ld hl,(0d3fah)		;6049
	ld de,0ffffh		;604c
	or a			;604f
	sbc hl,de		;6050
	jp nc,l6116h		;6052
	ld hl,(0d3fah)		;6055
	ld de,0ffffh		;6058
	or a			;605b
	sbc hl,de		;605c
	jp nc,l6108h		;605e
	ld hl,(0d3fah)		;6061
	ld de,0ffffh		;6064
	or a			;6067
	sbc hl,de		;6068
	jp nc,l60eeh		;606a
	ld a,(0d3ffh)		;606d
	or a			;6070
	ret nz			;6071
	ld hl,(0ca60h)		;6072
	inc hl			;6075
	ld (0ca62h),hl		;6076
	ld de,0002dh		;6079
	or a			;607c
	sbc hl,de		;607d
	ret nc			;607f
	ld hl,(0ca62h)		;6080
	ld de,0ffffh		;6083
	add hl,de			;6086
	ex de,hl			;6087
	ld hl,(0d3fah)		;6088
	or a			;608b
	sbc hl,de		;608c
	ret c			;608e
	ld a,(0ca63h)		;608f
	or a			;6092
	jr nz,l60b8h		;6093
	ld a,(0ca62h)		;6095
	cp 00ah		;6098
	jr z,l60afh		;609a
	jr nc,l60b8h		;609c
	ld l,a			;609e
	ld h,000h		;609f
	add hl,hl			;60a1
	add hl,hl			;60a2
	add hl,hl			;60a3
	add hl,hl			;60a4
	add hl,hl			;60a5
	ld de,06369h		;60a6
	add hl,de			;60a9
	call write_palette32		;60aa
	jr l60b8h		;60ad
l60afh:
	call upload_static_vram_blocks		;60af
	ld hl,064a9h		;60b2
	call write_palette32		;60b5
l60b8h:
	ld hl,(0ca62h)		;60b8
	ld c,a			;60bb
	ld b,000h		;60bc
	ld de,0000ah		;60be
l60c1h:
	xor a			;60c1
	sbc hl,de		;60c2
	jr c,l60c9h		;60c4
	inc b			;60c6
	jr l60c1h		;60c7
l60c9h:
	add hl,de			;60c9
	ld a,b			;60ca
	add a,016h		;60cb
	ld (0caf5h),a		;60cd
	xor a			;60d0
	ld (0caf4h),a		;60d1
	ld a,l			;60d4
	add a,a			;60d5
	add a,l			;60d6
	add a,060h		;60d7
	ld h,a			;60d9
	ld l,000h		;60da
	ld (0caf6h),hl		;60dc
	call 0c8f2h		;60df
	ld hl,(0ca62h)		;60e2
	ld (0ca60h),hl		;60e5
	ld a,001h		;60e8
	ld (0d3ffh),a		;60ea
	ret			;60ed
l60eeh:
	call time_changed		;60ee
	ret z			;60f1
	ld hl,(0d3fah)		;60f2
	ld de,0ffffh		;60f5
	or a			;60f8
	sbc hl,de		;60f9
	add hl,hl			;60fb
	add hl,hl			;60fc
	add hl,hl			;60fd
	add hl,hl			;60fe
	add hl,hl			;60ff
	ld de,064c9h		;6100
	add hl,de			;6103
	call write_palette32		;6104
	ret			;6107
l6108h:
	call time_changed		;6108
	ret z			;610b
	ld hl,06a69h		;610c
	call write_palette32		;610f
	call 0c953h		;6112
	ret			;6115
l6116h:
	xor a			;6116
	ld (0d3ffh),a		;6117
	ld hl,handoff_to_bank28		;611a
	ld de,0ca50h		;611d
	ld bc,0000dh		;6120
	ldir		;6123
	jp 0ca50h		;6125
l6128h:
	ld hl,handoff_to_bank41		;6128
	ld de,0ca50h		;612b
	ld bc,0000dh		;612e
	ldir		;6131
	jp 0ca50h		;6133
time_changed:
	ld hl,(0d3fah)		;6136
	ex de,hl			;6139
	ld hl,(0ca7fh)		;613a
	or a			;613d
	sbc hl,de		;613e
	jr z,l614ah		;6140
	ex de,hl			;6142
	ld (0ca7fh),hl		;6143
	ld a,001h		;6146
	or a			;6148
	ret			;6149
l614ah:
	xor a			;614a
	ret			;614b
upload_static_vram_blocks:
	di			;614c
	ld a,002h		;614d
	out (099h),a		;614f
	ld a,08eh		;6151
	out (099h),a		;6153
	xor a			;6155
	out (099h),a		;6156
	ld a,04fh		;6158
	out (099h),a		;615a
	ld hl,06259h		;615c
	ld b,088h		;615f
	ld c,098h		;6161
	otir		;6163
	xor a			;6165
	out (099h),a		;6166
	ld a,06fh		;6168
	out (099h),a		;616a
	ld hl,062e1h		;616c
	ld b,088h		;616f
	ld c,098h		;6171
	otir		;6173
	ei			;6175
	ret			;6176
write_palette32:
	xor a			;6177
	out (099h),a		;6178
	ld a,090h		;617a
	out (099h),a		;617c
	ld b,020h		;617e
	ld c,09ah		;6180
	otir		;6182
	ret			;6184
handoff_to_bank28:
	di			;6185
	xor a			;6186
	ld (06801h),a		;6187
	ld a,01ch		;618a
	ld (06800h),a		;618c
	jp 07800h		;618f
handoff_to_bank41:
	di			;6192
	xor a			;6193
	ld (06801h),a		;6194
	ld a,029h		;6197
	ld (06800h),a		;6199
	jp 07800h		;619c

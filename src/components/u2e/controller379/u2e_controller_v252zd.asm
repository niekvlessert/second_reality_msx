; v2.52ZD: exact source reconstruction of the profiler-tested v2.52ZB direct-stream controller.
; Generated with bundled z80dasm 1.1.6 and round-tripped byte-exactly through tools/z80asm.py.
; z80dasm 1.1.6
; command line: /mnt/data/v252za_work/tools/z80dasm-linux-x86_64 -a -g 0x6000 -l /mnt/data/v252za_work/build/u2e_controller_v252zb.bin

	org	06000h

	ld a,(0ca82h)		;6000
	cp 0a6h		;6003
	jp z,l6082h		;6005
	di			;6008
	ld hl,06800h		;6009
	ld de,0ca00h		;600c
	ld bc,00012h		;600f
	ldir		;6012
	call 0ca00h		;6014
	di			;6017
	ld a,023h		;6018
	out (099h),a		;601a
	ld a,081h		;601c
	out (099h),a		;601e
	ei			;6020
	call sub_6247h		;6021
	ld hl,06840h		;6024
	ld de,08200h		;6027
	ld bc,00025h		;602a
	ldir		;602d
	ld hl,06880h		;602f
	ld de,08240h		;6032
	ld bc,00024h		;6035
	ldir		;6038
	ld hl,068c0h		;603a
	ld de,08280h		;603d
	ld bc,00033h		;6040
	ldir		;6043
	ld hl,06920h		;6045
	ld de,08300h		;6048
	ld bc,00080h		;604b
	ldir		;604e
	ld hl,06a20h		;6050
	ld de,08400h		;6053
	ld bc,00066h		;6056
	ldir		;6059
	xor a			;605b
	ld (0c003h),a		;605c
	call 04081h		;605f
	ld a,001h		;6062
	ld (0c003h),a		;6064
	call 04081h		;6067
	xor a			;606a
	ld (0c003h),a		;606b
	ld (0c005h),a		;606e
	ld hl,0ffffh		;6071
	ld (081c0h),hl		;6074
	ld hl,0ffffh		;6077
	ld (081c8h),hl		;607a
	ld a,0a6h		;607d
	ld (0ca82h),a		;607f
l6082h:
	ld hl,(0d3fah)		;6082
	ld de,04328h		;6085
	or a			;6088
	sbc hl,de		;6089
	jp c,l60dch		;608b
	srl h		;608e
	rr l		;6090
	ld de,002eeh		;6092
	or a			;6095
	sbc hl,de		;6096
	jp nc,l60dch		;6098
	add hl,de			;609b
	ld (081c2h),hl		;609c
	ld de,(081c0h)		;609f
	or a			;60a3
	sbc hl,de		;60a4
	jp z,l60dch		;60a6
	ld hl,(081c2h)		;60a9
	bit 0,l		;60ac
	jp nz,l60c0h		;60ae
	push hl			;60b1
	srl h		;60b2
	rr l		;60b4
	call sub_619ah		;60b6
	pop hl			;60b9
	ld (081c0h),hl		;60ba
	jp l60dch		;60bd
l60c0h:
	push hl			;60c0
	dec hl			;60c1
	ld de,(081c0h)		;60c2
	or a			;60c6
	sbc hl,de		;60c7
	pop hl			;60c9
	jp nz,l60d6h		;60ca
	push hl			;60cd
	srl h		;60ce
	rr l		;60d0
	call sub_61efh		;60d2
	pop hl			;60d5
l60d6h:
	ld hl,(081c2h)		;60d6
	ld (081c0h),hl		;60d9
l60dch:
	ret			;60dc
sub_60ddh:
	add hl,hl			;60dd
	ld d,h			;60de
	ld e,l			;60df
	add hl,hl			;60e0
	add hl,hl			;60e1
	add hl,de			;60e2
	add hl,de			;60e3
	add hl,de			;60e4
	ld de,06b00h		;60e5
	add hl,de			;60e8
	ret			;60e9
sub_60eah:
	push hl			;60ea
	call sub_60ddh		;60eb
	ld a,(hl)			;60ee
	ld (081cdh),a		;60ef
	inc hl			;60f2
	ld a,(hl)			;60f3
	ld (081cch),a		;60f4
	inc hl			;60f7
	ld e,(hl)			;60f8
	inc hl			;60f9
	ld d,(hl)			;60fa
	inc hl			;60fb
	ld c,(hl)			;60fc
	inc hl			;60fd
	ld b,(hl)			;60fe
	ld (081ceh),de		;60ff
	ld h,b			;6103
	ld l,c			;6104
	or a			;6105
	sbc hl,de		;6106
	ld (081d0h),hl		;6108
	call 08200h		;610b
	ld a,(08000h)		;610e
	ld (081c6h),a		;6111
	ld hl,08001h		;6114
	ld (081c4h),hl		;6117
	pop hl			;611a
	ld (081deh),hl		;611b
	xor a			;611e
	ld (081cah),a		;611f
	ret			;6122
	push hl			;6123
	ld a,003h		;6124
	ld (081cbh),a		;6126
	call sub_6298h		;6129
	pop hl			;612c
	call sub_60eah		;612d
	call sub_6143h		;6130
	ret			;6133
	push hl			;6134
	call sub_6298h		;6135
	pop hl			;6138
	call sub_60eah		;6139
	ld hl,(0d3fah)		;613c
	ld (081c8h),hl		;613f
	ret			;6142
sub_6143h:
	ld a,(081c6h)		;6143
	or a			;6146
	jp z,l6154h		;6147
l614ah:
	call sub_6181h		;614a
	ld a,(081c6h)		;614d
	or a			;6150
	jp nz,l614ah		;6151
l6154h:
	ld a,001h		;6154
	ld (081cah),a		;6156
	ret			;6159
	ld a,(081cah)		;615a
	or a			;615d
	ret nz			;615e
	ld hl,(0d3fah)		;615f
	ld de,(081c8h)		;6162
	or a			;6166
	sbc hl,de		;6167
	ret z			;6169
	ld hl,(0d3fah)		;616a
	ld (081c8h),hl		;616d
	ld b,020h		;6170
l6172h:
	ld a,(081c6h)		;6172
	or a			;6175
	jp z,l6154h		;6176
	push bc			;6179
	call sub_6181h		;617a
	pop bc			;617d
	djnz l6172h		;617e
	ret			;6180
sub_6181h:
	ld hl,(081c4h)		;6181
	ld b,(hl)			;6184
	inc hl			;6185
	ld c,(hl)			;6186
	inc hl			;6187
	ld d,(hl)			;6188
	inc hl			;6189
	ld e,(hl)			;618a
	inc hl			;618b
	ld (081c4h),hl		;618c
	call sub_6346h		;618f
	ld a,(081c6h)		;6192
	dec a			;6195
	ld (081c6h),a		;6196
	ret			;6199
sub_619ah:
	ld (081e0h),hl		;619a
	ld a,(0c003h)		;619d
	ld (081cbh),a		;61a0
	call sub_62d5h		;61a3
	call 04071h		;61a6
	ld hl,(081e0h)		;61a9
	call sub_60eah		;61ac
	call sub_6143h		;61af
	ld hl,(081e0h)		;61b2
	call sub_61d4h		;61b5
	call sub_6247h		;61b8
	ld a,(0c003h)		;61bb
	call 040a9h		;61be
	di			;61c1
	ld a,063h		;61c2
	out (099h),a		;61c4
	ld a,081h		;61c6
	out (099h),a		;61c8
	ei			;61ca
	ld a,(0c003h)		;61cb
	xor 001h		;61ce
	ld (0c003h),a		;61d0
	ret			;61d3
sub_61d4h:
	call sub_60ddh		;61d4
	ld a,(hl)			;61d7
	ld (081cdh),a		;61d8
	inc hl			;61db
	ld a,(hl)			;61dc
	ld (081cch),a		;61dd
	inc hl			;61e0
	inc hl			;61e1
	inc hl			;61e2
	ld e,(hl)			;61e3
	inc hl			;61e4
	ld d,(hl)			;61e5
	ld (081ceh),de		;61e6
	call 08400h		;61ea
	ret			;61ed
	ret			;61ee
sub_61efh:
	ld a,(0c003h)		;61ef
	xor 001h		;61f2
	ld (081cbh),a		;61f4
	call 04071h		;61f7
	push hl			;61fa
	call sub_60ddh		;61fb
	ld de,00006h		;61fe
	add hl,de			;6201
	ld a,(hl)			;6202
	ld (081cdh),a		;6203
	inc hl			;6206
	ld a,(hl)			;6207
	ld (081cch),a		;6208
	inc hl			;620b
	ld e,(hl)			;620c
	inc hl			;620d
	ld d,(hl)			;620e
	inc hl			;620f
	push hl			;6210
	ld (081ceh),de		;6211
	call sub_622fh		;6215
	pop hl			;6218
	ld a,(hl)			;6219
	ld (081cdh),a		;621a
	inc hl			;621d
	ld a,(hl)			;621e
	ld (081cch),a		;621f
	inc hl			;6222
	ld e,(hl)			;6223
	inc hl			;6224
	ld d,(hl)			;6225
	ld (081ceh),de		;6226
	call sub_622fh		;622a
	pop hl			;622d
	ret			;622e
sub_622fh:
	call 08240h		;622f
l6232h:
	ld a,(081d2h)		;6232
	or a			;6235
	ret z			;6236
	call 08300h		;6237
	call sub_6301h		;623a
	ld a,(081d2h)		;623d
	dec a			;6240
	ld (081d2h),a		;6241
	jp l6232h		;6244
sub_6247h:
	di			;6247
	ld hl,06a00h		;6248
	xor a			;624b
	out (099h),a		;624c
	ld a,090h		;624e
	out (099h),a		;6250
	ld b,020h		;6252
	ld c,09ah		;6254
	db 0xED,0xB3		;6256
	ei			;6258
	ret			;6259
	call 04071h		;625a
	di			;625d
	ld a,020h		;625e
	out (099h),a		;6260
	ld a,091h		;6262
	out (099h),a		;6264
	xor a			;6266
	out (09bh),a		;6267
	out (09bh),a		;6269
	ld a,02eh		;626b
	out (09bh),a		;626d
	ld a,002h		;626f
	out (09bh),a		;6271
	xor a			;6273
	out (09bh),a		;6274
	out (09bh),a		;6276
	ld a,02eh		;6278
	out (09bh),a		;627a
	ld a,(081cbh)		;627c
	out (09bh),a		;627f
	xor a			;6281
	out (09bh),a		;6282
	inc a			;6284
	out (09bh),a		;6285
	ld a,078h		;6287
	out (09bh),a		;6289
	xor a			;628b
	out (09bh),a		;628c
	out (09bh),a		;628e
	out (09bh),a		;6290
	ld a,0d0h		;6292
	out (09bh),a		;6294
	ei			;6296
	ret			;6297
sub_6298h:
	call 04071h		;6298
	di			;629b
	ld a,020h		;629c
	out (099h),a		;629e
	ld a,091h		;62a0
	out (099h),a		;62a2
	xor a			;62a4
	out (09bh),a		;62a5
	out (09bh),a		;62a7
	ld a,02eh		;62a9
	out (09bh),a		;62ab
	ld a,003h		;62ad
	out (09bh),a		;62af
	xor a			;62b1
	out (09bh),a		;62b2
	out (09bh),a		;62b4
	ld a,02eh		;62b6
	out (09bh),a		;62b8
	ld a,002h		;62ba
	out (09bh),a		;62bc
	xor a			;62be
	out (09bh),a		;62bf
	inc a			;62c1
	out (09bh),a		;62c2
	ld a,078h		;62c4
	out (09bh),a		;62c6
	xor a			;62c8
	out (09bh),a		;62c9
	out (09bh),a		;62cb
	out (09bh),a		;62cd
	ld a,0d0h		;62cf
	out (09bh),a		;62d1
	ei			;62d3
	ret			;62d4
sub_62d5h:
	call 04071h		;62d5
	di			;62d8
	call 04078h		;62d9
	xor a			;62dc
	out (09bh),a		;62dd
	out (09bh),a		;62df
	ld a,02eh		;62e1
	out (09bh),a		;62e3
	ld a,(081cbh)		;62e5
	out (09bh),a		;62e8
	xor a			;62ea
	out (09bh),a		;62eb
	inc a			;62ed
	out (09bh),a		;62ee
	ld a,078h		;62f0
	out (09bh),a		;62f2
	xor a			;62f4
	out (09bh),a		;62f5
	out (09bh),a		;62f7
	out (09bh),a		;62f9
	ld a,0c0h		;62fb
	out (09bh),a		;62fd
	ei			;62ff
	ret			;6300
sub_6301h:
	ld a,(0c100h)		;6301
	ld e,a			;6304
	ld a,(0c101h)		;6305
	add a,02eh		;6308
	ld d,a			;630a
	ld a,(0c102h)		;630b
	ld b,a			;630e
	ld a,d			;630f
	srl a		;6310
	ld h,a			;6312
	ld a,000h		;6313
	jp nc,l631ah		;6315
	ld a,080h		;6318
l631ah:
	add a,e			;631a
	ld l,a			;631b
	ld a,(081cbh)		;631c
	or a			;631f
	jp z,l6327h		;6320
	ld a,h			;6323
	add a,080h		;6324
	ld h,a			;6326
l6327h:
	di			;6327
	ld a,h			;6328
	and 0c0h		;6329
	rlca			;632b
	rlca			;632c
	out (099h),a		;632d
	ld a,08eh		;632f
	out (099h),a		;6331
	ld a,l			;6333
	out (099h),a		;6334
	ld a,h			;6336
	and 03fh		;6337
	or 040h		;6339
	out (099h),a		;633b
	ld hl,0c103h		;633d
	ld c,098h		;6340
	db 0xED,0xB3		;6342
	ei			;6344
	ret			;6345
sub_6346h:
	ld a,b			;6346
	ld (081d6h),a		;6347
	ld a,c			;634a
	ld (081d7h),a		;634b
	ld a,d			;634e
	ld (081d8h),a		;634f
	ld a,e			;6352
	ld (081d9h),a		;6353
	xor a			;6356
	ld (081dch),a		;6357
	ld a,(081d8h)		;635a
	ld b,a			;635d
	ld a,(081d6h)		;635e
	cp b			;6361
	jp c,l6374h		;6362
	jp z,l6382h		;6365
	sub b			;6368
	ld (081dah),a		;6369
	ld a,004h		;636c
	ld (081dch),a		;636e
	jp l6386h		;6371
l6374h:
	ld a,b			;6374
	ld c,a			;6375
	ld a,(081d6h)		;6376
	ld b,a			;6379
	ld a,c			;637a
	sub b			;637b
	ld (081dah),a		;637c
	jp l6386h		;637f
l6382h:
	xor a			;6382
	ld (081dah),a		;6383
l6386h:
	ld a,(081d9h)		;6386
	ld b,a			;6389
	ld a,(081d7h)		;638a
	cp b			;638d
	jp c,l63a5h		;638e
	jp z,l63b3h		;6391
	sub b			;6394
	ld (081dbh),a		;6395
	ld b,a			;6398
	ld a,(081dch)		;6399
	or 008h		;639c
	ld (081dch),a		;639e
	ld a,b			;63a1
	jp l63b7h		;63a2
l63a5h:
	ld a,b			;63a5
	ld c,a			;63a6
	ld a,(081d7h)		;63a7
	ld b,a			;63aa
	ld a,c			;63ab
	sub b			;63ac
	ld (081dbh),a		;63ad
	jp l63b7h		;63b0
l63b3h:
	xor a			;63b3
	ld (081dbh),a		;63b4
l63b7h:
	ld a,(081dah)		;63b7
	ld b,a			;63ba
	ld a,(081dbh)		;63bb
	cp b			;63be
	jp c,l63d5h		;63bf
	jp z,l63d5h		;63c2
	ld c,a			;63c5
	ld a,(081dch)		;63c6
	or 001h		;63c9
	ld (081dch),a		;63cb
	ld a,c			;63ce
	ld d,a			;63cf
	ld a,b			;63d0
	ld e,a			;63d1
	jp l63dbh		;63d2
l63d5h:
	ld a,b			;63d5
	ld d,a			;63d6
	ld a,(081dbh)		;63d7
	ld e,a			;63da
l63dbh:
	call 04071h		;63db
	di			;63de
	call 04078h		;63df
	ld a,(081d6h)		;63e2
	out (09bh),a		;63e5
	xor a			;63e7
	out (09bh),a		;63e8
	ld a,(081d7h)		;63ea
	add a,02eh		;63ed
	out (09bh),a		;63ef
	ld a,(081cbh)		;63f1
	out (09bh),a		;63f4
	ld a,d			;63f6
	out (09bh),a		;63f7
	xor a			;63f9
	out (09bh),a		;63fa
	ld a,e			;63fc
	out (09bh),a		;63fd
	xor a			;63ff
	out (09bh),a		;6400
	ld a,007h		;6402
	out (09bh),a		;6404
	ld a,(081dch)		;6406
	out (09bh),a		;6409
	ld a,070h		;640b
	out (09bh),a		;640d
	ei			;640f
	ret			;6410

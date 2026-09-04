
	org	0c100h

setup_vdp_command_state:
	call 04071h		;c100
	call 0432ah		;c103
	xor a			;c106
	out (09bh),a		;c107
	out (09bh),a		;c109
	ld a,052h		;c10b
	out (09bh),a		;c10d
	ld a,002h		;c10f
	out (09bh),a		;c111
	xor a			;c113
	out (09bh),a		;c114
	out (09bh),a		;c116
	ld a,052h		;c118
	out (09bh),a		;c11a
	ld a,(0c003h)		;c11c
	out (09bh),a		;c11f
	xor a			;c121
	out (09bh),a		;c122
	inc a			;c124
	out (09bh),a		;c125
	ld a,026h		;c127
	out (09bh),a		;c129
	xor a			;c12b
	out (09bh),a		;c12c
	xor a			;c12e
	out (09bh),a		;c12f
	out (09bh),a		;c131
	ld a,0d0h		;c133
	out (09bh),a		;c135
	ret			;c137
issue_vdp_rect:
	ld a,(lc2e7h)		;c138
	or a			;c13b
	jr z,rect_done		;c13c
	call 04071h		;c13e
	call 0432ah		;c141
	ld a,(lc2e3h)		;c144
	out (09bh),a		;c147
	xor a			;c149
	out (09bh),a		;c14a
	ld a,(lc2e4h)		;c14c
	out (09bh),a		;c14f
	ld a,003h		;c151
	out (09bh),a		;c153
	ld a,(lc2e5h)		;c155
	out (09bh),a		;c158
	xor a			;c15a
	out (09bh),a		;c15b
	ld a,(lc2e6h)		;c15d
	out (09bh),a		;c160
	ld a,(0c003h)		;c162
	out (09bh),a		;c165
	ld a,(lc2e7h)		;c167
	out (09bh),a		;c16a
	xor a			;c16c
	out (09bh),a		;c16d
	ld a,004h		;c16f
	out (09bh),a		;c171
	xor a			;c173
	out (09bh),a		;c174
	xor a			;c176
	out (09bh),a		;c177
	xor a			;c179
	out (09bh),a		;c17a
	ld a,098h		;c17c
	out (09bh),a		;c17e
rect_done:
	ret			;c180
render_parameter_records:
	ld hl,parameter_records		;c181
	ld a,01bh		;c184
	ld (lc2e2h),a		;c186
record_loop:
	ld a,(hl)			;c189
	inc hl			;c18a
	ld (lc2e4h),a		;c18b
	ld a,(hl)			;c18e
	inc hl			;c18f
	ld (lc2e6h),a		;c190
	ld a,(hl)			;c193
	inc hl			;c194
	ld (lc2e5h),a		;c195
	ld a,(hl)			;c198
	inc hl			;c199
	ld (lc2e7h),a		;c19a
	ld a,(hl)			;c19d
	inc hl			;c19e
	ld (lc2e8h),a		;c19f
	push hl			;c1a2
	ld hl,(lc2e0h)		;c1a3
	ld a,(lc2e8h)		;c1a6
	ld e,a			;c1a9
	ld d,000h		;c1aa
	add hl,de			;c1ac
	ld a,l			;c1ad
	ld (lc2e3h),a		;c1ae
	ld a,h			;c1b1
	or a			;c1b2
	jr z,no_page_carry		;c1b3
	ld a,(lc2e4h)		;c1b5
	add a,020h		;c1b8
	ld (lc2e4h),a		;c1ba
no_page_carry:
	ld a,(lc2e3h)		;c1bd
	ld b,a			;c1c0
	ld a,(lc2e7h)		;c1c1
	add a,b			;c1c4
	jr nc,single_segment		;c1c5
	ld a,(lc2e3h)		;c1c7
	ld b,a			;c1ca
	xor a			;c1cb
	sub b			;c1cc
	ld (lc2e9h),a		;c1cd
	ld b,a			;c1d0
	ld a,(lc2e7h)		;c1d1
	sub b			;c1d4
	ld (lc2eah),a		;c1d5
	ld a,(lc2e9h)		;c1d8
	ld (lc2e7h),a		;c1db
	call issue_vdp_rect		;c1de
	ld a,(lc2e5h)		;c1e1
	ld b,a			;c1e4
	ld a,(lc2e9h)		;c1e5
	add a,b			;c1e8
	ld (lc2e5h),a		;c1e9
	xor a			;c1ec
	ld (lc2e3h),a		;c1ed
	ld a,(lc2e4h)		;c1f0
	add a,020h		;c1f3
	ld (lc2e4h),a		;c1f5
	ld a,(lc2eah)		;c1f8
	ld (lc2e7h),a		;c1fb
	call issue_vdp_rect		;c1fe
	jr record_done		;c201
single_segment:
	call issue_vdp_rect		;c203
record_done:
	pop hl			;c206
	ld a,(lc2e2h)		;c207
	dec a			;c20a
	ld (lc2e2h),a		;c20b
	jr z,records_done		;c20e
	jp record_loop		;c210
records_done:
	ret			;c213
	ld hl,(0c038h)		;c214
	ld de,00186h		;c217
	or a			;c21a
	sbc hl,de		;c21b
	jr nc,after_0186_window		;c21d
	ld a,0dbh		;c21f
	ld (06800h),a		;c221
	call 0703dh		;c224
	ld a,0dch		;c227
	ld (06800h),a		;c229
	ret			;c22c
after_0186_window:
	ld de,00153h		;c22d
	or a			;c230
	sbc hl,de		;c231
	jr nc,clamp_time_0153		;c233
	ld hl,(0c038h)		;c235
	ld de,00186h		;c238
	or a			;c23b
	sbc hl,de		;c23c
	jr render_current_frame		;c23e
clamp_time_0153:
	ld hl,00153h		;c240
render_current_frame:
	ld (lc2e0h),hl		;c243
	call setup_vdp_command_state		;c246
	call render_parameter_records		;c249
	call 04071h		;c24c
	xor a			;c24f
	call 05dc7h		;c250
	ld a,0dch		;c253
	ld (06800h),a		;c255
	ret			;c258

; 27 five-byte VDP rectangle parameter records consumed by render_parameter_records.
parameter_records:
    db 00h,54h,20h,36h,00h    ; record 00
    db 00h,54h,5Dh,29h,3Dh    ; record 01
    db 00h,54h,8Dh,24h,6Dh    ; record 02
    db 04h,58h,1Dh,39h,00h    ; record 03
    db 04h,58h,61h,25h,44h    ; record 04
    db 04h,58h,94h,1Fh,77h    ; record 05
    db 08h,5Ch,1Ah,34h,00h    ; record 06
    db 08h,5Ch,63h,11h,49h    ; record 07
    db 08h,5Ch,82h,06h,68h    ; record 08
    db 08h,5Ch,97h,25h,7Dh    ; record 09
    db 0Ch,60h,17h,33h,00h    ; record 10
    db 0Ch,60h,66h,0Dh,4Fh    ; record 11
    db 0Ch,60h,83h,03h,6Ch    ; record 12
    db 0Ch,60h,9Dh,1Fh,86h    ; record 13
    db 10h,64h,14h,36h,00h    ; record 14
    db 10h,64h,66h,0Dh,52h    ; record 15
    db 10h,64h,0A4h,15h,90h    ; record 16
    db 14h,68h,11h,3Eh,00h    ; record 17
    db 14h,68h,52h,03h,41h    ; record 18
    db 14h,68h,6Ah,06h,59h    ; record 19
    db 14h,68h,0AAh,0Bh,99h    ; record 20
    db 18h,6Ch,0Eh,41h,00h    ; record 21
    db 18h,6Ch,6Ah,05h,5Ch    ; record 22
    db 18h,6Ch,0ABh,0Ah,9Dh    ; record 23
    db 1Ch,70h,0Bh,44h,00h    ; record 24
    db 1Ch,70h,6Ah,05h,5Fh    ; record 25
    db 1Ch,70h,0B4h,04h,0A9h    ; record 26

; Mutable state copied into RAM with the resident block.
lc2e0h:
    db 00h,00h
lc2e2h:
    db 00h
lc2e3h:
    db 00h
lc2e4h:
    db 00h
lc2e5h:
    db 00h
lc2e6h:
    db 00h
lc2e7h:
    db 00h
lc2e8h:
    db 00h
lc2e9h:
    db 00h
lc2eah:
    db 00h

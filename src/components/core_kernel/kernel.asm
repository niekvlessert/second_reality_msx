; Second Reality V9958/MSX fixed bank-0 kernel -- canonical v2.52ZS source
; Recovered from the final live kernel with control-flow-aware disassembly and
; semantic reconstruction of every embedded table/resource. This file is the
; canonical owner of ROM bank 0; it is not assembled over a base ROM.
;
; NOTE: the historical fixed kernel has two intentional overlapping entry points:
; $4403 enters the operand byte of OUT ($AA),A as XOR D; $4427 enters the
; address operand of LD ($C004),A as INC B / RET NZ. The primary instruction
; encoding is retained exactly; external callers may still target those addresses.

	org 04000h

MAPPED_BANK_BASE equ 06000h   ; mapper window used by scene/resource banks

header_start:
	db 041h,042h                 ; MSX ROM signature "AB"
	dw startup_start             ; init entry = $4018
	db 00h,00h,00h,00h,00h,00h,00h,00h,00h,00h,00h,00h
header_end:
; NEO-8 mapper signature. openMSX recognizes these exact eight bytes at ROM
; offset $0010 and selects the 10-bit NEO-8 mapper without an override.
neo8_mapper_signature:
	db 052h,04Fh,04Dh,05Fh,04Eh,045h,04Fh,038h ; "ROM_NEO8"

; v0.49 compact startup. The old $4010-$4045 startup contained 18 padding NOPs;
; compacting those leaves room for the mapper signature while keeping $4046 and
; every subsequent fixed-kernel address unchanged.
startup_start:
	ld a,005h
	call 0005fh
	call sub_5d90h
	call sub_4046h
l4023h:
	di
	call sub_4060h
	call sub_5c1ch
	call sub_4071h
	call sub_4069h
	ei
	halt
	di
	call 0caach
	call 0d2b9h
	jp l4023h
	; Preserve historical $4046 entry for all remaining fixed-kernel code.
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
sub_4046h:
	call sub_42d8h
	call sub_5b00h
	ret
	nop
	nop
sub_404fh:
	xor a
	out (099h),a
	ld a,090h
	out (099h),a
	ld hl,startup_data_start
	ld b,020h
	ld c,09ah
	otir
	ret
sub_4060h:
	ld a,002h
	out (099h),a
	ld a,08fh
	out (099h),a
	ret
sub_4069h:
	xor a
	out (099h),a
	ld a,08fh
	out (099h),a
	ret
sub_4071h:
	jp l5be0h
	nop
	nop
	nop
	nop
sub_4078h:
	ld a,024h
	out (099h),a
	ld a,091h
	out (099h),a
	ret
sub_4081h:
	call sub_4071h
	call sub_4078h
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
	ld a,0c0h
	out (09bh),a
	ret
sub_40a9h:
	jp kernel_b_start
	or a
	jr z,l40b3h
	ld a,03fh
	jr l40b5h
l40b3h:
	ld a,01fh
l40b5h:
	out (099h),a
	ld a,082h
	out (099h),a
	ret
sub_40bch:
	add a,a
	ld e,a
	ld d,000h
	ld hl,0c100h
	add hl,de
	ld e,(hl)
	inc hl
	ld d,(hl)
	ex de,hl
	ret
sub_40c9h:
	ld d,(hl)
	inc hl
	ld a,(hl)
	inc hl
	ld (0c001h),a
l40d0h:
	ld e,(hl)
	inc hl
	ld a,(hl)
	inc hl
	ld (0c002h),a
l40d7h:
	ld b,(hl)
	inc hl
	ld c,(hl)
	inc hl
	call sub_40f5h
	ld a,e
	add a,b
	ld e,a
	ld a,(0c002h)
	dec a
	ld (0c002h),a
	jr nz,l40d7h
	inc d
	ld a,(0c001h)
	dec a
	ld (0c001h),a
	jr nz,l40d0h
	ret
sub_40f5h:
	call sub_4071h
	call sub_4078h
	ld a,e
	out (09bh),a
	xor a
	out (09bh),a
	ld a,d
	out (09bh),a
	ld a,(0c003h)
	out (09bh),a
	ld a,b
	out (09bh),a
	xor a
	out (09bh),a
	inc a
	out (09bh),a
	xor a
	out (09bh),a
	ld a,c
	out (09bh),a
	xor a
	out (09bh),a
	ld a,0c0h
	out (09bh),a
	ret
startup_data_start:
; 16-colour V9958 palette uploaded by $404F ($9A port).
startup_palette_4120:
	db 00h,00h,04h,01h,45h,04h,07h,03h
	db 30h,00h,23h,01h,54h,03h,25h,02h
	db 50h,01h,43h,01h,64h,04h,45h,03h
	db 70h,02h,53h,02h,74h,04h,55h,04h
; 40 little-endian phase/timing thresholds retained by the fixed kernel.
phase_timing_thresholds_4140:
	dw 4200h,46ACh,46ACh,4CA4h,4CA4h
	dw 52D2h,52D2h,592Ah,592Ah,5EA8h
	dw 5EA8h,6430h,6430h,69E6h,69E6h
	dw 6FCEh,6FCEh,75F6h,75F6h,7B94h
	dw 7B94h,7B94h,8164h,8164h,8776h
	dw 8776h,8DFAh,8DFAh,945Ah,945Ah
	dw 99D0h,99D0h,9FE6h,9FE6h,A5E8h
	dw A5E8h,ACDAh,ACDAh,B2A0h,B2A0h
kernel_a_start:
	di
	call sub_404fh
	xor a
	out (099h),a
	ld a,087h
	out (099h),a
	ld a,02ah
	out (099h),a
	ld a,088h
	out (099h),a
	xor a
	out (099h),a
	ld a,097h
	out (099h),a
	xor a
	out (099h),a
	ld a,099h
	out (099h),a
	xor a
	out (099h),a
	ld a,09ah
	out (099h),a
	xor a
	out (099h),a
	ld a,09bh
	out (099h),a
	ld a,01fh
	out (099h),a
	ld a,082h
	out (099h),a
	call sub_4060h
	xor a
	ld (0c003h),a
	call sub_4081h
	call sub_4071h
	ld a,001h
	ld (0c003h),a
	call sub_4081h
	call sub_4071h
	call sub_4060h
	ld a,001h
	ld (0c003h),a
	ret
l41e8h:
	ld a,006h
	out (099h),a
	ld a,080h
	out (099h),a
	xor a
	out (099h),a
	ld a,099h
	out (099h),a
	jp kernel_d_start

; $41FA-$41FF unused FF gap between dispatcher groups.
padding_41fa:
	db 0FFh,0FFh,0FFh,0FFh,0FFh,0FFh
sub_4200h:
	call kernel_a_start
	xor a
	ld (0c004h),a
	ld (0c000h),a
	call sub_422eh
	ret
	ld a,(0c000h)
	inc a
	cp 007h
	jr c,l422ah
	xor a
	ld (0c000h),a
	ld a,(0c004h)
	inc a
	cp 00eh
	jr c,l4223h
	xor a
l4223h:
	ld (0c004h),a
	call sub_422eh
	ret
l422ah:
	ld (0c000h),a
	ret
sub_422eh:
	ret
	inc b
	ret nz
	add a,002h
	ld (06800h),a
	ld hl,MAPPED_BANK_BASE
	ld de,0c100h
	call sub_4240h
	ret
sub_4240h:
	ld bc,0ffffh
	push bc
	inc bc
	ld a,080h
l4247h:
	call sub_4275h
	ldir
	add a,a
	jr c,l425ch
	call sub_4275h
l4252h:
	ex (sp),hl
	push hl
	add hl,de
	ldir
	pop hl
	ex (sp),hl
	add a,a
	jr nc,l4247h
l425ch:
	pop bc
	ld c,0feh
	call sub_4276h
	inc c
	ret z
	ld b,c
	ld c,(hl)
	inc hl
	rr b
	rr c
	push bc
	ld bc,00001h
	call nc,sub_427dh
	inc bc
	jr l4252h
sub_4275h:
	inc c
sub_4276h:
	add a,a
	jr nz,l427ch
	ld a,(hl)
	inc hl
	rla
l427ch:
	ret c
sub_427dh:
	add a,a
	rl c
	rl b
	jr sub_4276h
l4284h:
	ld a,023h
	out (099h),a
	ld a,081h
	out (099h),a
	ld a,00eh
	out (099h),a
	ld a,080h
	out (099h),a
	ld a,00bh
	out (099h),a
	ld a,099h
	out (099h),a
	ld a,03fh
	out (099h),a
	ld a,082h
	out (099h),a
	xor a
	out (099h),a
	ld a,097h
	out (099h),a
	xor a
	out (099h),a
	ld a,09ah
	out (099h),a
	xor a
	out (099h),a
	ld a,09bh
	out (099h),a
	nop
	nop
	nop
	nop
	nop
	nop
	xor a
	call sub_4547h
	ld a,001h
	call sub_4547h
	call sub_4071h
	xor a
	ld (0c003h),a
	ld a,063h
	out (099h),a
	ld a,081h
	out (099h),a
	ret
sub_42d8h:
	xor a
	ld (0c000h),a
	di
	ld a,001h
	ld (06801h),a
	xor a
	ld (06800h),a
	ld hl,MAPPED_BANK_BASE
	ld de,0d000h
	ld bc,003e8h
	ldir
	xor a
	ld (06801h),a
	ld a,0ffh
	ld (06800h),a
	call 0d049h
	ret

; $42FE-$42FF alignment gap.
padding_42fe:
	db 0FFh,0FFh
sub_4300h:
	call sub_4200h
	xor a
	ld (0c005h),a
	call sub_430bh
	ret
sub_430bh:
	; v0.70: retired cold-start checkerboard loader. Physical bank 1 used to
	; contain the obsolete perspective-board segment stream and this routine
	; decoded it into VRAM before the actual black-text intro. Clear the active
	; SCREEN5 page through the BIOS instead, so display-on after the blocking
	; audio load reveals only black. Bank 1 is no longer built.
	call 000C3h          ; CLS
	ret
	defs 27,0FFh
sub_432ah:
	ld a,020h
	out (099h),a
	ld a,091h
	out (099h),a
	ret
sub_4333h:
	call sub_4071h
	call sub_432ah
	xor a
	out (09bh),a
	out (09bh),a
	xor a
	out (09bh),a
	ld a,002h
	out (09bh),a
	xor a
	out (09bh),a
	out (09bh),a
	xor a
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
	xor a
	out (09bh),a
	out (09bh),a
	ld a,0d0h
	out (09bh),a
	ret
	ld a,(0c005h)
	or a
	jr nz,l437bh
	call sub_4333h
	ld a,(0c000h)
	call sub_40bch
	jp l4387h
l437bh:
	call sub_4081h
	ld a,(0c000h)
	call sub_40bch
	jp l43b7h
l4387h:
	ld d,(hl)
	inc hl
	ld a,(hl)
	inc hl
	ld (0c001h),a
l438eh:
	ld e,(hl)
	inc hl
	ld a,(hl)
	inc hl
	ld (0c002h),a
l4395h:
	ld b,(hl)
	inc hl
	ld c,(hl)
	inc hl
	ld a,c
	or a
	jr z,l43a0h
	call sub_40f5h
l43a0h:
	ld a,e
	add a,b
	ld e,a
	ld a,(0c002h)
	dec a
	ld (0c002h),a
	jr nz,l4395h
	inc d
	ld a,(0c001h)
	dec a
	ld (0c001h),a
	jr nz,l438eh
	ret
l43b7h:
	ld a,(hl)
	inc hl
	ld (0c006h),a
l43bch:
	ld e,(hl)
	inc hl
	ld d,(hl)
	inc hl
	ld c,(hl)
	inc hl
	call sub_43cfh
	ld a,(0c006h)
	dec a
	ld (0c006h),a
	jr nz,l43bch
	ret
sub_43cfh:
	call sub_4071h
	call sub_4078h
	ld a,e
	out (09bh),a
	xor a
	out (09bh),a
	ld a,d
	out (09bh),a
	ld a,(0c003h)
	out (09bh),a
	ld a,002h
	out (09bh),a
	xor a
	out (09bh),a
	ld a,002h
	out (09bh),a
	xor a
	out (09bh),a
	ld a,c
	out (09bh),a
	xor a
	out (09bh),a
	ld a,0c0h
	out (09bh),a
	ret
sub_43fch:
	in a,(0aah)
	and 0f0h
	or 008h
	out (0aah),a
	in a,(0a9h)
	and 001h
	xor 001h
	ret
sub_440bh:
	ld a,(0c004h)
	add a,010h
	ld (06800h),a
	ld hl,MAPPED_BANK_BASE
	ld de,0c100h
	call sub_4240h
	ret
sub_441dh:
	ld a,001h
	ld (0c005h),a
	xor a
	ld (0c000h),a
	ld (0c004h),a
	call sub_440bh
	ret
	ld a,(0c005h)
	or a
	jr nz,l445dh
	call sub_43fch
	or a
	jr z,l443dh
	call sub_441dh
	ret
l443dh:
	ld a,(0c000h)
	inc a
	cp 007h
	jr c,l4459h
	xor a
	ld (0c000h),a
	ld a,(0c004h)
	inc a
	cp 00eh
	jr c,l4452h
	xor a
l4452h:
	ld (0c004h),a
	call sub_422eh
	ret
l4459h:
	ld (0c000h),a
	ret
l445dh:
	ld a,(0c000h)
	inc a
	cp 008h
	jr c,l4479h
	xor a
	ld (0c000h),a
	ld a,(0c004h)
	inc a
	cp 00ch
	jr c,l4472h
	xor a
l4472h:
	ld (0c004h),a
	call sub_440bh
	ret
l4479h:
	ld (0c000h),a
	ret

; $447D-$447F alignment gap.
padding_447d:
	db 0FFh,0FFh,0FFh
sub_4480h:
	call sub_4300h
	xor a
	ld (0c007h),a
	ret
sub_4488h:
	call sub_43fch
	or a
	jr z,l449eh
	ld a,(0c007h)
	or a
	jr nz,l449ch
	ld a,001h
	ld (0c007h),a
	ld a,001h
	ret
l449ch:
	xor a
	ret
l449eh:
	xor a
	ld (0c007h),a
	ret
sub_44a3h:
	ld a,(0c004h)
	add a,01ch
	ld (06800h),a
	ld hl,MAPPED_BANK_BASE
	ld de,0c100h
	call sub_4240h
	ret
sub_44b5h:
	ld a,002h
	ld (0c005h),a
	xor a
	ld (0c000h),a
	ld (0c004h),a
	call sub_44a3h
	ret
l44c5h:
	call sub_4488h
	ld b,a
	ld a,(0c005h)
	cp 000h
	jr z,l44d7h
	cp 001h
	jr z,l44ffh
	jp l4527h
l44d7h:
	ld a,b
	or a
	jr z,l44dfh
	call sub_441dh
	ret
l44dfh:
	ld a,(0c000h)
	inc a
	cp 007h
	jr c,l44fbh
	xor a
	ld (0c000h),a
	ld a,(0c004h)
	inc a
	cp 00eh
	jr c,l44f4h
	xor a
l44f4h:
	ld (0c004h),a
	call sub_422eh
	ret
l44fbh:
	ld (0c000h),a
	ret
l44ffh:
	ld a,b
	or a
	jr z,l4507h
	call sub_44b5h
	ret
l4507h:
	ld a,(0c000h)
	inc a
	cp 008h
	jr c,l4523h
	xor a
	ld (0c000h),a
	ld a,(0c004h)
	inc a
	cp 00ch
	jr c,l451ch
	xor a
l451ch:
	ld (0c004h),a
	call sub_440bh
	ret
l4523h:
	ld (0c000h),a
	ret
l4527h:
	ld a,(0c000h)
	inc a
	cp 008h
	jr c,l4543h
	xor a
	ld (0c000h),a
	ld a,(0c004h)
	inc a
	cp 00ch
	jr c,l453ch
	xor a
l453ch:
	ld (0c004h),a
	call sub_44a3h
	ret
l4543h:
	ld (0c000h),a
	ret
sub_4547h:
	ld (0c031h),a
	call sub_4071h
	call sub_432ah
	xor a
	out (09bh),a
	out (09bh),a
	out (09bh),a
	ld a,(0c031h)
	out (09bh),a
	xor a
	out (09bh),a
	out (09bh),a
	ld a,080h
	out (09bh),a
	ld a,(0c031h)
	out (09bh),a
	xor a
	out (09bh),a
	inc a
	out (09bh),a
	ld a,080h
	out (09bh),a
	xor a
	out (09bh),a
	out (09bh),a
	out (09bh),a
	ld a,0d0h
	out (09bh),a
	ret
sub_4580h:
	ld a,(0c004h)
	add a,028h
	ld (06800h),a
	ld hl,MAPPED_BANK_BASE
	ld de,0c100h
	call sub_4240h
	ret
sub_4592h:
	ld a,003h
	ld (0c005h),a
	xor a
	ld (0c000h),a
	ld (0c004h),a
	call sub_4580h
	ret
l45a2h:
	ld a,(0c005h)
	cp 002h
	jr z,l45b0h
	cp 003h
	jr z,l45bdh
	jp l44c5h
l45b0h:
	call sub_4488h
	or a
	jr z,l45bah
	call sub_4592h
	ret
l45bah:
	jp l44c5h
l45bdh:
	ld a,(0c000h)
	inc a
	cp 008h
	jr c,l45d9h
	xor a
	ld (0c000h),a
	ld a,(0c004h)
	inc a
	cp 00ch
	jr c,l45d2h
	xor a
l45d2h:
	ld (0c004h),a
	call sub_4580h
	ret
l45d9h:
	ld (0c000h),a
	ret

; $45DD-$45DF alignment gap.
padding_45dd:
	db 0FFh,0FFh,0FFh
sub_45e0h:
	ld a,(0c004h)
	add a,034h
	ld (06800h),a
	ld hl,MAPPED_BANK_BASE
	ld de,0c100h
	call sub_4240h
	ret
sub_45f2h:
	ld a,004h
	ld (0c005h),a
	xor a
	ld (0c000h),a
	ld (0c004h),a
	call sub_45e0h
	ret
	ld a,(0c005h)
	cp 003h
	jr z,l4610h
	cp 004h
	jr z,l461dh
	jp l45a2h
l4610h:
	call sub_4488h
	or a
	jr z,l461ah
	call sub_45f2h
	ret
l461ah:
	jp l45a2h
l461dh:
	call sub_4488h
	ld a,(0c000h)
	inc a
	cp 008h
	jr c,l463ch
	xor a
	ld (0c000h),a
	ld a,(0c004h)
	inc a
	cp 004h
	jr c,l4635h
	xor a
l4635h:
	ld (0c004h),a
	call sub_45e0h
	ret
l463ch:
	ld (0c000h),a
	ret
l4640h:
	ld e,(hl)
	inc hl
	ld d,(hl)
	inc hl
	ld b,(hl)
	inc hl
	ld a,b
	or a
	ret z
	ld a,(0c003h)
	or a
	jr z,l4651h
	set 7,d
l4651h:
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
	out (099h),a
	ld c,098h
	otir
	jr l4640h
sub_466ch:
	add a,a
	add a,a
	ld e,a
	ld d,000h
	ld hl,scene_desc_start
	add hl,de
	ret
sub_4676h:
	ld b,a
	ld a,(0c005h)
	call sub_466ch
	ld e,(hl)
	inc hl
	ld d,(hl)
	ld a,b
	ld l,a
	ld h,000h
	ld c,l
	ld b,h
	add hl,hl
	add hl,bc
	add hl,de
	ld a,(hl)
	inc hl
	ld e,(hl)
	inc hl
	ld d,(hl)
	ex de,hl
	ret
l4690h:
	ld a,(0c000h)
	call sub_4676h
	ld (06800h),a
	jp 0d2a8h
sub_469ch:
	xor a
	ld (0c003h),a
	call sub_4333h
	call sub_4071h
	ld a,001h
	ld (0c003h),a
	call sub_4333h
	call sub_4071h
	ld a,006h
	ld (06800h),a
	ld hl,06002h
	ld e,(hl)
	inc hl
	ld d,(hl)
	ex de,hl
	call l4640h
	call sub_40a9h
	xor a
	ld (0c003h),a
	ld hl,MAPPED_BANK_BASE
	ld e,(hl)
	inc hl
	ld d,(hl)
	ex de,hl
	call l4640h
	ret
	call sub_4060h
	ld a,(0c005h)
	call sub_466ch
	inc hl
	inc hl
	inc hl
	ld a,(hl)
	ld (06800h),a
	call sub_4081h
	call sub_4071h
	ld hl,06002h
	ld e,(hl)
	inc hl
	ld d,(hl)
	ex de,hl
	call l4640h
	call sub_40a9h
	ld a,(0c003h)
	xor 001h
	ld (0c003h),a
	call sub_4081h
	call sub_4071h
	ld hl,MAPPED_BANK_BASE
	ld e,(hl)
	inc hl
	ld d,(hl)
	ex de,hl
	call l4640h
	ret
sub_470eh:
	ld (0c005h),a
	xor a
	ld (0c000h),a
	ld (0c004h),a
	call 0caa0h
	ret
	call sub_4488h
	or a
	jr z,l472fh
	ld a,(0c005h)
	cp 004h
	jr z,l472eh
	inc a
	call sub_470eh
	ret
l472eh:
	ret
l472fh:
	ld a,(0c000h)
	inc a
	ld b,a
	ld a,(0c005h)
	call sub_466ch
	inc hl
	inc hl
	ld a,(hl)
	ld c,a
	ld a,b
	cp c
	jr c,l4744h
	ld b,000h
l4744h:
	ld a,b
	ld (0c000h),a
	ret
scene_desc_start:
; Five scene families. Descriptor = {entry_table:u16, entry_count:u8, preload_bank:u8}.
; Each entry below = {mapper_bank:u8, mapped_pointer:u16}.
	dw scene_family_0_entries
	db 62h,06h
	dw scene_family_1_entries
	db 60h,02h
	dw scene_family_2_entries
	db 60h,03h
	dw scene_family_3_entries
	db 60h,C2h
	dw scene_family_4_entries
	db 20h,05h

scene_family_0_entries:
	db 07h
	dw 6000h	; entry 00
	db 08h
	dw 7073h	; entry 01
	db 0Ah
	dw 6063h	; entry 02
	db 0Ah
	dw 79EEh	; entry 03
	db 0Bh
	dw 7427h	; entry 04
	db 0Ch
	dw 6CDBh	; entry 05
	db 0Dh
	dw 657Fh	; entry 06
	db 0Dh
	dw 7D1Fh	; entry 07
	db 0Eh
	dw 728Fh	; entry 08
	db 0Fh
	dw 6934h	; entry 09
	db 10h
	dw 6116h	; entry 10
	db 10h
	dw 791Ah	; entry 11
	db 11h
	dw 725Ch	; entry 12
	db 12h
	dw 6AF2h	; entry 13
	db 13h
	dw 6394h	; entry 14
	db 13h
	dw 7C0Ah	; entry 15
	db 14h
	dw 7583h	; entry 16
	db 15h
	dw 6E75h	; entry 17
	db 16h
	dw 6733h	; entry 18
	db 16h
	dw 7FB3h	; entry 19
	db 17h
	dw 77BFh	; entry 20
	db 18h
	dw 6FE0h	; entry 21
	db 19h
	dw 67ADh	; entry 22
	db 1Ah
	dw 600Eh	; entry 23
	db 1Ah
	dw 780Dh	; entry 24
	db 1Bh
	dw 6FC1h	; entry 25
	db 1Ch
	dw 67A8h	; entry 26
	db 1Dh
	dw 617Ch	; entry 27
	db 1Dh
	dw 7ABAh	; entry 28
	db 1Eh
	dw 73A4h	; entry 29
	db 1Fh
	dw 6C4Fh	; entry 30
	db 20h
	dw 658Fh	; entry 31
	db 20h
	dw 7F15h	; entry 32
	db 21h
	dw 78EAh	; entry 33
	db 22h
	dw 7281h	; entry 34
	db 23h
	dw 6C8Ch	; entry 35
	db 24h
	dw 6607h	; entry 36
	db 24h
	dw 7E91h	; entry 37
	db 25h
	dw 776Ah	; entry 38
	db 26h
	dw 704Fh	; entry 39
	db 27h
	dw 69C6h	; entry 40
	db 28h
	dw 6345h	; entry 41
	db 28h
	dw 7CF2h	; entry 42
	db 29h
	dw 760Eh	; entry 43
	db 2Ah
	dw 6EAEh	; entry 44
	db 2Bh
	dw 67A5h	; entry 45
	db 2Ch
	dw 616Dh	; entry 46
	db 2Ch
	dw 7C1Ah	; entry 47
	db 2Dh
	dw 76EBh	; entry 48
	db 2Eh
	dw 7168h	; entry 49
	db 2Fh
	dw 6B3Eh	; entry 50
	db 30h
	dw 63DFh	; entry 51
	db 30h
	dw 7DBAh	; entry 52
	db 31h
	dw 7837h	; entry 53
	db 32h
	dw 7306h	; entry 54
	db 33h
	dw 6DBBh	; entry 55
	db 34h
	dw 6783h	; entry 56
	db 35h
	dw 607Ah	; entry 57
	db 35h
	dw 7912h	; entry 58
	db 36h
	dw 722Eh	; entry 59
	db 37h
	dw 6BE1h	; entry 60
	db 38h
	dw 6560h	; entry 61
	db 38h
	dw 7ECFh	; entry 62
	db 39h
	dw 77B5h	; entry 63
	db 3Ah
	dw 708Eh	; entry 64
	db 3Bh
	dw 691Dh	; entry 65
	db 3Ch
	dw 629Ah	; entry 66
	db 3Ch
	dw 7C9Dh	; entry 67
	db 3Dh
	dw 7633h	; entry 68
	db 3Eh
	dw 7008h	; entry 69
	db 3Fh
	dw 6996h	; entry 70
	db 40h
	dw 62D4h	; entry 71
	db 40h
	dw 7B79h	; entry 72
	db 41h
	dw 7466h	; entry 73
	db 42h
	dw 6DACh	; entry 74
	db 43h
	dw 6780h	; entry 75
	db 43h
	dw 7F60h	; entry 76
	db 44h
	dw 7714h	; entry 77
	db 45h
	dw 6F1Bh	; entry 78
	db 46h
	dw 677Ch	; entry 79
	db 46h
	dw 7F42h	; entry 80
	db 47h
	dw 7765h	; entry 81
	db 48h
	dw 6F71h	; entry 82
	db 49h
	dw 67F9h	; entry 83
	db 4Ah
	dw 60B8h	; entry 84
	db 4Ah
	dw 79A4h	; entry 85
	db 4Bh
	dw 731Dh	; entry 86
	db 4Ch
	dw 6B9Bh	; entry 87
	db 4Dh
	dw 643Dh	; entry 88
	db 4Dh
	dw 7CCCh	; entry 89
	db 4Eh
	dw 7612h	; entry 90
	db 4Fh
	dw 6E1Ch	; entry 91
	db 50h
	dw 65FDh	; entry 92
	db 50h
	dw 7C9Ah	; entry 93
	db 51h
	dw 7209h	; entry 94
	db 52h
	dw 69B1h	; entry 95
	db 53h
	dw 6255h	; entry 96
	db 53h
	dw 7B01h	; entry 97

scene_family_1_entries:
	db 55h
	dw 6000h	; entry 00
	db 55h
	dw 6507h	; entry 01
	db 55h
	dw 69D7h	; entry 02
	db 55h
	dw 6E2Eh	; entry 03
	db 55h
	dw 724Eh	; entry 04
	db 55h
	dw 76E0h	; entry 05
	db 55h
	dw 7B3Bh	; entry 06
	db 56h
	dw 6000h	; entry 07
	db 56h
	dw 6462h	; entry 08
	db 56h
	dw 6903h	; entry 09
	db 56h
	dw 6D88h	; entry 10
	db 56h
	dw 71E6h	; entry 11
	db 56h
	dw 765Ah	; entry 12
	db 56h
	dw 7ADDh	; entry 13
	db 57h
	dw 6000h	; entry 14
	db 57h
	dw 6472h	; entry 15
	db 57h
	dw 68A4h	; entry 16
	db 57h
	dw 6D2Fh	; entry 17
	db 57h
	dw 71E3h	; entry 18
	db 57h
	dw 7667h	; entry 19
	db 57h
	dw 7AD4h	; entry 20
	db 58h
	dw 6000h	; entry 21
	db 58h
	dw 6446h	; entry 22
	db 58h
	dw 6891h	; entry 23
	db 58h
	dw 6CFAh	; entry 24
	db 58h
	dw 71C0h	; entry 25
	db 58h
	dw 763Fh	; entry 26
	db 58h
	dw 7AA2h	; entry 27
	db 59h
	dw 6000h	; entry 28
	db 59h
	dw 6447h	; entry 29
	db 59h
	dw 68ABh	; entry 30
	db 59h
	dw 6D41h	; entry 31
	db 59h
	dw 7193h	; entry 32
	db 59h
	dw 7637h	; entry 33
	db 59h
	dw 7A93h	; entry 34
	db 5Ah
	dw 6000h	; entry 35
	db 5Ah
	dw 649Eh	; entry 36
	db 5Ah
	dw 6901h	; entry 37
	db 5Ah
	dw 6D4Eh	; entry 38
	db 5Ah
	dw 71D5h	; entry 39
	db 5Ah
	dw 75EEh	; entry 40
	db 5Ah
	dw 7A6Fh	; entry 41
	db 5Bh
	dw 6000h	; entry 42
	db 5Bh
	dw 64B9h	; entry 43
	db 5Bh
	dw 6952h	; entry 44
	db 5Bh
	dw 6E04h	; entry 45
	db 5Bh
	dw 724Ch	; entry 46
	db 5Bh
	dw 7691h	; entry 47
	db 5Ch
	dw 6000h	; entry 48
	db 5Ch
	dw 6516h	; entry 49
	db 5Ch
	dw 6A14h	; entry 50
	db 5Ch
	dw 6EC9h	; entry 51
	db 5Ch
	dw 7320h	; entry 52
	db 5Ch
	dw 77A1h	; entry 53
	db 5Dh
	dw 6000h	; entry 54
	db 5Dh
	dw 6481h	; entry 55
	db 5Dh
	dw 68E4h	; entry 56
	db 5Dh
	dw 6DB5h	; entry 57
	db 5Dh
	dw 723Bh	; entry 58
	db 5Dh
	dw 766Bh	; entry 59
	db 5Dh
	dw 7AD5h	; entry 60
	db 5Eh
	dw 6000h	; entry 61
	db 5Eh
	dw 6449h	; entry 62
	db 5Eh
	dw 688Eh	; entry 63
	db 5Eh
	dw 6CBBh	; entry 64
	db 5Eh
	dw 713Ch	; entry 65
	db 5Eh
	dw 75C9h	; entry 66
	db 5Eh
	dw 7A1Bh	; entry 67
	db 5Fh
	dw 6000h	; entry 68
	db 5Fh
	dw 6465h	; entry 69
	db 5Fh
	dw 68D5h	; entry 70
	db 5Fh
	dw 6D42h	; entry 71
	db 5Fh
	dw 71B8h	; entry 72
	db 5Fh
	dw 76A5h	; entry 73
	db 60h
	dw 6000h	; entry 74
	db 60h
	dw 64ADh	; entry 75
	db 60h
	dw 6943h	; entry 76
	db 60h
	dw 6D7Ch	; entry 77
	db 60h
	dw 71F5h	; entry 78
	db 60h
	dw 7699h	; entry 79
	db 60h
	dw 7B32h	; entry 80
	db 61h
	dw 6000h	; entry 81
	db 61h
	dw 64C2h	; entry 82
	db 61h
	dw 690Eh	; entry 83
	db 61h
	dw 6D7Eh	; entry 84
	db 61h
	dw 7210h	; entry 85
	db 61h
	dw 76BFh	; entry 86
	db 61h
	dw 7B46h	; entry 87
	db 62h
	dw 6000h	; entry 88
	db 62h
	dw 64A0h	; entry 89
	db 62h
	dw 6951h	; entry 90
	db 62h
	dw 6DCEh	; entry 91
	db 62h
	dw 7274h	; entry 92
	db 62h
	dw 7701h	; entry 93
	db 62h
	dw 7B89h	; entry 94
	db 63h
	dw 6000h	; entry 95

scene_family_2_entries:
	db 64h
	dw 6000h	; entry 00
	db 64h
	dw 6B2Dh	; entry 01
	db 64h
	dw 7600h	; entry 02
	db 65h
	dw 6000h	; entry 03
	db 65h
	dw 69B4h	; entry 04
	db 65h
	dw 7390h	; entry 05
	db 66h
	dw 6000h	; entry 06
	db 66h
	dw 6978h	; entry 07
	db 66h
	dw 72D9h	; entry 08
	db 67h
	dw 6000h	; entry 09
	db 67h
	dw 68F8h	; entry 10
	db 67h
	dw 71D5h	; entry 11
	db 68h
	dw 6000h	; entry 12
	db 68h
	dw 6903h	; entry 13
	db 68h
	dw 722Ch	; entry 14
	db 69h
	dw 6000h	; entry 15
	db 69h
	dw 689Dh	; entry 16
	db 69h
	dw 7145h	; entry 17
	db 6Ah
	dw 6000h	; entry 18
	db 6Ah
	dw 6889h	; entry 19
	db 6Ah
	dw 7128h	; entry 20
	db 6Bh
	dw 6000h	; entry 21
	db 6Bh
	dw 6885h	; entry 22
	db 6Bh
	dw 7105h	; entry 23
	db 6Ch
	dw 6000h	; entry 24
	db 6Ch
	dw 68F8h	; entry 25
	db 6Ch
	dw 71EDh	; entry 26
	db 6Dh
	dw 6000h	; entry 27
	db 6Dh
	dw 68BEh	; entry 28
	db 6Dh
	dw 7157h	; entry 29
	db 6Eh
	dw 6000h	; entry 30
	db 6Eh
	dw 68B9h	; entry 31
	db 6Eh
	dw 7188h	; entry 32
	db 6Fh
	dw 6000h	; entry 33
	db 6Fh
	dw 68DEh	; entry 34
	db 6Fh
	dw 71AFh	; entry 35
	db 70h
	dw 6000h	; entry 36
	db 70h
	dw 68AFh	; entry 37
	db 70h
	dw 715Fh	; entry 38
	db 71h
	dw 6000h	; entry 39
	db 71h
	dw 68EFh	; entry 40
	db 71h
	dw 71EBh	; entry 41
	db 72h
	dw 6000h	; entry 42
	db 72h
	dw 6921h	; entry 43
	db 72h
	dw 7225h	; entry 44
	db 73h
	dw 6000h	; entry 45
	db 73h
	dw 690Fh	; entry 46
	db 73h
	dw 7245h	; entry 47
	db 74h
	dw 6000h	; entry 48
	db 74h
	dw 6989h	; entry 49
	db 74h
	dw 7301h	; entry 50
	db 75h
	dw 6000h	; entry 51
	db 75h
	dw 692Dh	; entry 52
	db 75h
	dw 726Fh	; entry 53
	db 76h
	dw 6000h	; entry 54
	db 76h
	dw 692Ah	; entry 55
	db 76h
	dw 7220h	; entry 56
	db 77h
	dw 6000h	; entry 57
	db 77h
	dw 68D2h	; entry 58
	db 77h
	dw 716Ah	; entry 59
	db 78h
	dw 6000h	; entry 60
	db 78h
	dw 690Dh	; entry 61
	db 78h
	dw 7239h	; entry 62
	db 79h
	dw 6000h	; entry 63
	db 79h
	dw 687Bh	; entry 64
	db 79h
	dw 7159h	; entry 65
	db 7Ah
	dw 6000h	; entry 66
	db 7Ah
	dw 6916h	; entry 67
	db 7Ah
	dw 71E7h	; entry 68
	db 7Bh
	dw 6000h	; entry 69
	db 7Bh
	dw 68D0h	; entry 70
	db 7Bh
	dw 71C2h	; entry 71
	db 7Ch
	dw 6000h	; entry 72
	db 7Ch
	dw 69ACh	; entry 73
	db 7Ch
	dw 7372h	; entry 74
	db 7Dh
	dw 6000h	; entry 75
	db 7Dh
	dw 6944h	; entry 76
	db 7Dh
	dw 72B0h	; entry 77
	db 7Eh
	dw 6000h	; entry 78
	db 7Eh
	dw 6937h	; entry 79
	db 7Eh
	dw 7297h	; entry 80
	db 7Fh
	dw 6000h	; entry 81
	db 7Fh
	dw 69F3h	; entry 82
	db 7Fh
	dw 73BFh	; entry 83
	db 80h
	dw 6000h	; entry 84
	db 80h
	dw 69CFh	; entry 85
	db 80h
	dw 7374h	; entry 86
	db 81h
	dw 6000h	; entry 87
	db 81h
	dw 698Ah	; entry 88
	db 81h
	dw 734Fh	; entry 89
	db 82h
	dw 6000h	; entry 90
	db 82h
	dw 69DBh	; entry 91
	db 82h
	dw 73C5h	; entry 92
	db 83h
	dw 6000h	; entry 93
	db 83h
	dw 692Dh	; entry 94
	db 83h
	dw 72C8h	; entry 95

scene_family_3_entries:
	db C3h
	dw 6000h	; entry 00
	db C3h
	dw 6001h	; entry 01
	db C3h
	dw 6002h	; entry 02
	db C3h
	dw 6007h	; entry 03
	db C3h
	dw 600Ch	; entry 04
	db C3h
	dw 6011h	; entry 05
	db C3h
	dw 6016h	; entry 06
	db C3h
	dw 601Bh	; entry 07
	db C3h
	dw 6020h	; entry 08
	db C3h
	dw 6029h	; entry 09
	db C3h
	dw 6032h	; entry 10
	db C3h
	dw 603Bh	; entry 11
	db C3h
	dw 6040h	; entry 12
	db C3h
	dw 6045h	; entry 13
	db C3h
	dw 604Ah	; entry 14
	db C3h
	dw 6053h	; entry 15
	db C3h
	dw 605Ch	; entry 16
	db C3h
	dw 6065h	; entry 17
	db C3h
	dw 606Ah	; entry 18
	db C3h
	dw 606Fh	; entry 19
	db C3h
	dw 6074h	; entry 20
	db C3h
	dw 607Dh	; entry 21
	db C3h
	dw 6086h	; entry 22
	db C3h
	dw 608Fh	; entry 23
	db C3h
	dw 6094h	; entry 24
	db C3h
	dw 6099h	; entry 25
	db C3h
	dw 609Eh	; entry 26
	db C3h
	dw 60A3h	; entry 27
	db C3h
	dw 60A8h	; entry 28
	db C3h
	dw 60ADh	; entry 29
	db C3h
	dw 60AEh	; entry 30
	db C3h
	dw 60AFh	; entry 31
	db C3h
	dw 60B0h	; entry 32
	db C3h
	dw 611Fh	; entry 33
	db C3h
	dw 618Eh	; entry 34
	db C3h
	dw 61E9h	; entry 35
	db C3h
	dw 6244h	; entry 36
	db C3h
	dw 629Fh	; entry 37
	db C3h
	dw 62FAh	; entry 38
	db C3h
	dw 6355h	; entry 39
	db C3h
	dw 63B0h	; entry 40
	db C3h
	dw 640Bh	; entry 41
	db C3h
	dw 6466h	; entry 42
	db C3h
	dw 64C1h	; entry 43
	db C3h
	dw 6530h	; entry 44
	db C3h
	dw 659Fh	; entry 45
	db C3h
	dw 660Eh	; entry 46
	db C3h
	dw 667Dh	; entry 47
	db C3h
	dw 66ECh	; entry 48
	db C3h
	dw 675Bh	; entry 49
	db C3h
	dw 67CAh	; entry 50
	db C3h
	dw 6839h	; entry 51
	db C3h
	dw 68A8h	; entry 52
	db C3h
	dw 6917h	; entry 53
	db C3h
	dw 6986h	; entry 54
	db C3h
	dw 69F5h	; entry 55
	db C3h
	dw 6A64h	; entry 56
	db C3h
	dw 6AD3h	; entry 57
	db C3h
	dw 6B06h	; entry 58
	db C3h
	dw 6B39h	; entry 59
	db C3h
	dw 6B6Ch	; entry 60
	db C3h
	dw 6B9Fh	; entry 61
	db C3h
	dw 6BD2h	; entry 62
	db C3h
	dw 6C05h	; entry 63
	db C3h
	dw 6C42h	; entry 64
	db C3h
	dw 6C89h	; entry 65
	db C3h
	dw 6CD0h	; entry 66
	db C3h
	dw 6D17h	; entry 67
	db C3h
	dw 6D5Eh	; entry 68
	db C3h
	dw 6DA5h	; entry 69
	db C3h
	dw 6DECh	; entry 70
	db C3h
	dw 6E33h	; entry 71
	db C3h
	dw 6E7Fh	; entry 72
	db C3h
	dw 6EDAh	; entry 73
	db C3h
	dw 6F35h	; entry 74
	db C3h
	dw 6F90h	; entry 75
	db C3h
	dw 6FD7h	; entry 76
	db C3h
	dw 7032h	; entry 77
	db C3h
	dw 708Dh	; entry 78
	db C3h
	dw 70E8h	; entry 79
	db C3h
	dw 7157h	; entry 80
	db C3h
	dw 71C6h	; entry 81
	db C3h
	dw 7235h	; entry 82
	db C3h
	dw 72A4h	; entry 83
	db C3h
	dw 7313h	; entry 84
	db C3h
	dw 7378h	; entry 85
	db C3h
	dw 73D8h	; entry 86
	db C3h
	dw 743Dh	; entry 87
	db C3h
	dw 74A2h	; entry 88
	db C3h
	dw 7511h	; entry 89
	db C3h
	dw 7576h	; entry 90
	db C3h
	dw 75E5h	; entry 91
	db C3h
	dw 7654h	; entry 92
	db C3h
	dw 76C3h	; entry 93
	db C3h
	dw 7732h	; entry 94
	db C3h
	dw 77A1h	; entry 95

scene_family_4_entries:
	db B4h
	dw 6000h	; entry 00
	db B4h
	dw 6808h	; entry 01
	db B4h
	dw 6F9Dh	; entry 02
	db B5h
	dw 6000h	; entry 03
	db B5h
	dw 6D26h	; entry 04
	db B6h
	dw 6000h	; entry 05
	db B6h
	dw 6D33h	; entry 06
	db B7h
	dw 6000h	; entry 07
	db B7h
	dw 6D35h	; entry 08
	db B8h
	dw 6000h	; entry 09
	db B8h
	dw 6BB0h	; entry 10
	db B9h
	dw 6000h	; entry 11
	db B9h
	dw 6B53h	; entry 12
	db BAh
	dw 6000h	; entry 13
	db BAh
	dw 6BD2h	; entry 14
	db BBh
	dw 6000h	; entry 15
	db BBh
	dw 6BF2h	; entry 16
	db BCh
	dw 6000h	; entry 17
	db BCh
	dw 6B72h	; entry 18
	db BDh
	dw 6000h	; entry 19
	db BDh
	dw 6AA3h	; entry 20
	db BDh
	dw 7649h	; entry 21
	db BEh
	dw 6000h	; entry 22
	db BEh
	dw 6AFCh	; entry 23
	db BFh
	dw 6000h	; entry 24
	db BFh
	dw 6BF3h	; entry 25
	db C0h
	dw 6000h	; entry 26
	db C0h
	dw 6A3Dh	; entry 27
	db C0h
	dw 7338h	; entry 28
	db C1h
	dw 6000h	; entry 29
	db C1h
	dw 6607h	; entry 30
	db C1h
	dw 6A11h	; entry 31
kernel_b_start:
	ld a,(0c005h)
	cp 009h
	jr z,l4c5ch
	ld a,(0c003h)
	or a
	jr z,l4c54h
	ld a,03fh
	jr l4c56h
l4c54h:
	ld a,01fh
l4c56h:
	out (099h),a
	ld a,082h
	out (099h),a
l4c5ch:
	ret
kernel_b_end:
pad_4c5d_start:
	db 0FFh,0FFh,0FFh            ; alignment / unused bytes
palette_4c60_start:
; Palette used by the $4C80 scene setup path.
	db 00h,00h,24h,02h,24h,02h,35h,03h
	db 24h,02h,35h,03h,35h,03h,46h,04h
	db 24h,02h,35h,03h,35h,03h,46h,04h
	db 35h,03h,46h,04h,46h,04h,67h,06h
kernel_c_start:
	xor a
	out (099h),a
	ld a,090h
	out (099h),a
	ld hl,palette_4c60_start
	ld b,020h
	ld c,09ah
	otir
	ret
sub_4c91h:
	call sub_4071h
	call sub_4078h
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
	ld a,0ffh
	out (09bh),a
	xor a
	out (09bh),a
	ld a,0c0h
	out (09bh),a
	ret
sub_4cbch:
	call sub_4071h
	call sub_4078h
	ld a,e
	out (09bh),a
	xor a
	out (09bh),a
	ld a,d
	out (09bh),a
	ld a,(0c003h)
	out (09bh),a
	ld a,b
	out (09bh),a
	xor a
	out (09bh),a
	ld a,c
	out (09bh),a
	xor a
	out (09bh),a
	xor a
	out (09bh),a
	out (09bh),a
	ld a,0c0h
	out (09bh),a
	ret
l4ce6h:
	ld a,(0c000h)
	cp 002h
	jr nc,l4cf0h
	call sub_4c91h
l4cf0h:
	ld a,(0c000h)
	call sub_4676h
	ld (06800h),a
	ld a,(hl)
	inc hl
	ld (0c008h),a
	or a
	jr z,l4d17h
l4d01h:
	ld e,(hl)
	inc hl
	ld d,(hl)
	inc hl
	ld b,(hl)
	inc hl
	ld c,(hl)
	inc hl
	push hl
	call sub_4cbch
	pop hl
	ld a,(0c008h)
	dec a
	ld (0c008h),a
	jr nz,l4d01h
l4d17h:
	ret
sub_4d18h:
	call sub_4071h
	call sub_4078h
	ld a,e
	out (09bh),a
	xor a
	out (09bh),a
	ld a,d
	out (09bh),a
	ld a,(0c003h)
	out (09bh),a
	ld a,b
	out (09bh),a
	xor a
	out (09bh),a
	ld a,c
	out (09bh),a
	xor a
	out (09bh),a
	ld a,(0c00dh)
	out (09bh),a
	ld a,(0c009h)
	out (09bh),a
	ld a,073h
	out (09bh),a
	ret
sub_4d47h:
	call sub_4676h
	ld (06800h),a
	ld a,(hl)
	inc hl
	ld (0c008h),a
	or a
	jr z,l4d70h
l4d55h:
	ld e,(hl)
	inc hl
	ld d,(hl)
	inc hl
	ld b,(hl)
	inc hl
	ld c,(hl)
	inc hl
	ld a,(hl)
	inc hl
	ld (0c009h),a
	push hl
	call sub_4d18h
	pop hl
	ld a,(0c008h)
	dec a
	ld (0c008h),a
	jr nz,l4d55h
l4d70h:
	ret
sub_4d71h:
	ld a,(0c00eh)
	srl a
	and 003h
	ld e,a
	ld d,000h
	ld hl,lookup_4e2a_start
	add hl,de
	ld a,(hl)
	ld (0c00dh),a
	ret
l4d84h:
	ld a,(0c000h)
	sub 020h
	ld (0c00eh),a
	call sub_4d71h
	ld a,(0c00fh)
	or a
	jr nz,l4d9fh
	ld a,(0c00eh)
	cp 002h
	jr nc,l4d9fh
	call sub_4081h
l4d9fh:
	ld a,(0c00fh)
	or a
	jr nz,l4dach
	ld a,(0c00eh)
	cp 008h
	jr c,l4db8h
l4dach:
	ld a,(0c00eh)
	add a,038h
	and 03fh
	add a,020h
	call sub_4d47h
l4db8h:
	ld a,(0c00eh)
	add a,020h
	call sub_4d47h
	ld a,(0c00eh)
	cp 001h
	jr nz,l4dcch
	ld a,001h
	ld (0c00fh),a
l4dcch:
	ret
l4dcdh:
	ld a,(0c005h)
	cp 003h
	jr z,l4dd7h
	jp l4690h
l4dd7h:
	ld a,(0c000h)
	cp 020h
	jr nc,l4d84h
	jp l4ce6h
sub_4de1h:
	cp 003h
	jr z,l4dech
	cp 004h
	jr z,l4df8h
	jp sub_470eh
l4dech:
	xor a
	ld (0c00fh),a
	call kernel_c_start
	ld a,003h
	jp sub_470eh
l4df8h:
	call sub_404fh
	ld a,004h
	jp sub_470eh
l4e00h:
	call sub_4488h
	or a
	jr z,l4e12h
	ld a,(0c005h)
	cp 004h
	jr z,l4e11h
	inc a
	call sub_4de1h
l4e11h:
	ret
l4e12h:
	ld a,(0c005h)
	cp 003h
	jr z,l4e1ch
	jp l472fh
l4e1ch:
	ld a,(0c000h)
	inc a
	cp 060h
	jr c,l4e26h
	ld a,020h
l4e26h:
	ld (0c000h),a
	ret
lookup_4e2a_start:
; Four-way bit mask selected by $4D71.
	db 01h,02h,04h,08h
kernel_d_start:
	xor a
	out (099h),a
	ld a,097h
	out (099h),a
	xor a
	call sub_5dc7h
	call sub_4e8bh
	jp l4f6ch

; $4E3F single unused FF byte.
padding_4e3f:
	db 0FFh
sub_4e40h:
	ld a,006h
	out (099h),a
	ld a,080h
	out (099h),a
	ld a,023h
	out (099h),a
	ld a,081h
	out (099h),a
	ld a,02ah
	out (099h),a
	ld a,088h
	out (099h),a
	; MSX2/V9938 safety: leave status register 0 selected. Keep this
	; as LD A,0 (not XOR A) so all historical fixed-kernel addresses stay fixed.
	ld a,000h
	out (099h),a
	ld a,08fh
	out (099h),a
	ret
sub_4e61h:
	xor a
	out (099h),a
	ld a,090h
	out (099h),a
	ld hl,palette_5254
	ld b,020h
l4e6dh:
	ld a,(hl)
	out (09ah),a
	inc hl
	nop
	nop
	djnz l4e6dh
	ret
sub_4e76h:
	xor a
	out (099h),a
	ld a,090h
	out (099h),a
	ld hl,l5274h
	ld b,020h
l4e82h:
	ld a,(hl)
	out (09ah),a
	inc hl
	nop
	nop
	djnz l4e82h
	ret
sub_4e8bh:
	xor a
	out (099h),a
	ld a,090h
	out (099h),a
	ld hl,l5294h
	ld b,020h
l4e97h:
	ld a,(hl)
	out (09ah),a
	inc hl
	nop
	nop
	djnz l4e97h
	ret
sub_4ea0h:
	ld (06800h),a
	ld a,b
	out (099h),a
	ld a,08eh
	out (099h),a
	xor a
	out (099h),a
	ld a,c
	out (099h),a
	ld hl,MAPPED_BANK_BASE
	ld e,020h
l4eb5h:
	ld b,000h
	ld c,098h
	otir
	dec e
	jr nz,l4eb5h
	ret
sub_4ebfh:
	ld a,084h
	ld b,004h
	ld c,040h
	call sub_4ea0h
	ld a,085h
	ld b,004h
	ld c,060h
	call sub_4ea0h
	ld a,086h
	ld b,005h
	ld c,040h
	call sub_4ea0h
	ld a,087h
	ld b,005h
	jp l50c8h
kernel_d_end:
legacy_4ee1_start:
; Unreferenced historical bytes between two live routines. Preserved byte-exact;
; no reachable control-flow edge into this three-byte span was found.
	db 00h,04Eh,0C9h
kernel_e_start:
	ld a,088h
	ld b,004h
	ld c,040h
	call sub_4ea0h
	ld a,089h
	ld b,004h
	ld c,060h
	call sub_4ea0h
	ld a,08ah
	ld b,005h
	ld c,040h
	call sub_4ea0h
	ld a,08bh
	ld b,005h
	ld c,060h
	call sub_4ea0h
	ret
sub_4f09h:
	ld a,090h
	ld b,004h
	ld c,040h
	call sub_4ea0h
	ld a,091h
	ld b,004h
	ld c,060h
	call sub_4ea0h
	ld a,092h
	ld b,005h
	ld c,040h
	call sub_4ea0h
	ld a,093h
	ld b,005h
	ld c,060h
	call sub_4ea0h
	ret
	ld a,08ch
	ld b,000h
	ld c,040h
	call sub_4ea0h
	ld a,08dh
	ld b,000h
	ld c,060h
	call sub_4ea0h
	ld a,08eh
	ld b,001h
	ld c,040h
	call sub_4ea0h
	ld a,08fh
	ld b,001h
	ld c,060h
	call sub_4ea0h
	ret
l4f53h:
	xor a
	ld (0c003h),a
	call sub_4333h
	call sub_4071h
	call sub_40a9h
	ld a,001h
	ld (0c003h),a
	call sub_4333h
	call sub_4071h
	ret
l4f6ch:
	xor a
	ld (0c003h),a
	call sub_4081h
	call sub_4071h
	call sub_40a9h
	ld a,001h
	ld (0c003h),a
	call sub_4081h
	call sub_4071h
	ret
l4f85h:
	ld a,(hl)
	inc hl
	ld (0c021h),a
	or a
	jr z,l4fa3h
l4f8dh:
	ld a,(hl)
	inc hl
	ld (06800h),a
	push hl
	ld hl,MAPPED_BANK_BASE
	call 0d270h
	pop hl
	ld a,(0c021h)
	dec a
	ld (0c021h),a
	jr nz,l4f8dh
l4fa3h:
	ret
l4fa4h:
	jp l5098h
	and 01fh
	add a,a
	ld (0c024h),a
	or a
	jr z,l5029h
	call sub_4071h
	call sub_432ah
	ld a,(0c024h)
	out (09bh),a
	xor a
	out (09bh),a
	xor a
	out (09bh),a
	ld a,002h
	out (09bh),a
	xor a
	out (09bh),a
	out (09bh),a
	xor a
	out (09bh),a
	ld a,(0c003h)
	out (09bh),a
	ld a,(0c024h)
	cpl
	inc a
	out (09bh),a
	xor a
	out (09bh),a
	ld a,0d4h
	out (09bh),a
	xor a
	out (09bh),a
	xor a
	out (09bh),a
	out (09bh),a
	ld a,0d0h
	out (09bh),a
	call sub_4071h
	call sub_432ah
	xor a
	out (09bh),a
	out (09bh),a
	xor a
	out (09bh),a
	ld a,002h
	out (09bh),a
	ld a,(0c024h)
	cpl
	inc a
	out (09bh),a
	xor a
	out (09bh),a
	xor a
	out (09bh),a
	ld a,(0c003h)
	out (09bh),a
	ld a,(0c024h)
	out (09bh),a
	xor a
	out (09bh),a
	ld a,0d4h
	out (09bh),a
	xor a
	out (09bh),a
	xor a
	out (09bh),a
	out (09bh),a
	ld a,0d0h
	out (09bh),a
	ret
l5029h:
	jp sub_4333h
l502ch:
	ld a,(0c020h)
	cp 002h
	jr z,l5049h
	cp 001h
	jr z,l504eh
	ld a,(0c000h)
	add a,a
	ld e,a
	ld d,000h
	ld hl,l531dh
	add hl,de
	ld e,(hl)
	inc hl
	ld d,(hl)
	ex de,hl
	jp l4f85h
l5049h:
	ld hl,l52b4h
	jr l5051h
l504eh:
	ld hl,l52b6h
l5051h:
	ld a,(0c020h)
	dec a
	ld (0c020h),a
	jp l4f85h
	call sub_4071h
	call sub_432ah
	ld a,e
	out (09bh),a
	xor a
	out (09bh),a
	ld a,d
	out (09bh),a
	ld a,002h
	out (09bh),a
	ld a,(0c022h)
	out (09bh),a
	xor a
	out (09bh),a
	ld a,(0c023h)
	out (09bh),a
	ld a,(0c003h)
	out (09bh),a
	ld a,010h
	out (09bh),a
	xor a
	out (09bh),a
	ld a,010h
	out (09bh),a
	xor a
	out (09bh),a
	xor a
	out (09bh),a
	out (09bh),a
	ld a,0d0h
	out (09bh),a
	ret
l5098h:
	ld a,0dch
	ld (06800h),a
	jp MAPPED_BANK_BASE
l50a0h:
	ld a,0dbh
	ld (06800h),a
	jp 07094h
sub_50a8h:
	ld a,(0c005h)
	cp 009h
	jr z,l50b2h
	jp l5f0eh
l50b2h:
	ld hl,(0c038h)
	ld b,006h
l50b7h:
	srl h
	rr l
	djnz l50b7h
	ld a,l
	cp 020h
	jr c,l50c4h
	ld a,01fh
l50c4h:
	ld (0c000h),a
	ret
l50c8h:
	call sub_4ea0h
	ld a,0ddh
	ld b,006h
	ld c,040h
	call sub_4ea0h
l50d4h:
	ld a,087h
	ld (06800h),a
	ret
kernel_e_end:
pad_50da_start:
	db 00h,00h
kernel_f_start:
	ld a,0dch
	ld (06800h),a
	jp 07000h
l50e4h:
	ld hl,(0d3fah)
	ld de,021fah
	or a
	sbc hl,de
	jp c,l502ch
	ld a,02ah
	ld (06800h),a
	xor a
	ld (06801h),a
	jp MAPPED_BANK_BASE
kernel_f_end:
pad_50fc_start:
	db 00h,00h,00h,00h,00h,00h
kernel_g_start:
	call sub_4071h
	call sub_4078h
	ld a,e
	out (09bh),a
	xor a
	out (09bh),a
	ld a,d
	out (09bh),a
	ld a,(0c003h)
	out (09bh),a
	ld a,b
	out (09bh),a
	xor a
	out (09bh),a
	ld a,005h
	out (09bh),a
	xor a
	out (09bh),a
	ld a,c
	out (09bh),a
	xor a
	out (09bh),a
	ld a,0c0h
	out (09bh),a
	ret
l512eh:
	jp l5e4eh
	call sub_4071h
l5134h:
	ld a,(0c000h)
	ld e,a
	ld d,000h
	ld l,e
	ld h,d
	add hl,hl
	add hl,de
	ld de,l53fdh
	add hl,de
	ld a,(hl)
	inc hl
	ld (06800h),a
	ld e,(hl)
	inc hl
	ld d,(hl)
	ex de,hl
	ld a,(hl)
	inc hl
	ld (0c021h),a
	or a
	jr z,l5169h
l5153h:
	ld e,(hl)
	inc hl
	ld d,(hl)
	inc hl
	ld b,(hl)
	inc hl
	ld c,(hl)
	inc hl
	push hl
	call kernel_g_start
	pop hl
	ld a,(0c021h)
	dec a
	ld (0c021h),a
	jr nz,l5153h
l5169h:
	ret
l516ah:
	jp 0cae5h
	cp 005h
	jr c,l5189h
	cp 005h
	jr z,l518ch
	cp 006h
	jr z,l518fh
	cp 007h
	jr z,l5192h
	cp 008h
	jr z,l5195h
	cp 009h
	jr z,l5198h
	cp 00ah
	jr z,l519bh
l5189h:
	jp l4dcdh
l518ch:
	jp l4fa4h
l518fh:
	jp l50e4h
l5192h:
	jp 050cch
l5195h:
	jp l50d4h
l5198h:
	jp kernel_f_start
l519bh:
	jp l512eh
sub_519eh:
	ld (0c005h),a
	xor a
	ld (0c000h),a
	call sub_5dbah
	ld a,(0c005h)
	cp 006h
	jr z,l51b5h
	xor a
	ld (0c020h),a
	jr l51bah
l51b5h:
	ld a,002h
	ld (0c020h),a
l51bah:
	ld a,(0c005h)
	cp 005h
	jr z,l51d3h
	cp 006h
	jr z,l51dch
	cp 007h
	jr z,l51e5h
	cp 008h
	jr z,l51eeh
	cp 009h
	jr z,l51f7h
	jr kernel_h_start
l51d3h:
	call sub_4ebfh
	call sub_4e61h
	jp l4f53h
l51dch:
	nop
	nop
	nop
	call sub_4e76h
	jp l4f53h
l51e5h:
	call kernel_e_start
	call sub_4e76h
	jp l4f53h
l51eeh:
	call sub_4f09h
	call sub_4e76h
	jp l4f53h
l51f7h:
	jp l4284h
kernel_g_end:
pad_51fa_start:
	db 00h,00h,00h,00h,00h,00h
kernel_h_start:
	jp l41e8h
kernel_h_end:
pad_5203_start:
	db 00h,00h,00h
kernel_i_start:
	ld a,(0c005h)
	cp 004h
	jr c,l5251h
	call sub_4488h
	or a
	jr z,l521fh
	ld a,(0c005h)
	cp 00ah
	jr z,l521eh
	inc a
	call sub_519eh
l521eh:
	ret
l521fh:
	ld a,(0c005h)
	cp 004h
	jr z,l524eh
	ld a,(0c000h)
	inc a
	ld b,a
	ld a,(0c005h)
	cp 005h
	jr z,l5247h
	cp 006h
	jr z,l523fh
	cp 009h
	jr z,l5247h
	ld a,b
	and 01fh
	jr l524ah
l523fh:
	ld a,b
	cp 030h
	jr c,l524ah
	xor a
	jr l524ah
l5247h:
	ld a,b
	and 03fh
l524ah:
	ld (0c000h),a
	ret
l524eh:
	jp l472fh
l5251h:
	jp l4e00h
palette_5254:
scene_tables_5254_start:
; Three complete 32-byte V9958 palettes.
	db 00h,00h,01h,00h,02h,01h,12h,01h
	db 13h,02h,24h,03h,26h,04h,37h,04h
	db 00h,01h,11h,02h,11h,03h,22h,04h
	db 44h,03h,45h,04h,56h,05h,77h,07h
l5274h:
palette_5274:
	db 00h,00h,10h,00h,20h,01h,31h,02h
	db 41h,02h,52h,03h,53h,04h,64h,05h
	db 02h,01h,23h,02h,56h,04h,04h,01h
	db 35h,04h,60h,05h,67h,06h,45h,03h
l5294h:
palette_5294:
	db 00h,00h,02h,00h,05h,00h,07h,02h
	db 07h,05h,05h,06h,12h,06h,41h,07h
	db 71h,07h,71h,04h,72h,01h,75h,01h
	db 47h,01h,27h,02h,67h,05h,67h,07h
; Mapper-bank preload lists consumed by $4F85. Two special lists are
; addressed directly by the mode selector; the following 48 lists are indexed
; through the pointer table at $531D.
l52b4h:
preload_special_mode2:
	db 01h,094h
l52b6h:
preload_special_mode1:
	db 01h,095h
preload_frame_00:
	db 01h,96h	; active bank list 0
preload_frame_01:
	db 01h,97h	; active bank list 1
preload_frame_02:
	db 01h,98h	; active bank list 2
preload_frame_03:
	db 01h,99h	; active bank list 3
	db 9Ah	; retired second-bank tail, count patched down
preload_frame_04:
	db 02h,9Bh,9Ch	; active bank list 4
preload_frame_05:
	db 01h,9Dh	; active bank list 5
preload_frame_06:
	db 01h,9Eh	; active bank list 6
	db 9Fh	; retired second-bank tail, count patched down
preload_frame_07:
	db 01h,A0h	; active bank list 7
preload_frame_08:
	db 01h,A1h	; active bank list 8
preload_frame_09:
	db 01h,A2h	; active bank list 9
preload_frame_10:
	db 01h,A3h	; active bank list 10
preload_frame_11:
	db 01h,A4h	; active bank list 11
preload_frame_12:
	db 01h,A5h	; active bank list 12
preload_frame_13:
	db 01h,A6h	; active bank list 13
preload_frame_14:
	db 01h,A7h	; active bank list 14
preload_frame_15:
	db 01h,A8h	; active bank list 15
preload_frame_16:
	db 01h,A9h	; active bank list 16
	db AAh	; retired second-bank tail, count patched down
preload_frame_17:
	db 01h,ABh	; active bank list 17
preload_frame_18:
	db 01h,ACh	; active bank list 18
	db ADh	; retired second-bank tail, count patched down
preload_frame_19:
	db 01h,AEh	; active bank list 19
preload_frame_20:
	db 01h,AFh	; active bank list 20
preload_frame_21:
	db 01h,B0h	; active bank list 21
preload_frame_22:
	db 01h,B1h	; active bank list 22
preload_frame_23:
	db 01h,B2h	; active bank list 23
preload_frame_24:
	db 01h,B3h	; active bank list 24
preload_frame_25:
	db 01h,C4h	; active bank list 25
preload_frame_26:
	db 01h,C5h	; active bank list 26
preload_frame_27:
	db 01h,C6h	; active bank list 27
preload_frame_28:
	db 01h,C7h	; active bank list 28
preload_frame_29:
	db 01h,C8h	; active bank list 29
preload_frame_30:
	db 01h,C9h	; active bank list 30
preload_frame_31:
	db 01h,CAh	; active bank list 31
preload_frame_32:
	db 01h,CBh	; active bank list 32
preload_frame_33:
	db 01h,CCh	; active bank list 33
preload_frame_34:
	db 01h,CDh	; active bank list 34
preload_frame_35:
	db 01h,CEh	; active bank list 35
preload_frame_36:
	db 01h,CFh	; active bank list 36
preload_frame_37:
	db 01h,D0h	; active bank list 37
preload_frame_38:
	db 01h,D1h	; active bank list 38
preload_frame_39:
	db 01h,D2h	; active bank list 39
preload_frame_40:
	db 01h,D3h	; active bank list 40
preload_frame_41:
	db 01h,D4h	; active bank list 41
preload_frame_42:
	db 01h,D5h	; active bank list 42
preload_frame_43:
	db 01h,D6h	; active bank list 43
preload_frame_44:
	db 01h,D7h	; active bank list 44
preload_frame_45:
	db 01h,D8h	; active bank list 45
preload_frame_46:
	db 01h,D9h	; active bank list 46
preload_frame_47:
	db 01h,DAh	; active bank list 47
l531dh:
preload_pointer_table:
	dw preload_frame_00,preload_frame_01,preload_frame_02,preload_frame_03,preload_frame_04,preload_frame_05
	dw preload_frame_06,preload_frame_07,preload_frame_08,preload_frame_09,preload_frame_10,preload_frame_11
	dw preload_frame_12,preload_frame_13,preload_frame_14,preload_frame_15,preload_frame_16,preload_frame_17
	dw preload_frame_18,preload_frame_19,preload_frame_20,preload_frame_21,preload_frame_22,preload_frame_23
	dw preload_frame_24,preload_frame_25,preload_frame_26,preload_frame_27,preload_frame_28,preload_frame_29
	dw preload_frame_30,preload_frame_31,preload_frame_32,preload_frame_33,preload_frame_34,preload_frame_35
	dw preload_frame_36,preload_frame_37,preload_frame_38,preload_frame_39,preload_frame_40,preload_frame_41
	dw preload_frame_42,preload_frame_43,preload_frame_44,preload_frame_45,preload_frame_46,preload_frame_47
; Two historically distinct 32-entry mapped-address tables. They are
; byte-identical in v2.52ZS but retained separately because code addresses both layouts.
stream_address_table_a_537d:
	dw 6000h,60E1h,61C2h,62A3h,6384h,6465h,6546h,6627h
	dw 6708h,67E9h,68CAh,69ABh,6A8Ch,6B6Dh,6C4Eh,6D2Fh
	dw 6E10h,6EF1h,6FD2h,70B3h,7194h,7275h,7356h,7437h
	dw 7518h,75F9h,76DAh,77BBh,789Ch,797Dh,7A5Eh,7B3Fh
stream_address_table_b_53bd:
	dw 6000h,60E1h,61C2h,62A3h,6384h,6465h,6546h,6627h
	dw 6708h,67E9h,68CAh,69ABh,6A8Ch,6B6Dh,6C4Eh,6D2Fh
	dw 6E10h,6EF1h,6FD2h,70B3h,7194h,7275h,7356h,7437h
	dw 7518h,75F9h,76DAh,77BBh,789Ch,797Dh,7A5Eh,7B3Fh
l53fdh:
frame_bank_pointer_table_53fd:
; 32 records = {mapper_bank:u8, mapped_pointer:u16}.
	db DEh
	dw 6000h	; frame 00
	db DEh
	dw 614Dh	; frame 01
	db DEh
	dw 62A6h	; frame 02
	db DEh
	dw 640Fh	; frame 03
	db DEh
	dw 6560h	; frame 04
	db DEh
	dw 6631h	; frame 05
	db DEh
	dw 671Ah	; frame 06
	db DEh
	dw 67EBh	; frame 07
	db DEh
	dw 68E0h	; frame 08
	db DEh
	dw 69E1h	; frame 09
	db DEh
	dw 6AD6h	; frame 10
	db DEh
	dw 6BE7h	; frame 11
	db DEh
	dw 6CE4h	; frame 12
	db DEh
	dw 6DCDh	; frame 13
	db DEh
	dw 6ED2h	; frame 14
	db DEh
	dw 7013h	; frame 15
	db DEh
	dw 7158h	; frame 16
	db DEh
	dw 72B1h	; frame 17
	db DEh
	dw 740Ah	; frame 18
	db DEh
	dw 7507h	; frame 19
	db DEh
	dw 75E0h	; frame 20
	db DEh
	dw 768Dh	; frame 21
	db DEh
	dw 774Ah	; frame 22
	db DEh
	dw 77EFh	; frame 23
	db DEh
	dw 78A4h	; frame 24
	db DEh
	dw 7959h	; frame 25
	db DEh
	dw 7A4Eh	; frame 26
	db DEh
	dw 7B47h	; frame 27
	db DEh
	dw 7C40h	; frame 28
	db DEh
	dw 7D49h	; frame 29
	db DEh
	dw 7E5Ah	; frame 30
	db DEh
	dw 7F3Fh	; frame 31
kernel_j_start:
	xor a
	out (099h),a
	ld a,090h
	out (099h),a
	ld b,020h
l5466h:
	ld a,(hl)
	out (09ah),a
	inc hl
	nop
	nop
	djnz l5466h
	ret
sub_546fh:
	ld a,0e7h
	ld b,004h
	ld c,040h
	call sub_4ea0h
	ld a,0e8h
	ld b,004h
	ld c,060h
	call sub_4ea0h
	ld a,0e9h
	ld b,005h
	ld c,040h
	call sub_4ea0h
	ld a,0eah
	ld b,005h
	ld c,060h
	call sub_4ea0h
	ret
sub_5494h:
	ld a,0ebh
	ld b,006h
	ld c,040h
	call sub_4ea0h
	ld a,0ech
	ld b,006h
	ld c,060h
	call sub_4ea0h
	ld a,0edh
	ld b,007h
	ld c,040h
	call sub_4ea0h
	ld a,0eeh
	ld b,007h
	ld c,060h
	call sub_4ea0h
	ret
sub_54b9h:
	ld a,0f0h
	ld b,004h
	ld c,040h
	call sub_4ea0h
	ld a,0f1h
	ld b,004h
	ld c,060h
	call sub_4ea0h
	ld a,0f2h
	ld b,005h
	ld c,040h
	call sub_4ea0h
	ld a,0f3h
	ld b,005h
	ld c,060h
	call sub_4ea0h
	ret
sub_54deh:
	call sub_4071h
	call sub_4078h
	ld a,(0c031h)
	out (09bh),a
	xor a
	out (09bh),a
	ld a,(0c032h)
	out (09bh),a
	ld a,(0c003h)
	out (09bh),a
	ld a,(0c033h)
	out (09bh),a
	xor a
	out (09bh),a
	ld a,(0c034h)
	out (09bh),a
	xor a
	out (09bh),a
	ld a,(0c035h)
	out (09bh),a
	xor a
	out (09bh),a
	ld a,0c0h
	out (09bh),a
	ret
sub_5513h:
	call sub_4081h
	call sub_4071h
	xor a
	ld (0c031h),a
	ld a,06ah
	ld (0c032h),a
	ld a,0feh
	ld (0c033h),a
	ld a,00ch
	ld (0c034h),a
	ld a,066h
	ld (0c035h),a
	call sub_54deh
	xor a
	ld (0c031h),a
	ld a,076h
	ld (0c032h),a
	ld a,0feh
	ld (0c033h),a
	ld a,00fh
	ld (0c034h),a
	ld a,055h
	ld (0c035h),a
	call sub_54deh
	xor a
	ld (0c031h),a
	ld a,085h
	ld (0c032h),a
	ld a,0feh
	ld (0c033h),a
	ld a,011h
	ld (0c034h),a
	ld a,044h
	ld (0c035h),a
	call sub_54deh
	xor a
	ld (0c031h),a
	ld a,096h
	ld (0c032h),a
	ld a,0feh
	ld (0c033h),a
	ld a,013h
	ld (0c034h),a
	ld a,033h
	ld (0c035h),a
	call sub_54deh
	xor a
	ld (0c031h),a
	ld a,0a9h
	ld (0c032h),a
	ld a,0feh
	ld (0c033h),a
	ld a,015h
	ld (0c034h),a
	ld a,022h
	ld (0c035h),a
	call sub_54deh
	xor a
	ld (0c031h),a
	ld a,0beh
	ld (0c032h),a
	ld a,0feh
	ld (0c033h),a
	ld a,016h
	ld (0c034h),a
	ld a,011h
	ld (0c035h),a
	call sub_54deh
	ret
l55bch:
	ld b,(hl)
	inc hl
	ld a,b
	or a
	jr z,l55deh
l55c2h:
	ld c,(hl)
	inc hl
	ld a,(0c003h)
	add a,a
	add a,c
	out (099h),a
	ld a,08eh
	out (099h),a
	ld a,(hl)
	inc hl
	out (099h),a
	ld a,(hl)
	inc hl
	out (099h),a
	ld a,(hl)
	inc hl
	out (098h),a
	dec b
	jr nz,l55c2h
l55deh:
	ret
l55dfh:
	jp l56e0h
	call sub_4071h
	ld a,(0c000h)
	srl a
	and 07fh
	ld e,a
	ld d,000h
	ld l,e
	ld h,d
	add hl,hl
	add hl,de
	ld de,l5885h
	add hl,de
	ld a,(hl)
	inc hl
	ld (06800h),a
	ld e,(hl)
	inc hl
	ld d,(hl)
	ex de,hl
	jp l55bch
l5603h:
	ld a,(0c035h)
	or a
	jr z,l564ch
	call sub_4071h
	call sub_432ah
	ld a,(0c031h)
	out (09bh),a
	xor a
	out (09bh),a
	ld a,(0c032h)
	out (09bh),a
	ld a,003h
	out (09bh),a
	ld a,(0c033h)
	out (09bh),a
	xor a
	out (09bh),a
	ld a,(0c034h)
	out (09bh),a
	ld a,(0c003h)
	out (09bh),a
	ld a,(0c035h)
	out (09bh),a
	xor a
	out (09bh),a
	ld a,(0c036h)
	out (09bh),a
	xor a
	out (09bh),a
	xor a
	out (09bh),a
	xor a
	out (09bh),a
	ld a,098h
	out (09bh),a
l564ch:
	ret
l564dh:
	jp l5ef4h
	call sub_4071h
	ld a,0efh
	ld (06800h),a
	ld a,(0c000h)
	ld l,a
	ld h,000h
	ld d,h
	ld e,l
	add hl,hl
	add hl,de
	add hl,hl
	ld de,MAPPED_BANK_BASE
	add hl,de
	ld a,(hl)
	inc hl
	ld (0c031h),a
	ld a,(hl)
	inc hl
	ld (0c032h),a
	ld a,(hl)
	inc hl
	ld (0c033h),a
	ld a,(hl)
	inc hl
	ld (0c034h),a
	ld a,(hl)
	inc hl
	ld (0c035h),a
	ld a,(hl)
	inc hl
	ld (0c036h),a
	jp l5603h
sub_5688h:
	and 07fh
	ld e,a
	ld d,000h
	ld l,e
	ld h,d
	add hl,hl
	add hl,de
	ld de,l5885h
	add hl,de
	ld a,(hl)
	inc hl
	ld (06800h),a
	ld e,(hl)
	inc hl
	ld d,(hl)
	ex de,hl
	ret
sub_569fh:
	ld (0c036h),a
	ld b,(hl)
	inc hl
	ld a,b
	or a
	jr z,l56dfh
l56a8h:
	ld c,(hl)
	inc hl
	ld a,(0c003h)
	add a,a
	add a,c
	out (099h),a
	ld a,08eh
	out (099h),a
	ld a,(hl)
	inc hl
	out (099h),a
	ld a,(hl)
	inc hl
	out (099h),a
	ld a,(hl)
	inc hl
	ld c,a
	ld a,(0c036h)
	or a
	jr z,l56d1h
	ld a,c
	and 0f0h
	ld c,a
	rrca
	rrca
	rrca
	rrca
	or c
	jr l56dah
l56d1h:
	ld a,c
	and 00fh
	ld c,a
	rlca
	rlca
	rlca
	rlca
	or c
l56dah:
	out (098h),a
	dec b
	jr nz,l56a8h
l56dfh:
	ret
l56e0h:
	ld a,(0c000h)
	cp 002h
	jr c,l56f3h
	srl a
	dec a
	call sub_5688h
	xor a
	call sub_569fh
	jr l56f9h
l56f3h:
	call sub_5513h
	call sub_4071h
l56f9h:
	ld a,(0c000h)
	srl a
	call sub_5688h
	ld a,001h
	jp sub_569fh
	out (09bh),a
	xor a
	out (09bh),a
	xor a
	out (09bh),a
	xor a
	out (09bh),a
	ld a,0d0h
	out (09bh),a
	ret
	call sub_4071h
	call sub_432ah
	xor a
	out (09bh),a
	out (09bh),a
	ld a,(0c032h)
	out (09bh),a
	ld a,002h
	out (09bh),a
	xor a
	out (09bh),a
	out (09bh),a
	ld a,(0c033h)
	out (09bh),a
	ld a,(0c003h)
	out (09bh),a
	xor a
	out (09bh),a
	out (09bh),a
	ld a,(0c034h)
	out (09bh),a
	xor a
	out (09bh),a
	xor a
	out (09bh),a
	xor a
	out (09bh),a
	ld a,0d0h
	out (09bh),a
	ret
l5751h:
	jp l50a0h
	srl a
	srl a
	and 03fh
	ld e,a
	ld d,000h
	ld l,e
	ld h,d
	add hl,hl
	add hl,de
	ld de,l5a05h
	add hl,de
	ld a,(hl)
	inc hl
	ld (06800h),a
	ld e,(hl)
	inc hl
	ld d,(hl)
	ex de,hl
	ld a,(hl)
	inc hl
	ld (0c030h),a
l5773h:
	ld a,(hl)
	inc hl
	ld (0c031h),a
	ld a,(hl)
	inc hl
	ld (0c032h),a
	ld a,(hl)
	inc hl
	ld (0c033h),a
	ld a,(hl)
	inc hl
	ld (0c034h),a
	push hl
	call sub_5688h
	pop hl
	ld a,(0c030h)
	dec a
	ld (0c030h),a
	jr nz,l5773h
	ret
l5796h:
	ld a,(0c005h)
	cp 00bh
	jr c,l57aeh
	cp 00bh
	jr z,l57a8h
	cp 00ch
	jr z,l57abh
	jp l5751h
l57a8h:
	jp l55dfh
l57abh:
	jp l564dh
l57aeh:
	jp l516ah
sub_57b1h:
	ld (0c005h),a
	xor a
	ld (0c000h),a
	call sub_5dbah
	ld a,(0c005h)
	cp 00bh
	jr z,l57c8h
	cp 00ch
	jr z,l57d1h
	jr l57e0h
l57c8h:
	ld hl,palette_5825
	call kernel_j_start
	jp l4f6ch
l57d1h:
	call sub_546fh
	call sub_5494h
	ld hl,l5845h
	call kernel_j_start
	jp l4f53h
l57e0h:
	call sub_54b9h
	ld hl,l5865h
	call kernel_j_start
	jp l4f53h
l57ech:
	ld a,(0c005h)
	cp 00ah
	jr c,l5822h
	call sub_4488h
	or a
	jr z,l580ch
	ld a,(0c005h)
	cp 00dh
	jr z,l580bh
	inc a
	cp 00bh
	jr c,l580ah
	call sub_57b1h
	jr l580bh
l580ah:
	ret
l580bh:
	ret
l580ch:
	ld a,(0c000h)
	inc a
	ld b,a
	ld a,(0c005h)
	cp 00ah
	jr z,l581bh
	ld a,b
	jr l581eh
l581bh:
	ld a,b
	and 01fh
l581eh:
	ld (0c000h),a
	ret
l5822h:
	jp kernel_i_start
palette_5825:
scene_tables_5825_start:
; Three scene palettes followed by two mapper-bank/pointer lookup tables.
	db 00h,00h,11h,01h,22h,02h,33h,03h
	db 44h,04h,55h,05h,66h,06h,77h,07h
	db 03h,02h,05h,04h,07h,06h,27h,07h
	db 47h,07h,15h,03h,27h,05h,57h,07h
l5845h:
palette_5845:
	db 00h,00h,01h,00h,02h,00h,03h,00h
	db 04h,01h,05h,02h,16h,03h,27h,04h
	db 37h,05h,23h,02h,44h,04h,66h,06h
	db 77h,07h,70h,02h,70h,05h,23h,06h
l5865h:
palette_5865:
	db 00h,00h,01h,00h,02h,00h,22h,00h
	db 13h,00h,04h,01h,05h,01h,05h,02h
	db 06h,02h,06h,03h,26h,02h,07h,03h
	db 17h,04h,37h,02h,27h,05h,37h,06h
l5885h:
frame_bank_pointer_table_5885:
; 128 records, indexed by half-frame / frame selection logic.
	db DFh
	dw 6000h	; record 000
	db DFh
	dw 61E9h	; record 001
	db DFh
	dw 63D2h	; record 002
	db DFh
	dw 65BBh	; record 003
	db DFh
	dw 67A4h	; record 004
	db DFh
	dw 698Dh	; record 005
	db DFh
	dw 6B76h	; record 006
	db DFh
	dw 6D5Fh	; record 007
	db DFh
	dw 6F48h	; record 008
	db DFh
	dw 7131h	; record 009
	db DFh
	dw 731Ah	; record 010
	db DFh
	dw 7503h	; record 011
	db DFh
	dw 76ECh	; record 012
	db DFh
	dw 78D5h	; record 013
	db DFh
	dw 7ABEh	; record 014
	db DFh
	dw 7CA7h	; record 015
	db E0h
	dw 6000h	; record 016
	db E0h
	dw 61E9h	; record 017
	db E0h
	dw 63D2h	; record 018
	db E0h
	dw 65BBh	; record 019
	db E0h
	dw 67A4h	; record 020
	db E0h
	dw 698Dh	; record 021
	db E0h
	dw 6B76h	; record 022
	db E0h
	dw 6D5Fh	; record 023
	db E0h
	dw 6F48h	; record 024
	db E0h
	dw 7131h	; record 025
	db E0h
	dw 731Ah	; record 026
	db E0h
	dw 7503h	; record 027
	db E0h
	dw 76ECh	; record 028
	db E0h
	dw 78D5h	; record 029
	db E0h
	dw 7ABEh	; record 030
	db E0h
	dw 7CA7h	; record 031
	db E1h
	dw 6000h	; record 032
	db E1h
	dw 61E9h	; record 033
	db E1h
	dw 63D2h	; record 034
	db E1h
	dw 65BBh	; record 035
	db E1h
	dw 67A4h	; record 036
	db E1h
	dw 698Dh	; record 037
	db E1h
	dw 6B76h	; record 038
	db E1h
	dw 6D5Fh	; record 039
	db E1h
	dw 6F48h	; record 040
	db E1h
	dw 7131h	; record 041
	db E1h
	dw 731Ah	; record 042
	db E1h
	dw 7503h	; record 043
	db E1h
	dw 76ECh	; record 044
	db E1h
	dw 78D5h	; record 045
	db E1h
	dw 7ABEh	; record 046
	db E1h
	dw 7C9Fh	; record 047
	db E2h
	dw 6000h	; record 048
	db E2h
	dw 61DDh	; record 049
	db E2h
	dw 63B6h	; record 050
	db E2h
	dw 658Bh	; record 051
	db E2h
	dw 6760h	; record 052
	db E2h
	dw 6935h	; record 053
	db E2h
	dw 6B0Ah	; record 054
	db E2h
	dw 6CDFh	; record 055
	db E2h
	dw 6EB4h	; record 056
	db E2h
	dw 7089h	; record 057
	db E2h
	dw 725Eh	; record 058
	db E2h
	dw 7433h	; record 059
	db E2h
	dw 7608h	; record 060
	db E2h
	dw 77DDh	; record 061
	db E2h
	dw 79B2h	; record 062
	db E2h
	dw 7B87h	; record 063
	db E2h
	dw 7D60h	; record 064
	db E3h
	dw 6000h	; record 065
	db E3h
	dw 61E9h	; record 066
	db E3h
	dw 63D2h	; record 067
	db E3h
	dw 65BBh	; record 068
	db E3h
	dw 67A4h	; record 069
	db E3h
	dw 698Dh	; record 070
	db E3h
	dw 6B76h	; record 071
	db E3h
	dw 6D5Fh	; record 072
	db E3h
	dw 6F48h	; record 073
	db E3h
	dw 7131h	; record 074
	db E3h
	dw 731Ah	; record 075
	db E3h
	dw 7503h	; record 076
	db E3h
	dw 76ECh	; record 077
	db E3h
	dw 78D5h	; record 078
	db E3h
	dw 7ABEh	; record 079
	db E3h
	dw 7CA7h	; record 080
	db E4h
	dw 6000h	; record 081
	db E4h
	dw 61E9h	; record 082
	db E4h
	dw 63D2h	; record 083
	db E4h
	dw 65BBh	; record 084
	db E4h
	dw 67A4h	; record 085
	db E4h
	dw 698Dh	; record 086
	db E4h
	dw 6B76h	; record 087
	db E4h
	dw 6D5Fh	; record 088
	db E4h
	dw 6F48h	; record 089
	db E4h
	dw 7131h	; record 090
	db E4h
	dw 731Ah	; record 091
	db E4h
	dw 7503h	; record 092
	db E4h
	dw 76ECh	; record 093
	db E4h
	dw 78D5h	; record 094
	db E4h
	dw 7ABEh	; record 095
	db E4h
	dw 7CA7h	; record 096
	db E5h
	dw 6000h	; record 097
	db E5h
	dw 61E9h	; record 098
	db E5h
	dw 63D2h	; record 099
	db E5h
	dw 65BBh	; record 100
	db E5h
	dw 67A4h	; record 101
	db E5h
	dw 6985h	; record 102
	db E5h
	dw 6B62h	; record 103
	db E5h
	dw 6D3Bh	; record 104
	db E5h
	dw 6F10h	; record 105
	db E5h
	dw 70DDh	; record 106
	db E5h
	dw 72A6h	; record 107
	db E5h
	dw 7467h	; record 108
	db E5h
	dw 7628h	; record 109
	db E5h
	dw 77E5h	; record 110
	db E5h
	dw 799Ah	; record 111
	db E5h
	dw 7B4Bh	; record 112
	db E5h
	dw 7CF8h	; record 113
	db E6h
	dw 6000h	; record 114
	db E6h
	dw 61A1h	; record 115
	db E6h
	dw 6336h	; record 116
	db E6h
	dw 64BFh	; record 117
	db E6h
	dw 6634h	; record 118
	db E6h
	dw 67A5h	; record 119
	db E6h
	dw 690Ah	; record 120
	db E6h
	dw 6A67h	; record 121
	db E6h
	dw 6BB4h	; record 122
	db E6h
	dw 6CF5h	; record 123
	db E6h
	dw 6E22h	; record 124
	db E6h
	dw 6F37h	; record 125
	db E6h
	dw 7048h	; record 126
	db E6h
	dw 7141h	; record 127
l5a05h:
frame_bank_pointer_table_5a05:
; 64 records, indexed by (frame >> 2) & $3F.
	db F4h
	dw 6000h	; record 00
	db F4h
	dw 6081h	; record 01
	db F4h
	dw 6102h	; record 02
	db F4h
	dw 6183h	; record 03
	db F4h
	dw 6204h	; record 04
	db F4h
	dw 6285h	; record 05
	db F4h
	dw 6306h	; record 06
	db F4h
	dw 6387h	; record 07
	db F4h
	dw 6408h	; record 08
	db F4h
	dw 6489h	; record 09
	db F4h
	dw 650Ah	; record 10
	db F4h
	dw 658Bh	; record 11
	db F4h
	dw 660Ch	; record 12
	db F4h
	dw 668Dh	; record 13
	db F4h
	dw 670Eh	; record 14
	db F4h
	dw 678Fh	; record 15
	db F4h
	dw 6810h	; record 16
	db F4h
	dw 6891h	; record 17
	db F4h
	dw 6912h	; record 18
	db F4h
	dw 6993h	; record 19
	db F4h
	dw 6A14h	; record 20
	db F4h
	dw 6A95h	; record 21
	db F4h
	dw 6B16h	; record 22
	db F4h
	dw 6B97h	; record 23
	db F4h
	dw 6C18h	; record 24
	db F4h
	dw 6C99h	; record 25
	db F4h
	dw 6D1Ah	; record 26
	db F4h
	dw 6D9Bh	; record 27
	db F4h
	dw 6E1Ch	; record 28
	db F4h
	dw 6E9Dh	; record 29
	db F4h
	dw 6F1Eh	; record 30
	db F4h
	dw 6F9Fh	; record 31
	db F4h
	dw 7020h	; record 32
	db F4h
	dw 70A1h	; record 33
	db F4h
	dw 7122h	; record 34
	db F4h
	dw 71A3h	; record 35
	db F4h
	dw 7224h	; record 36
	db F4h
	dw 72A5h	; record 37
	db F4h
	dw 7326h	; record 38
	db F4h
	dw 73A7h	; record 39
	db F4h
	dw 7428h	; record 40
	db F4h
	dw 74A9h	; record 41
	db F4h
	dw 752Ah	; record 42
	db F4h
	dw 75ABh	; record 43
	db F4h
	dw 762Ch	; record 44
	db F4h
	dw 76ADh	; record 45
	db F4h
	dw 772Eh	; record 46
	db F4h
	dw 77AFh	; record 47
	db F4h
	dw 7830h	; record 48
	db F4h
	dw 78B1h	; record 49
	db F4h
	dw 7932h	; record 50
	db F4h
	dw 79B3h	; record 51
	db F4h
	dw 7A34h	; record 52
	db F4h
	dw 7AB5h	; record 53
	db F4h
	dw 7B36h	; record 54
	db F4h
	dw 7BB7h	; record 55
	db F4h
	dw 7C38h	; record 56
	db F4h
	dw 7CB9h	; record 57
	db F4h
	dw 7D3Ah	; record 58
	db F4h
	dw 7DBBh	; record 59
	db F4h
	dw 7E3Ch	; record 60
	db F4h
	dw 7EBDh	; record 61
	db F4h
	dw 7F3Eh	; record 62
	db F5h
	dw 6000h	; record 63
kernel_k_start:
	ld a,0f6h
	ld b,004h
	ld c,040h
	call sub_4ea0h
	ld a,0f7h
	ld b,004h
	ld c,060h
	call sub_4ea0h
	ld a,0f8h
	ld b,005h
	ld c,040h
	call sub_4ea0h
	ld a,0f9h
	ld b,005h
	ld c,060h
	call sub_4ea0h
	ret
l5aeah:
	ld a,0f5h
	ld (06800h),a
	ld hl,06100h
	ld de,0c100h
	ld bc,00772h
	ldir
	jp 0c100h
sub_5afdh:
	call sub_5d9dh
sub_5b00h:
	ld a,063h
	out (099h),a
	ld a,081h
	out (099h),a
	ret
	nop
	nop
	nop
	nop
	nop
	nop
sub_5b0fh:
	push af
	ld a,0ffh
	ld (06800h),a
	pop af
	ld l,a
	ld h,000h
	add hl,hl
	add hl,hl
	add hl,hl
	add hl,hl
	add hl,hl
	add hl,de
	ld de,MAPPED_BANK_BASE
	add hl,de
	jp kernel_j_start
sub_5b26h:
	ld a,00eh
	ld (0c005h),a
	xor a
	ld (0c000h),a
	call sub_5dbah
	call kernel_k_start
	ld a,00fh
	ld de,00200h
	call sub_5b0fh
	jp l4f53h
sub_5b40h:
	ld a,00fh
	ld (0c005h),a
	xor a
	ld (0c000h),a
	call sub_4e40h
	jp l5aeah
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
l5b59h:
	jp l5dech
	cp 03fh
	jr nc,l5ba9h
	ld a,0feh
	ld (06800h),a
	ld a,(0c000h)
	ld e,a
	ld d,000h
	ld l,e
	ld h,d
	add hl,hl
	add hl,hl
	add hl,hl
	add hl,hl
	add hl,hl
	ld c,l
	ld b,h
	ld l,e
	ld h,d
	add hl,hl
	add hl,hl
	add hl,hl
	add hl,hl
	add hl,bc
	add hl,de
	ld de,MAPPED_BANK_BASE
	add hl,de
	ld a,(hl)
	inc hl
	ld (0c030h),a
l5b85h:
	ld a,(hl)
	inc hl
	ld (0c031h),a
	ld a,(hl)
	inc hl
	ld (0c032h),a
	ld a,(hl)
	inc hl
	ld (0c033h),a
	ld a,(hl)
	inc hl
	ld (0c034h),a
	push hl
	call sub_5688h
	pop hl
	ld a,(0c030h)
	dec a
	ld (0c030h),a
	jr nz,l5b85h
	jr l5bach
l5ba9h:
	call sub_4333h
l5bach:
	ld a,(0c039h)
	cp 003h
	jr nz,l5bceh
	ld a,(0c038h)
	cp 00ch
	jr c,l5bceh
	ld b,a
	ld a,048h
	sub b
	srl a
	srl a
	cp 010h
	jr c,l5bc8h
	ld a,00fh
l5bc8h:
	ld de,00200h
	call sub_5b0fh
l5bceh:
	ret
l5bcfh:
	jp 0c103h
l5bd2h:
	ld a,(0c005h)
	cp 00fh
	jp z,0c106h
	call sub_4488h
	jp l5d45h
l5be0h:
	push bc
l5be1h:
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
	jr z,l5bfeh
	ei
	nop
	jr l5be1h
l5bfeh:
	pop bc
	ei
	ret
	nop
	nop
	nop
	nop
	nop
sub_5c06h:
	ld a,010h
	ld (0c005h),a
	xor a
	ld (0c000h),a
	call sub_5dbah
	xor a
	ld de,00000h
	call sub_5b0fh
	jp l4f6ch
sub_5c1ch:
	ld a,(0c005h)
	cp 00eh
	jr z,l5c2eh
	cp 00fh
	jr z,l5c31h
	cp 010h
	jr z,l5c34h
	jp l5796h
l5c2eh:
	jp l5b59h
l5c31h:
	jp l5bcfh
l5c34h:
	ret
	ld a,(0c005h)
	cp 00dh
	jr c,l5c57h
	jr nz,l5c4bh
	call sub_4488h
	or a
	jr z,l5c48h
	call sub_5b26h
	ret
l5c48h:
	jp l57ech
l5c4bh:
	ld a,(0c000h)
	cp 03fh
	jr nc,l5c56h
	inc a
	ld (0c000h),a
l5c56h:
	ret
l5c57h:
	jp l57ech
sub_5c5ah:
	ld hl,(0c038h)
l5c5dh:
	srl h
	rr l
	djnz l5c5dh
	ld a,l
	ret
	ld a,(0c005h)
	cp 005h
	jr z,l5c89h
	cp 007h
	jr z,l5c92h
	cp 008h
	jr z,l5ca1h
	cp 009h
	jr z,l5cb0h
	cp 00ah
	jr z,l5cbbh
	cp 00bh
	jr z,l5cc6h
	cp 00ch
	jr z,l5ccfh
	cp 00dh
	jr z,l5cd8h
	ret
l5c89h:
	ld b,004h
	call sub_5c5ah
	ld (0c000h),a
	ret
l5c92h:
	ld b,005h
	call sub_5c5ah
	cp 020h
	jr c,l5c9dh
	ld a,01fh
l5c9dh:
	ld (0c000h),a
	ret
l5ca1h:
	ld b,004h
	call sub_5c5ah
	cp 020h
	jr c,l5cach
	ld a,01fh
l5cach:
	ld (0c000h),a
	ret
l5cb0h:
	ld b,003h
	call sub_5c5ah
	and 03fh
	ld (0c000h),a
	ret
l5cbbh:
	ld b,002h
	call sub_5c5ah
	and 01fh
	ld (0c000h),a
	ret
l5cc6h:
	ld b,003h
	call sub_5c5ah
	ld (0c000h),a
	ret
l5ccfh:
	ld b,003h
	call sub_5c5ah
	ld (0c000h),a
	ret
l5cd8h:
	ld b,001h
	call sub_5c5ah
	ld (0c000h),a
	ret
l5ce1h:
	jp l5fach
	ret nz
	ld (0c039h),a
	ld a,(0c005h)
	cp 00fh
	jr z,l5d1ah
	cp 010h
	jr z,l5d1eh
	cp 00eh
	jr z,l5d16h
	cp 00dh
	jr z,l5d12h
	cp 00ah
	jr nc,l5d0dh
	cp 004h
	jr nc,l5d08h
	inc a
	call sub_4de1h
	ret
l5d08h:
	inc a
	call sub_519eh
	ret
l5d0dh:
	inc a
	call sub_57b1h
	ret
l5d12h:
	call sub_5b26h
	ret
l5d16h:
	call sub_5c06h
	ret
l5d1ah:
	call sub_5dc1h
	ret
l5d1eh:
	call sub_5b40h
	ret
scene_duration_thresholds_5d22:
timing_5d22_start:
; Scene duration thresholds in kernel ticks, indexed by scene-mode * 2 at $5D7D.
	dw 0834h,0474h,03FCh,0708h,03C0h,0690h,0348h,04ECh
	dw 0258h,0924h,0690h,08E8h,0708h,0654h,0348h,0294h
kernel_l_start:
	jp l5bd2h
l5d45h:
	or a
	jr z,l5d4bh
	jp l5ce1h
l5d4bh:
	ld a,(0c005h)
	cp 00eh
	jr c,l5d58h
	cp 00eh
	jr z,l5d5dh
	jr l5d68h
l5d58h:
	call l57ech
	jr l5d68h
l5d5dh:
	ld a,(0c000h)
	cp 03fh
	jr nc,l5d68h
	inc a
	ld (0c000h),a
l5d68h:
	ld hl,(0c038h)
	inc hl
	ld (0c038h),hl
	call sub_50a8h
	ld a,(0c005h)
	cp 010h
	jr z,l5d8fh
	add a,a
	ld e,a
	ld d,000h
	ld hl,scene_duration_thresholds_5d22
	add hl,de
	ld e,(hl)
	inc hl
	ld d,(hl)
	ld hl,(0c038h)
	or a
	sbc hl,de
	jr c,l5d8fh
	jp l5ce1h
l5d8fh:
	ret
sub_5d90h:
	call sub_4480h
	xor a
	ld (0c038h),a
	ld (0c039h),a
	jp sub_5b40h
sub_5d9dh:
	xor a
	out (099h),a
	ld a,097h
	out (099h),a
	xor a
	out (099h),a
	ld a,099h
	out (099h),a
	xor a
	out (099h),a
	ld a,09ah
	out (099h),a
	xor a
	out (099h),a
	ld a,09bh
	out (099h),a
	ret
sub_5dbah:
	call sub_4e40h
	call sub_5afdh
	ret
sub_5dc1h:
	call sub_5d9dh
	jp sub_4300h
sub_5dc7h:
	ld b,a
	and 007h
	ld c,a
	ld a,b
	srl a
	srl a
	srl a
	ld b,a
	ld a,c
	or a
	jr z,l5dddh
	inc b
	neg
	and 007h
	ld c,a
l5dddh:
	ld a,b
	out (099h),a
	ld a,09ah
	out (099h),a
	ld a,c
	out (099h),a
	ld a,09bh
	out (099h),a
	ret
l5dech:
	ld a,(0c000h)
	cp 03fh
	jr nc,l5e12h
	ld a,0feh
	ld (06800h),a
	ld a,(0c000h)
	ld l,a
	ld h,000h
	add hl,hl
	ld de,MAPPED_BANK_BASE
	add hl,de
	ld a,(hl)
	inc hl
	call sub_5dc7h
	ld a,(hl)
	out (099h),a
	ld a,097h
	out (099h),a
	jp l5bach
l5e12h:
	call sub_5d9dh
	jp l5bach
	ld a,(0c038h)
	srl a
	and 00fh
	cp 008h
	jr c,l5e27h
	ld b,a
	ld a,00fh
	sub b
l5e27h:
	jp sub_5dc7h
	jp l5f7fh
	nop
	ld l,b
	ld hl,(0c038h)
	srl h
	rr l
	ld a,l
	and 07fh
	ld l,a
	ld h,000h
	add hl,hl
	ld de,06100h
	add hl,de
	ld a,(hl)
	inc hl
	call sub_5dc7h
	ld a,(hl)
	out (099h),a
	ld a,097h
	out (099h),a
	ret
l5e4eh:
	jp l5f42h
	nop
	ld l,b
	ld a,(0c000h)
	add a,01eh
	and 01fh
	ld l,a
	ld h,000h
	add hl,hl
	add hl,hl
	ld de,06300h
	add hl,de
	ld a,(hl)
	inc hl
	ld (0c031h),a
	ld a,(hl)
	inc hl
	ld (0c032h),a
	ld a,(hl)
	inc hl
	ld (0c033h),a
	ld a,(hl)
	inc hl
	ld (0c034h),a
	xor a
	ld (0c035h),a
	call sub_54deh
	jp l5134h
sub_5e81h:
	ld l,a
	ld h,000h
	ld d,h
	ld e,l
	add hl,hl
	add hl,de
	add hl,hl
	ld de,MAPPED_BANK_BASE
	add hl,de
	ld a,0efh
	ld (06800h),a
	ld a,(hl)
	inc hl
	ld (0c031h),a
	ld a,(hl)
	inc hl
	ld (0c032h),a
	ld a,(hl)
	inc hl
	ld (0c033h),a
	ld a,(hl)
	inc hl
	ld (0c034h),a
	ld a,(hl)
	inc hl
	ld (0c035h),a
	ld a,(hl)
	inc hl
	ld (0c036h),a
	ret
sub_5eb1h:
	call sub_4071h
	call sub_432ah
	ld a,(0c033h)
	out (09bh),a
	xor a
	out (09bh),a
	ld a,(0c034h)
	out (09bh),a
	ld a,002h
	out (09bh),a
	ld a,(0c033h)
	out (09bh),a
	xor a
	out (09bh),a
	ld a,(0c034h)
	out (09bh),a
	ld a,(0c003h)
	out (09bh),a
	ld a,(0c035h)
	out (09bh),a
	xor a
	out (09bh),a
	ld a,(0c036h)
	out (09bh),a
	xor a
	out (09bh),a
	xor a
	out (09bh),a
	out (09bh),a
	ld a,0d0h
	out (09bh),a
	ret
l5ef4h:
	ld a,(0c000h)
	sub 002h
	call sub_5e81h
	ld a,(0c035h)
	or a
	jr z,l5f05h
	call sub_5eb1h
l5f05h:
	ld a,(0c000h)
	call sub_5e81h
	jp l5603h
l5f0eh:
	ld a,(0c005h)
	cp 009h
	jr z,l5f1ah
	cp 00ah
	jr z,l5f30h
	ret
l5f1ah:
	ld hl,(0c038h)
	srl h
	rr l
	srl h
	rr l
	srl h
	rr l
	ld a,l
	and 03fh
	ld (0c000h),a
	ret
l5f30h:
	ld hl,(0c038h)
	srl h
	rr l
	srl h
	rr l
	ld a,l
	and 01fh
	ld (0c000h),a
	ret
l5f42h:
	ld a,(0c000h)
	add a,01eh
	and 01fh
	ld e,a
	ld d,000h
	ld l,e
	ld h,d
	add hl,hl
	add hl,de
	ld de,l53fdh
	add hl,de
	ld a,(hl)
	inc hl
	ld (06800h),a
	ld e,(hl)
	inc hl
	ld d,(hl)
	ex de,hl
	ld a,(hl)
	inc hl
	ld (0c030h),a
	or a
	jr z,l5f7ch
l5f65h:
	ld e,(hl)
	inc hl
	ld d,(hl)
	inc hl
	ld b,(hl)
	inc hl
	inc hl
	ld c,000h
	push hl
	call kernel_g_start
	pop hl
	ld a,(0c030h)
	dec a
	ld (0c030h),a
	jr nz,l5f65h
l5f7ch:
	jp l5134h
l5f7fh:
	ld a,0feh
	ld (06800h),a
	ld a,(0c038h)
	and 03fh
	ld l,a
	ld h,000h
	add hl,hl
	add hl,hl
	add hl,hl
	add hl,hl
	add hl,hl
	ld de,06400h
	add hl,de
	call kernel_j_start
	ld a,(0c038h)
	srl a
	and 07fh
	ld l,a
	ld h,000h
	add hl,hl
	ld de,06100h
	add hl,de
	ld a,(hl)
	call sub_5dc7h
	ret
l5fach:
	xor a
	ld (0c038h),a
	ld (0c039h),a
	ld a,(0c005h)
	cp 00fh
	jr z,l5ff7h
	cp 010h
	jr z,l5ffah
	cp 00eh
	jr z,l5ff4h
	cp 00dh
	jr z,l5ff1h
	cp 003h
	jr z,l5fdbh
	cp 006h
	jr z,l5fe1h
	cp 00ah
	jr nc,l5fech
	cp 004h
	jr nc,l5fe7h
	inc a
	call sub_4de1h
	ret
l5fdbh:
	ld a,005h
	call sub_519eh
	ret
l5fe1h:
	ld a,009h
	call sub_519eh
	ret
l5fe7h:
	inc a
	call sub_519eh
	ret
l5fech:
	inc a
	call sub_57b1h
	ret
l5ff1h:
	jp l5d12h
l5ff4h:
	jp l5d16h
l5ff7h:
	jp l5d1ah
l5ffah:
	jp l5d1eh
kernel_l_end:
pad_end_start:
	db 0FFh,0FFh,0FFh

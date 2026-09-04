; v0.46 V9938 SCREEN8 vertical colour-wave helper at bank220:$7100.
;
; This deliberately keeps the V9938-compatible vertical part of the accepted
; v0.43 SCREEN12 helper and drops only the V9958 horizontal-scroll registers
; R#26/R#27.  The original source computes R#23 from TIMER ($C038) as a slow
; triangular displacement.  No framebuffer writes occur here, so SCREEN8 pixel
; colours remain intact and there is no XOR band / geometry damage.
;
; Original v0.43 vertical term:
;   v = TIMER >> 4
;   if v bit7: v = ~v
;   R#23 = v & 127
;
; The source texture is mirrored to 256 lines offline, making the vertical wrap
; seamless for this 0..127 displacement.

        org     07100h
wave_tick:
        ld      hl,(0c038h)
        ld      b,4
shift_scroll_4:
        srl     h
        rr      l
        djnz    shift_scroll_4
        ld      a,l
        bit     7,a
        jr      z,write_r23
        cpl
write_r23:
        and     07fh
        di
        out     (099h),a
        ld      a,097h          ; VDP R#23
        out     (099h),a
        ei
        ret
        defs 0100h-($-07100h),0FFh

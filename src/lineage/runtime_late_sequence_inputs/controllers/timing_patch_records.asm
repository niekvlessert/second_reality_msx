; v2.52I source timing records.
; Record format: bank:db, CPU operand address:dw, new 16-bit cue:dw.
; These records are assembled by tools/z80asm.py and consumed by the ROM builder.
        org 0x0100

; Bank 27: PANIC -> black hold -> forest -> ball dispatch.
        db 0x1B
        dw 0x602F,0x1EAC        ; BALL_ENTRY compare: 7544 -> 7852
        db 0x1B
        dw 0x604D,0x18DD        ; FOREST visible start: 6052 -> 6365
        db 0x1B
        dw 0x6059,0x17EA        ; PANIC black start: 5814 -> 6122
        db 0x1B
        dw 0x6065,0x17BD        ; PANIC dot start: 5769 -> 6077
        db 0x1B
        dw 0x6084,0x1790        ; PANIC squash/collapse start: 5724 -> 6032
        db 0x1B
        dw 0x60F6,0x17BD        ; dot palette phase base

; Bank 28: preserve the existing 738-frame forest renderer and move only cues.
        db 0x1C
        dw 0x7846,0x1E00        ; mode-6 lens preload starts at tick 7680 (128 x 256 B)
        db 0x1C
        dw 0x7852,0x18EB        ; first secondary palette cue 6066 -> 6379
        db 0x1C
        dw 0x785D,0x18DD        ; forest frame clock base 6052 -> 6365
        db 0x1C
        dw 0x7873,0x1E76        ; tail palette cue 7485 -> 7798
        db 0x1C
        dw 0x787F,0x1EA0        ; tail palette cue 7527 -> 7840
        db 0x1C
        dw 0x788B,0x1E9A        ; tail palette cue 7521 -> 7834
        db 0x1C
        dw 0x7897,0x1E94        ; tail palette cue 7515 -> 7828
        db 0x1C
        dw 0x78A3,0x1E8E        ; tail palette cue 7509 -> 7822
        db 0x1C
        dw 0x78AF,0x1E88        ; tail palette cue 7503 -> 7816
        db 0x1C
        dw 0x78BB,0x1E82        ; tail palette cue 7497 -> 7810
        db 0x1C
        dw 0x78C7,0x1E7C        ; tail palette cue 7491 -> 7804
        db 0x1C
        dw 0x791D,0x18DD        ; forest desired-frame clock base
        db 0x1C
        dw 0x797E,0x1EAC        ; BALL_ENTRY handoff: 7544 -> 7852

        db 0xFF                ; end marker

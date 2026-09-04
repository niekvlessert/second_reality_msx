; Safe trampoline for calling the inherited SCREEN5/mode-6 initializer while
; the controller itself occupies mapper page 6000h-7FFFh.  Mode6's historical
; 32 KiB blocking upload is NOPed in the v2.52M baseline.
        org 0xCA00
mode_init_ram:
        di
        ld a,6
        call 0x519E
        ld a,1
        ld (0x6801),a
        ld a,0x7B              ; restore bank 379
        ld (0x6800),a
        ei
        ret
mode_init_ram_end:

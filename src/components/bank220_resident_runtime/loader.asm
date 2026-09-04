; Bank 220 loader at $6000. Copies the scene runtime stored at $6020 to RAM $C100.
org 06000h
    ld hl,06020h
    ld de,0C100h
    ld bc,001EBh
    ldir
    jp 0C214h
    defs 18,0FFh

# JP-logo runtime/controller — bank 696

The active MSX JP-logo entry point is bank 696 `$7800`.  The controller installs a
175-byte RAM helper at `$C8F2`, derives the displayed frame from the MUSIC1 tick,
and renders three groups of eight 32-byte tiles through VDP port `$98`.

The renderer itself runs from RAM. Before it reads the 24-byte frame record it
selects relocated legacy bank 1014, now physical **bank 54**. It then selects the
two explicit dictionaries in banks 697/698 and relocated legacy bank 1013 in
bank 53, before restoring bank 696.

Therefore bank696 `$6000-$77FF` is not a current frame table. It is stale
historical payload and is intentionally left `FF` in the clean source build.
Only `$7800-$7974` is generated here: readable Z80 controller/helper source plus
the 32-byte palette.

The two mapper relocations previously applied as four post-build byte patches
are now expressed directly in `runtime.asm` (`bank54` and `bank53`).

# v2.50F runtime/controller source recovery

This module removes the current Phase A-J control runtime from the generic compatibility payload.

`generate.py` retains the readable Python/Z80 emitter from the preserved historical
`build_v250f_troll_color_timing.py`. It does **not** read a ROM. The large scene inputs that
were missing from the historical archive are supplied by the semantic Phase A/AB/C/D/E/F/G/H/J
recovery already present in this clean tree.

Eight small named palette/table inputs were no longer present as historical intermediate files.
They were recovered once from the accepted controller using the emitter's own labels
(`ab_pal`, `ab_fade_pals`, `c_pal`, `d_pal`, `f_pal`, `f_white`, `g_pals`, `d_colors`) and are
stored explicitly under `assets/`. They are data assets, not executable ROM-bank copies.

Generated ownership:
- full bank 454 (v2.50F Phase A-J controller),
- bank 20 `$6000-$69FF` Phase-J controller prefix, including the current `JP $6A00` entry,
- bank 245 offset `$071F` low resident hook,
- bank 256 offset `$082E` high resident hooks.

# VDP / SCREEN conventions

Programmer-facing documentation uses normal MSX BASIC-style **SCREEN n** names rather than raw VDP “graphic mode” numbering.

Important current modes:

- **SCREEN 1** — wireframe Future Crew city.
- **SCREEN 2** — several tile/delta effects, including lens/head, cube, dots, rays and the current PC-like 3D sinus/plasma frame player.
- **SCREEN 5** — intro/U2A, ball/devil family, Jellypic and ending material.
- **SCREEN 8** — canonical V9938 colour-wave replacement.

Some recovered source filenames/comments still contain historical `G2`, `mode6`, or hardware mode terminology. Do not infer the user-visible MSX SCREEN number from those names alone. For example, recovered “mode6” code in this project is part of the established SCREEN 5 path.

When adding a new scene or documenting an existing one, use `SCREEN n` in scene tables and user-facing documentation.

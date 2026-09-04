# v2.99E woman/beast Jellypic phase-index fix

## Symptom

After the SCREEN 5 woman/beast picture first appears, the elastic entrance rapidly turns into repeated rectangular image fragments and black gaps. The underlying bitmap and the preceding 3D Sinus/plasma scene remain intact.

## Root cause

`render_jelly_phase_a` entered with `A=phase` (0..15), then called `clear_page1` before calculating the fixed 32-byte run-table slot. `clear_page1` returns with `A=$C0`, the HMMV command byte. Consequently the controller calculated `$C0 * 32` and read about 6 KiB beyond `jelly_run_table`, interpreting unrelated controller bytes as `(Y,height,shift)` VDP commands.

Phase 0 did not use this path, which explains why the first image could look valid before the corruption began.

## Source fix

The validated phase is preserved around the page clear:

```asm
        push af
        call clear_page1
        pop af
```

No bitmap, palette, timing table, SCREEN 7 forest data, plasma data or ball/devil code is changed.

## Validation

- clean source build SHA-256: `30d4ca41a284551edbfc92f0ee59e82e7294566949cde7c1a11c1cec2d3fb3b7`
- current validator passes
- binary comparison with v2.99D: only physical bank 695 differs
- generated late controller uses 5194 bytes, below the forest payload boundary at bank-695 offset `$15DC`

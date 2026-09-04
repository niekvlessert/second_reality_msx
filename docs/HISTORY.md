# History / archaeology policy

The project intentionally preserves the development lineage without letting it obscure the current implementation.

## `history/msx_source_variants/`

Retired alternate implementations such as older late SCREEN 5, city, music and ending variants. Generated/build/cache directories are removed from these copies.

## `history/lineage/`

Recovered older source lineage, including the complete v2.52-era branch material. Build products and cache/verification output are not retained.

## `history/tools/`

Old release-specific validators and audits. They are useful for understanding why a particular bank or timing choice exists, but they are not part of the current acceptance test.

## `history/handovers/` and `history/reports/`

Chronological engineering notes and validation reports.

## `reference/original_pc_source/`

The extracted original Future Crew source remains available as source/provenance. The redundant ZIP copy was intentionally removed.

## Promotion rule

If an old implementation is revived:

1. copy/rework it into a current, non-versioned component under `src/components/`;
2. make current build dependencies explicit;
3. add current validation;
4. leave the original historical variant untouched in `history/`.

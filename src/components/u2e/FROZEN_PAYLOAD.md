# Frozen U2E payload

`frozen_payload/` is intentionally **not** a build-output directory.

The current v2.98 ROM still consumes a subset of the legacy U2E bank payload. The
current top-level ROM builder does not regenerate these banks; older experimental
U2E generator code was retained for archaeology but depends on historical workspace
inputs/tooling and is not a deterministic dependency of the v2.98 build.

For that reason these bank images and their metadata are treated as canonical legacy
source assets. They are build inputs, are covered by the final ROM SHA-256, and must
not be deleted as if they were `/build` output.

If the U2E payload is later fully regenerated from normalized source, replace this
folder with that generator and move the old payload to `history/`.

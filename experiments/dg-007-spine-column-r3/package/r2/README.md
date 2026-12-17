# package/r2: round 2's package, vendored

What this is: the files of round 2's pinned package (`experiments/dg-006-spine-column-r2`) that this package's scripts and tests
import or read at run time, copied byte for byte so the package runs where round 2's tree is absent.

Layout (round 2's own, so the copies' relative paths resolve inside `package/r2` with no edit):

- `package/scripts/`: `spinelib.py`, `column.py`, `leadcheck.py`, `ringfit.py`, `levels.py` (the modules imported).
- `package/data/`: the round 2 json files those modules and this package's scripts read: `column.json`, `dynamics.json`,
  `leadcheck.json`, `levels.json`, `parts.json`, `reversal.json`, `targets.json`, `twist.json`.
- `inputs/`: `spine_articulation.json` (read by `spinelib.py` through `INPUTS = PKG.parent / "inputs"`).
- `package/claims.md`: round 2's claims, read by `tests/test_spec_cites.py` to check `C<n> of dg-006` citations.

How the paths resolve:

- `spinelib.py`: `PKG = parents[1]` of its file is `package/r2/package`, so `DATA = PKG / "data"` and `INPUTS = PKG.parent / "inputs"`
  land on the copies above. `LEVELS` is `DATA / "levels.json"`, which exists, so its fallback to `dg-005` is never taken.
- `levels.py`: `REPO = parents[4]` of its file now lands on this goal's folder, not the repo root. It is used only to find the meshes
  when no mesh folder is passed; this package passes one (`detail_geom.py` sets `levels.DEFAULT_MESH_DIR` to the absolute path of
  `inputs/meshes`), so the join gives the right folder.

Edited copies: none. No file needed a path repoint, so no copy carries the `# dg-007 vendored: path repointed` comment and every
copy's sha256 equals its source's.

How the file list was found: by grepping every script and test for round 2 imports and paths, and by an open-file trace (a Python
audit hook logging every file opened under another goal's folder or under `package/r2`) over every entry point in
`package/README.md`'s order, the full `twist_fit.py`, and the test suite. The trace showed no file opened under
`experiments/dg-006-*` or `experiments/dg-005-*` after the repoint. Round 2 files that nothing opened were not kept.

Check: `MANIFEST.json` gives each copy's source path and both sha256 values (written by `package/scripts/r2_manifest.py`, which needs
round 2's tree); `tests/test_r2_vendor.py` checks every copy against it, and checks the sources too when round 2's tree is present.

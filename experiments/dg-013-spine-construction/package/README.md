# dg-013-spine-construction: package

What this is: a scorer for the spine column's cable bosses (reach from bone, skin gap, canal, stiffness kept, cable factor, cable mouths, the vertebra's load path, ear and screw room) and the layouts it was run on. Claims are in `claims.md`; each names its script and JSON key.

## Run order (repo root, system Python with the repo's requirements)

| script | writes | time (4 CPUs) | what |
|---|---|---|---|
| `scripts/search.py` | `data/search.json` | about 6 min | least-move lever search per boss kind, group and allowance |
| `scripts/layouts.py` | `data/layouts.json` | about 4 min | candidate layouts joined on one ratio and scored (S1 to S5) |
| `scripts/mouths.py` | `data/mouths.json` | about 1 min | round 3's routing rerun on each candidate (flares, kinks, pads) |
| `scripts/final.py` | `data/final.json` | about 1 min | the lead layout: repair for flare room, then the scorer once |
| `scripts/loadpath.py` | `data/loadpath.json` | seconds | free body of each vertebra |
| `scripts/ears.py` | `data/ears.json` | 25 s | plate arm width, bending and M3 screw room |
| `scripts/extras.py` | `data/extras.json` | 5 s | lever shares, boss volume beyond 10 mm, skin references, drive scaling |
| `scripts/round2.py` | `data/round2.json` | about 6 min, 4 processes | after review 1: real walls, per-level back spacing, allowances 10 to 14 mm |
| `scripts/spacing.py` | `data/spacing.json` | about 14 min, 4 processes | after review 2: every back spacing joined, trimmed and round ears, allowances 10 to 12 mm |
| `scripts/frontier.py` | `data/frontier.json` | 40 s | litres, skin, ears and round 3's bell for the picks of spacing.json |
| `scripts/figures.py` | `figures/*.png` | 10 s | side and back views, stiffness chart |

`scripts/conlib.py` (geometry, bone distance, skin) and `scripts/colsolve.py` (round 3's column solver with custom levers) are imported by all of them.

Tests: `python -m pytest experiments/dg-013-spine-construction/tests -q -p no:cacheprovider` (offline, no meshes; 149 tests, under 1 s).

## Inputs

- `r3/package/`: byte copies of dg-007's scripts, its vendored round 2 code and its data (the column as detailed).
- `inputs/bench/`: the L4/5 bench layout, predictions, build pack, record 0056 and the CAD session's findings log.
- `inputs/drive/`: memo 137's interface, loads and cable notes (branch `claude/project-thread-he1d85`, unreviewed).
- `inputs/meshes/` (git-ignored): the four fitted skeleton OBJ files and the body mesh. Regenerate as in `../RESUME.md`; `conlib.check_meshes()` refuses to run on a mesh whose hash differs from the committed fit record. `inputs/cache/` holds the voxel and distance caches built on first use.

## Tolerances and design values chosen here

All are named constants at the top of the script that uses them, tagged `[design]` where they are this run's choice: boss radii per kind (`conlib.KINDS`), tube station spacing 1.5 mm, skin bar 5 mm (adr-0007), canal wall 1.0 mm (round 3), search grid 0.25 mm and field margin 0.5 mm, zigzag cap 1.0 mm between neighbouring levels' back levers (chosen after seeing the first joined layout's flares; `mouths.json :: zigzag_caps` shows none, 3, 2 and 1 mm), cable bar 4.0 at x1.12 (round 3), friction 0.22 and factor 1.5 in the load path, arm reach 8 mm, arm width floor 6 mm, M3 spacing rules in `ears.py`.

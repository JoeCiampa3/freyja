# dg-008-spine-drive package

What each spine axis asks of its drive, and where the motor may sit. Read `claims.md` (C1 to C27), `score.md` (generated table) and
`0057-spine-drive-interface.md` (the draft record). Pictures are in `figures/`.

Run from the repo root, in this order; each script has one entry point and writes one file in `data/`:

| Script | Writes | Time |
|---|---|---|
| `python experiments/dg-008-spine-drive/package/scripts/vendor.py --check` | checks `inputs/` against `inputs/MANIFEST.json` | 1 s |
| `scripts/loads.py` | `data/loads.json` | 2 s |
| `scripts/twist_loads.py` | `data/twist_loads.json` (needs mujoco and the repo's model) | 10 s |
| `scripts/room.py` | `data/room.json`, `figures/room_*.png` (numpy and scipy only; needs `inputs/meshes/`, which is gitignored and rebuilt from the repo as the script's docstring says, and dg-007's `meshlib.py`) | 10 to 15 min |
| `scripts/room.py --no-link` | `data/room_nolink.json`: the same without the link's input sectors | 10 to 15 min |
| `scripts/interface.py` | `data/interface.json` | 1 s |
| `scripts/routes.py` | `data/routes.json` | 1 s |
| `scripts/score.py` | `data/score.json`, `score.md` | 1 s |
| `scripts/figures.py` | `figures/drive_*.png`, `reach.png`, `summary.png` | 5 s |

`scripts/drivelib.py` is the one shared library (statics of the tendon groups, the friction iteration, the cable-loop forms).
`data/constants.json` holds every input value with its source. `data/sources.json` and `sources/*.md` hold what was read from the web;
every entry there is `fetch-summary` (read through a summarising fetch, not checked against the primary page).
`inputs/` holds copies of other goals' files so that the package runs on its own.

Tests: `python -m pytest experiments/dg-008-spine-drive/tests -q` (19 tests).

Not runnable from an export of this package alone: `twist_loads.py` and `room.py`, which read the repo's model and meshes. Their outputs
are committed.

# dg-007-spine-column-r3: package

Where to find things (spec inputs and results):

- What is claimed, with the json key behind every number: `claims.md` (checked by `tests/test_claims.py`).
- Human range of motion per level (the primary range table, both share bases): `data/rom.json`, `rom-table.md`; transcribed sources in `data/rom_sources.json`.
- Material properties, cup allowables, cable break loads, every value with its source tag: `data/materials.json`; source notes in `sources/materials.md`.
- Spring catalogue rows (fetch-summary): `data/spring_catalogue.json`, `sources/springs.md`. Bearing rows: `data/bearing_catalogue.json`, `sources/bearings.md`.
- Spring sizing by formula, trade curve, A2 leaf and A3 progressive: `data/springs.json`, `data/springs_tables.md`.
- Spring room and fit (where units fit on the meshes): `data/spring_room.json` (superseded for side bend), `data/spring_fit2.json`, `data/spring_fit3.json`, and the result of record `data/spring_set.json` (verdict, buildable sets, levers named).
- Lead column detail (moved pivots, levers, plates, routing, gates G4/G5 for the column): `data/detail.json`, `data/detail_tables.md`, `data/tolerances.json`.
- The lead column as detailed, one evaluation for no springs / stock springs / ring: `data/lead_column.json`.
- Twist joint: `data/twist_design.json` (axis, loads, bearing options), `data/twist_fit.json`, and the choice of record `data/twist_choice.json`; views and tables in `twist-fit/`.
- Parts, mass, routes (G1) and the Stage 1 test plan: `data/bom.json`, `bom.md`, `test-plan.md`. The slider page: `spring-model.html`, checked in `data/spring_model_check.json`.

## Scripts, in the order to run them

Run from the repo root with the repo `.venv` (`python experiments/dg-007-spine-column-r3/package/scripts/<script>`). Each script reads only files written by scripts above it, round 2's pinned package (`experiments/dg-006-spine-column-r2`) and `inputs/`. "Meshes" means `inputs/meshes` (gitignored, hash-checked); a script that needs them stops if they are absent. Runtimes are one run on a 4-CPU container.

| # | script | writes | needs meshes | runtime |
|---|---|---|---|---|
| 1 | `p1_explore.py` | `data/p1_explore.json` (early back-of-envelope; cited for P1's estimates) | no | under 1 s |
| 2 | `rom.py` | `data/rom.json`, `rom-table.md` | no | under 1 s |
| 3 | `materials.py` | `data/materials.json` | no | under 1 s |
| 4 | `springs.py` | `data/springs.json`, `data/springs_tables.md`, `figures/springs_*.png` | no | 78 s |
| 5 | `spring_room.py` | `data/spring_room.json`, `data/spring_room_tables.md`, `figures/spring_room_*.png` (reads `p1_explore.json`) | yes | 187 s |
| 6 | `detail.py` | `data/detail.json`, `data/detail_tables.md`, `figures/detail_*.png` (reads `materials.json`) | yes | 97 s |
| 7 | `spring_fit2.py` | `data/spring_fit2.json`, `data/spring_fit2_tables.md`, `figures/spring_fit2_*.png`, and an older `spring_set.json` that step 8 replaces (reads `detail.json`) | yes | 152 s |
| 8 | `spring_fit3.py` | `data/spring_fit3.json`, `data/spring_set.json`, `data/spring_fit3_tables.md`, `figures/spring_fit3_*.png` | yes | 137 s |
| 9 | `twist_design.py` | `data/twist_design.json`, `data/twist_design_tables.md`, `data/bearing_catalogue.json` (reads `springs.json`) | yes | 158 s |
| 10 | `twist_fit.py` | `data/twist_fit.json`, `data/twist_choice.json`, `twist-fit/fit-tables.md`, `twist-fit/README.md`, `twist-fit/*.png` | yes | about 12 min |
| 10a | `twist_fit.py --choice-only` | rebuilds `twist_choice.json`, `fit-tables.md` and `twist-fit/README.md` from the saved `twist_fit.json` (use after a change to `twist_design.py` that does not move the fit) | no | under 1 s |
| 11 | `bom.py` | `data/bom.json`, `data/tolerances.json`, `bom.md`, `test-plan.md` | no | under 1 s |
| 12 | `lead_column.py` | `data/lead_column.json` (reads `detail.json`, `spring_set.json`, `spring_fit3.json`, `materials.json`, `bom.json`) | no | 70 s |
| 13 | `build_spring_model.py` | `spring-model.html`, `data/spring_model_check.json` (the check runs the page's solver in node) | optional: outlines from the meshes, schematic blocks without them | 3 s |
| 14 | `node shoot_spring_model.js` (from `scripts/`) | `figures/spring_model_default.png`, `_overlay.png`, `_loaded.png` (Playwright, headless chromium) | no | 4 s |

Helper modules, not entry points: `springlib.py` (spring column on round 2's solver), `meshlib.py`, `detail_geom.py`, `detail_parts.py`, `detail_route.py`, `detail_fit.py`, `detail_figs.py`, `detail_tables_md.py`.

Determinism: steps 1 to 9 and 10a to 14 were run twice in this order at the join pass; the second run changed no file (sha256 over every file under the goal, `inputs/` excluded). Step 10 in full was not rerun at the join pass; its saved `twist_fit.json` is the input to 10a.

Tests: `python -m pytest experiments/dg-007-spine-column-r3/tests -q -p no:cacheprovider` (about 2 minutes; they read the json files, they do not run the scripts).

STATE: base 78ce5bc3991a | brief architecture sha256:892d421ea68b, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 3800/3873 | dirty yes (cloud, 2 workers; dirty: this memo. The one failing test, test_ui_home, reads the newest tracked memo: main's 113c has no decision summary; it passes once this memo is tracked)

# Memo 115: the spine is now a column of fitted vertebrae, in Harmonia and in every placing analysis; the pinned spine modules are gone

No brief. Joe asked (project thread, 2026-12-12) to move the spine into Harmonia as one more component and retire the pinned spine modules
of `data/envelope/reservations.yaml`. On the decision card he chose **"Skeleton column per zone"**: the fitted vertebrae plus a 10 mm route
allowance replace both the pins and the corridor as the spine volume the shoulder and fall analyses read. Cloud, Opus.
Branch `claude/project-thread-ooxs5y`, on main at 7c92b1f (after PR 117, memo 113b's refit).

## Decision summary

- **What changed for Freyja.** The spine is now where her skeleton puts it: one keep-out per vertebra, T1 to L5, from the fitted bones
  (memos 108, 112, 113b), grown by 10 mm for cables and structure. No route, joint or actuator place is committed. The three spine actuators
  (one per axis, Joe's spine design) are counted in Harmonia but not placed.
- **Harmonia got fuller, not broken.** The column takes **0.93 l in the chest and 0.62 l in the abdomen**. The board goes from 24 clear /
  104 tight / 160 over to **0 clear / 88 tight / 200 over**. The leading plan is the same plan; it is now **tight by 0.5 points**: abdomen
  **75.5 %** (was 60.1 %), chest **72.7 %** (was 66.2 %). At a 5 mm allowance the abdomen would be about 70 % (clear).
- **The shoulder places again.** With the pins, memo 113b's chest pitch actuator had no place. With the column, all three chest units
  place: pitch AKE90-8 at 8.1 mm margin (none before), yaw AKE90-8 at 8.1 mm (was AK60-39 at 6.2 mm, bound by a pin), roll unchanged.
- **The back fall gets room.** Back fall room 94.1 mm at a 20 kN cap (was 56.4 mm, needing 40 kN). Hip zone 157.9 mm (was 24.3, no cap).
- **What got worse.** The column is drawn as one circle per vertebra, around the whole bone including the transverse and spinous
  processes. That is about 1.7 times the bone grown by 10 mm, and it pokes up to 11.8 mm out of her back skin (T4 to T5; 11.2 mm at L3 and L5). In the upper
  back it now meets the shoulder's inboard element: the fall arc's inset nodes (15 and 30 mm) bind on T2/T3 (capsule 0 to 12 mm, was 21 to 37).
- **Is the skeleton good enough?** The spinous tips sit 10 to 18 mm under the skin in the chest and 5 to 15 mm in the lumbar spine. I found
  no per-level published depth for women; the one MRI range I have (lumbar, 19 to 30 mm) says her lumbar tissue is thin, which fits her
  thin waist (memo 113: 1.1 SD). Column position is good to about ±10 mm.
- **Decisions for Joe** (each with my recommendation):
  1. Route allowance: **keep 10 mm** (5 mm buys about 5 abdomen points; decide after the first spine CAD).
  2. Rename the Harmonia subject `sys.spine-modules` to `sys.spine`: **yes, in the loose-ends PR** (a rename reruns the app tests).
  3. Delete the corridor files (`fy envelope corridor`, now a report nobody reads): **yes, in the loose-ends PR**.
  4. A narrow PC pass (fy test, no cache push; the envelope cache is unchanged): **yes, before merging**.
- **What would change this.** A published spinous-process depth for women that disagrees with ours by more than 10 mm; or Joe choosing the
  grown-bone shape for the placing analyses too (the second new lever row), which would give the shoulder back most of the upper-back room.

## Findings

### 1. The column: one keep-out per vertebra from the fitted skeleton

`analysis/spine_column.py` (new) places the fitted vertebrae exactly as `analysis/torso_skeleton_fit.py` does (that script's bone placement
is now a function, `fit_bones`, that both call; torso_fit's numbers are unchanged, see finding 7). Per level, `tools/skeleton/column.py`
takes the smallest circle around the vertebra seen from above (Welzl on the convex hull), grows it by the allowance, and runs it from halfway
to the level above to halfway to the level below. Output `data/skeleton/spine_column.json` and `spine_column.png` (side and top views).

| Zone (Joe's) | Levels | Keep-out (circles), l | Diameter, mm | Spinous tip under the skin, mm | Harmonia counts, l |
|---|---|---|---|---|---|
| Neck | C1 to C7 | not placed (`zones_not_placed`: out of scope, Joe) | | | |
| Cage block | T1 to T9 | 1.321 | 86.2 to 95.2 | 9.9 to 17.6 | thorax 0.5435 |
| Junction | T10 to L1 | 0.658 | 82.5 to 86.3 | 7.4 to 12.9 | thorax 0.3219 |
| Lumbar | L2 to L5 | 1.257 | 94.7 to 125.2 (L5) | 5.2 to 15.4 | thorax 0.0609, abdomen 0.6201 |

- The column runs from y 978.2 mm (model LJC 978.8) to 1435.1 mm (CJC 1434.1): it fills the trunk between the joints with no gap.
- Circle centres sit 6 to 35 mm behind the vertebral body centres (the circle takes in the spinous process).
- The model's TJC (1105.8 mm) cuts the column at L2 (memo 112b: the model TJC is the Dumas 10th-rib plane, not T12/L1). So the whole
  junction zone is in the thorax segment, and L2 straddles the plane.

### 2. Harmonia counts the grown bone, not the circles

The circles overstate the column for volume bookkeeping: 1.68 l in the thorax and 1.06 l in the abdomen, which made every plan's abdomen over.
Harmonia counts the vertebra voxels grown by 10 mm (exact distance transform on the 2 mm grid of ribcage_fit), inside the 5 mm shell, less
the bone the thorax frame allowance already counts (T1 to T9 plus the ribcage). Tenants, all unzoned in `bodyplan/splits/sys.spine-modules.yaml`:

| Tenant | Segment | Volume, l | Mass, kg | Mass basis |
|---|---|---|---|---|
| spine-column-block (T1 to T9) | thorax | 0.5435 | 0 | in the thorax frame allowance |
| spine-column-junction (T10 to L1) | thorax | 0.3219 | 0 | in the frame allowance |
| spine-column-lumbar (top of L2) | thorax | 0.0609 | 0.02 | bone 0.0142 l at about 1.3 kg/l |
| spine-column-lumbar (L2 to L5) | abdomen | 0.6201 | 0.22 | bone 0.1725 l at about 1.3 kg/l |
| spine-actuator, ×3 per split | as the split places them | 0.5186 each (Ø90 × 81.5, AKH70 stand-in) | 1.4 each | catalog stand-in, size not chosen |

- The three split ids are kept (all-thorax, thorax-pair-pelvis-one, all-pelvis) so no body plan id changed. The fit-outs
  `fo.thorax.frame-a` and `fo.abdomen.link-a` now list the column's splits.
- Sensitivity (grown bone): at 5 mm the column is thorax 0.476 l, abdomen 0.400 l. At 0 mm it is the bone alone less the frame's share.
- Board: **0 clear / 88 tight / 200 over** (was 24 / 104 / 160). Leader `bp.b09fca1e5cba` unchanged: abdomen 75.532 % (60.074), chest
  72.683 % (66.247), pelvis 65.861 % (unchanged).

### 3. The pins and the corridor are retired

- `data/envelope/reservations.yaml` holds the hands and the face only. `spine_v2` and its pinned centres are gone (Joe's decision covered it).
- `fy envelope reserve` is replaced by `fy envelope column` (`tools/envelope/column.py`): the column's circles carried by the live trunk map
  into each trunk body's model frame, cut at the body planes, written as reserved registries: `reserved/thorax.yaml` (T1 to L2, 14 pieces,
  2.054 l) and `reserved/abdomen.yaml` (L2 to L5, 1.132 l). `reserved/pelvis.yaml` is gone (no vertebra below the LJC). Every placing
  analysis already read `reserved/<body>.yaml`, so they read the column with no change of mechanism. Clearance 5 mm as before.
- Deleted: `tools/envelope/reserve.py`, `tests/test_envelope_reserve.py`, `data/envelope/reservations_result.json`.
- The corridor (`fy envelope corridor`) stays as a sweep report: it no longer reads reserve, and no analysis reads its cylinder. Its
  committed files are unchanged (trunk_joints.json feeds sculpt_stance_statics, so touching it would cascade). Decision 3 asks to delete it.

### 4. Fall room (`data/falls/room.json`)

| Zone | Before (pins) | After (column) |
|---|---|---|
| Back | 56.4 mm, bound by module m2, needs the 40 kN cap | 94.1 mm, nothing named binds, fits the 20 kN cap |
| Buttock | 82.8 mm | 116.8 mm, fits 10 kN |
| Hip | 24.3 mm, no cap fits | 157.9 mm, fits 10 kN |

The hip zone lost its cap in memo 113b because the pelvis pins moved with the sculpt; with no spine in the pelvis it is back. The shoulder's
inboard sample now reads one spine (the column) where it read two module rows.

### 5. Shoulder room, fall arc, packaging, drive map

- **Shoulder room** (`data/shoulder/room.json`): the inboard m1 axis now runs into the column at T1 to T3: least room along it 0.5 mm
  (was 6.3 to 24 mm). The largest free sphere in the thorax is 48.3 mm (was 63.9 mm). The AKH70 envelope is still printed as a scale mark
  (`AKH70_MARKS_MM` in the script; it used to be read from the pins' module).
- **Fall arc** (`data/shoulder/fall_arc.json`): at inset 15 and 30 mm the element's capsule radius falls to 0 to 12 mm (was 21 to 37),
  bound by T2 and T3. At inset 0 it is unchanged. Lateral rows with the axial stroke off below 40 kN: 17 (was 50). Rows over 45°: 78 (85).
- **Packaging** (`data/shoulder/packaging.json`), with the column in ("on"):
  - Pitch: 116 to 192 of 192 searched placements fit per actuator (was 0 of 0). Placed: AKE90-8, margin 8.142 mm, binds conduit on skin.
  - Yaw: 48 to 192 per actuator (was 0 to 43). Placed: AKE90-8, 8.136 mm (was AK60-39, 6.227 mm, bound by m1).
  - Roll: 160 to 192 (was 91 to 192). Placed: AKE90-8, 8.150 mm (8.148).
  - Without the column ("off") the counts fall (pitch 192 to 130–174), because each axis is placed after the one before it and those
    moved. The keep-out is unchanged. G5's lateral 0° ball-only stroke reads 31.7 and 36.4 mm (was 112.5): the ball now meets the column.
- **Drive map** (`data/drives/jnt.shoulder.json`): the Bowden bends follow the new placements. Pitch 231 → 274°, nominal efficiency
  0.635 → 0.589, ratio 1.69 → 1.76. Roll 165 → 130°, efficiency 0.713 → 0.758.
- **Unchanged**: upper-arm characterization, yaw room, yaw elbow room, yaw concepts.

### 6. Is the skeleton reliable enough to be the source?

For a placeholder keep-out, yes. Checked:

- Height: T12/L1 from three independent estimates within 19 mm (memo 112b); lumbar 173 mm against 179 ± 13 (Hay 2015, women).
- After 113b's 21 mm refit no bone is outside the skin; the sacrum is 8.7 mm under it.
- New here: spinous tips under the skin at every level (table in finding 1). No per-level reference for women found (two searches;
  Grünwald 2024 is older scoliotic patients with values only in a figure; PMC8820050 is medial-branch depth). The lumbar MRI range in
  memo 112c (19 to 30 mm, PMC4130951) is deeper than ours (5.2 to 15.4), consistent with her thin waist. Reported, not gated.
- Weak: the thoracic column's front-to-back place has no independent check; one male source skeleton, so no spread. I estimate ±10 mm.

### 7. Housekeeping

- `analysis/torso_skeleton_fit.py`: the bone placement moved into `fit_bones()`. A rerun reproduces `torso_fit.json` except its inputs
  hash, the gitignored meshes' sha12s and three -0.0 flips. I did **not** commit a regenerated torso_fit.json from the cloud (the mesh
  sha12s and the PNGs differ by platform), so its recorded inputs hash is stale until the PC pass reruns it. No test reads that hash.
- CONVENTIONS.md: the `data/envelope/`, `data/skeleton/`, `tools/skeleton/` and `tools/envelope/` rows say what replaced what (schema
  change rule 7: the reserved registries' generator changed). Both envelope READMEs updated.
- `docs/levers.md`: two new rows (route allowance; the circles' shape) and the state line.
- Not edited: roadmap node `rm.v1-spine-reservation-decided` still describes memo 39's modules. It is done and historical; I left it.

## Tolerances and choices I made

- Allowance 10 mm: Joe's card. 0 and 5 mm are reported beside it, nothing tuned.
- Circle per level rather than the bone shape in the registries: the registries take primitives (`components/1`), and a circle is the
  conservative primitive. This is the source of finding 5's upper-back conflict. Lever row 2.
- Harmonia counts grown bone rather than circles: a volume ledger should count volume, and the circles double-count the gaps between
  spinous and transverse processes. Both numbers are in `spine_column.json`; a test checks the circles are never smaller.
- Envelope clearance on the column pieces: 5 mm, the old modules' value, not re-chosen. It adds to the 10 mm allowance in the placing analyses.
- Minimum piece when cutting at a body plane: 0.5 mm (`MIN_PIECE_MM`), so a sliver below the plane does not make a zero-length cylinder.
- Column tenants unzoned: they cross the inside-cage / outside-cage line. The actuators keep `inside-cage` as before.

## My mistakes

- My first Harmonia version counted the circles (1.68 l thorax, 1.06 l abdomen): every plan over. I switched to the grown bone before
  committing; this memo reports both.
- My first BodyParts3D sparse checkout filtered on the FMA ids and missed BP24/BP28; the column needs the same 91 files as the fit.
- Retiring `reserve.py` broke `fy envelope corridor`, which used its loader. I moved the two helpers it needs into `corridor.py`.

## Tests

- New: `tests/test_skeleton_column.py` (11: the circle and slab helpers, contiguity and zones of the committed result, the allowance, the
  zone sums, Harmonia's tenants equal `harmonia_l`, circles never smaller than the grown bone) and `tests/test_envelope_column.py` (5: the
  frame mapping, cutting at a plane and the model frame on a stub, a level outside every body, every level reserved once in the committed
  registries, the pins and reserve retired). Changed: `test_fall_room.py` (the column replaces the module-tie test; one inboard spine row),
  `test_bodyplan_seed.py` (the column in the hand checks, counts, bands, leader). Deleted: `test_envelope_reserve.py`.
- Each reader's own test file after its rerun: shoulder room 24 passed; fall arc 32 passed; drives shoulder/core/gimbal 48 passed.
- `fy test` (cloud, 2 workers, shared records): a full run of 215 files in 3454 s, 3790 passed. The reds were the product-hash test
  reading deletions git had not staged (fixed by staging) and `test_ui_home`, which is red on main in the cloud: the newest memo on main
  (113c) has no "## Decision summary" section. This memo has one. Rerun before the code commit: 30 files run, 185 reused.

## Questions for Joe

1. Allowance: keep 10 mm? (Recommend yes until the first spine CAD shows what the routes need.)
2. Rename `sys.spine-modules` to `sys.spine` in the loose-ends PR? (Recommend yes.)
3. Delete the corridor files and command in the loose-ends PR? (Recommend yes.)
4. PC pass before merge: `fy test`, and `python analysis/torso_skeleton_fit.py --source <bp3d> --pelvis-source <nih>` to refresh
   torso_fit.json's inputs hash. No envelope cache push is needed (the cache files did not change).

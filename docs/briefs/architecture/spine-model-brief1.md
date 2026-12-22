# Spine model brief 1 (for Claude Code): a 3D spine you can bend, human and machine side by side, with the skin over both

Approved by Joe 2026-12-17. Memo number: 130 (reserved by the coordinator). Before starting, list `docs/memos/` in this clone: if memo 130 is already used, take the next free number and say so in the memo. Runs on Joe's PC, second account, Claude Code on Opus 5.5.
Joe commits it to `docs/briefs/architecture/spine-model-brief1.md`; committing it approves it.

Read `CLAUDE.md`, `CONVENTIONS.md` and `docs/STATE.md` first, in the order `CLAUDE.md` gives, then the newest memo, then:

- `docs/briefs/architecture/body-mesh-brief1.md` and its memo 127 (the MakeHuman skin in the sim pane). This brief extends that work and
  copies none of it.
- `docs/memos/memo124-spine-column-r3.md` and `experiments/dg-007-spine-column-r3/package/` (the round 3 spine design): `spine-design-spec.md`,
  `spring-model.html` (the 2D model this brief makes 3D), `scripts/lead_column.py`, `data/rom.json`, `data/lead_column.json`,
  `data/twist_choice.json`, `twist-fit/README.md`.
- `data/skeleton/spine_column.json`, `data/skeleton/torso_fit.json`, `data/skeleton/ATTRIBUTION.md` and `tools/skeleton/` (the fitted bones).

## Purpose

Joe wants one model of Freyja's spine that a person can look at and Claude Code can compute on (2026-12-16, in chat):

- **Human:** the fitted human vertebrae, each level moving as a human spine moves.
- **Machine:** the V1 prototype column from memo 124, **with no springs**: the rigid T1 to T9 block with the T8/9 twist joint, and nine
  pivots below it that bend on their stops.
- **Skin:** the MakeHuman body skinned over both, so Joe can judge by eye, and Claude Code can measure, how far the machine's back and
  waist differ from the human's at the same pose.

The first use is to settle whether the no-springs column is visible from outside. Memo 124's 2D model says it probably is (14 deg of
redistribution at hang lean 60). If the 3D model shows it is not, the sharing element can wait. Later the same model grows to the rest of
the body as more parts are designed, for range-of-motion, collision and appearance checks.

## Settled in chat (2026-12-16)

1. The machine variant has no springs. Springs, or another sharing method, are added later as a variant.
2. Human and machine variants in the same scene, each togglable, with an overlay mode.
3. The 3D view is the goal. If Checkpoint A shows it is too far out, the 2D page stays the tool and the numbers still get computed.
4. The skin is MakeHuman's, as in body-mesh-brief1 (CC0 weights). Display and measurement only: it never enters `freyja.xml` or a load.

## What this brief does not do

- It changes no model (`freyja.xml`, the template, `pre_processor`), registration, skeleton fit, round 3 file or Harmonia file.
- It adds no dependency and no vendored file.
- It does not design machine parts in CAD. The machine variant shows the bones, moved as the machine moves them, plus simple marker
  shapes for the pivots and the twist housing.
- The fitted BodyParts3D meshes stay out of git and out of anything published (`data/skeleton/ATTRIBUTION.md`). The page reads them from
  the gitignored mesh folders, as the workbench already does.

## Stop and ask before

- Adding a dependency.
- Moving a joint point, a pivot, a registration or a skeleton fit because something looks wrong. That is a finding.
- Choosing any tolerance by tuning toward a result. The tolerances below are set before the work.
- Any tracked generated file over 5 MB.

## Facts this brief rests on (check each in T0; a mismatch is a finding)

- The skeleton fit and the MakeHuman workbench mesh share the workbench frame (mm, x anterior, y up, z right) and the sculpt posture.
  So the skin binds in the sculpt posture directly, with no rest bake for the trunk.
- Human per-level ranges and shares: `rom.json` (`in_vivo`, `shares`, `v1_target`; sources tagged per value).
- Machine: pivot centres after the memo 124 seat move, stops and lever data in `lead_column.json`; the twist axis (point
  [1.42, 1261.81, 0.70] mm, direction [-0.204, 0.979, 0.020]) and range (plus or minus 30.9 deg) in `twist_choice.json`. Below the twist
  joint the lumbar levels do not twist (facet stops, 1.6 deg of play).
- **Twist bearings changed after memo 124 (Joe, 2026-12-17):** a pair of 6905 (25 x 42 x 9), not 6805 (25 x 37 x 7), on the same
  bought 25 x 16 mm hollow shaft, still 45 mm apart. Static safety factor 2.31 (NSK, NTN, Misumi; 2.18 SKF) against 1.60. Sources:
  `data/maker-extracts/spine-r4/bearings.md` (on main once the extracts PR merges). Shoulders per NTN: 27 mm minimum on the
  shaft, 40 mm maximum in the housing. The housing grows 2.5 mm in radius and 2 mm in width per bearing, mass +21 g per bearing.
  Draw the housing marker at the 6905's size, and report its clearance to the canal, ribs 9 to 12, the T8 and T9 spinous processes and
  the skin, against round 3's 6805 numbers (`twist_choice.json`, `recommended`). A loss of clearance is a finding, not a reason to
  change the bearing.
- `spring-model.html` holds a JavaScript port of the round 3 solver, checked against Python within 0.0046 deg at its presets.

## Gates

Each gate is a test unless marked **(Joe)**.

- **G1 Rest.** At zero bend, every vertebra in both variants sits at its fitted position: 0.001 mm (same numbers, float64).
- **G2 Human pose.** For a requested total bend (forward, side, twist), the human per-level angles equal the total times `rom.json`'s
  shares within 1e-9 deg, and none exceeds its level's range. A total beyond the sum of ranges is refused with a message, not clipped.
- **G3 Machine pose.** The machine's per-level angles equal the round 3 solver's for the same total and load case within 0.05 deg (the
  2D page's own gate), at the 2D page's no-springs preset and at five more totals per axis. The twist goes only into the T8/9 joint.
- **G4 Shared weights.** Both variants use one skin weight set, so any skin difference comes from the bones' motion alone. A test moves
  both variants with identical per-level angles and finds the skins equal within 0.001 mm.
- **G5 Weights.** Every skin vertex has 1 to 4 influences summing to 1 within 1e-6. Each MakeHuman spine bone's weight is split between
  the vertebrae it spans by the vertex's height along the fitted spine curve (T2). Vertices on the ribcage follow their own thoracic
  levels. Pelvis, legs, arms and head ride on their trunk bodies rigidly (this brief moves only the spine).
- **G6 Difference numbers.** For each pose in the pose table (T4), the file reports, human against machine: the largest and 95th
  percentile skin displacement on the back (vertices behind the coronal plane through the pivots), on the waist sides and on the front;
  the chest-top position difference; and the sideways step in the spinous row at T8/9. Checked against a hand-built two-level case with
  a known answer to 0.001 mm.
- **G7 Collisions.** For each pose, bone-on-bone overlap between neighbouring vertebrae (machine and human) and between the T8/9
  housing marker and the bones, in mm3 by voxel count at 0.5 mm. Report only, not a pass/fail.
- **G7b Twist housing fit.** The 6905 housing marker's clearances (above) at rest and at plus or minus 30.9 deg twist, in mm,
  beside round 3's 6805 values. Report only.
- **G8 Determinism.** Two builds give identical bytes; a changed input marks the generated file stale by its `inputs` hash.
- **G9 (Joe)** In the window: a slider per axis (forward-back, side, twist) and a load-case picker; toggles Human, Machine, Both
  (machine see-through over human), Skin on or off, Bones on or off, and a heat map of the human-to-machine skin difference. The memo shows
  screenshots of each pose in the pose table, back and side views.
- **G10** Existing sim pane and Body tab tests pass unchanged.

## Tasks

**T0. Check the facts above** and report each in the memo. Name the commit of each round 3 file read.

**T1. The spine data.** `tools/skeleton/spine_model.py`, run as `fy skeleton spine-model [--check]`, writes
`data/skeleton/spine_model.json` (`spine-model/1`, generated, tracked, keys sorted, no timestamps, banner keys `generated_by` and
`inputs`): per level its name, rest centre and axes, human ranges and shares (with source tags), machine pivot, stops and the twist joint;
the solver's inputs for the machine. No mesh vertices in it (the bones are gitignored).

**T2. The skin weights.** Extend body-mesh-brief1's skin build with a spine split: per vertex, the weights of each MakeHuman `spine*`
bone are divided between the two nearest vertebrae along the fitted spine curve, linearly by height. Write `data/skeleton/spine_skin.json`
(generated, tracked; vertex indices and weights only). G4, G5.

**T3. The machine solver in Python and in the page.** Reuse the round 3 solver; do not write a new one. In Python, import from
`experiments/dg-007-spine-column-r3/package/scripts/` (read-only) or move the functions into `tools/skeleton/` with a test that both give
the same numbers. In the page, reuse the 2D page's JavaScript port. G3.

**T4. The pose table and the numbers.** `fy skeleton spine-diff` writes `data/skeleton/spine_diff.json`: for each pose, the per-level
angles of both variants and the G6 and G7 numbers. Poses: upright; forward bend 20, 40, 60 deg; extension 15; side bend 15, 30 each way;
twist 10, 20, 30.9 each way; memo 124's holds (hang lean 30 and 60, side lean 45, reach lean 30); and walking's peak trunk angles from
`rom.json` `walking`. The memo opens with this table.

**T5. The view.** A Spine mode in the workbench (a new pane or a mode of the sim pane, whichever the code makes simpler; say which and
why). three.js r160 as vendored. It draws the bones from the gitignored mesh folder, the machine markers, and the skin. G9, G10.

**Checkpoint A** (stop): memo with T0, every gate, the pose table, the screenshots, and the answer to Joe's question in one line: at
which poses the machine's skin differs from the human's by more than 3 mm on the back (3 mm is a display threshold for the summary,
not a design limit; the full numbers stand beside it).

**Checkpoint B** (only on Joe's word, a later session): the same machine as a MuJoCo model (`sim/models/spine_machine.xml`, generated):
the bend tendons as spatial tendons with their levers, pivots as joints with the stops as limits, gravity, and the load cases; check that
its per-level angles match the round 3 solver. That turns the view into a physics model for the controller and for the sharing variants.

## Decisions this brief makes (Joe approves them by committing it)

1. Display and measurement only; nothing enters `freyja.xml`.
2. One skin weight set for both variants (G4), so the difference is the machine's.
3. The machine solver is the round 3 one, reused, so the 3D view and memo 124 cannot disagree.
4. New commands: `fy skeleton spine-model` and `fy skeleton spine-diff`. New generated tracked files: `spine_model.json`,
   `spine_skin.json`, `spine_diff.json` under `data/skeleton/`.

## Prerequisites for Joe

- body-mesh-brief1's Part A (memo 127) is merged to main, or this runs on its branch: say which.
- The fitted skeleton meshes exist on the PC (`cad/workbench/mesh/skeleton/` and `ribcage/`; regenerate with `--source` if not).
- `fy test` before every commit, as `CLAUDE.md` says.

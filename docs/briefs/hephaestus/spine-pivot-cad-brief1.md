# Spine pivot CAD brief 1 (for Claude Code): the L4/5 bench article laid out, modelled and predicted

Read `CLAUDE.md`, `CONVENTIONS.md` and `docs/STATE.md` first, in the order `CLAUDE.md` gives, then the newest memo in `docs/memos/`. Then read:
- `decisions/0056-spine-pivot-test-plan.md` (after T0 merges it), cited below as "0056";
- `experiments/dg-007-spine-column-r3/package/spine-design-spec.md`, cited as "spec";
- `cad/README.md` and the Stage 3b brief (`docs/briefs/ariadne/stage3b-brief.md`) for the bridge.

This brief belongs to the Ariadne track. It is the CAD step of `rm.v1-spine-pivot-built`. It writes the predictions that `rm.v1-spine-pivot-benchmark` later checks against the bench.

Tag: Delegate (Part A), Pair (Checkpoint A: Joe models), Delegate (Part B).

## Purpose

Joe is building and testing one level of the spine, L4/5, as a proof of concept for the joint (0056 Context). Before anything is cut, three things must exist:

1. **A layout.** Every feature of the article, placed in one frame from the round 3 package's numbers: the pivot, the plates, the tubes, the six tendon paths, the bosses, the stops, the facet pads and the reserved spring tabs. It sits over the fitted L4 and L5 bone meshes in a Fusion document that Joe models in.
2. **The predictions 0056 D5 (b) asks for.** They are computed from the layout before the article exists and written into 0056 under Amendments, so the thresholds and the predictions are fixed before the part is.
3. **A check of Joe's model and a build pack.** The model is checked against the layout and the spec's checks that apply to one level, its mass is pulled, and the parts list, cut list and print list are written.

Joe models the solids himself (his choice, 2026-12-18). Code lays out, predicts, checks and reports; Code does not model the article's solids.

## Prerequisite (T0, run first)

Branch `claude/project-thread-yfpwpx` holds commits that never merged (PR 151 closed; Joe folded it into this brief):
- `docs/levers.md`: two rows moved to Pulled (the twist housing; V1 spine kinematic fidelity);
- `decisions/0056-spine-pivot-test-plan.md`: the test plan, status `proposed`;
- this brief.

T0:
1. Create this session's branch from `main`.
2. Merge `origin/claude/project-thread-yfpwpx` into it.
3. `roadmap/STATUS.md` and `roadmap/state.json` will conflict; they are generated. Take main's side, then run `python tools/fy roadmap build` and stage the result.
4. Run `python tools/fy test` and commit the merge with its numbers.

Known cloud-only reds do not apply on Joe's PC; any red here is a finding.

## Frame and names

- **Bench frame** [design, this brief; CONVENTIONS line lands with T1]: the L4/5 level-local frame of the round 3 package, in mm, with its origin moved to the pivot centre.
  - x is ap, forward positive.
  - y is the disc normal, up positive.
  - z is ml, right positive.
  - This is round 3's `[ap, n, ml]` (spec 3) with the origin at the dome's sphere centre.
  - The transform from the workbench frame (`cad/workbench`) to the bench frame is written into the layout file, so the bone meshes land with one known move.
- **Part ids** (thread records, created `proposed`):
  - `part.spine.l45_bench.l4`, `.l5` (printed vertebrae);
  - `.dome`, `.cup`, `.cup_plate`, `.tube_l4`, `.tube_l5`;
  - `.stop_pads` (one record for all pads and backings);
  - `.facet_pads`;
  - `.fixture` (one record for the fixture parts).
  - One work item, `work.spine-l45-cad`, mode `manual` (Joe models). Do not stamp it.

## Part A

**T1. Layout file.** Write `analysis/spine_pivot_layout.py`, which writes `data/spine_bench/l45_layout.json`. It is generated, carries a banner and an inputs hash, and has no timestamps. Every value carries the key path it came from in the round 3 package (`detail.json`, `lead_column.json`, `twist_choice.json`, `bom.json`) or the tag [design, this brief].

The file holds:
- The level frame: the workbench-to-bench transform, the disc centre and the pivot centre.
- The pivot:
  - dome sphere r_p 12.00, 14 mm bore axis;
  - cup rim 1.5 and seat OD 27.0;
  - cup wall 3 mm;
  - cup pocket depth band ±0.05 (placeholder, 0056 D2).
- The plates: the four end-plate planes (5 mm), L4 and L5 tube axes and lengths left (8.00 and 8.70).
- The tendons: six paths, each with its plate crossing points and its mouth bushes (6 x 8 x 5, flange 12 x 1), from `detail.json` `routing` and `levers.layout`.
  - Levers: back 48.80, front 27.82, side 31.30.
  - Kinks: the back L and R mouths are 13.4 and 13.8 deg with no flare room.
- The bosses: each boss surface, and its standing outside the bone (spec 5.2; reported, not a bench criterion).
- The stops, from `detail.json` `pads.rows`:
  - each pad's centre, normal and size, and its backing;
  - each stop's gap, computed as stop lever x the level's V1 range: forward 12.74, back 1.96, side 4.3 each way (spec 2, check 11);
  - the spinous pads moved in height clear of the back bosses (0056 D2: 2.1 mm overlap in plan).
- The facet anti-twist pads: centre, normal, size (at least 6.70 mm square; the BOM carries 10 x 10 x 2) and design play 0.13 deg.
- The reserved spring tabs: front and back tab faces on every end plate, with 1 mm clearance over the full range [design] (spec 8.3, check 9).
- The centre tie for phase A: the wire rope path through the bore and the pivot centre, and its clearance to the bore over the range (0056 D3).
- The fixture interfaces (0056 D3):
  - the L5 adapter on its lower end plate and the base plate on a 5 kN load cell;
  - the L4 lever, 250 mm from the pivot centre, turnable for forward-back, side and twist;
  - the indicator target at 250 mm;
  - the tendon terminals under L5 and the M6 adjusters above L4.

Tests, written first: the file reproduces spec 4.1 (r_p, rim, seat OD, margin 4.28), spec 5.2 (the three levers, ratio 0.57 ± C56's tolerance), spec 4.3 (tube lengths) and spec 4.4 (facet pad 6.70, play 0.13) to the package's printed digits. The layout and the meshes agree on the disc centre within 1 mm (spec 3, mesh accuracy).

**T2. Layout document.** Build the Fusion layout document "Freyja L45 Bench" through the bridge's Fusion-side module (`cad/fusion_addin/`), never with ad hoc scripts. It holds:
- the layout's numbers as user parameters, with short names under a `l45_` prefix, as for the workbench;
- one sketch per feature group (pivot, plates, tendons, stops, facets, tabs, fixture), driven by those parameters;
- the L4 and L5 meshes, regenerated by `analysis/torso_skeleton_fit.py` (gitignored), inserted with the T1 transform.

Joe models the solids in this document or in documents that reference it. Write `cad/spine_bench/README.md` with his steps, short and numbered, one screen long.

**T3. Predictions.** Write `analysis/spine_pivot_predict.py`, which writes `data/spine_bench/l45_predictions.json`. It reads only the layout and the round 3 package. Compute, at 0.75, 1.0 and 1.25 x the 0056 D4 preload where 0056 asks:
- Forward-back and side bending stiffness of the bench level about the pivot, from the six tendons' axial stiffness and levers, with the stops not touching.
- The moment at which a tendon first goes slack, each direction.
- The 7-day preload loss. Use the cup creep criterion in `materials.json` and the tendon stiffness, and state the model. If no sourced creep curve exists, say so, give the bound the criterion implies, and tag it [design].
- r_p f_zone from round 2's `leadcheck.pivot_level` at the as-laid-out geometry, and the A1 friction moment at mu 0.15 and 0.22. Expected: 30.9 mm and 13.6 to 20.0 N m. A different value is a finding.
- The cup wall under the dome.

The rope's axial modulus is not in the package. Find a sourced value (EN 12385, or a maker sheet in `data/maker-extracts/`). If none exists, use a stated value tagged `unsourced`, report the stiffness for ±30 % of it, and say so first in the memo. Do not choose it by tuning toward anything.

Write the predictions into 0056 under a new `## Amendments` section: the date, each value with its tag, and "predictions for D5 (b), from data/spine_bench/l45_predictions.json". The record stays `proposed`. Do not edit any D6 threshold.

**Checkpoint A.** Write memo N (the number from the prompt). Run `fy state`, then stop.

The memo opens with the decision summary (CLAUDE.md rule 6) and gives:
- the layout in pictures: a side view and a view from behind of the level at neutral and at each stop, with the bone meshes;
- the prediction table;
- every [design] value this brief or the session chose;
- the checks from spec 17 that the layout alone can answer at this level: 2, 3 (the cup tilt is round 2's at an unmoved seat; confirm), 4, 6, 9, 10, 11 and 12. Answer each with its number.

Joe then models the solids. That is his work, outside the session.

## Part B (only when the prompt says so)

**T4. Bind and pull.** For each part Joe modelled:
- write its binding (`cad/bindings/<part id>.yaml`);
- run `fy cad validate` and `fy cad pull`, which give the sidecar, the mass properties and the STL export.

Never `stamp` unless the prompt says so. Never save a document that had unsaved changes (`fy cad push` rules).

**T5. Check the model against the layout.** Write `analysis/spine_pivot_check.py`, which writes `data/spine_bench/l45_check.json`. It reads the STL exports and the layout and reports:
- each feature's position error against the layout. Bores and tube axes pass within 0.1 mm and pads within 0.2 mm [design]; above that it is a finding, not a fix;
- collisions over the full range (forward, back, each side and twist to the facet play), stepped at 0.5 deg [design]: no contact other than the intended stops;
- each stop's contact angle against its V1 range: pass within 0.3 deg (spec check 11);
- the dome never meeting the rim before a stop;
- the article's mass, total and per part, against the T3 file. It is written into 0056 Amendments as the CAD mass.

**T6. Build pack.** Write `data/spine_bench/l45_build.md`, a generated file with a banner. It holds:
- the parts list with counts, material and process (DMC2, printer, cut, bought), filtered to L4/5 from `bom.json`, plus the fixture;
- the print settings the spec gives (PETG, 100 % infill, Neptune 4 Plus);
- the metal parts' critical features with their tolerances from `bom.md` and `tolerances.json`;
- the buy list under 0056 D9.

No prices. No CAM: toolpaths are Joe's.

**Checkpoint B.** Write memo Nb, run `fy state`, then stop. The memo carries the check table, the mass, the build pack's link, and every finding.

## Out of scope

- The other eight levels, the twist joint, the block, springs and the column preload search.
- Accepting 0056, which is Joe's.
- Any change to the round 3 package, the model, the sheet or a geometry value because a result looks wrong (CLAUDE.md rule 3). A mismatch between the package and the meshes is a finding.
- Modelling the article's solids (Joe's).

## Ground rules

- CLAUDE.md applies in full: tests first, one commit per task with the `fy test` numbers, explicit staging, no hand edits to generated files, records only `proposed`.
- New paths need CONVENTIONS rows in the same commit as the files:
  - `data/spine_bench/` (generated);
  - `analysis/spine_pivot_*.py`;
  - `cad/spine_bench/` (authored);
  - the bench frame line.
- Pictures go in `docs/memos/memoN-assets/` (Joe reads pictures before numbers).
- If the Fusion MCP server is not running, stop at the end of T1 and T3, write what was done into the memo, and say what Joe needs to start.

## Decisions this brief makes (Joe approves them by committing it)

- The bench frame (pivot-centre origin, level-local axes).
- The part ids and the single manual work item.
- The 0.1 / 0.2 mm position bands and the 0.5 deg collision step.
- Predictions go into 0056 Amendments while it is `proposed`, and 0056 is accepted by Joe afterwards.

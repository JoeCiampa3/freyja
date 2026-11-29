# Shoulder fall arc brief (for Claude Code): stroke room at the sternal joint for the lateral shoulder and hand-and-arm fall zones, plus memo 59's two SJC rows fixed

Read `CLAUDE.md`, `CONVENTIONS.md` and `docs/STATE.md` first, in the order `CLAUDE.md` gives. Then read:
- memo 70 (all of it), and memo 68 findings 1 and 3;
- memo 59: finding 7, the shoulder rows and the Variants table;
- `docs/briefs/ariadne/shoulder-room-brief.md`, Amendments 1 and 2 (R1, R4 and R6 to R8 are the frame and union rules reused here);
- adr-0037 D2, D3, D5 and D7, adr-0044 D2, D3 and D5, and adr-0008 D5 and D6;
- `docs/schemas/envelope-oracle.md`, `data/envelope/reserved/thorax.yaml`;
- `thread/records/lc.fall-shoulder-lateral.yaml` and `lc.fall-hand-arm.yaml`.

This brief belongs to the Ariadne track. It has one group and one checkpoint. Its output is geometry evidence that `decisions/0025-shoulder-actuation-concept.md`, which Joe writes, cites under adr-0044 D2 to set the cap, stroke home and reserved stroke of two zones: the lateral shoulder zone (540 J) and the hand-and-arm zone (430 J, forward and backward). It closes no roadmap leaf.

Tag: Delegate. End the session with a few lines for Joe (the decision summary of `CLAUDE.md` rule 6, kept short).

`upper-arm-characterization-brief.md` stays paused (Group L waits on adr-0025).

## Purpose

The shoulder concept (Joe, chat 2026-11-28) has the following parts:
- **Pivot.** The shoulder module hangs on a clavicle member with a spherical sternal joint, one per side. The joint is rigid in normal use and yields only in a fall, through preloaded detents and then a stroke. The joint itself is a pivot. The yielding element acts at a lever, not inside the ball, because 20 kN on a 170 to 200 mm lever is 3.4 to 4 kN·m at the pivot.
- **Two kinds of stroke.**
  - *Rotation about the pivot.* This serves the hand-and-arm arrests. Their force on the shoulder is roughly perpendicular to the clavicle, with a lever of 170 to 200 mm, so the 45 mm stroke at 20 kN is about 13 to 15 degrees.
  - *Axial travel, medially along the member.* This serves the lateral shoulder fall. Its force is roughly along the clavicle: a pure medial force line passes about 55 mm from the pivot (Claude's hand arithmetic), so rotation alone would need about 59 degrees for the 57 mm stroke at 20 kN.
- **Two placements for the axial stroke** are measured here:
  - **P-A, in the member.** Each clavicle member telescopes, one element per side.
  - **P-B, shared.** One element lies between the two sternal joints. A lateral fall loads one shoulder only, so a single element can serve both sides. This shares the mechanism, not the energy: each event still puts its zone's full energy into the element, so adr-0037 D1(c) is untouched.
- **Load path at the shoulder.** The gimbal's actuators are torque-limited (slip clutch or torque limit, adr-0009 task class). At fall forces the shoulder joint is therefore a near-pin, and a contact force on the arm reaches the clavicle through the SJC.

This brief measures how far each stroke path can travel before the moving hardware proxy meets the fixed set. It also gives the room each axial placement has. adr-0025 then picks the mechanism and enters the caps.

Expected result, from Claude's hand estimate (an indicator, not a gate):
- With the spine reservation on, the joint ball's surface sits about 22 mm from `part.spine.m2`'s clearance surface.
- The lateral axial path should therefore meet m2 after about 23 mm, along either guide direction. That is below the 40 kN stroke of 28 mm.
- The rotation paths should clear m2.
- Confirm or refute these numbers. Do not tune toward them.

## What this brief does not do

- It chooses no mechanism, element type, detent preload or crush material, and it sets no cap, stroke or mass claim. The lowest cap whose stroke fits is reported as a candidate for adr-0025, not entered.
- It changes nothing under `tools/envelope/`, the model, the template, `pre_processor`, the sheet, `reservations.yaml` or any registry. It composes the oracle in a new `analysis/` script.
- It edits no decision record, roadmap node or thread record, and stamps nothing. The one tracked output it changes apart from its own is `data/falls/room.json`, through T1.
- It does not decide the spine placement (`rm.v1-spine-reservation-decided`). Every result is reported with the v2 spine modules subtracted and without them.
- It runs no simulation and credits no behaviour (adr-0036).

## Frames and conventions

- **Frame.** All geometry is in the thorax model body frame (x anterior, y left, z up, mm, origin at the CJC), as in the shoulder room brief.
- **SJC.** The SJC is the envelope's, by Amendment 1 R1, computed with the same functions `analysis/shoulder_room.py` uses. Import them; do not retype the chain.
- **Pivot P(c, i).** Start from the M4 node of Amendment 1 R4 at sternoclavicular offset c = 15, 25 or 35 mm. Then move it posteriorly (along -x) by inset i = 0, 15 or 30 mm. i = 0 is memo 70's node. The insets are sensitivity rows, as the c rows are; none is basis. They exist because M4's node ball is 11.8 to 13.75 mm, bound by thorax skin, so a real joint will sit deeper than the notch.
- **Clavicle axis.** u_c = (SJC - P) / |SJC - P|, pointing laterally.
- **Left side.** The left side enters only as an obstacle: the right side's rest set mirrored in y = 0 (memo 70 placed SUP at y = 0).
- **Shell.** t = 5 mm (adr-0007 D4).

### The moving set (the module proxy)

- **The joint ball B.** Centre SJC, radius R_B. Read R_B from `data/shoulder/room.json` (memo 70: 29.33 mm, already less t). B stands in for the shoulder module.
- **The clavicle capsule.** It runs from P to the SJC. Its radius r_c is M4's capsule radius at that c and reservation state, read from `data/shoulder/room.json`, so the capsule fits at rest by construction. With i > 0 the node moves, so recompute the capsule radius by M4's rule at the inset node and report it beside memo 70's.
- **What this proxy is.** Both parts are proxies. The real module and member are not designed. The fixed set holds reservations only, so every available stroke here is an upper bound with respect to unplaced thorax hardware, as memo 59 finding 5 is for its rows.

### The fixed set

- **Reservations on:** every component in `data/envelope/reserved/thorax.yaml`, dilated by its `clearance_mm`.
- **Reservations off:** nothing from that file.
- **Always, for the axial paths:** the mirrored left rest set (ball and capsule). For P-B, the left pivot is fixed at its outward stop, so the left set does not move.

### Stroke along a path

- **Definition.** On every path, the stroke is the SJC's displacement projected on the case's unit force direction f: s = f · (SJC(path) - SJC).
- **Available stroke (s_avail).** s at the last step at which the moving set's least component margin, against every fixed item, is at least 0. Use the oracle's component margin, which includes each component's clearance.
- **Required stroke.** s_res = 1.25 E / (η F_cap), with η = 0.6, for F_cap in 10, 20 and 40 kN (adr-0037 D2a and D2d). E is read by address:
  - 540 J from `thread/records/lc.fall-shoulder-lateral.yaml#/source/energy_j`;
  - 430 J from `thread/records/lc.fall-hand-arm.yaml#/source/energy_j`, for both forward and backward. The backward case has no record yet, and adr-0008 D6(c) assumes it equal.
- Compute s_res; do not type it.

## Inputs

`data/shoulder/inputs/fall_arc.yaml`, authored. Each entry is `{value, unit, source}`. Nothing an address already holds goes in this file.
- **η = 0.6 and the 1.25 stroke factor:** adr-0037 D2(a) and D2(d).
- **Cap series 10, 20, 40 kN:** adr-0037 D2(c).
- **c rows** 15, 25, 35 mm (`source_needed`, as in the shoulder room brief), and **i rows** 0, 15, 30 mm ([design], this brief).
- **Steps:** 0.25 degree for rotation, 0.5 mm for translation, then bisection to 0.1 mm of s at first contact.
- **Force-direction families,** each [design], this brief, chat 2026-11-28. The arm direction d is a unit vector in the thorax frame, and f is the force on the SJC.
  - *Forward arrest (430 J):* f = -d with d = (sin φ, 0, -cos φ), arm flexion φ = 60, 90, 120 and 150 degrees.
  - *Sideways arrest (430 J):* f = -d with d = (0, -sin α, -cos α), abduction α = 60, 90 and 120 degrees.
  - *Backward arrest (430 J):* f = -d with d = (-sin ε, 0, -cos ε), extension ε = 30 and 45 degrees, plus the sheet's shoulder extension limit. Read that limit by address from the snapshot; memo 66 quotes 57.3 degrees.
  - *Lateral shoulder (540 J):* f = (0, cos γ, sin γ), γ = -15, 0, 15, 30 and 45 degrees (medial, tilted up for positive γ). adr-0008 D6(c) calls this arc superomedial. γ = 0 is the governing direction, because no landing posture is credited.

## Paths

For every case direction f, every c, every i and both reservation states, report:
- the axial component a = f · (-u_c), compression positive;
- the lever ℓ = |(SJC - P) × f|;
- then the paths below.

The share each path takes of a combined load is adr-0025's, not this brief's.

- **R, rotation about P.** The moving set rotates rigidly about the axis n = unit((SJC - P) × f) through P. θ runs from 0 until s reaches the 10 kN s_res for the zone, or until first contact if that comes sooner. Report s_avail, θ at s_avail, and what binds.
- **A-A, axial in the member (P-A).** The ball translates along the guide g = -u_c by distance δ. The capsule runs from the fixed P to the moved SJC; P-A's telescoping shortens the member. Then s = δ (g · f). δ runs until s reaches the 10 kN s_res for the case's zone, or until first contact. Where g · f < 0.1 the axial path barely loads; report it as "not loaded" and run nothing. In practice the axial paths run for the lateral shoulder and the sideways arrest. Report s_avail, δ at s_avail, and what binds.
- **A-B, axial shared (P-B).** The whole right set (pivot, capsule and ball) translates along g = +y (medial for the right side) by δ, against the fixed left set and the fixed set. Run limits, the g · f rule and the report are as for A-A.
- **Room for the axial element itself:**
  - P-A: report memo 70's M4 capsule radii by address, without recomputing them, plus the inset rows' recomputed radii.
  - P-B: report the segment from P_R to P_L, its length (2c) and the largest capsule along it that fits in the thorax with margin t, reservations off and on, with where it binds.
  - State each beside the 20 kN and 40 kN s_res of the lateral zone. Compare nothing else: an element's stroke-to-length ratio is a design choice for adr-0025.
- **Shell seam (reported, not a limit).** Over each path to s_avail, report the least thorax-skin margin (sd less t) of the capsule's samples medial of the shoulder plane. The moving module carries its own shell, so the thorax shell beside the shoulder has to open or slide by about this much. That is a requirement adr-0025 states, and this brief does not judge it.

For each zone, path and state, the candidate cap is the lowest value in the series whose s_res ≤ s_avail. "None fits" is a valid answer.

## Stop and ask before

- Any change under `tools/envelope/`. If a path needs one, stop and describe it.
- Adding a dependency.
- Placing the pivot by any rule other than P(c, i) above. Choosing any step, tolerance or direction not in the inputs file.
- Choosing a step, tolerance or threshold by tuning toward a result, including toward the expected result in Purpose.
- Editing `analysis/fall_room.py` beyond T1's two rows.

## Report as a finding, and stop if it blocks a task

- `data/shoulder/room.json` does not record M4's node, capsule radii or R_B in a form that can be read by address. Then recompute them by memo 70's functions, check they equal memo 70's printed values to 0.01 mm, and say so. Stop only if they do not equal.
- Any binding point that is a slab overrun or a cut plane rather than skin or a reserved component.
- With reservations off, the lateral zone's A-A or A-B s_avail is below 28 mm (the 40 kN stroke). That would mean no cap fits even without the spine modules.
- Any rotation path whose θ at s_avail exceeds 45 degrees. Report it; the small-arc assumption behind the concept fails there.

## Gates

Authored before the work. Each gate is reported pass or fail with its numbers, and Joe signs off the gate table. Do not change a criterion to make a result pass.

- **G1. Frames.**
  - The SJC equals R1's computed point to 0.01 mm, which is memo 70's G-B1 point.
  - P(c, 0) equals memo 70's M4 node for each c to 0.01 mm, and |SJC - P| equals memo 70's M4 length (185.8, 176.3, 166.8 mm) to 0.1 mm.
  - Each f in the inputs is unit to 1e-12 after normalisation.
- **G2. Rotation kinematics.** On every R path, |SJC(θ) - P| is constant to 1e-9 mm. A test also checks the computed s(θ) against the closed form for a rotation about n through P, to 1e-9 mm; Code derives the form and states it in the memo.
- **G3. Contact, synthetic.** A ball translated toward a vertical cylinder component of known radius and clearance, and a ball rotated about a pivot into it, each report first contact at the analytic distance within the oracle's sample spacing plus the 0.1 mm bisection. Neither test uses the cache.
- **G4. Order.**
  - s_avail with reservations on ≤ s_avail with reservations off, for every row.
  - With reservations off and no left set, an axial path stops only at its run limit or at skin. With no fixed item in reach, it reports the run limit.
- **G5. Memo 59 fix (T1).**
  - The two shoulder Variants rows labelled "mesh SJC x" use R1's SJC. Its x in the thorax ledger frame reproduces memo 68's -5.12 mm to 0.01 mm.
  - Every other value in `data/falls/room.json` is unchanged; a test compares against the pre-fix file. Banner keys and hashes may move.
  - The memo prints the two rows before and after.
- **G6.** Two builds of `data/shoulder/fall_arc.json` are byte-identical, and the committed file equals a fresh build.

## Tasks

**T0. Baseline (no commit).**
- `fy thread build`, `fy test --quick` with `PYTEST_XDIST_AUTO_NUM_WORKERS=12` set if `tools/testkit` does not yet cap the workers. Record counts and timings.
- Confirm the cache is present and current for thorax and upper_arm_R (the ledgers' inputs hashes, as memo 70).
- Confirm what `data/shoulder/room.json` holds for M4 and R_B (first finding above).

**T1. Memo 59's two rows (one commit; tests first).** In `analysis/fall_room.py`, the "inboard of SJC, arm moves as a block, mesh SJC x" rows take the SJC from R1's chain. Share the function with `analysis/shoulder_room.py` through an import, not a copy. Regenerate `data/falls/room.json`. G5. This closes memo 68 finding 3.

**T2. Inputs, script and gates (one commit; tests first).** Write the inputs file and `analysis/shoulder_fall_arc.py`. The script takes no arguments and writes `data/shoulder/fall_arc.json` (generated, tracked, banner keys, no timestamp), the way `analysis/shoulder_room.py` writes `data/shoulder/room.json`. Tests for G1 to G4 and G6. The output test that needs the cache skips without it and says so.

**T3. The paths (one or more commits).** All paths, cases, c and i rows and both reservation states. If matplotlib is pinned, write one untracked plot per zone (s_avail against c, by path and state, with the s_res lines) and give the paths.

**Checkpoint.** Memo per `CLAUDE.md` rule 6. Lead with the decision summary, in plain language, answering these for adr-0025:
1. For each hand-and-arm direction (forward, sideways, backward): the R path's s_avail at c = 25, i = 0, both states; the candidate cap; θ; what binds.
2. For the lateral shoulder at γ = 0: the A-A and A-B s_avail, both states; the candidate cap; what binds. Whether the spine reservation alone decides it.
3. The room for the axial element in each placement, beside the 20 and 40 kN strokes.
4. The shell-seam opening each path needs.
5. Whether the expected result in Purpose held.

Then the gate table, a table per zone over every c, i, direction and state, the T1 rows before and after, findings and questions. `fy state`, stop.

## Decisions this brief makes (Joe approves them by committing it)

1. Fall force reaches the clavicle through the SJC. The gimbal's torque limits make the shoulder joint a near-pin at fall forces.
2. The moving set is a proxy: the joint ball B plus the clavicle capsule at M4's radius. The fixed set is reservations only. Every s_avail is therefore an upper bound.
3. The force-direction families are [design], and γ = 0 governs the lateral zone.
4. Rotation and axial paths are measured separately. How a combined load splits between them is adr-0025's.
5. The pivot inset rows override the shoulder room brief's M4-only placement rule, for this brief only and as sensitivity.
6. Right side only. The left side is an obstacle, mirrored in y = 0.
7. T1 is authorized to edit `analysis/fall_room.py` and regenerate `data/falls/room.json`. Amendment 1 R5 of the shoulder room brief held that back until now.
8. `data/shoulder/fall_arc.json` is a tracked file carrying cache-derived numbers, as `data/shoulder/room.json` is. Joe approves that exception by committing the brief.

## Prerequisites for Joe

- This brief was written into the home clone (`C:\Users\Joe\Desktop\freyja`), at HEAD 13d913f. Pull or push as needed so both clones agree before Code runs.
- `CLAUDE.md`'s Current Ariadne brief line already points here. Commit both, then prompt Code with this path and its `sha256sum` prefix.
- A source for the sternoclavicular offset c, if you have one, before the run.

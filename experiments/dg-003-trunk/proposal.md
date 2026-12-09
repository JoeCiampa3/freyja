# dg-003-trunk: proposal (P1)

Ticket: `docs/briefs/daedalus/dg-003-trunk.md`. One section per surviving approach: the idea, the expected scorer behaviour, the kill criterion and
the estimated cost. Approaches crossed out in P1 are listed at the end with the back-of-envelope numbers that killed them.

Frames used below. **Oracle frame**: x anterior from the mesh hip line, y left, z up from the CJC plane of the zero pose, mm; the conformed sculpt
as the envelope caches hold it. The thorax runs z = 0 to -330.0, the abdomen to -457.6, the pelvis slab to -555.7 (the hip joint plane). **Workbench
frame** (memo 100): the model's zero-pose world; workbench = oracle + (hjc_x, 0, cjc_z), with hjc_x = `snapshot#/thigh_right_pos_x` (56.94 mm on
main; 43.47 mm once adr-0047's sheet edit lands). Every position is carried relative to the hip line, so adr-0047 moves the workbench x of
everything by the same 13.47 mm and changes no fit.

## Approaches

### A1. Extract audit: the three modes as actuator demand

- **Idea.** Read the lumbosacral rows of `sim/benchmarks/gait_extract.json` (17 subjects, 1.4 and 1.6 m/s; 0.5 shown) and the static rows of
  `stand_static` and `rom_sweep` from the run records; put each mode beside the reference module's ratings (AKH70-48: 74 N m rated, 222 N m peak,
  28 rpm rated; AKH70-16 beside it) with adr-0009 D4's balance factor 1.5. One table per hinge and mode: p95 x 1.5 against peak, p95 speed against
  rated speed, power.
- **Expected scorer behaviour.** `rigid`: lateral p95 113 N m and sagittal 120 N m at 1.6 m/s, zero speed; factored 170 and 180 N m, inside 222 but
  above the 74 N m continuous rating, so the mode is "promising" on the ticket's peak rule and open on heat. `counter_rotate`: lateral 22 N m at
  1.6 rad/s and axial 2 N m at 1.7 rad/s; factored 33 N m, inside every rating. The sagittal row is the same in every mode (97 to 120 N m p95).
- **Kill criterion.** None for the read itself. A claim about heat is not made from the extract (it has no RMS).
- **Cost.** 30 min.

### A2. What the sagittal row is made of (model statics and inertia)

- **Idea.** No mode moves `lsj_fe`: the trunk is carried at the standing pose on the dataset's pelvis pitch in all three. On `sim/models/freyja.xml`
  compute, for everything above the lumbosacral joint, the mass, the centre of mass and the inertia about the joint, the gravity torque as a
  function of absolute trunk pitch, and the torque per unit pelvis pitch acceleration and per unit fore-aft acceleration. That bounds how much of
  the 97 to 120 N m is posture, how much is the pelvis's own pitching, and what an upright-trunk sagittal mode (the sagittal twin of
  `counter_rotate`) could remove. The same numbers give the reaction the pelvis sees and the standing hold of the sculpt stance.
- **Expected scorer behaviour.** If the trunk's inertia times a plausible pelvis pitch acceleration is a large share of the row, an upright mode
  would cut the sagittal demand the way `counter_rotate` cuts the lateral (95 to 21 N m): a model result, labelled so.
- **Kill criterion.** The model's standing `lsj_fe` in the design stance must reproduce `stand_static`'s 16.15 N m within 2%; otherwise the
  decomposition is not trusted and is reported as failed.
- **Cost.** 45 min.

### A5. Literature placement of the modes

- **Idea.** Net lumbosacral (L5/S1) moments in level walking from the biomechanics literature, per kg, scaled to 65 kg, beside the three modes.
  A cross-check on which bracket end a human trunk sits near, independent of Camargo.
- **Kill criterion.** A number with no retrievable primary source is not used.
- **Cost.** 30 min.

### B1. Baseline audit on the ticket's vector

- **Idea.** Rebuild the package's own harness on the caches (the union skin field of pelvis, abdomen and thorax; an exact check through
  `oracle.clearance_union`) and score the two committed arrangements (`data/envelope/reserved/pelvis.yaml`, `thorax.yaml`) on s1 to s6 and on
  feasibility rule 3 (adr-0025 D8(a)).
- **Expected scorer behaviour.** Thorax baseline: margin 13.5 mm, but infeasible by rule 3 (adr-0025 D7(b)(ii) already measured 22.1 mm of the 60 mm
  channel before the rebuild), and its two lateral modules sit at oracle x = 12 and 24 mm, y = +-87 mm, z = -92 to -174 mm, where the breast is
  (front skin at y = -85 mm: x = 121 to 151 mm, against 109 to 115 mm on the midline). Pelvis baseline: margin 17.0 mm, rest-density 1.71 kg/l,
  above the ticket's 1.5.
- **Kill criterion.** The harness must reproduce the committed margins (17.0 and 13.5 mm, each within the search's 0.5 mm step plus the 6 mm
  lattice note of memo 39) and "abdomen: none", or it is wrong and nothing else runs on it.
- **Cost.** 45 min.

### B2. One body, free orientation and height

- **Idea.** Drop `reserve`'s two assumptions (vertical axes, one height). For 13 axis directions (3 axes, 6 face diagonals, 4 body diagonals)
  compute the margin field of one module by shifted minima of the skin field, then search three centres per body with pairwise clearance by exact
  cylinder-cylinder distance; verify finalists in the oracle at 1 mm sampling.
- **Expected scorer behaviour.** A single module fits almost anywhere on the midline (coarse run: margin 42 to 53 mm in every body, every axis);
  three in one body is a packing question. The lower thorax (z below about -100 mm) clears the shoulder channel. Lying modules (lateral axis)
  show the largest single-module margin (53 mm).
- **Kill criterion.** If no single-body arrangement passes rule 3 with a margin of at least 5 mm, the family is disproven and B3 carries the goal.
- **Cost.** 90 min.

### B3. Split across bodies, and the column

- **Idea.** Assign the modules to different bodies: 1 + 2 and 1 + 1 + 1, including the midline column (one module per level) and a lateral pair
  at one level. The abdomen takes at most two (see Pruned), so the splits are pelvis 2 + abdomen 1, pelvis 1 + abdomen 1 + thorax 1, abdomen 1 +
  thorax 2, pelvis 1 + thorax 2 and their mirrors in count.
- **Expected scorer behaviour.** Each body then carries 1.4 or 2.8 kg instead of 4.2 kg, so s2 improves most where it is worst (the pelvis:
  one module leaves about (9.49 - 1.4) / 4.4 l = 1.8 kg/l, no better than the pelvis without modules at 1.85; the abdomen with one module leaves about (2.665 - 1.4) / 3.3 l = 0.38 kg/l; both to be computed).
  A module that straddles a joint plane is flagged: it is legal only while that joint is rigid (the thoracolumbar in v1), never across the
  lumbosacral.
- **Kill criterion.** A split whose module would cross the lumbosacral plane is excluded.
- **Cost.** 90 min.

### B4. The shortlist under the keep-outs, and the CAD hand-over

- **Idea.** Run B2 and B3 again with the keep-outs on: rule 3 as a gate, the breast cap (below), and a spine tube along the sculpt-stance joint
  line (LJC to TJC to CJC of `data/envelope/trunk_joints.json`) whose largest clear radius is s4's second reading beside the vertical corridor.
  Keep the non-dominated candidates on (s1, s2, s3, s4), name at most six, and write for each: centres and axes in the oracle, workbench and raw
  mesh frames, as Fusion parameter rows (`name, unit, expression, comment`) whose x is an expression of `hjc_x`; the keep-outs as primitives; the
  sculpt-stance joint points; and the trunk's inner-shell section outlines at 20 mm stations.
- **The breast cap [design].** In the thorax band, no point of a module may lie further forward than the midline front skin at its height, less
  the shell: x <= x_front(y = 0, z) - 5 mm. Behind the breasts the midline (the sternum line) is the least-forward front skin, so the cap removes
  the bulge ahead of it and nothing else; a real rib cage lies behind it, so the cap is permissive. No rule exists in the repo; Joe's stated intent
  (planning chat, 2026-11-28) is that breast volume is not hardware room.
- **Kill criterion.** If nothing survives the keep-outs, the node's deferral trigger is reported as met.
- **Cost.** 120 min.

## Pruned in P1

- **A3. A synthetic-pelvis dynamic model for RMS and a compliant mode.** It cannot be validated in the cloud. With the pelvis roll taken as
  one harmonic of the extract's amplitude (7.8 deg p95 at 1.4 m/s, about 0.93 Hz stride frequency [unsourced: typical cadence]), the trunk's
  inertia about the joint (about 5.6 kg m2, order of magnitude) gives 5.6 x 0.136 x 5.84^2 = 26 N m; gravity at 7.8 deg adds about 17 N m and a
  1.5 m/s2 lateral sway about 19 N m: at most about 62 N m against the extract's 94.7 N m p95. The missing third is in harmonics the cloud does
  not hold. A model tuned until it matched would be circular.
- **A4. Recompute the strides with a sagittal mode and RMS.** The right experiment, but the Camargo strides are on Joe's PC, the dataset host
  (`data.mendeley.com`) is refused by this environment's network policy, and a new mode means a change under `sim/scripts/`, outside this goal's
  write scope. It is the first "next check" of the report.
- **Three modules in the abdomen, any orientation.** The waist (z = -330 to -370 mm) is 194 to 206 mm wide at the skin on the hip line and 164 mm
  deep on the midline. Three side by side need at least 3 x 81.5 + 2 x 5 + 2 x 5 = 264.5 mm; two in depth need 2 x 81.5 + 5 + 10 = 178 mm. The
  abdomen holds at most a lateral pair. `reservations_result.json` already has "none even at a margin of 0" for three vertical modules.
- **Any module across the lumbosacral plane.** The joint moves in v1 (3 DOF, actuated in gait).
- **Head, neck and limbs.** Not candidate bodies in `reservations.yaml`.

## Joe

Mark each approach `approve`, `prune` or `modify: <text>`, and set the order.

Answered by Daedalus, not by Joe, under Joe's standing rule of 2026-12-09 (project chat, message `cmsg_01F46txxdqpkcehZDq4dTNinLzTyLFexryRpjTAJQgAX6s`:
Daedalus and the coordinator decide in-run, no card mid-run, Joe reviews the final product). No card was posted. The reasoning:

- A1 `approve`. It is the decision's base and costs nothing.
- A2 `approve`. The sagittal row is the largest lumbosacral demand in every mode and no mode addresses it; the record cannot name a sizing mode
  without saying what that row is.
- A5 `approve`, bounded at 30 minutes.
- A3 `prune`, A4 `prune` (deferred to the report's next checks) for the reasons above.
- B1 `approve`, first: it is the harness's own test.
- B2 `approve`, B3 `approve`, B4 `approve`, in that order.
- `modify` (B, all): the breast cap is a gate for "promising" and for the shortlist. Candidates that cross it stay in the tables, marked. Joe's
  stated intent is the only source, and a candidate he would reject on sight is not a result. The crossing is costed in the report as the ticket
  requires.
- Order: B1, A1, B2, A2, B3, B4, A5. The spine placement goes first because Joe's CAD session waits on it.

## Amendment in P2 (2026-12-09, Daedalus, under the same standing rule)

A4 was pruned because no stride data existed in the cloud. At 01:52 UTC the coordinator reported that the hip goal had exported per-stride trials
on Joe's PC. A4 is revived in this form: `package/export_root.py` exports the pelvis motion of every stride (run on the PC by the hip thread,
read-only on the pipeline), and `package/modes.py` recomputes the lumbosacral rows of any trunk mode from it in the cloud. Its kill criterion,
written before the run: the rigid mode must reproduce the exported pipeline torques to 0.01 N m and the hip goal's counter_rotate torques to
0.1 N m, or nothing else is read from it. A3 stays pruned. Nothing else in the plan changed.

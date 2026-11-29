# Shoulder demand brief (for Claude Code): torque and speed per hardware axis of the shoulder gimbal, for adr-0025's actuator placement check

Read `CLAUDE.md`, `CONVENTIONS.md` and `docs/STATE.md` first, in the order `CLAUDE.md` gives. Then read:
- memo 66 (all of it), memo 67 and memo 71's decision summary;
- `docs/briefs/ariadne/shoulder-axis-search-brief.md` (the gimbal and the required set R);
- adr-0008 D2, D3, D7 and D8, and adr-0009 D1 to D4;
- `data/shoulder/inputs/axis_search.yaml`.

This brief belongs to the Ariadne track. It has one group and one checkpoint. Its output is the concept-level demand that `decisions/0025-shoulder-actuation-concept.md`, which Joe writes, uses to check that a small actuator fits each axis. It closes no roadmap leaf. It is not the adr-0009 map: `rm.v1-shoulder-actuator-map` does that later, against catalog entries.

Tag: Delegate. End the session with a few lines for Joe (the decision summary of `CLAUDE.md` rule 6, kept short).

`upper-arm-characterization-brief.md` stays paused (Group L waits on adr-0025).

## Purpose

The shoulder is a three-axis gimbal with intersecting axes at the SJC (memo 66):
- axis 1 (pitch) is fixed in the thorax along u1 and driven from the thorax through a hollow actuator;
- axis 2 (roll) is perpendicular to u1, driven from the thorax by a cable pair through the pitch bore;
- axis 3 (yaw) lies along the humerus, driven from the proximal upper arm.

Design intent (Joe, chat 2026-11-16 to 11-28): a 1 kg payload plus the arm's own mass. The arm favours speed and articulation over torque and must never look speed-limited.

Two things set the actuators, and this brief computes both per hardware axis:

1. **Speed.** Joint rates are q̇ = A⁻¹ ω, where A = [a1 a2 a3] holds the three axes at the pose and ω is the humerus's angular velocity. Near the singular line, axes 1 and 3 run faster than the arm by up to the rate gain: 3.15 at the worst point of R for basin 2, and about 4 near folded arms (a hand estimate).
2. **Torque.** With intersecting axes, joint j carries τ_j = a_j · M, where M is the moment at the SJC that holds and accelerates everything distal. So no joint torque exceeds |M|, and the gain does not amplify torque.

Claude's hand arithmetic, to be confirmed or refuted, not tuned toward:
- |M| static with the arm horizontal, elbow straight and 1 kg at the hand is about 12.1 N·m.
- With the upper arm horizontal and the forearm horizontal, axis 3 carries the elbow's own static case, 5.00 N·m at 1 kg (adr-0008 D2). So yaw is not a light axis.

Speed is reported first.

## What this brief does not do

- It selects no actuator and reads nothing under `catalog/`. It carries no factor, margin or allowance (adr-0009 D1). Where the memo prints 1.25 × demand for scale, it labels it memo arithmetic.
- It changes nothing in the model, the template, `pre_processor`, the sheet or `tools/envelope/`. It does not re-chain the simulation. Hardware-axis demand comes from a map between the anatomical description of a pose and the gimbal (Joe, chat 2026-11-28); the sim keeps its chain.
- It edits no decision record, roadmap node or thread record, and stamps nothing.
- It does not move the SJC. Every quantity here is relative to the SJC, so the model-versus-envelope offset (memo 68) does not enter.

## Conventions (Joe, chat 2026-11-28; this brief records them, and adr-0025 adopts them)

All conventions are for the right arm, in the thorax model frame (x anterior, y left, z up).

- **Axis 1.** a1 = u1 = `data/shoulder/axis_search.json#/basins/1/u1`, read by address, normalised, residual reported, oriented to its upper end (up, behind, lateral).
- **Neutral.** q = (0, 0, 0) is the neutral hanging arm:
  - humerus straight down, with the distal direction d0 = (0, 0, -1);
  - elbow at 90 degrees, with the forearm pointing anterior (ISB zero axial rotation).
  - Each zero is defined by a body-relative pose, not by world orientation, so it survives a later posture fix.
- **Axis 2 at neutral.** a2(0) = unit(u1 × d0). It rotates with q1: a2(q) = R(u1, q1) a2(0).
- **Axis 3.** Axis 3 lies along the humerus, pointing proximally (elbow to SJC): a3(0) = (0, 0, 1). It is carried by q1 and q2.
- **Orientation.** The humerus orientation is R(q) = R(u1, q1) R(a2(0), q2) R(a3(0), q3) applied to the neutral humerus frame. Rotations are right-handed about each axis as defined.
- **Signs.** Right-handed about the proximal-pointing a3, positive q3 is internal rotation for the right arm, which is the clinical sign of `checks/joint_polarity.yaml`. For q1 and q2, the memo reports which clinical motion a small positive step produces at neutral. That report is the record of their sense.
- **Left side.** The left side is the y-mirror, with clinical senses preserved. It is not computed here.
- **Note.** At neutral the humerus is 46 degrees from u1's lower end, not perpendicular to u1. That is memo 66's q2 ≈ 44 degree offset, now carried as a stop offset rather than as the zero.

## Inputs

`data/shoulder/inputs/demand.yaml`, authored. Each entry is `{value, unit, source}`; nothing an address already holds.

- **Segment properties, by address from `params/snapshot.csv`:** masses, centres of mass and inertias of the upper arm, forearm and hand, and the upper-arm and forearm lengths. Report the keys. adr-0008 D2's 1.43, 0.845 and 0.325 kg and its 255.2 and 259.4 mm are the check values.
- **Payloads:** 1.0 kg design and 0.5 kg nominal, at the hand's centre of mass (adr-0008 D2). Also no payload.
- **Required set:**
  - humerus directions: memo 66's R, that is A1 to A3 and B1, by address from `axis_search.yaml`;
  - humeral axial rotation: the sheet's shoulder internal and external rotation rows, by address (report the keys), taken as a box over R [design: overstated, like B1];
  - elbow: from adr-0008 D4's extension end to 157 degrees.
  - S1 to S4 are sensitivity entries, as in memo 66 and memo 67.
- **Payload over the whole range.** The payload is held over the whole range [design: conservative]. adr-0008 claims the elbow's payload only across Morrey's arc, which is unsourced; here no arc is applied, and the rows are labelled "payload held everywhere".
- **Speed family** [design, this brief, Joe's "never look speed-limited"]. Peak humerus angular speed ω_pk = 180, 360, 540 and 720 deg/s.
- **Swing strokes.** Minimum-jerk strokes of 90 degrees about each arc's own fixed axis: A1 flexion, A2 extension and A3 abduction, from memo 66's arc definitions. The durations are T = 1.875 A / ω_pk. Start angles are swept at 5 degree steps over every start that keeps the stroke inside the arc. Elbow at 0 and 90 degrees, each payload.
- **Sourced speed rows.** Look for a source giving peak humerothoracic angular velocity in activities of daily living or reaching, such as reach-to-grasp or hair combing. Report what you find as sensitivity rows with table and row citations. If nothing usable turns up, say so; the design family stands either way.
- **Grids.** Humerus directions on B1's 1 degree grid and the arcs' 0.5 degree steps (memo 66). Axial rotation at 5 degrees; elbow at 5 degrees plus both ends. A finer grid is a sensitivity row, not a tuning step.

## Measures

**D1. Speed gain map (first).** For every humerus direction in R, and every axial rotation in its box:
- A = [a1 a2 a3], σ_min(A), and the per-axis gain g_j = |row_j(A⁻¹)|: the largest |q̇_j| per unit |ω| over all ω directions.
- Report, per axis, the maximum of g_j over R and where it occurs, and the distribution as 50th, 95th and 100th percentiles over R's directions.
- Report the same at S1 to S4, not re-optimised.
- Then the joint-speed demand per axis for each ω_pk: g_j × ω_pk, in rad/s and in rpm at the joint output.

**D2. Static torque.** For each payload, over R × the axial box × elbow:
- M = Σ r_i × (m_i g) about the SJC, with g = -9.81 z;
- τ_j = a_j · M.
- Report per axis the maximum |τ_j| and its pose (plane, elevation, axial rotation, elbow), and max |M| with its pose.
- Also report the maximum over the whole sphere of humerus directions, as an upper bound labelled as such.

**D3. Swing.** For each stroke, ω_pk, elbow angle, payload and start angle:
- M(t) = I_SJC α + ω × (I_SJC ω) + M_gravity(t) for the rigid arm (elbow fixed, no pronation), with q(t) by inverse kinematics and q̇(t) = A⁻¹ ω;
- τ_j(t) = a_j · M(t).
- Report per axis the peak |q̇_j|, the peak |τ_j|, and the peak mechanical power |τ_j q̇_j| with its instant.
- Keep the (τ_j, q̇_j) samples of each trial in the output, so a candidate's torque-speed boundary can be checked later (adr-0009 D2(e)).

**D4. Governing summary.** One table per axis with these columns:
- peak speed per ω_pk;
- static torque per payload;
- swing peak torque at 360 and 720 deg/s with 1 kg;
- RMS torque over the swing trials (pooled, adr-0009 D3(c));
- the pose or trial that governs each column.

## Stop and ask before

- Adding a dependency.
- Any input not an address, an adr clause or an inputs-file entry with its source.
- Choosing a grid, step or tolerance by tuning toward a result, the hand arithmetic above included.
- Changing the conventions above. If they turn out ill-posed, for example if a3(0) is not perpendicular to a2(0), stop and report it.

## Report as a finding, and stop if it blocks a task

- σ_min(A) at some direction of R differs from memo 66's sqrt(1 - |u1 · d|) by more than 1e-9: the chain here is not memo 66's gimbal.
- The worst gain over R's directions is not memo 66's basin-2 value (floor 25.982 degrees, gain 3.15) to 1e-3, at zero axial-rotation sensitivity.
- Any pose in the axial box whose A is singular to 1e-6.
- Static |M| over R exceeds the whole-sphere bound. That would be a defect.

## Gates

Authored before the work. Each gate is reported pass or fail with its numbers, and Joe signs off the gate table.

- **G1. Mass reading.** With the snapshot values read here, the elbow static torque at forearm horizontal is 5.00, 3.45 and 1.89 N·m at the design payload, the nominal payload and none, to ±0.005 (adr-0008 D2, D7).
- **G2. Closed form.** With the arm horizontal, elbow straight and 1 kg, |M| equals Σ m_i g r_i, with r_i the centres' distances from the SJC along the arm, to 1e-9 N·m. Report the value; the hand estimate is about 12.1.
- **G3. Cross-check against the model.** For five random arm orientations at rest, with the elbow at 0 and at 90 degrees, the gravity moment at the shoulder computed here equals MuJoCo's inverse dynamics on `sim/models/freyja.xml` to 1e-6 N·m. Set the orientation through the model's own shoulder joints and read the humerus orientation back from the model; do not retype the chain. This pins the closed form and the mass properties to the sim's.
- **G4. Gimbal.**
  - IK followed by FK round-trips every orientation in the grid to 1e-12.
  - σ_min(A) equals memo 66's formula to 1e-9.
  - The worst gain over R reproduces memo 66's 3.15 to 1e-3.
  - q = 0 gives the neutral pose of the conventions to 1e-12.
- **G5. Minimum jerk.** The constants 1.875 and 5.7735 (peak velocity and acceleration factors) are computed from the polynomial, not typed. One stroke's numerical ω and α match them to 1e-9.
- **G6. Energy check.** For one no-payload swing trial, the integral of Σ_j τ_j q̇_j over the stroke equals the change in kinetic plus potential energy of the arm, to 1e-6 J.
- **G7.** Two builds of `data/shoulder/demand.json` are byte-identical, and the committed file equals a fresh build.

## Tasks

**T0. Baseline (no commit).** `fy thread build`, `fy test --quick`; record counts and timings. Confirm the addresses named above resolve, and report the snapshot and sheet keys used.

**T0a. Memo 71's G4 (one commit; tests first).** Joe's ruling on memo 71 Q1 is (a): the member capsule radius is the on-state radius in both reservation states. Apply it in `analysis/shoulder_fall_arc.py`, rebuild `data/shoulder/fall_arc.json`, and turn G4's strict xfail into a passing test. The memo reports G4's result and any row whose candidate cap changed. Nothing else in that script changes.

**T1. Inputs, script, gates (one commit; tests first).** Write the inputs file and `analysis/shoulder_demand.py`. The script takes no arguments and writes `data/shoulder/demand.json` (generated, tracked, banner keys, no timestamp). Tests for G1 to G7.

**T2. Measures (one or more commits).** D1 to D4, with the sourced speed rows if any are found. If matplotlib is pinned, write untracked plots:
- the gain map g_j over B1's (plane, elevation) grid, one panel per axis;
- the (τ, q̇) samples per axis at 360 and 720 deg/s with 1 kg.
Give their paths.

**Checkpoint.** Memo per `CLAUDE.md` rule 6. Lead with the decision summary, in plain language:
1. Per axis, the peak joint speed at 360 and 720 deg/s of arm speed, and where in R it occurs.
2. Per axis, the static torque at 1 kg and the swing peak at 720 deg/s.
3. Which axis is hardest, and why.
4. Whether the hand arithmetic held.
5. What any sourced arm speed implies.

Then the gate table, D1 to D4, the T0a result, findings and questions. `fy state`, stop.

## Decisions this brief makes (Joe approves them by committing it)

1. Demand is at the hardware axes, through a map from anatomical pose to gimbal angles. The sim is not re-chained.
2. The zero and sign conventions above.
3. The payload is held over the whole range, the axial-rotation range is a box over R, and the elbow is fixed during a swing. All three are conservative simplifications for a concept check.
4. The speed family 180 to 720 deg/s is [design]. It stands for "never looks speed-limited" until a sourced requirement replaces it.
5. Intermediate gimbal links are massless here. The yaw actuator's mass belongs to the upper arm's budget (adr-0008 D2), not added on top.

## Prerequisites for Joe

- Rule on memo 71 Q1 before committing. If your ruling is not (a), edit or delete T0a.
- `CLAUDE.md`'s Current Ariadne brief line already points here. Commit, then prompt Code with this path and its `sha256sum` prefix.

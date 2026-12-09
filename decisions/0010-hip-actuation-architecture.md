---
id: adr-0010
status: proposed
date: 2026-12-09
links: [adr-0004, adr-0007, adr-0009, adr-0035, adr-0039, adr-0046, adr-0047]
---
## Context

This record answers rm.v1-hip-architecture-adr: how many actuators the hip has, where each sits, and how each reaches the joint. Earlier hip-module work (AKH70-48 units on the axes, an AKH70-16 cable drive or a four-bar for the second axis) was an input and not a commitment.

It is the product of the research goal `dg-001-hip-arch`, written up in memo 101. The goal's ticket (`docs/briefs/daedalus/dg-001-hip-arch.md`), scripts, results and the referee's reviews (`experiments/dg-001-hip-arch/`) are on the branch `exp/daedalus-dg-001-hip-arch` and not on main; this record cites them as "claim Cn" (`package/claims.md` there).

What the numbers stand on.
- **Demand.** The treadmill walking trials at 1.4 and 1.6 m/s, every stride of 17 subjects, both legs (938 and 1038 leg-strides), the three hip hinges sampled together, plus the standing and range-of-motion static rows. No stairs, sit-to-stand, running or fall is in it: the repo has no reference motion for them.
- **Checks.** adr-0009 D4's rows with its factors: every sample times 1.5 inside the actuator's torque-speed boundary (the envelope row), the recurring peak, the tail and the thermal row. adr-0009 D6's default is frozen: a geared unit's repeatable torque `T_rep` is its continuous rating until a vendor statement or a bench test says otherwise.
- **Utilization `u`.** Demand over allowance on a row. A row closes at `u` at or below 1.
- **Two torque-speed boundaries.** The catalog entries cite two points (no-load and rated). The vendor's 48 V test charts are also in the repo (`catalog/actuators/actuator-torque-curves/`) and disagree with the line through those two points. The AKE90-8's chart reads 172 rpm at zero torque where the table says 210, and 132 rpm at 55 N m where the table says 120: slower below about 43 N m, faster above. The hip's fastest samples are at low torque, so the chart is the harder boundary for this hip. Numbers below are on the chart unless marked "table line".
- **Two flexion torques.** `sim/runs/ENVELOPE.md` says the dataset's own flexion moment is the sagittal sizing basis until the ankle gain of the model's inverse dynamics (A_filtered) is explained. The two differ most in the largest strides (A_filtered's largest flexion torque is 138.7 N m at 1.4 m/s; the dataset's own is about 80). Both are run. "Both bases" below means the worse of the two.
- **Speed margin** [design]. The ratio that minimises `u` puts the fastest sample exactly on the boundary. A second number, "with margin", holds the fastest sample at 0.90 of the unit's zero-torque speed. adr-0009 puts no factor on speed; the margin is this record's caution, not a rule.
- **Fit.** Actuator cans (catalog diameter and length) and a 45 mm keep-out sphere at the hip joint centre [design], inside the sculpted skin with 5 mm of margin (adr-0007), over 590 sampled hip poses. No structure, bearing, pulley, cable, ratio stage, driver or wiring is placed, so a fit here is a necessary condition and not a packaging result.
- **The research ticket's verdicts.** By the ticket as written no layout is promising: its fit gate asks the hip to clear the spine modules that main reserves in the pelvis, and one of them sits on the hip joint (D6). The fit numbers in D4 are with no spine module in the pelvis. On load the recommended layout is open, not passed (D5).
- **Review.** A referee (a separate model with no access to the researcher's notes) tried to break the 24 claims over four rounds. None was refuted. Her last table and her standing reservations are in memo 101.

Tags are as in adr-0009: [design], [derived], [source: ...], [source needed].

## Decision

**D1 Three axes through the hip joint centre, the two main axes turned about the vertical.**
- (a) Axis 1 is fixed in the pelvis. Axis 2 is carried by axis 1 and perpendicular to it. Axis 3 is the thigh's long axis, carried by axis 2. All three pass through the hip joint centre. This is the model's hinge order (flexion, adduction, rotation) with the first two axes turned.
- (b) At the zero pose axes 1 and 2 are horizontal, turned by an angle φ about the vertical from the model's flexion and adduction axes. A negative φ runs axis 1 of the right hip from the front-inside to the back-outside. In the right hip's frame (x forward, y left, z up) axis 1 is `cos φ · (0, −1, 0) + sin φ · (1, 0, 0)`; at −27° that is (−0.454, −0.891, 0). The left hip is the mirror image.
- (c) **φ = −25° to −27°, provisional** [derived]. Each axis then carries a mix of flexion and adduction, and two equal units share the load evenly. One AKE90-8 per axis (D2), chart:

  | Turn φ | A_filtered flexion | dataset's own flexion | worse of the two |
  |---|---|---|---|
  | 0° (the model's axes) | 1.43 (1.53 with margin) | 1.11 (1.11) | 1.43 (1.53) |
  | −10° | 1.34 (1.48) | 1.06 (1.09) | 1.34 (1.48) |
  | −25° | 1.15 (1.27) | 1.22 (1.27) | 1.22 (1.27) |
  | −27° | 1.12 (1.24) | 1.23 (1.29) | 1.23 (1.29) |

  The dataset's own flexion alone would pick −10°; A_filtered punishes that turn far more than the dataset's flexion punishes −27°, so the turn is set near −25°. It is fixed for good when the sagittal basis is settled (claims C8, C17).
- (d) **Conditioning** [derived]. At −27° the smallest singular value of the map between the model's hinge rates and the mechanism's axis rates is 0.633 over the hip's range (1 on the model's axes; the hip-packing brief's floor is 0.5). It is met, not generously: the ratio of the smallest to the largest singular value is 0.47. Turns beyond −33° fall under 0.5 and are excluded (claim C9).
- (e) **Travel** [derived]. Over the model's hip range the mechanism's axes travel −38° to 148° (axis 1), −49° to 53° (axis 2) and −97° to 54° (axis 3). The rotation axis travels 151° where the model's rotation hinge travels 89°: the turn is paid for in rotation travel.
- (f) The simulation model is not re-chained. The map between the model's hinges and the mechanism's axes is exact and pose-dependent (`hiparch/chain.py` on the experiment branch, tested against MuJoCo to 1e-9). It becomes an adr-0035 element type when the hip's drive file is written (Consequences).

**D2 One AKE90-8 on each main axis, each through its own cable stage. No coupling.**
- (a) The unit is the CubeMars AKE90-8 KV35: 55 N m continuous, 170 N m peak, Ø107.5 × 43.5 mm, 1.4 kg, 8:1 planetary, no driver and no encoder in the housing [source: `catalog/actuators/cubemars-ake90-8-kv35.md`].
- (b) Neither unit sits on its joint axis. Each drives its axis through one cable stage. Ratios, provisional: about 2.5 to 2.7 on axis 1 and 3.3 to 3.7 on axis 2 (chart; 3.0 to 3.2 and 4.1 to 4.4 on the table line). They are fixed with the boundary (D5).
- (c) Each unit drives one axis. A coupled pair (a differential, or any other 2 × 2 mix of the two units onto the two axes) gains nothing: the best coupling found is 1.124 against the uncoupled pair's 1.123 (claim C13).
- (d) **State of the sizing, frozen rule** [derived]. Only the envelope row is open; the pair's other rows close:

  | Row (chart, φ = −27°, A_filtered) | axis 1 | axis 2 |
  |---|---|---|
  | envelope (every sample × 1.5) | 1.12 | 1.12 |
  | recurring peak | 0.86 | 0.77 |
  | tail peak | 0.24 | 0.24 |
  | thermal | 0.23 | 0.23 |

  The envelope row is exceeded on 1.4 % of the leg-strides at 1.6 m/s and 0.3 % at 1.4 m/s (axis 1; with the margin 2.8 % and 1.5 %). On the table line the same pair is at 0.96 (1.03 with margin) on A_filtered and 1.08 (1.09) on the dataset's own flexion (claims C10 to C12, C17).
- (e) Largest torque about the mechanism's axes: 114 N m (axis 1) and 136 N m (axis 2), unfactored; 95th percentile of stride peaks 75 and 91 N m. On a 45 mm joint pulley that is 2.5 and 3.0 kN of cable tension [derived; the pulley radius is not decided here].

**D3 The rotation unit sits on the thigh's long axis, below the two main axes.**
- (a) Its body is in the thigh, 80 to 230 mm below the hip joint centre for a Ø98 × 62 mm can (the AK10-9 V3's and the AK80-64's size).
- (b) No housed unit in the catalog closes the rotation rows on the axis without a ratio (best 1.54). Through a ratio the lightest that closes is the AK10-9 V3 on the table line (0.94 kg, 0.91 at 6.7:1) and the AKE90-8 on the chart (0.53 at 3.5:1; the AK10-9 V2 is at 1.00 and the V3 at 1.07). With an AKE90-8 can as the rotation unit the layout of D4(b) still fits, by 3.1 mm. The rotation unit's ratio stage is not placed.
- (c) The unit, its ratio and its backlash spec are record 0013's. This record fixes only where the axis is.

**D4 Placement: unit 1 in the pelvis above the joint, unit 2 on the link below the joint.**
- (a) Unit 1 is fixed in the pelvis and drives axis 1. Unit 2 rides on the link between axis 2 and the rotation axis (inside the top of the thigh's skin) and drives axis 2. No cable crosses a joint axis it does not drive.
- (b) **It fits, by 4 mm, when no spine module is in the pelvis** [derived]. Best placement found (two seeded searches, 12 752 evaluations, verified at 3 mm sampling over 590 poses): 9.2 mm of skin margin at the neutral pose (5 required), 5.0 mm of skin margin over the hip's range, 4.1 mm between the pelvis can and the joint sphere. The pelvis can lies flat 46 to 90 mm above the hip joint centre; with its mirror image the two cans span the pelvis side to side, 5.2 mm apart at the midline (claim C20, figure in memo 101).
- (c) **Alternative: both main units on the link below the joint.** It fits by 2.4 mm (φ = −25°) and needs no pelvis volume. Unit 1's cable then passes axis 2, which couples the two; the best such routing is at 1.145 against 1.123 (claims C13, C20).
- (d) **Does not fit:** both main units in the pelvis (short by 7.7 mm over the range); one in the pelvis and one fixed in the thigh below the rotation axis (the two collide over the range, 9.4 mm).
- (e) These are existence proofs for motor cans and a joint sphere. No ratio stage, pulley, cable run, structure, bearing, driver or wiring is placed; a can's axis was left free, not held parallel to the axis it drives. Detail design starts from (b), not from a guarantee.
- (f) **The fit depends on the joint's size** [design]. With a 35 mm sphere (b) has 6.0 mm to spare, with 45 mm 4.1 mm, and with 55 mm it is 1.9 mm short (the two pelvis cans meet at the midline) (claim C22).

**D5 The record is conditional on the AKE90-8's repeatable torque.**
- (a) Under adr-0009's frozen default (`T_rep` = 55 N m) the pair does not close: 1.12 to 1.29 on the envelope row, depending on the flexion basis and the speed margin (D1c).
- (b) It closes at `T_rep` of **62 to 71 N m**, 1.13 to 1.29 times the continuous rating and 36 to 42 % of the 170 N m peak. Read at the peak rating the pair is at 0.40 to 0.45.
- (c) Two facts settle it, both from the vendor or a bench: the AKE90-8's torque-speed boundary at 48 V (the chart was read from an image), and a torque it can repeat every stride for hours at the gait's duty (the recurring-peak row is already closed at 0.86 with the continuous rating; the envelope row asks for the largest stride times 1.5).
- (d) **Fallback if `T_rep` stays at 55 N m: a third AKE90-8** on axis 1 (two units share it), at a turn near +15°: 0.92, or 1.00 with the margin (chart, A_filtered). It is not shown to fit: the best three-unit placements found are 4.4 and 4.6 mm short (claim C22).
- (e) **Second route if the vendor gives no number: a frameless motor with a gear stage of our own.** adr-0046 lets a frameless kit repeat its peak torque, with heat checked against its continuous rating. On that rule the motor's rows close with room on these axes: RI115-PH KV40 (1.1 kg) at 0.48 to 0.50, RO100 KV55 lite (0.5 kg) at 0.52 to 0.55, RI85-PH KV85 (0.4 kg) at 0.63 to 0.67 (table line, φ = −25°, with margin, both flexion bases; 8 of the catalog's 21 rated kits close). This is not a candidate yet. Each kit needs 23:1 to 87:1, so a gear stage ahead of the cable stage, and the gear stage is its own element with its own repeated-torque row; the catalog's three reducers are rated 2.4 to 15 N m against 111 to 203 N m at the axis. Nothing of it has a mass or a size, so fit is unknown, and rotor inertia at the axes would be 0.2 to 1.2 kg m² against the AKE90-8 pair's 0.16 and 0.29 (claim C24). What it shows: the motor is not the limit on either route. The open number is a gear stage's repeated torque, which CubeMars does not print for the AKE90-8's own stage and some reducer vendors print for theirs.
- (f) Nothing is ordered on this record. The bench question of (c) comes first.

**D6 The pelvis above the hip joints is the hip's volume.**
- (a) The spine modules as reserved on main (`data/envelope/reserved/pelvis.yaml`) sit on the hip joint: module 2's bottom face is 0.31 mm above the hip joint centre and the centre lies under its footprint, so any joint hardware there is inside the module's 5 mm clearance whatever its size. A 45 mm joint sphere overlaps the module by 44 mm. With the modules in place not even one AKE90-8 fits in the pelvis (short by 9.9 mm), and the layout of D4(b) is 10.0 mm short (10.4 mm with the hip joint centre at adr-0047's position). This is why the research ticket's fit gate, which keeps today's reservation, is failed by every layout (claims C19, C21, C23).
- (b) Proposed record 0041 (the trunk goal) moves all three spine modules into the thorax. That is what this record needs.
- (c) Its alternative `tp` keeps one module on the pelvis midline. Unit 1 of D4(b) is then short by 5.3 mm, and D4(c) collides with the module when the thigh is raised (short by 15.8 mm). No two-unit layout was found to fit beside a module in the pelvis. These two numbers are best-found values of first-stage searches, good to a few millimetres, not bounds (claim C21).

## Consequences

- **rm.v1-hip-architecture-adr** closes when Joe accepts this record. It stays conditional (D5) until the bench question is answered; a reversal there reopens D2 and D4, not D1.
- **rm.v1-hip-b2-transmission and its two studies.** The "B2" candidates as titled are overtaken. The AKH70-16 cable drive (rm.v1-b2-cable-drive-study) does not carry the hip on any axis pair (Rejected options). The four-bar (rm.v1-b2-parallelogram-study) was not assessed; any transmission for axis 2 now has to carry 136 N m at up to 4.9 rad/s from a unit on the link below the joint. Both main axes now need a transmission, not one.
- **Record 0011 (hip cable concept).** Its input is D2(e): 2.5 to 3.0 kN at the largest unfactored torque on a 45 mm pulley, two cable stages a hip plus the rotation stage, ratios of 2.5 to 4.4. Cable type, size, preload and the pulley radii stay 0011's.
- **Record 0013 (rotation actuator).** Its input is D3 and the menu of claim C15. The rotation axis needs 151° of travel (D1e).
- **rm.v1-hip-actuator-map.** The hip's drive file needs an element type for the turned chain (pose-dependent, two inputs and two outputs) under adr-0035 D2 and D8. The code exists on the experiment branch (`hiparch/chain.py`, with its tests); bringing it into `tools/drives/` is a builder's brief.
- **Catalog.** The AKE90-8 and AK10-9 V3 entries cite the two table points and not the charts beside them. The chart's boundary should be cited in the entries (adr-0009 D6), from the vendor's data and not from an image, before a unit is ordered. D5(e)'s route needs a reducer of the hip's torque class in `catalog/reducers`, with its published repeated-peak torque, before it can be scored.
- **Drivers and encoders.** The AKE90-8 has neither. Two drivers and at least two joint encoders a hip are new parts with their own volume; none is placed in D4.
- **The trunk.** D6 is an input to record 0041. Its `tp` alternative leaves this record without a layout that fits.
- **adr-0047** (hip joint centre 13.5 mm back) changes no hip torque (claim C2) and moves the reserved spine modules relative to the hip by the same 13.5 mm; D6 was checked on both.
- **Not covered.** Stairs, sit-to-stand, running and falls have no demand here. Slow, high-torque tasks are the cable stage's good side: at the margin ratios the pair holds 128 N m (axis 1) and 174 N m (axis 2) continuously at the joint. A fast task is the risk: the hip's zero-torque speed is 6.7 rad/s (axis 1) and 4.9 rad/s (axis 2) against a largest walking speed of 6.2 rad/s.

## Rejected options, and why each one died

All numbers are the largest utilization of the two main axes under the frozen rule, chart unless marked.

- **A unit on each axis with no ratio (direct).** No housed unit in the catalog that is fast enough carries the recurring peak: the best is 2.15 on flexion and 2.38 on adduction (AKE90-8), against a kill line of 1.5 (claim C3).
- **AKH70-48 on the axes (the earlier concept).** Too slow at any ratio: its no-load speed is 3.67 rad/s against a hip that reaches 5.3 to 6.2 rad/s. Direct, its speed row is at 1.69; through its best ratio it is at 5.13 (table line; claims C3, C6).
- **AKH70-16 through a cable stage (the earlier B2 candidate).** 4.80 with one unit a hinge and 3.89 on the turned axes; four units a hip are at 2.0 to 2.4, and close only if the unit may run at its peak rating every stride (0.68 to 0.92) (table line; claims C6, C12).
- **AK10-9 V3.** 2.39 with one unit an axis; four units 1.23; five (three and two) 1.04 (claims C6, C12).
- **One AKE90-8 per axis on the model's own axes (no turn).** 1.43: flexion carries the load and adduction idles at 0.95. It would need `T_rep` at 1.52 times the continuous rating where the turned pair needs 1.13 (claims C6, C12). On the dataset's own flexion it is at 1.11 and the turn gains little; see D1(c) for why the turn is kept.
- **A cable differential, or any coupled pair.** With two AKE90-8 a constant-ratio differential on the model's axes is at 1.47; the best of all 2 × 2 couplings at any turn is 1.124, no better than the uncoupled turned pair, with more cable (claims C6, C13). One coupled form is kept in view: both units in the pelvis on the model's own axes with unit 2's cable passing axis 1 reaches 1.131, but two AKE90-8 do not fit in the pelvis (D4d).
- **Four AKE90-8 (two an axis).** 0.59. Not needed if D5 resolves, and three AKE90-8 cans do not fit in the pelvis half (short by 20.5 mm).
- **Three AKE90-8.** Not rejected: D5(d)'s fallback.
- **Any 3 × 3 coupling of three units (a bound, not a mechanism).** An unconverged search reached 0.79 on one seed and 1.08 on the other (table line, constant map). Not pursued: no mechanism was attached to it.
- **A frameless motor with a purpose-built gearbox.** Not rejected and not a candidate: D5(e). Its motor rows pass; its gear stage has no catalog entry.
- **Linear struts.** Not scored: the catalog has no entry.
- **The rotation axis above the joint, in the pelvis.** Not scored: it changes the model's hinge order, and that volume is unit 1's.

## Amendments

# Freyja spine column: design spec for the 3D model (round 2)

Status: research product of Daedalus run dg-006-spine-column-r2, for Joe's review. It supersedes round 1's spec
(`experiments/dg-005-spine-column/package/spine-design-spec.md`) and is written to be the only source a Hephaestus brief needs for
the 3D spine model. Nothing here is accepted until Joe says so. Every choice below is a recommendation.

**Where things stand, in plain words.** No candidate column passes every hard gate as the ticket wrote them.

- Round 1's crown column (K) is disproven under preload. Its contacts roll, so no pulley keeps the two tendon pairs in step. A rigid
  loop then swings the tension by about 14 kN, and a sprung take-up leaves 2.05 deg of lost motion (C11).
- The disc column fails either its nod bars or its strain limits. Sized for a small walking load it nods 8.41 deg; sized for the
  ticket's walking bound its discs strain 1.84 times their limit (C7, C8, C15).
- The pivot column ("L2") fails four gates as the ticket wrote them: G2 (a bend tendon goes slack at 57 to 71 N m forward-back and
  23 to 24 N m sideways, inside the 85.8 and 30.6 N m bounds; it has zero dead band), G4 (pivot fit), the 3 mm end plates, and the
  print's bearing loads at the tube mouths and stop pads (C14, C10, C16, C17). Its pivot is a custom part nobody has tested.
- Two holes in L2 are now measured and open (C39). No listed urethane ring gives the ring stiffness the solve assumes, at any level:
  at the junction the ring has -0.2 to 0.1 mm of radial room beside the pivot's rim. And the 27 mm pivot seat, centred on the disc
  centre where the solve puts the bend axis, breaks the real bone outline at 7 of 9 levels.

So no column passes the ticket's hard gates as written. L2 remains only the **least-bad route**. It is **not ready to be modelled as
the spec'd design**: its per-level stiffness element (the ring) has no design that fits (C39), and its pivot does not fit the real
outline at 7 of 9 levels (C39). The first rig tests the pivot alone (`rig-plan.md`). This spec keeps the keyed-disc column ("L1") on file
as the runner-up (section 4.5).

What would rescue L2. Each is a lever that is Joe's to pull; this run pulls none. None is in `docs/levers.md` yet.

- **(a) G2's wording.** "No tendon slack inside the reversal bound" to "no lost motion at reversal". This rescues G2 for a fixed pivot:
  the dead band is 0.000 deg at the carried preload (C6, C14). The signed gait rerun on Joe's PC (`pc-prompt-signed-gait.md`) would also
  shrink the 85.8 N m bound, which is the widest reading (plus and minus the unsigned p95 peak, C5).
- **(b) The humanlike per-level share target at the junction** (the ticket's plus or minus 25 %). It sets the ring stiffness nobody can
  fit. Relaxed, the junction can be softer (`ringfit.json` `alternatives.d_lower_junction_stiffness`): at half the junction stiffness
  the unloaded share error rises from 0.06 to 0.90 deg and the walking p95 nod to 1.22 deg (bar 1.0, fails); at zero, 2.16 deg error,
  a 4.04 deg jump and a 2.74 deg walking nod; with every level at its best fitting ring (0.02 to 0.48 of target) the loaded error is
  9.38 deg, the jump 13.92 deg and the walking nod 2.50 deg. So relaxing the share target alone also needs the walking nod bar moved.
- **(c) Where the per-level stiffness lives.** Outside the body outline: springs or elastic links between the posterior elements (not
  computed this round; flagged as the next check). Or springs or ties at the outline's extreme (`ringfit.json`
  `alternatives.c_springs_ties`): r 13.3 to 15.7 mm at the junction, 2878 to 5723 N/mm, 1.6 to 3.1 kN and 0.31 to 0.65 mm of travel per
  spring, and a tie pair adds 1.6 to 3.1 kN of squeeze at its level (round 1's 16 mm disc spring row: 3846 N/mm, 1000 N).
- **(d) The frozen "printed vertebrae in V1"** for the end-plate region, or a local metal rim, **and the 1:1 vertebra outline and wall
  rule** for the pivot fit. On the real outline, centred on the disc centre, the 27 mm seat (r_p 12 plus a 1.5 mm rim) fits only L3/4
  (+1.75 mm) and L4/5 (+4.00 mm) and fails T9/10 -1.25, T10/11 -0.25, T11/12 -1.25, T12/L1 -1.50, L1/2 -2.00, L2/3 -1.25 and L5/S1
  -13.5 mm; at its best point, 0.8 to 2.5 mm ahead of the disc centre, it fits 8 of 9 with 0.00 to 4.75 mm (L5/S1 -0.92), at the cost of
  a lever-layout rerun (C39). The margins at T10/11 and T11/12 sit inside the 0.25 mm raster.

How to read it. Section 1 says what changed from round 1 and why. Sections 2 to 15 are the spec. Section 16 lists what the 3D model must
check, section 17 what is still open. The rig plan is a separate file, `package/rig-plan.md` (C36). Every number comes from the package's
scripts (`package/scripts/`, outputs in `package/data/`) or its source files (`package/sources/*.md`), and is backed by a numbered claim in
`package/claims.md`, cited as (C14). A value marked `[design]` is a first cut chosen here, with its reason. A value marked `unsourced`
could not be traced to a source. A value marked "(arithmetic)" is simple arithmetic done in this file on numbers the data hold; the
inputs are named beside it.

**Every sourced number in this round was read through a summarising fetch tool.** The container's proxy refused direct downloads of the
papers and catalogues, so no number was read from an original PDF page (C33). Each such number carries the tag `fetch-summary` in
`sources/*.md`. Treat all of them as one step weaker than a direct read. Section 17, item 12, lists what must be checked against an
original data sheet before money or metal is committed.

All mechanics are first-order statics, one bend axis at a time, small angles, rigid parts except where stiffness is the subject. The
combined-axis case is covered only by a x1.12 factor on cable loads (C19). The values are good enough to build the 3D model and the first
rig. They are not good enough to cut metal without the checks in section 16 and the rig.

Words used.

| Word | Meaning here |
|---|---|
| Level | The joint between two neighbouring vertebrae. T9/10 is the joint between T9 and T10 |
| Block | T1 to T9, one rigid printed piece. Its bottom face is the top of the moving column |
| Junction | The levels T9/10 to T12/L1 |
| Forward bend, back bend | Flexion and extension |
| Tendon | A steel cable a drive pulls. Six of them bend the column |
| Preload | The tension each tendon group carries when the robot stands still. The groups pull against each other |
| Standing squeeze | The sum of all tendon tensions standing upright. It presses the column together |
| Nod | How far the block rotates when the drive shafts are held and a load is applied. It is motion the drives did not command |
| Dead band | Rotation at a load reversal with nothing resisting it: both tendons of a pair slack, or a spring take-up moving |
| Hysteresis | Rotation lost to friction when the load reverses. The column is held, but not at quite the same angle |
| Reversal bound | The walking moment, in each direction, through which no bend tendon may go slack (the ticket's gate G2) |
| Pivot | At each level, an aluminium dome sitting in a plastic (POM) cup, both bored through. The upper vertebra rocks on it |
| Ring | A cast urethane ring around the pivot. It sets how much of each bend this level takes. It carries 0.1 to 1.2 % of the squeeze (C39). No listed urethane ring meets its stiffness in the room: open (C39) |
| Centre path | An aluminium tube through each printed vertebra, with an aluminium end plate at each end. It carries the squeeze so the print does not, and its bore is the wiring passage |
| Sealed | A level fixed for walking by clip-in gap blocks |
| Gates G1 to G5 | The ticket's pass or fail tests: G1 every custom part made in house; G2 no bend tendon slack inside the reversal bound; G3 no glued or sealed assembly at a level; G4 the column fits the fitted bone outlines; G5 strength (cables at least 4 on breaking load, print within its long-term and short-term limits, every contact and bearing within its rating) |

## 1. What changed from round 1, and why

| Round 1 said | This spec says | Why (claims) |
|---|---|---|
| A hardened steel crown rolling on a flat plate at each level (K) | A **bored spherical pivot made in house** at each level: an aluminium dome in a POM cup, sphere radius 12 mm, 14 mm bore, seated in aluminium end plates, plus a **cast urethane ring** around it. The crown is disproven; the keyed urethane disc is the runner-up on file | The crown's contact rolls, so its front and back tendon lengths drift apart by 4.0 mm (stepped pulley) or 0.74 mm (best profile). Locked against each other that swings the tension by 14 kN; a take-up is 2.05 deg of lost motion (C11). No bought spherical bearing fits the bodies or is rated for a pure squeeze (C9). The custom pivot fits every level only with a 1.5 mm metal rim, and that on diameters alone; on the real outline it fits 2 of 9 levels centred on the disc centre (C10, C39) |
| Preload of 1200 N from one looped spring cable; the drive tendons idle at zero | **No spring loop.** The six tendons are **preloaded against each other**: back 882, front 1300, each side 300 N | Joe's ruling 2: no idle tendons. The spring loop is removed (C19, C20 of round 1 overturned; C2). This is the smallest preload with zero dead band that meets both nod bars and keeps every group at 300 N or more (C14) |
| Back tendons 32 to 43 mm behind, tapered; front tendons in bosses 6 mm ahead of the rim | **Ratio-matched levers**: at every level the front lever is 0.57 times the back lever. Back 32.3 to 48.8 mm, front 18.4 to 27.8 mm, front bosses 3.2 to 10.0 mm | With a fixed pivot and a fixed ratio, one stepped pulley keeps each pair in step: the lever part of the mismatch is 0.000 mm (C12). The regenerated lumbar geometry also raises the lower bound of the back-lever window to 42 to 46 mm at L1/2 to L3/4 (C1) |
| The squeeze passes through the printed vertebra under a steel insert's flange | A **metal centre path**: a 16 x 13 mm aluminium tube through each vertebra's centre, an aluminium end plate at each end. The print carries no squeeze | With the correct property, every preloaded column's print fails its long-term limit if it carries the squeeze: 8.8 to 15.5 MPa standing against 2.56 MPa (C17). The tube runs at 46 MPa with an Euler margin of 725 (C16) |
| Print rule: PETG at 13.4 MPa across layers, 25 % sustained | PETG's **compressive** yield across layers is 22.5 MPa; short-term gate 13.3 MPa; long-term **2.56 MPa** (1 % creep in 10^4 h) `[design criterion]`. With the centre path PETG is limited only by the tube mouths and stop pads, which get **metal bushes and metal-backed pads** | Round 1 used a tensile layer strength for a compressive load and an unsourced 25 % rule (C17, C24 of round 1 overturned). Without bushes the mouths run at 3.32 MPa standing and the pads at 26.9 MPa transient (C17) |
| Strap flexion stops, spinous extension stops, side straps | **Kept**, with loads rechecked: strap 1346 N, spinous 1031 N, side strap 915 N | Joe leaned to the straps. The higher preload raises the stop loads (C20) |
| Twist from a two-joint Cardan shaft in the canal, block to T12 | **Recommended for V1 (decision for Joe): a single twist joint at T9/10**, driven at the level; on the pivot column it needs no added bearing. Base yaw (a yaw bearing under the sacral plate) is the fallback. The junction Cardan with T12/L1 is kept on file as the most humanlike option not buildable today. Of the options buildable from sourced parts, T9/10 is the most humanlike (RMS 2.11 deg); base yaw is the worst of all ten on RMS and max error (4.97 / 14.80 deg with its base joint counted) (section 10; C22, C25, C27) | The shaft's joints work at 6.1 to 7.6 deg, not 3.2. Two sourced joints and a slider need 67.2 mm and the space is 56.6 mm. The smallest joint's estimated rating at angle is 0.63 times the drive torque. Backlash is 14 to 23 % of the range (C23). No full-length torque member fits (C24). Nothing distributed is buildable (C22) |
| Canal free for wiring below T12, shared with the twist shaft above | The **wiring sheaf runs through the 13 mm tube bores on the bend axis**. Its length does not change over the full range | 13.0 mm passage, 0.5 mm radial clearance for a 12 mm sheaf; 0.000 mm length change against 22.5 mm in the canal (C28) |
| (not scored) | **Damping finding**: no joint family gives the column useful passive damping. Shock passes through; the drives must damp the trunk's wobble | With the tendons taut, the cables hold 0.988 of the strain energy; shock transmission is 1.01 to 1.04 for every family; damping ratio 0.005 to 0.007 (C29, C30) |
| Walking: bottom three levels free, the rest sealed by gap blocks; drives powered | **Unchanged**. The blocks now hold without a pull from the tendons | Margins 1.61 to 1.98 on the push blocks (C20, C32) |
| Three shaft encoders, an IMU on the block, a second IMU on L1 recommended | **Unchanged** | Round 1's C8 holds (C2) |
| 4 mm 7x19 breaking load 8.34 kN "scaled from a 3 mm row" | 8.34 kN is a **real 4 mm stainless row** (S3i, `fetch-summary`). Factors on the lead at the x1.12 corner: 8.2 back, 6.2 front, 6.0 side | C15 of round 1 overturned (C2, C19) |
| Level geometry from mesh copies that were stale below L1 | **Geometry regenerated** from the committed skeleton fit. Lumbar spinous tips moved 2.6 to 7.9 mm; the L1/2 spinous gap is +3.4 mm, not an overlap | The committed fit reproduces with zero differences; round 1's copies were 3.2 to 19.1 mm off at L2 to L5 (C1) |

What did not change (frozen): the four zones; the rigid T1 to T9 block as one piece; the first moving level as a parameter (T7/8, T8/9 or
T9/10; T9/10 throughout here); full spine motion in V1 with the walking seal applied by hand and no lock mechanism; one actuator per axis
with hard stops on the vertebrae; spinous processes as extension stops and visible anatomy; printed vertebrae in V1; no choice or
placement of actuators; the fitted skeleton as committed.

## 2. The column at a glance

The moving column runs from T9/10 to L5/S1.

| | Value | Source |
|---|---|---|
| Levels | 9: T9/10, T10/11, T11/12, T12/L1, L1/2, L2/3, L3/4, L4/5, L5/S1 | |
| Separate vertebrae | 8: T10 to L5 (T9 is the block's bottom; S1 is the pelvis end) | |
| Length through the disc centres, T9/10 to L5/S1 | 263.4 mm | C1 (`levels_note.md` section 4) |
| Length of the sheaf's centre route, block to sacrum | 295.4 mm | C28 |
| Forward bend | 57.1 deg | C28 of round 1, holds (C2) |
| Back bend | 20.4 deg | same |
| Side bend, each way | 31.4 deg | same |
| Twist, each way | 7.1 deg driven at T9/10 (recommended, decision for Joe); 14.8 deg with the base yaw fallback. The levels' in-vivo sum is 14.8 deg | C22, C25, C27 |

Per-level motion (deg, each way where it says so). Bend ranges come from round 1's table, which came from the design doc (Morita 2013,
Fujimori 2014, Widmer 2019); the forward and back split is a `[design]` 60/40 at the junction and Pearcy's lumbar split, which is still
`unsourced` (C3). Twist is in vivo: Fujimori 2012 for T9/10 to T12/L1, Fujii 2007 for L1/2 to L5/S1 (`fetch-summary`, C22).

| Level | Forward | Back | Side, each way | Twist in vivo, each way | Twist as built here |
|---|---|---|---|---|---|
| T9/10 | 1.98 | 1.32 | 1.6 | 2.7 | facet gap 1.36 mm (passive, section 10) |
| T10/11 | 2.16 | 1.44 | 1.8 | 2.6 | facet gap 1.26 mm |
| T11/12 | 2.28 | 1.52 | 2.3 | 1.3 | facet gap 0.65 mm |
| T12/L1 | 2.52 | 1.68 | 2.2 | 0.5 | facet gap 0.26 mm |
| L1/2 | 6.09 | 3.81 | 5.2 | 1.3 | running fit, 0.1 mm |
| L2/3 | 8.84 | 2.66 | 5.7 | 1.4 | running fit, 0.1 mm |
| L3/4 | 11.26 | 0.94 | 5.7 | 1.7 | running fit, 0.1 mm |
| L4/5 | 12.75 | 1.96 | 4.3 | 1.7 | running fit, 0.1 mm |
| L5/S1 | 9.20 | 5.11 | 2.6 | 1.6 | running fit, 0.1 mm |

Note on range. Record 0049's governing pose bends the model's spine 90 deg forward. The column gives 57.1 deg; the rest has to come from
the hips (round 1 C28, holds). The loads are used as written.

The lead column's headline numbers (all from `leadcheck.json` key `carried.B_custom_core` unless stated).

| Quantity | L2, the lead | Reference | Source |
|---|---|---|---|
| Preload per group: back / front / each side | 881.9 / 1300 / 300 N | floor 300 N per group `[design]`, Joe's ruling 2 | C14 |
| Standing / peak / lowest squeeze | 2782 / 3110 / 1274 N | round 1: 1200 standing, 4600 peak | C14 |
| What G2 as written would need (85.8 N m bound) | 4167 N standing (4481 N sealed, B design point) | | C5, C14 |
| Nod at the governing load, upright / mid-range | -0.53 / -0.39 deg | bar 3.0 deg `[design]` | C14 |
| Nod at the walking p95 load, unsealed / sealed | 0.85 / 0.97 deg | bar 1.0 deg `[design]` | C14 |
| Dead band at load reversal | 0.000 deg | round 1: 5.2 deg | C6 |
| Hysteresis at load reversal, friction 0.1 / 0.2 | 0.94 / 0.72 deg | | C6 |
| Held stiffness, forward-back / side, unsealed | 40.5 / 20.5 N m/deg | | C14 |
| Held stiffness, sealed for walking | 170.2 / 46.9 N m/deg | | C14 |
| Held axial stiffness | 24870 N/mm | | C14 |
| Worst level error against its share, loaded / unloaded | 3.06 deg (hang lean 60, L5/S1) / 0.06 deg (rings assumed at target; none fits, C39) | round 1: 4.7 deg loaded | C13 |
| Largest jump between neighbouring levels | 2.37 deg (reach lean 45) | | C13 |
| Cable factor on breaking load at the x1.12 corner: back / front / side | 8.2 / 6.2 / 6.0 | gate 4 `[design]` | C19 |
| Stop loads: flexion strap / spinous / side strap | 1346 / 1031 / 915 N; largest stop moment 61.7 N m | round 1 design load 1.5 kN | C20 |
| Pivot pressure, standing / peak | 9.6 MPa at 2782 N / 14.0 MPa at the full solve's 3110 N peak, r_p 12 | POM 10 / 66.7 MPa, both `unsourced` | C10 |
| Largest drive shaft torque, forward-back axis | 113.4 N m | round 1: 349 N m | C21 |
| Mass, parts, kinds | 0.858 kg, 208 parts, 54 kinds (no twist mechanism, 3 mm plates, no bushes) | round 1: 0.85 kg, 175, 29 | C31 |

The gates, for the lead.

| Gate | Result | The number | Source |
|---|---|---|---|
| G1 in house | assessed, not demonstrated (a note written by hand in `leadcheck.json`, not a check): every custom part has a named process on Joe's equipment, none has a demonstrated route; the ticket's D6 tolerance-against-process table was not done | dome and cup milled on the DMC2 (not yet qualified, adr-0022); ring cast (no ring section meets its stiffness, C39); tube bought | C34 |
| G2 no slack inside the reversal bound | **fail as written**. A bend tendon goes slack at 57.1 to 71.4 N m (forward-back) and 22.9 to 24.4 N m (side), inside the 85.8 and 30.6 N m bounds. It passes only the zero-dead-band reading (0.000 deg) and the hold_pitch p95 bound (about 41 N m) | C6, C14 (`gates.G2`) |
| G3 no glued or sealed level | pass, assessed, not demonstrated (a note written by hand in `leadcheck.json`, not a check) | no bonded joint anywhere in the column as drawn; restring time not done | C14, C35 |
| G4 fit | **fail as the gate is written** (a 4 mm printed wall round the pivot fits only L3/4 and L4/5). With the 1.5 mm metal rim it fits all 9 levels on diameters alone (0.0 mm to spare at L1/2, 0.2 mm at L5/S1), but on the real outline, centred on the disc centre, it fits only L3/4 and L4/5 (T9/10..L2/3 -0.25 to -2.00 mm, L5/S1 -13.5 mm). The gate was not rewritten for the rim | C10, C39 |
| G5 cables | pass | least 6.0 at x1.12 | C19 |
| G5 centre tube | pass | 46 MPa peak; Euler margin 725 | C16 |
| G5 end plates | **fail at 3 mm** | 584 MPa (plate formula) against 276 MPa yield (`recalled, unsourced`); 4.36 mm needed to reach yield. This spec specifies 6 mm (section 4.3) | C16 |
| G5 print remaining loads | **fail without bushes and metal pads** | mouths 3.32 MPa standing against 2.56; pads 26.9 MPa transient against 13.3 | C17 |
| G5 pivot pressure | pass on `unsourced` limits | 9.6 / 14.0 MPa against 10 / 66.7 MPa | C10 |
| Nod bars | pass with the ring stiffness the solve assumes, which no listed urethane gives in the room (open) | -0.53 deg against 3.0 (signed: shape redistribution cancels stretch and squash; the nearest frozen-share figure, 0.785 deg, also passes); 0.97 deg against 1.0 (sealed walking, 0.03 deg to spare). With the junction ring at half its stiffness the walking nod is 1.22 deg (fails) | C14, C39 |

## 3. Geometry

Level shapes were measured on meshes regenerated from the committed fit (`levels.py`, `data/levels.json`, figure `figures/levels.png`).
The fit reproduces `data/skeleton/torso_fit.json` with zero numeric differences. On the 2 mm decimated meshes the body centres sit 0.16
to 1.05 mm from `spine_column.json` (T9 to L5 pass the 1 mm test, worst 0.90 mm at T9; T7 misses by 0.05 mm); at full resolution they
agree within 0.01 mm (C1). The meshes are not committed; `levels_note.md` gives the exact commands to regenerate them.

Frame at each level: origin at the disc centre, forward positive, right positive. Sizes in mm. "Behind" values are distances behind the
disc centre. Canal and lamina columns are the lower vertebra's.

| Level | Height above the floor | Disc depth | Disc width | Disc space | Pitch to the next level | Front rim, ahead | Canal centre, behind | Canal, largest circle (upper / lower) | Lamina back face, behind | Spinous tip, behind | Facets, behind | Facets, from the mid-line |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 1236.1 | 29.5 | 30.7 | 5.9 | 27.5 | 15.2 | 19.8 | 13.6 / 13.8 | 34.3 | 51.3 | 25.7 | 13.3 |
| T10/11 | 1209.5 | 29.4 | 31.3 | 6.5 | 29.1 | 14.7 | 20.4 | 13.8 / 13.6 | 34.4 | 49.9 | 25.9 | 10.4 |
| T11/12 | 1181.5 | 30.9 | 31.9 | 6.9 | 30.8 | 15.2 | 19.1 | 13.6 / 14.2 | 33.8 | 49.5 | 26.4 | 11.1 |
| T12/L1 | 1150.0 | 30.4 | 33.4 | 7.5 | 34.6 | 15.3 | 18.2 | 14.2 / 12.7 | 29.8 | 51.7 | 28.4 | 9.1 |
| L1/2 | 1116.9 | 29.5 | 31.4 | 6.7 | 33.6 | 15.1 | 20.4 | 12.7 / 14.0 | 35.5 | 67.1 | 25.7 | 8.1 |
| L2/3 | 1084.1 | 31.9 | 36.1 | 6.3 | 35.7 | 16.5 | 20.7 | 14.0 / 14.8 | 33.5 | 68.6 | 33.2 | 11.8 |
| L3/4 | 1049.2 | 34.1 | 41.1 | 6.5 | 35.0 | 16.7 | 23.2 | 14.8 / 17.0 | 39.3 | 65.5 | 34.2 | 16.6 |
| L4/5 | 1013.5 | 37.9 | 50.6 | 8.5 | 37.1 | 18.6 | 25.5 | 17.0 / 17.2 | 42.2 (at 9 mm off the mid-line) | 60.8 | 33.2 | 22.0 |
| L5/S1 | 978.2 | 41.2 | 54.7 | 11.2 | (pelvis) | 16.6 | 26.6 | 17.2 / 12.5 (sacral canal) | 47.6 | 58.4 | 30.6 | 23.0 |

New measurements this round, per vertebra (mm). The body's inscribed circle is the largest circle inside the body section 3 mm inside
the endplate; the pivot fit uses the smaller of the two faces at a level. The centre passage is the straight bore along the line between
the two disc centres keeping a 5 mm wall `[design]`. The canal is the projected inscribed circle (clear over the whole height).

| Vertebra | Body height | Inscribed circle, upper face / lower face | Inscribed centre, ahead of the disc-centre line, upper / lower | Centre passage, 5 mm wall | Canal, projected | Tube length | Print wall from tube to canal |
|---|---|---|---|---|---|---|---|
| T9 (block) | 20.9 | 29.2 / 28.4 | 1.5 / 2.0 | 14.5 | 12.8 | (block) | (block) |
| T10 | 21.4 | 28.5 / 29.1 | 1.0 / 0.5 | 16.5 | 12.7 | 15.6 | 5.25 |
| T11 | 22.4 | 29.5 / 28.5 | 1.5 / 1.0 | 16.5 | 12.8 | 16.6 | 5.25 |
| T12 | 23.6 | 29.1 / 27.7 | 2.5 / 1.8 | 12.5 | 12.6 | 17.9 | **3.25** |
| L1 | 27.6 | 28.5 / 27.0 | 2.2 / 2.0 | 12.5 | 11.7 | 21.1 | **3.25** |
| L2 | 27.1 | 30.0 / 29.1 | 0.5 / 2.5 | 14.5 | 10.7 | 20.9 | 4.25 |
| L3 | 29.3 | 32.0 / 34.0 | 1.0 / 1.8 | 17.5 | 11.7 | 23.4 | 5.75 |
| L4 | 27.5 | 35.0 / 36.5 | -0.2 / 0.8 | 20.0 | 14.5 | 22.5 | 7.00 |
| L5 | 27.2 | 39.5 / 43.0 | 0.0 / 0.5 | 27.5 | 17.2 | 22.6 | 10.75 |
| S1 (pelvis end) | - | 27.2 (upper face; its centre sits 16.5 mm off the mid-line) | -2.5 | no straight bore (16 mm of bone on the disc normal) | 12.5 | - | - |

Sources: `levels_note.md` section 4 and `levels.json` `vertebrae[].body_section` (C1); tube walls `leadcheck.json` `carried.B_custom_core.core_tubes` (C16).

**The facet finding that moves the back tendons (C1).** In the lumbar spine the facets sit 8 to 23 mm from the mid-line, so a back tendon
9 mm off the mid-line passes behind the articular pillar, not the thin mid-line lamina. The pillar's back face is 9 to 13 mm further back.
That raises the lower bound of the back-lever window to 42 to 46 mm at L1/2 to L3/4 (round 1 used 31 to 37 mm). The ratio-matched levers
in section 5 sit inside the new windows.

**What else moved since round 1 (C1, C2).** Lumbar spinous tips sit 2.6 to 7.9 mm closer to the disc centre. The L1/2 spinous gap is +3.4
mm, not an overlap. The L5/S1 disc depth grew from 39.5 to 41.2 mm. Everything else moved 1 mm or less.

Start each vertebra from its regenerated mesh for the outer surface and cut the features below into it. No mesh is a closed solid, so
volumes and masses are approximate.

## 4. The joint at each level

### 4.1 The pivot

Each level has a spherical pivot on the column's centre line, centred on the disc centre:

- a **dome**: convex aluminium (6061), sphere radius 12 mm, bored 14 mm, on the upper vertebra's lower end plate (milled with the plate
  or screwed to it `[design]`);
- a **cup**: concave POM, the same radius, 3 mm thick under the sphere with a 1 mm lip, bored 14 mm, seated in the lower vertebra's upper
  end plate behind a **1.5 mm aluminium rim** `[design]`.

The squeeze passes dome, cup, plate, tube, plate, dome, and so on down the column. The upper vertebra rocks on the dome in any
direction and also turns on it in twist. The facets limit twist (4.4).

**The pivot is untested.** POM's long-term pressure limit (10 MPa) is a `[design, unsourced]` value; its creep, wear and friction against
a sliding aluminium dome at about 10 MPa are not sourced. The rig must measure, before the design is trusted: creep of the cup under the
standing squeeze for at least 10^3 h, friction against squeeze and sliding speed (stick-slip), wear depth after a walking-duty cycle
count, and the cup's short-term crush load (C10; `leadcheck.json` `job5_custom_pivot.untested`). See `package/rig-plan.md`.

Per level, at sphere radius 12 mm. Pressures at L2's own squeeze (standing 2782 N, peak 3110 N). Friction, its ratio to the ring and the
stick band were computed at the B design squeeze (4010 N); Coulomb friction scales with squeeze, so at L2's standing squeeze they are
about 0.69 of these values (arithmetic: 2782 / 4010).

| Level | Tilt needed, deg | Pre-tilt built in, deg | Tilt the cup gives before the dome meets the rim, deg | Pressure standing / peak, MPa | Friction moment, mu 0.1 / 0.2, N m | Friction over the ring's full-range moment, forward / back / side, mu 0.2 | Stick band forward / side, mu 0.1 to 0.2, deg | Fit need with the metal rim / inscribed circle, mm | Margin, mm |
|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 2.55 | 0.33 | 2.30 | 9.3 / 11.1 | 11.3 / 22.6 | 0.58 / 1.02 / 0.88 | 0.58 to 1.15 / 0.71 to 1.41 | 27 / 28.4 | 1.4 |
| T10/11 | 2.81 | 0.36 | 2.55 | 9.3 / 11.2 | 11.2 / 22.5 | 0.58 / 1.01 / 0.86 | 0.62 to 1.25 / 0.78 to 1.56 | 27 / 29.1 | 2.1 |
| T11/12 | 3.24 | 0.38 | 2.98 | 9.4 / 11.3 | 11.1 / 22.3 | 0.55 / 0.97 / 0.85 | 0.63 to 1.27 / 0.97 to 1.94 | 27 / 28.5 | 1.5 |
| T12/L1 | 3.35 | 0.42 | 3.04 | 9.4 / 11.3 | 11.1 / 22.2 | 0.49 / 0.86 / 0.82 | 0.61 to 1.23 / 0.90 to 1.80 | 27 / 27.7 | 0.7 |
| L1/2 | 8.01 | 1.14 | 7.18 | 9.5 / 13.2 | 10.3 / 20.5 | 0.40 / 0.70 / 0.79 | 1.22 to 2.44 / 2.05 to 4.10 | 27 / 27.0 | **0.0** |
| L2/3 | 10.52 | 3.09 | 8.10 | 9.6 / 13.7 | 10.1 / 20.2 | 0.36 / 0.64 / 0.70 | 1.60 to 3.20 / 1.99 to 3.99 | 27 / 29.1 | 2.1 |
| L3/4 | 12.62 | 5.16 | 8.35 | 9.6 / 13.9 | 10.1 / 20.1 | 0.36 / 0.63 / 0.63 | 2.01 to 4.03 / 1.80 to 3.60 | 27 / 34.0 | 7.0 |
| L4/5 | 13.45 | 5.39 | 8.52 | 9.6 / 14.0 | 10.0 / 20.0 | 0.34 / 0.60 / 0.53 | 2.18 to 4.36 / 1.15 to 2.29 | 27 / 36.5 | 9.5 |
| L5/S1 | 9.56 | 2.04 | 7.61 | 9.6 / 13.4 | 10.2 / 20.4 | 0.37 / 0.64 / 0.51 | 1.68 to 3.36 / 0.66 to 1.32 | 27 / 27.2 | **0.2** |

Sources: `leadcheck.json` `job5_custom_pivot.options.12` and `carried.B_custom_core.pivot.by_r_p_at_carried_squeeze` (C10). Margins are
inscribed circle less 27 mm on diameters only (arithmetic); the real-outline margins are in the Fit bullet below (C39). The quoted pivot
pressure is the gate's: 14.0 MPa peak at the full solve's 3110 N and 9.6 MPa standing at 2782 N, r_p 12, against 66.7 and 10 MPa (C10).
The 16.0 MPa in the radius-selection record is that loop's estimate at 3562 N and is not a design value (C10).

What these mean:

- **Tilt.** The pre-tilt is the cup's built-in tilt toward forward bend, so the cup's range is centred on the level's range. The cup is
  cut so the dome reaches the rim exactly at the level's need: there is no spare tilt. The flexion straps, spinous stops and side straps
  must stop every level before the dome meets the rim (section 16, check 7).
- **Friction.** At friction 0.2 the pivot's friction moment reaches 0.51 to 1.02 of the ring's moment at full range (C10). Where it is
  near 1 (back bend at the junction) the ring may not return the level by itself. The stick band, 0.29 to 4.36 deg per level (C10), is
  the range over which a level stays where friction left it. This blurs the share between levels. It is the largest unknown in the
  design, and the rig measures it.
- **Hysteresis.** The full solve gives 0.94 deg of hysteresis at the low friction value and 0.72 deg at the high one, at the governing
  load reversal (C6). That the higher friction gives the smaller figure is what the solver reports; the rig checks it.
- **Fit, on the real outline (C39, open).** The fit test above compared diameters only. Measured on the meshes' 3 mm endplate sections
  (`ringfit.json` `pivot`), the 27 mm seat centred on the disc centre, where the solve puts the bend axis, fits only L3/4 (+1.75 mm)
  and L4/5 (+4.00 mm). It breaks the outline at T9/10 -1.25, T10/11 -0.25, T11/12 -1.25, T12/L1 -1.50, L1/2 -2.00 and L2/3 -1.25 mm.
  At S1 the 3 mm section has no bone at the disc centre (the inscribed circle sits 16.5 mm off the mid-line, in the ala); 8 mm below
  the face the clearance there is 14.5 mm (+1.0 mm), so the S1 seat must sit deeper. Moved to the best point (0.8 to 2.5 mm ahead of the
  disc centre) the seat fits 8 of 9 levels with 0.00 to 4.75 mm; L1/2 has 0.00 mm. A forward move changes the lever ratio from 0.57 to
  0.48 to 0.55 unless the front tube moves forward 1.57 times as far (0.8 to 3.9 mm) and the lever layout is rerun. On the disc centre
  the largest radius that fits with the rim is 10.0 to 11.75 mm at T9/10..L2/3, and the junction's pressure needs at least 11.74 mm.
- **Why radius 12.** Radius 10 fits but runs at 17.4 to 18.1 MPa standing, over the 10 MPa long-term figure. Radius 14 runs at 6.0 to 6.2
  MPa but fits only L3/4 and L4/5 even with the metal rim (C10).
- **Height.** The dome stands 12.7 to 15.4 mm and the cup recess sits 7.2 to 9.8 mm below the endplate face (`job5_custom_pivot`, radius
  12). Both go into the vertebral bodies (body heights 20.9 to 29.3 mm) together with the end plates and the tube. The model checks the stack.
- **Grease.** None. The cup runs dry. Friction 0.2 is the sourced dry acetal figure (counterface not stated); 0.1 is a `[design]` lower
  end that a greased or iglidur-class cup might give (`leadcheck.json` `constants.friction`).

### 4.2 The ring

A cast urethane ring sits round each pivot between the two end plates. It sets how much of each bend the level takes. It carries 0.1 to 1.2 %
of the squeeze (C39). Its stiffness follows one rule: **every level reaches its forward range at the same tendon tension, T_full = 1200 N**
`[design]`, so stiffness = T_full x tendon lever / range (C12, C13). The same rule sets back and side.

| Level | Stiffness needed, forward / back / side, N m/deg | Moment at full forward range, N m | Radial room beside the 1.5 mm rim, footprint / mesh outline, mm | Best fraction of the needed stiffness a ring can give, circle / oval |
|---|---|---|---|---|
| T9/10 | 19.6 / 16.7 / 16.0 | 38.8 | 0.1 / -2.2 | 0.01 / 0.04 |
| T10/11 | 18.0 / 15.4 / 14.4 | 38.9 | -0.2 / -1.2 | 0.00 / 0.03 |
| T11/12 | 17.6 / 15.1 / 11.5 | 40.1 | 0.1 / -2.2 | 0.01 / 0.06 |
| T12/L1 | 18.1 / 15.5 / 12.4 | 45.6 | 0.0 / -2.5 | 0.00 / 0.07 |
| L1/2 | 8.4 / 7.7 / 5.0 | 51.3 | -0.1 / -3.0 | 0.00 / 0.02 |
| L2/3 | 6.3 / 12.0 / 5.1 | 55.8 | 0.8 / -2.2 | 0.02 / 0.04 |
| L3/4 | 5.0 / 34.1 / 5.6 | 56.2 | 2.4 / 0.8 | 0.03 / 0.04 |
| L4/5 | 4.6 / 17.1 / 8.7 | 58.6 | 4.1 / 3.0 | 0.08 / 0.13 |
| L5/S1 | 6.1 / 6.2 / 15.4 | 55.7 | 5.4 / -14.5 (S1 section) | 0.26 / 0.48 |

Sources: stiffness and moment `leadcheck.json` `carried.B_custom_core.levels[].ring`; room and fractions `ringfit.json` `ring.levels[]`
(`circle_radial_room_mm`, `circle_mesh_radial_room_mm`, `circle.best_least_k_avail_over_target`, `oval_footprint.best_least_k_avail_over_target`)
(C39). The round's earlier figure, 0.3 to 0.6 mm at the junction, allowed 1.0 mm beside the dome instead of the 1.5 mm rim.

What the ring does, and what is not yet shown:

- **Forward bend.** The ring resists bending in proportion to the angle. Because every level needs the same tendon tension to reach its
  limit, an unloaded column bends with every level at its own share: the worst unloaded error is 0.06 deg (C13), if each ring gives its target stiffness, which no listed ring does in the room (C39).
- **Back bend and side bend.** Same rule, with the front lever and the side lever. Back-bend stiffness is high at L3/4 (34.1 N m/deg)
  because that level's back range is only 0.94 deg.
- **Stiffer ring, better loaded shape.** Raising T_full from 300 to 1200 N cut the worst loaded level error from 6.37 to 3.08 deg and the
  levels on a stop in walking from 7 to 1 (`column_tables.md` sweep, B taper 1; C12, C13). The ring is not what makes the column stiff
  when held: the tendons hold 0.988 of the strain energy, the ring 0.002 (C13, C30).
- **No ring fits: open (section 17, item 3; C39).** `ringfit.py` sized an unbonded urethane ring (one-sided, edge strain at full range
  against the 0.16 Hz limit) in every listed hardness, 60A to 60D. No ring meets the needed stiffness at any level, on the circle beside
  the rim or on an oval over the whole body outline (fractions above). At the junction the oval would need a modulus of 629 to 7640 MPa
  against 207 MPa for 60D; in the lumbar the forward edge strain over the whole oval is 0.29 to 0.49 against limits of 0.10 to 0.35, and
  a taller, pocketed ring does not help (moment per edge strain does not depend on height). Alternatives evaluated, none chosen (C39):
  a smaller junction pivot (r_p 10 runs 17.4 MPa standing against 10; the smallest radius meeting 10 MPa, 11.74 mm, leaves 0.06 to 0.36
  mm of room); springs or ties (2878 to 5723 N/mm and 1.6 to 3.1 kN each at the outline, or 1.6 to 3.1 kN of added squeeze per level for
  a tie pair); a softer junction ring (at half the stiffness the walking p95 nod is 1.22 deg against the 1.0 bar; with every level at
  the best ring that fits, 2.50 deg, and the mid nod -3.31 deg against 3.0).
- **Unbonded.** The ring is captured between the plates and keyed to them by its shape. No glue.

### 4.3 The centre path

| Part | Spec | Numbers | Source |
|---|---|---|---|
| Tube | 6061 aluminium tube 16 mm outside x 13 mm inside, bought, cut to length, one per printed vertebra, through the vertebra's centre bore | 15.6 to 23.4 mm long (table in section 3); 68.3 mm2; stress 41 MPa standing, 46 MPa peak; Euler margin 725 or more | C16 |
| End plates | One at each end of each tube: 18 plates. 6061 aluminium, milled. Each carries the dome (upper vertebra's lower plate) or seats the cup behind its 1.5 mm rim (lower vertebra's upper plate) | **6 mm thick `[design]`** (see below) | C16 |
| Print walls left | Tube to canal 3.25 mm at T12 and L1 (tightest), 4.25 to 10.75 mm elsewhere; no wall under 3 mm. To the sides 6.0 to 19.4 mm, to the front 6.4 to 12.9 mm | | C16 |
| Ends | At S1 and at the block the tendons end on metal: an anchor plate on S1's end plate, and the block's bottom plate. No end print carries the squeeze `[design]` | | `leadcheck.json` `constants.core.s1_end` |
| Aluminium mass | 137 g at 3 mm plates; 9.5 g of print removed; net +127 g | | C16 |

**End plate thickness.** The 3 mm first cut fails: by the plate formula (an annular plate loaded by the cup and supported on the tube) it
reaches 584 MPa at the peak squeeze against 276 MPa yield, and every plate yields. The data give the thickness that just reaches yield
at the peak: 3.81 mm (T9/10) to 4.36 mm (L4/5) (C16; `core_plates`). This spec specifies **6 mm** `[design]`. Plate stress falls with
thickness squared, so 6 mm gives:

- a factor of 1.89 on yield against the 4.36 mm worst case (arithmetic: (6 / 4.36)^2), about 146 MPa at the peak;
- a factor of 1.26 on the ticket's own gate, yield / 1.5 = 184 MPa, which needs 5.34 mm (arithmetic: 4.36 x sqrt(1.5));
- a factor of 1.64 on yield if 6061's specified minimum is 240 MPa, the figure adr-0021 D3(c) assumes (arithmetic: 4.36 x sqrt(276 / 240) = 4.68 mm).

The aluminium properties used (276 MPa yield, 68.9 GPa, 2.7 g/cm3) are **`recalled, unsourced`**. The plate model is a first cut; the 3D
model must recheck the plate with its real outline and the cup seat cut into it (section 16, check 10). Doubling the thickness roughly
doubles the plates' 107 g, so about +107 g for the column if the outline is unchanged (arithmetic on `parts.json`); the 3 mm of extra
height per plate comes out of the vertebral body or the disc space, which the model checks.

### 4.4 What keeps the pivot seated sideways, and what the facets now do

The dome sits in its cup, so the cup carries forward and sideways shear. Nothing else needs to: round 1 needed facet pads as a shear
keeper because a rolling crown carries shear only by friction (C18 of round 1, overturned and moot). The facets now do one job: they limit
twist. Each vertebra's lower facets face the upper facets of the one below through cast urethane pads (36 pads, `parts.json`), with the
gaps in section 2's table. The facet pad loads in twist were not computed (`remaining_print_loads.facets`); the pads stay printed or
cast urethane.

### 4.5 The runner-up on file: the keyed-disc column (L1)

If the pivot fails on the rig, this is the column to fall back on. At each level a cast urethane disc with a centre passage, keyed into
the end plates without glue, around the same metal centre path. Preload back 483 / front 600 / each side 300 N, standing squeeze 1683 N
(C15).

| Level | Hardness | Footprint scale | Thickness | Pocket each side | Stiffness forward / side, N m/deg | Static / walking / governing strain | Static limit | Walking limit (0.32 Hz) | Governing limit (0.16 Hz) |
|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 95A | 1.0 | 17.9 | 6 | 1.83 / 2.05 | 0.051 / 0.089 / 0.077 | 0.10 | 0.10 | 0.20 |
| T10/11 | 95A | 1.0 | 18.5 | 6 | 1.68 / 2.06 | 0.051 / 0.090 / 0.079 | 0.10 | 0.10 | 0.20 |
| T11/12 | 95A | 1.0 | 18.9 | 6 | 1.81 / 2.21 | 0.048 / 0.080 / 0.083 | 0.10 | 0.10 | 0.20 |
| T12/L1 | 95A | 1.0 | 19.5 | 6 | 1.80 / 2.48 | 0.046 / 0.072 / 0.077 | 0.10 | 0.10 | 0.20 |
| L1/2 | 80A | 1.0 | 18.7 | 6 | 0.68 / 0.83 | 0.126 / 0.190 / 0.207 | 0.15 | 0.20 | 0.35 |
| L2/3 | 80A | 0.9 | 18.3 | 6 | 0.64 / 0.93 | 0.125 / 0.187 / 0.251 | 0.15 | 0.20 | 0.35 |
| L3/4 | 80A | 0.8 | 18.5 | 6 | 0.62 / 0.97 | 0.124 / 0.164 / 0.276 | 0.15 | 0.20 | 0.35 |
| L4/5 | 80A | 0.7 | 20.5 | 6 | 0.55 / 1.10 | 0.116 / 0.164 / 0.266 | 0.15 | 0.20 | 0.35 |
| L5/S1 | 80A | 0.7 | 23.2 | 6 | 0.67 / 1.34 | 0.096 / 0.188 / 0.200 | 0.15 | 0.20 | 0.35 |

Source: `leadcheck.json` `carried.D_keyed_core.levels[].disc`; strain limits Gallagher (`fetch-summary`). Thickness includes the pockets
into the vertebral bodies.

Why it is second:

- **Nod.** At its own sizing it nods 8.41 deg at the governing load (bar 3.0) and 6.62 / 13.20 deg at the walking p95 load unsealed /
  sealed (bar 1.0). No preload on the grid meets both nod bars (C15).
- **Strain.** Preloaded to the ticket's 85.8 N m bound it nods 2.61 deg but its discs strain 1.84 times their static limit (C8, C15).
- **Shape.** Its worst loaded level error is 8.50 deg against the pivot's 3.06 (C13). In walking 8 levels sit on their stops and one
  level swings 9.31 deg (C8).
- **What it does better.** No untested custom pivot; cheaper to make (cast discs, no milled sphere); the disc carries 24 to 45 % of the
  junction's twist stiffness (`twist_tables.md`); compression set is sourced (Gallagher D395 B), POM creep is not.
- Its fails are G5 core plate and G5 print remaining (as L2), plus the three nod bars (C15).

## 5. Tendons

### 5.1 Pattern

Six tendons, no spring cable (C14, C19):

| Tendon | Count | Where in each vertebra | Job |
|---|---|---|---|
| Back | 2 | behind the lamina or pillar, 9 mm either side of the mid-line (round 1's spacing), at the back lever below | bend forward under control; hold the trunk against gravity |
| Front | 2 | in a boss ahead of the front rim, 9 mm either side of the mid-line, at the front lever below | bend back; hold a backward lean; preload the back pair |
| Side | 1 each side | in a boss outside the disc edge, level with the centre, at the side lever below | side bend; preloaded against each other |

The back and front pairs run on **one stepped pulley per bend axis**, front radius 0.57 of back radius; the two side tendons run on one
plain pulley (C21). Nothing sprung is in any tendon path.

### 5.2 Levers and bosses

| Level | Back lever | Back window (regenerated) | Front lever (0.57 x back) | Front boss ahead of the rim | Side lever |
|---|---|---|---|---|---|
| T9/10 | 32.3 | 32.3 to 39.3 | 18.4 | 3.2 | 21.4 |
| T10/11 | 32.4 | 32.4 to 37.9 | 18.5 | 3.8 | 21.7 |
| T11/12 | 33.4 | 31.9 to 37.5 | 19.1 | 3.9 | 22.0 |
| T12/L1 | 38.0 | 32.1 to 39.7 | 21.6 | 6.3 | 22.7 |
| L1/2 | 42.7 | 33.5 to 44.0 | 24.4 | 9.3 | 21.7 |
| L2/3 | 46.5 | 34.2 to 46.5 | 26.5 | 10.0 | 24.1 |
| L3/4 | 46.8 | 37.3 to 46.8 | 26.7 | 10.0 | 26.6 |
| L4/5 | 48.8 | 40.2 to 48.8 | 27.8 | 9.2 | 31.3 |
| L5/S1 | 46.4 | 45.6 to 46.4 | 26.4 | 9.8 | 33.4 |

Sources: `column_tables.md` "Lever layout: ratio-matched"; `leadcheck.json` `carried.B_custom_core.levers_mm` (C12). Levers in mm from
the disc centre (the pivot centre).

Reasons. With the pivot fixed, keeping front / back = 0.57 at every level makes the pair's length changes proportional at every pose, so
the stepped pulley keeps both taut: the lever part of the mismatch is 0.000 mm and the remaining tube-mouth term is -0.36 to -0.02 mm
(C12). A single lever for every level would break the facet windows by 4.05 mm; the full per-level taper breaks none (C12). The lumbar
front bosses grow to 9.2 to 10.0 mm ahead of the rim, inside memo 115's 10 mm allowance with nothing to spare at L2/3 and L3/4.

### 5.3 Forces and cable

| Group | Preload | Peak tension | Cable | Factor on breaking load, single axis / at the x1.12 corner |
|---|---|---|---|---|
| Back (pair) | 881.9 N | 1808 N | 2 x 4 mm 7x19 stainless (316) | 9.2 / 8.2 |
| Front (pair) | 1300 N | 2416 N | 2 x 4 mm 7x19 stainless | 6.9 / 6.2 |
| Left side | 300 N | 1231 N | 1 x 4 mm 7x19 stainless | 6.8 / 6.0 |
| Right side | 300 N | 1174 N | 1 x 4 mm 7x19 stainless | 7.1 / 6.3 |

Breaking load 8.34 kN per 4 mm 7x19 316 cable (S3i; Hobson gives 9.10 kN, galvanized 10.25 kN; all `fetch-summary`) (C19). The x1.12
factor is record 0049's combined-axis corner check; it is the only combined-axis check in this round. Hobson says swaged ends take a
typical 10 % off the breaking load (`materials.md` W3); the factors above do not include it and stay above 4 with it.

Cable type. Steel 7x19: minimum bend diameter 25 times the cable, 50 mm radius at 4 mm (round 1, sourced; C21). First cut: steel 7x19
everywhere.

**For Harmonia: synthetic tendons.** A synthetic tendon would allow smaller pulleys and so smaller drives. The data hold: Dyneema
(AmSteel-Blue) 4 mm 17.8 kN average, axial stiffness about 510 kN against 597 kN for 4 mm 7x19 steel; Vectran 12-strand 4 mm 14.8 kN
minimum (`materials.md` topic 5, `fetch-summary`). The minimum bend ratio for small synthetic braid is `unsourced`. The catch is creep:
Dyneema SK75 creeps about 0.1 % per month at 20 % load (carried from round 1), which is 0.34 mm per month on a 343 mm tendon
(arithmetic), and every 0.1 mm the loop shortens or lengthens moves the squeeze by 614 N (C18). A synthetic tendon is not carried until a
creep test on the rig says how often it would need re-tensioning. The choice is not made here.

### 5.4 Tube mouths and bushes

Each tendon passes every vertebra in a tube with a PTFE liner (6 per vertebra, 48 in all, `parts.json`). At the mouths the tendon bends
by the level's angle and presses on the print. With the centre path carrying the squeeze, the mouths are what is left for the print
(C17):

| Load on the print | Value | PETG limit | Result |
|---|---|---|---|
| Mouth bearing, standing (L5, front tendon) | 3.32 MPa on 6 x 4 mm `[design]` | 2.56 MPa long-term | fails; a 5.2 mm long bearing would pass |
| Mouth bearing, peak | 5.34 MPa | 13.3 MPa short-term | passes |
| Spread along the tube, standing | 0.95 MPa | 2.56 MPa | passes |

Spec: **a metal bush at every loaded tube mouth** `[design]`, at least 5.2 mm long in bearing (C17's needed length), carrying the liner,
with a flared mouth cut at the cable's minimum radius (50 mm at 4 mm). The bush size and material (milled 6061, or bought bronze or brass
bushing if a standard size fits, adr-0021 D2) are open: no bush row was sourced. Count: at most 96, one per tube end (arithmetic: 6 tubes
x 2 ends x 8 vertebrae); the model shows which mouths carry load.

Kinks and flares. Round 1's kink and flare figures hold on its own levers (largest kink 7.6 deg, flare up to 8.3 mm long and 0.70 mm
deep; round 1 C22, holds). The ratio-matched back levers are longer at the bottom (up to 48.8 mm), and the kink grows with the lever (8.0
deg at 30 mm, 13.3 deg at 50 mm; round 1 C5, holds). **Recompute every kink and flare in the model** for the levers in 5.2.

### 5.5 How the cables end and adjust

- **At the block:** all six tendons end on the block's bottom metal plate, each with a threaded swage stud and locknut (6 of each,
  `parts.json`). These are the adjusters for preload.
- **At the pelvis end:** the six tendons pass the S1 anchor plate and run on to the drive module's pulleys. Where the drive module sits is
  Harmonia's choice; with the recommended T9/10 twist joint it stays on the pelvis; with the base yaw fallback it turns with the column
  (section 10).
- Length of each tendon in the column: 343.4 mm (`parts.json`).

## 6. Preload

| | Value | Reason | Source |
|---|---|---|---|
| Preload per group, standing upright with the trunk on it | back 881.9, front 1300, each side 300 N | The least preload on the grid that gives zero dead band in every walking and reference reversal (both axes, sealed and unsealed), meets both nod bars, and keeps every group at 300 N or more | C14 |
| The 300 N floor | every group at least 300 N `[design]` | Joe's ruling 2 (no idle tendons); 300 N is the grid's side-preload step, not a computed need | `leadcheck.json` `constants.min_group_preload_note` |
| Same, on the bench with no trunk (zero moment) | back 781, front 1368, each side 303 N | The trunk's standing moment loads the back pair and unloads the front; set these on the bench | `carried.B_custom_core.drive.upright_unloaded_tensions_n` |
| Standing / peak / lowest squeeze | 2782 / 3110 / 1274 N | | C14 |
| Drive shaft torque standing | 12.4 N m | | C21 |

**G2 as written, and what it would cost.** G2 says no bend tendon may go slack anywhere inside the reversal bound. From the committed gait
data, which hold only unsigned per-stride peaks, the widest defensible bound is plus and minus the p95 peak, 85.8 N m forward-back and
30.6 N m side (C5). The lead does not meet that: in the full solve a bend tendon goes slack at 57 to 71 N m forward-back and at 23 to 24 N
m in side bend (`reversal.cases`). It still loses no motion: the dead band is 0.000 deg at any preload on the grid, because on a fixed
pivot with matched levers a slack pair costs stiffness, not position. The stiffness with one pair slack is 0.17 to 0.20 of the taut value
for the pivot family (C6).

| Sizing | Preload back / front / side | Standing / peak squeeze | Nod governing / walk unsealed / sealed | Fails | Source |
|---|---|---|---|---|---|
| **Carried (zero dead band, nod bars, 300 N floor)** | 882 / 1300 / 300 | 2782 / 3110 | -0.53 / 0.85 / 0.97 | G4, G5 plate, G5 print remaining | C14 |
| G2 as written at the 85.8 N m p95 bound | 1167 / 1800 / 600 | 4167 / 4371 | -0.53 / 0.86 / 0.59 | G4, **G5 pivot pressure**, G5 plate, G5 print remaining | `also.g2_p95_85_8` |
| G2 as written at the hold_pitch p95 bound (41.4 N m) | 597 / 800 / 300 | 1997 / 2782 | -0.40 / 0.85 / **1.35** | G4, G5 plate, G5 print remaining, and the sealed nod bar | `also.g2_hold_pitch_p95` |

Sealed walking raises the G2-as-written squeeze for the pivot family from 4010 to 4481 N (+11.7 %) (C5).

**Decision for Joe.** Recommended: keep the carried preload and reword G2 as "no lost motion at reversal" (zero dead band), with the
stiffness drop as a scored number. G2 as written would cost 50 % more squeeze (4167 against 2782 N) and push the pivot over its pressure
limit. What settles the bound: the signed gait rerun on Joe's PC (prompt in `package/pc-prompt-signed-gait.md`). Signed histories give
each stride's signed minimum and maximum moment; where a moment does not reverse, the idle tendon needs no preload against it
(`reversal.json` `signed_rerun_would_add`).

**Retention and the re-tension routine.** With the centre path, the print is out of the squeeze path, so print creep costs no preload.
What remains is metal, POM and cable (C18):

| Loss | Size | Source |
|---|---|---|
| Any shortening of the loop (cable bedding-in, seating, wear) | 614 N of squeeze per 0.1 mm | C14, C18 |
| Creep of the nine cups (27 mm of POM in all) | 1658 N per 1 % creep strain | C14, C18 |
| POM creep law | `unsourced` | C18 |
| Cable bedding-in of 7x19 strand and swaged ends | `unsourced`; measured on the rig | C18 |

So a 0.1 mm settle takes 22 % off the standing squeeze, and 1 % cup creep takes 60 % (arithmetic on 2782 N). The routine `[design]`:
re-tension at 100 h of service (the data's note), then at an interval set by the rig's creep and bedding-in measurement. Check the
tension by pluck frequency before every session until the rig gives an interval (section 13.4).

## 7. Stops

Stops carry real force every day: under load they help set the column's shape (section 8).

| Motion | Stop | Why this feature |
|---|---|---|
| Forward bend | A **strap** between the spinous processes of the two vertebrae: a short loop of low-stretch cord with an adjuster, slack upright and tight at the level's forward limit | It works at a 31.7 to 50.0 mm lever (`stops.strap_and_spinous_lever_mm`). A front rim works at 7 to 9 mm |
| Back bend | **Spinous process against spinous process**, through a pad on an adjusting screw | Frozen decision |
| Side bend | A **strap each side** between the transverse processes | Lever 17.2 to 51.1 mm (`stops.side_strap_lever_mm`) |
| Twist | **Facet faces** with set gaps (section 2) | As in the body |
| Every direction | All three stops must act before the dome meets its cup rim | The cup gives no spare tilt (4.1) |

Loads with the new preload (C20; worst of record 0049's single-axis cases with the drive holding):

| Stop | Largest force | Pad bearing at 50 mm2 `[design]` | PETG short-term limit | Area needed for 13.3 MPa (arithmetic) |
|---|---|---|---|---|
| Flexion strap anchor | 1346 N | 26.9 MPa | 13.3 MPa | 101 mm2 |
| Spinous stop pad | 1031 N | 20.6 MPa | 13.3 MPa | 77 mm2 |
| Side strap anchor | 915 N | 18.3 MPa | 13.3 MPa | 69 mm2 |

Largest stop moment 61.7 N m (C20). Round 1 designed every strap and anchor for 1.5 kN `[design]`; the largest is now 1346 N, a margin of
1.11 (arithmetic). Keep 1.5 kN.

Pads. **Metal-backed** `[design]`: each strap anchor and spinous stop bears on the print through an aluminium plate large enough to bring
the print's bearing under 13.3 MPa at the forces above (at least the areas in the last column), because the print fails at 26.9 MPa
without it (C17). The pad face is hard cast urethane (95A, static strain limit 10 %, Gallagher `fetch-summary`), 2 mm thick, as round 1:
nothing softer, because a soft pad makes the stop angle depend on load. The noise table suggests an 80A face to quiet landings
(section 14); choose on the rig.

Gaps to set. The per-level gaps (forward strap slack, spinous gap, side strap slack) were not regenerated for the new levers and
regenerated bones. **Recompute in the model**: each gap is the stop's lever times the level's range in that direction (levers in
`leadcheck.json` `carried.B_custom_core.stops`, ranges in section 2). Do not copy round 1's gap table; it was computed on stale lumbar
meshes and other levers.

How the fitted shapes must change (round 1's C30, rerun on the regenerated geometry; C2):

| Feature | Change | Source |
|---|---|---|
| Spinous gap in the fit today | T9/10 10.0, T10/11 9.1, T11/12 12.3, T12/L1 14.3, L1/2 3.4, L2/3 5.4, L3/4 4.8, L4/5 4.8, L5/S1 3.6 mm | `levels_note.md` section 4 (C1) |
| Spinous gaps the stops need | 0.67 to 3.88 mm (round 1's levers; recompute in the model) | C2 (`carryover.md` C14) |
| Fill between the processes | 8.3 to 13.4 mm at the four junction levels; 3.4 to 4.1 mm at L2/3 to L4/5; **0.2 mm at L1/2 (not round 1's 5.6 mm trim)**; trim 0.3 mm at L5/S1 | C2 (`carryover.md` C30) |
| Where the fill sits | Between the processes, not on the tips. At the junction 8.6 to 19.2 mm ahead of the line joining the two tips; at L4/5 and L5/S1 the stop sits 17.2 and 12.6 mm ahead of the tip line (round 1 had 1.5 mm ahead and 7.3 mm behind) | C2 |
| Per-level fill values and skin depth over each stop | **recompute in the model** | |
| Bosses | Front tendon bosses 3.2 to 10.0 mm ahead of the rim; side bosses outside the disc edge, inside memo 115's 10 mm allowance | C12 |
| Strap anchors | A cross-hole or hook near each spinous root and transverse tip, with its metal backing | |

## 8. How the column behaves under load

The drive sets a tendon length, so it sets the sum of the level angles. How that sum is shared depends on the load.

| Behaviour | Value | Source |
|---|---|---|
| Nod at the governing load, upright / mid-range | -0.53 / -0.39 deg (the block tips slightly back) | C14 |
| Nod at the walking p95 load, unsealed / sealed | 0.85 / 0.97 deg | C14 |
| Where the nod comes from | Cable stretch and the motion moving between levels, not joint squash. Two taut pairs pin the squash | C4 |
| Dead band at reversal | 0.000 deg, any preload on the grid | C6 |
| Hysteresis at reversal | 0.94 deg (friction 0.1), 0.72 deg (friction 0.2), forward-back; 0.23 to 0.71 deg in side bend | C6; `reversal.cases` |
| Stiffness with one pair slack, over taut | 0.17 to 0.20 | C6 |
| Worst level error, loaded / unloaded | 3.06 deg (hang lean 60, at L5/S1) / 0.06 deg (rings assumed at target; none fits, C39) | C13 |
| Largest neighbour jump | 2.37 deg (reach lean 45) | C13 |
| Side-loaded: worst deviation / largest jump | 1.23 / 2.48 deg | `carried.B_custom_core.side_loaded` |
| Walking p95: levels on a stop / largest single-level swing | 1 / 3.63 deg | `carried.B_custom_core.walk_p95_*` |

What this means for Freyja. Unloaded, every level takes its share. Loaded, the shape departs from the share by at most about 3 deg at one
level, against 4.7 deg in round 1 and 8.50 deg for the disc column (C13). The stiffer ring is what bought that (section 4.2). The
remaining error is set by the ring and tendon stiffness; no passive joint that fits can remove it while one tendon set drives every level
(round 1 C13, changed but its conclusion stands; C2). The 3D model should pose the loaded shapes beside the share pose (section 16,
check 13).

Sealed for walking (section 12): held stiffness 170.2 N m/deg forward-back and 46.9 N m/deg side (C14, C32).

## 9. Drive interface

No drive is chosen or placed here. This is what a drive must do at the column's interface (C21; `carried.B_custom_core.drive`).

| Axis | Tendon travel | Pulley radius | Shaft stroke | Largest shaft torque |
|---|---|---|---|---|
| Forward and back | back pair 60.5 mm end to end (45.3 to full forward, 15.3 to full back); front pair 34.5 mm | back 87.7 mm, front 50.0 mm on one stepped pulley (ratio 0.57) | +29.6 / -10.0 deg | 113.4 N m; 12.4 N m standing |
| Side | 14.5 mm each way on each side tendon | 50.0 mm, both on one pulley | 16.6 deg each way | not tabled separately |
| Twist | recommended: a drive at T9/10 (link from the block or a cable pair; placement is Harmonia's); fallback: the whole column on the base yaw bearing | - | 7.1 deg each way at T9/10; 14.8 deg on the fallback | 44.5 N m drive torque at T9/10 (B design preload; about 37.6 N m scaled to L2's carried preload, C25); 16.9 N m on the fallback bearing (C27) |

| Tensions at the drive | Back | Front | Left | Right |
|---|---|---|---|---|
| Upright, no load | 781 | 1368 | 303 | 303 |
| Full forward bend, no load | 0 | 2093 | 0 | 0 |
| Full side bend, no load | 644 | 1062 | 0 | 1189 |

The smallest pulley is set by the steel cable's 25 d bend rule (50 mm radius). A thinner or synthetic tendon would allow smaller pulleys
(section 5.3). Joe's module idea (input shafts on the column, all tension set inside the module) fits these numbers and stays an option.

## 10. Twist

**Decision for Joe.** Joe ranks humanlike movement first. The error against in vivo now counts every joint that twists, including an
added base joint against its in-vivo value of 0 (C22; review 2 finding 1). On that metric base yaw is the worst of the ten options on
RMS (4.97 deg) and max error (14.80 deg); the round-2 figure of 1.76 deg, "sixth of ten", left the base joint out and was the score of a
column that twists nothing.

**Recommended for V1: a single twist joint at T9/10.** Of the options buildable today from sourced parts it is the most humanlike: RMS
2.11 deg, max 4.40 deg, largest level 2.63 times in vivo, a 6.0 mm step under the skin (in vivo 2.29 mm), rib 10 turns 7.1 deg against
2.7 in vivo (C22, C25). On the pivot column it needs no added bearing: the pivot already turns, so the level is an opened facet gap plus a
drive (`single_joint@T9/10.families.B`). It gives 7.1 deg each way, about the human walking value (7.2 to 7.65 deg each way, S12), but
5.6 to 6.8 deg short of the gait model's p95 (12.68 to 13.87 deg), so **the gait model's trunk twist needs a cap at 7.1 deg each way**.
Its costs (C25): tendons crossing T9/10 kink up to 19.1 deg and gain up to 1215 N; the drive torque is 44.5 N m; the undriven slop of
the other eight levels is 1.42 deg each way. The drive torque and the pivot friction were computed at the B family's design preload
(3853 N squeeze), not L2's carried 2782 N; scaled linearly to L2 the drive torque is about 37.6 N m (C25, arithmetic). The ring's own
torsion is not in it (there is no ring design, C39).

Not yet checked (Athena round 3, not answered in the package): the single joint's tendon gain of 1215 N was not put through the cable
gate (the referee's arithmetic gives a front-group factor of 4.10 against the 4.0 bar), and the 37.6 N m drive torque at L2's carried
preload is a hand scaling. The recommendation is provisional until a script checks both.

**Fallback: base yaw** (`base_yaw` in the data), if the rig shows the tendon kink at T9/10 is not acceptable or Joe wants the gait
model's full range. It covers the p95 with a bought crossed-roller bearing whose moment rating is unsourced, and it is the worst of the ten
on likeness; on Joe's ordering it is not recommended.

**Most humanlike option not buildable today:** the junction Cardan with T12/L1 (RMS 1.15 deg, 7.1 deg each way): the 15.7 mm joint (US10) is rated 0.58 to 0.62 of
the 27.3 N m drive torque at angle; the 22.1 mm joint (US14) is rated 1.07 to 1.14 and fits the length, but needs the canal opened
11.5 mm, through the lamina (C23; corrected after Athena round 3, not re-reviewed).

For either the joint or the fallback, the junction's other facet gaps can be built at their in-vivo twist values (T9/10 1.36, T10/11
1.26, T11/12 0.65, T12/L1 0.26 mm at facet radii 29.0, 27.9, 28.7 and 29.8 mm) or at the 0.1 mm running fit; the lumbar facets are a
0.1 mm running fit (`twist_tables.md`, B rows).

| Option | Driven each way, deg | Overall error vs in vivo (RMS), deg | Largest twist at one level / in vivo | Rib 10 turns, deg (in vivo 2.7) | Step under the skin, mm / in vivo | Short of the gait p95 by, deg | Buildable today from sourced parts? | Service: parts / cables off |
|---|---|---|---|---|---|---|---|---|
| Torque shaft, whole length | 14.8 | 0.00 | 1.00 | 2.7 | 2.37 / 2.37 | covers it | **no**: a Cardan chain places only 3 joints, worst angle 34.8 deg, rated 5.8 to 10.7 N m against 27.3; flexible shafts need a 200 to 305 mm bend radius against 107 mm (C24) | - |
| Spiral tendons, whole length | 14.8 | 0.00 | 1.00 | 2.7 | 2.37 / 2.37 | covers it | **no**: a quarter turn needs 8.26 kN (about that much added squeeze); a full turn 2.32 kN with 33 % capstan loss and crosses the canal (C26) | 4 / 2 |
| Cardan shaft, junction to T12/L1 | 7.1 | 1.15 | 1.00 | 2.7 | 2.37 / 2.37 | 5.6 to 6.8 | **no**: fits (88.1 mm) but joints at up to 9.35 deg and the canal opened 6.0 mm at L1 (C23) | 4 / 0 |
| Cardan shaft, junction (round 1) | 6.6 | 1.17 | 1.00 | 2.7 | 2.37 / 2.37 | 6.1 to 7.3 | **no**: 67.2 mm needed in 56.6 mm; US10 rated 17.2 N m at angle against 27.3 N m drive torque; canal opened 5.1 mm leaving 1.8 mm of lamina at T10; backlash 0.93 to 1.50 deg, 14 to 23 % of the range (C23) | 4 / 0 |
| Spiral tendons, junction | 6.6 | 1.17 | 1.00 | 2.7 | 2.37 / 2.37 | 6.1 to 7.3 | **no**: a full side bend with the pair held demands 12.4 deg of twist (C26) | 4 / 2 |
| **Single joint at T9/10 (recommended, decision for Joe)** | 7.1 | 2.11 | 2.63 | 7.1 | 6.04 / 2.29 | 5.6 to 6.8 | yes for this column (the pivot twists; a drive link is added) | 1 / 0 |
| Single joint at T10/11 | 7.1 | 2.15 | 2.73 | 0 | 6.48 / 2.37 | 5.6 to 6.8 | as above | 1 / 0 |
| Single joint at T11/12 | 7.1 | 2.58 | 5.46 | 0 | 6.17 / 1.13 | 5.6 to 6.8 | as above | 1 / 0 |
| Single joint at T12/L1 | 7.1 | 2.81 | 14.20 | 0 | 6.20 / 0.44 | 5.6 to 6.8 | as above | 1 / 0 |
| Base yaw (fallback) | 14.8 | 4.97 (ten joints; 1.76 over the nine levels only) | 9.25 (all at the base) | 0 | 15.1 / 1.6 (at the sacrum) | covers it | **yes**, apart from the bearing's moment rating (`unsourced`) | 8 / 0 |

Sources: `twist_tables.md` "Movement likeness" and "Ranking rows"; `twist.json` `options.<o>.service` (C22 to C27). The gait model's
lumbosacral twist peaks are 12.68 to 13.87 deg p95 and 7.49 to 8.01 deg median. Order on RMS, best first: spiral_full and
torque_shaft_full 0.00, Cardan T12/L1 1.15, junction Cardan and spiral 1.17, single joints T9/10 2.11, T10/11 2.15, T11/12 2.58, T12/L1
2.81, base yaw 4.97; max error the same order (base yaw 14.80). On largest-level ratio and step ratio base yaw (9.25) is ninth, ahead of
the single joint at T12/L1 (14.20); its 15.1 mm step is the largest in mm (`twist.json` `ranking.rows[].order_best_first`).

**What the T9/10 joint costs, against the base** (C25):

- It puts 7.1 deg at one level, 2.63 times T9/10 in vivo, with a 6.0 mm step under the skin (base: 15.1 mm at the sacrum).
- Rib 10 turns 7.1 deg (in vivo 2.7); with base yaw it does not turn at all.
- Every tendon crossing T9/10 kinks up to 19.1 deg and gains up to 1215 N. At the base no tendon crosses a twisting joint: the tendons
  close inside the column and its drive module, which turn together (`base_yaw.loads_on_bearing`). The rig settles whether the kink is
  acceptable.
- It needs a drive torque of 44.5 N m at T9/10 (about 37.6 N m at L2's carried preload).
- It covers less of the walking twist (7.1 against 14.8 deg): the gait model's twist needs a cap.

**What the base yaw fallback needs** (C27; `twist.json` `options.base_yaw`):

| Item | Value | Status |
|---|---|---|
| Loads on the bearing | 288 N axial (weight above); 142.7 N m forward bend; 65.6 N m side bend; 16.9 N m twist | from the data |
| Bearing | McMaster 2010N12 face-mount crossed-roller, 20 x 70 x 12 mm, 1700 / 1850 lbf (8.2 kN) (`hardware.md` S45, `fetch-summary`); the same row in `twist.json` and, since this revision, in `parts.json` (198.5 g) | **moment rating `unsourced`**; no price (C27, C38). The SKF 61806 thin ball bearing that `parts.json` named before is dropped: the twist loads were never stated against it (C27) |
| Room in the pelvis for the bearing and the turning drive module | not computed | Harmonia's job |
| The sheaf at the base | takes the whole 14.8 deg of twist at the base joint, outside the column | needs a twist allowance in the pelvis (Harmonia) |

A crossed-roller **bearing** is a bought rolling bearing. It is not the crossed-cylinder line-contact joint Joe ruled out.

**What the open junction gaps cost** (computed for the base yaw case; with the T9/10 joint the same applies to T10/11..T12/L1 and was
not recomputed). Built at in-vivo values, the junction can twist without the drive: the three junction levels reach
their facet stops at 6.58 N m, below the 16.9 N m twist load, so under that load the top of the column twists up to 6.6 deg each way that
the base drive did not command. The pivot's friction (2.77 N m per level, at 3853 N of squeeze) leaves a stick band up to 1.14 deg per
level, 42 % of a junction level's range, so where the twist lands is not repeatable (`twist_tables.md` "Family notes"; C26). If Joe
prefers control to likeness, build the junction facets at the 0.1 mm running fit too: the whole column then has 1.6 deg of undriven twist
each way (`base_yaw.undriven_slop_each_way_deg`). Decision for Joe (section 17, item 5).

## 11. Wiring sheaf

| Item | Value | Source |
|---|---|---|
| Route | Through the 13 mm bores of the centre tubes, on the bend axis, from the block to the S1 plate; through the 14 mm bores of every dome, cup and plate between them | C28 |
| Passage | 13.0 mm; 0.5 mm radial clearance for the 12 mm reference sheaf `[design]`. No liner fits; the tube bore is the liner: deburr and chamfer every tube mouth | C28 |
| Length change over the full range | 0.000 mm in every pose. The canal route would change 22.5 mm at full forward bend | C28 |
| Bend at each level | The sheaf bends by the level's angle at the pivot. At R 96 mm `[design]` the bore mouths must flare to 14.05 (T9/10) to 15.32 mm (L4/5) over 2.1 to 11.2 mm each side of the pivot. That is wider than the 14 mm dome and cup bores at the lumbar levels: the model places the flares | `sheaf_tables.md` w2 bore flare table |
| Tightest walls | Tube to canal 3.25 mm at T12 and L1; no wall under 3 mm | C16, C28 |
| Bottom exit | S1 has no straight bore: 16 mm of bone on the L5/S1 disc normal, then the line leaves S1's front face. The sheaf goes straight on along the disc normal (26.7 deg from vertical) and turns outside the bone: 106.1 mm of arc to horizontal-forward, 44.7 mm to straight down at R 96. Turning inside the bone would need R 17.9 | C1, C28 |
| Connectors | A 10 x 25 mm connector `[design]` fits inside no vertebra's centre passage. Connectors sit at the block end and the pelvis end. (The canal at L1 to L5 has room for one, but the sheaf is not in the canal) | C28 |
| Conflict with twist | With the recommended T9/10 joint the sheaf on the axis twists 7.1 deg over the 5.9 mm disc space (1.20 deg/mm; `twist_tables.md` "Single twist joint"); with the base yaw fallback none in the column, and the sheaf twists 14.8 deg at the base joint (section 10) | `sheaf_tables.md` w3 |

Consequence for service: the sheaf's end connectors do not pass a 13 mm bore, so taking a vertebra off the column means taking the
sheaf out first, with one end connector removed (section 13.3).

## 12. Walking lock and sensing

**Walking lock: unchanged from round 1** (frozen: no lock mechanism; sealed by hand; the base joint stays active) (C32).

| Item | Value | Source |
|---|---|---|
| Free levels | L3/4, L4/5, L5/S1: 12.6 deg of side bend each way and 33.2 deg forward against the gait's 8.92 deg p95 side-bend need. Two free levels give 6.9 deg, short | C32 |
| Sealed levels | T9/10 to L2/3, each by four clip-in gap blocks (front, back, left, right) that fill the stop gaps | round 1, unchanged |
| Lock moments in walking | 30.7 N m (p95) and 35.3 N m (max) at T9/10 for the pivot family | C32; `leadcheck_tables.md` section 1 |
| Block margins | 1.98 (p95), 1.91 (max); no lock needs a pull from the tendons | C20, C32 |
| Held stiffness sealed | 170.2 N m/deg forward-back, 46.9 N m/deg side | C14 |
| Nod in sealed walking | 0.97 deg against the 1.0 deg bar | C14 |
| Twist in walking | With the recommended T9/10 joint, 7.1 deg each way: about the human 7.2 to 7.65 deg (S12) but 5.6 to 6.8 deg short of the gait model's 12.68 to 13.87 deg p95, so the gait model's trunk twist needs a cap at 7.1 deg. The base yaw fallback covers it (14.8 deg) | C22, C25, C27 |

The drives stay powered while walking (round 1, unchanged). The gap blocks are not in the parts count (section 15).

**Sensing: unchanged from round 1.** Three encoders on the input shafts and an IMU on the block give the block's three angles. They do not
say where along the column the bend sits, and that moves the block about 45 mm per 10 deg (round 1 C8, holds; C2). Recommended, as round 1:
**a second IMU on L1**, which splits every angle into a junction part and a lumbar part. Add a yaw encoder on the base bearing's drive.

## 13. Building it in house

### 13.1 Custom parts

Joe's shop (`joe-review-of-round-1.md` section 4; adr-0021, adr-0022, adr-0024): the Shariff DMC2 Mini, not yet qualified; no lathe (soft
rule); 1 to 6 mm carbide end mills, 4 mm ball mills, 3 and 5 mm reamers; a 0 to 1 in micrometer, a pin set 1.725 to 6.025 mm, an
indicator; the Elegoo Neptune 4 Plus printing PLA and PETG; a vacuum pump; a drill press, an arbor press; hand tools. Until the mill is
qualified a design may assume position within ±0.05 mm in one setup and ±0.1 mm between setups, interpolated bores ±0.03 mm, faces flat
to 0.05 mm over 100 mm, Ra 1.6 µm on seats (adr-0024 D2). The review judged 0.02 to 0.04 mm realistic for the DMC2, unqualified.

| Part | Count | Process on Joe's equipment | Tightest tolerance it needs | Against what the process holds | Waits on |
|---|---|---|---|---|---|
| Printed vertebra T10 to L5 | 8 | FDM, PETG, Neptune 4 Plus | tube bore (16 mm slip fit on the tube) and tendon tube positions; values to set in the model from the 0.4 mm pair-mismatch budget (C12) | FDM tolerance on Joe's printer not measured | rm.v1-printing-qualified (adr-0021 D5b) |
| End plate | 18 | DMC2, 6061 plate 6 mm, milled both faces; cup seat pocket with its 1.5 mm rim | cup seat diameter where the margin is 0.0 to 0.2 mm (L1/2, L5/S1): no positive tolerance fits, so the model must create margin first | interpolated bore ±0.03 mm (adr-0024 D2) | rm.v1-dmc2-qualified (adr-0022 T1 to T4) |
| Dome | 9 | DMC2, 6061, convex sphere r 12 mm by 3D contouring with the 4 mm ball mill, bored 14 mm; milled with its plate or screwed to it | sphere form against the cup: not computed; set by the rig | position ±0.05 mm in one setup | adr-0022; the rig |
| Cup | 9 | DMC2, POM, concave sphere r 12 mm, 3 mm under the sphere, 1 mm lip, bored 14 mm, pre-tilted per level | as the dome; its outside to the plate's seat | as above | adr-0022; the rig (creep, wear, friction) |
| Ring | 9 | cast urethane, room-temperature cure in printed moulds, degassed with the vacuum pump | hardness and section: open (4.2) | PMC-790 90A: 20 min pot life allows degassing; its 65 C post-cure suits PETG moulds (HDT 69 to 75 C) and may not suit PLA. Simpact 85A's 4 min pot life is too short to degas (`materials.md` topic 3) | a ring sizing script; mould prints are non-functional (adr-0021 D5a, D5c) |
| Tube, cut to length | 8 | bought 16 x 13 mm 6061 tube (adr-0021 D2), cut and faced square on the DMC2 | end squareness: not computed | faces flat to 0.05 mm per 100 mm | adr-0022; the tube size is not confirmed in any fetched row (`hardware.md` topic 4) |
| Tube-mouth bush | up to 96 | milled 6061, or bought bushing if a standard size fits | bush seat in the print | - | size not sourced (5.4) |
| Stop pad backing | 9 spinous, 9 flexion anchors, 18 side anchors | milled 6061 plate | none tight | - | adr-0022 |
| Stop pad face, facet pads | 9 + 36 | cast urethane in printed moulds | 2 mm thickness | - | as the ring |
| Flexion and side straps | 9 + 18 | assembled from low-stretch cord and an adjuster, by hand | slack set to the gaps in section 7 | adjuster thread pitch | strap cord not sourced; design load 1.5 kN |
| Gap blocks | 4 per sealed level, 24 | FDM, PETG | fill the stop gap | - | rm.v1-printing-qualified |
| Block bottom plate, S1 anchor plate | 1 + 1 | DMC2, 6061 | tendon anchor positions as the vertebrae | position ±0.05 mm | adr-0022 |
| Stepped pulley (drive module) | 1 + side pulley | DMC2, 6061 | - | a 175 mm back pulley (2 x 87.7 mm) is wider than the 101.6 mm vise: it needs a fixture or table clamping (adr-0024 D7(a)) | outside this spec (drive module) |

Nothing is outsourced. Every custom part has a named process on Joe's equipment, with the qualification it waits on named; none has a
demonstrated route, so G1 is assessed from `parts.json` and this table, not demonstrated (C34). The ring has no section that meets its
stiffness (C39), so its row is open. The no-lathe rule holds: the dome and cup are milled spheres, the tube is bought.

### 13.2 Bought parts

| Part | Count | Indicative price | Source |
|---|---|---|---|
| 4 mm 7x19 316 stainless cable, cut to 343.4 mm per tendon plus the run to the drive | 6 tendons | no price sourced | `parts.json`, `materials.md` W2 |
| Threaded swage stud and locknut | 6 + 6 | no price sourced | `parts.json` |
| PTFE tube liner | 48 | no price sourced | `parts.json` |
| 6061 tube 16 x 13 mm | about 0.17 m (8 lengths) | no price sourced | `parts.json` |
| Spinous stop screws | 9 | no price sourced | `parts.json` |
| 6061 plate, POM stock, casting urethane | stock | no price sourced | |
| Base yaw bearing (fallback only; not needed with the recommended T9/10 joint) | 1 | McMaster 2010N12: no price sourced | `hardware.md` S45 (C27) |

No bought row in the column itself has a sourced price; the only sourced prices are catalogue rows in `hardware.md` (C31, C38).

### 13.3 Serviceability

| Question | Answer | Source |
|---|---|---|
| Bonded joints | **None.** The cup sits loose in its plate's seat behind the rim, held by the squeeze. The dome is milled with its plate or screwed to it. The tube is a slip fit in the print, held between its plates. The ring is captured between the plates by shape. No glue anywhere | C14, C35 (G3) |
| Grease | **None.** The cup runs dry; no grease cover is needed | 4.1 |
| Worst-placed wear part | The **POM cup at a mid-column level** (L1/2 or T12/L1): four vertebrae either side of it | |
| What comes off to replace that cup | The column comes out of the robot as a unit (counted for the base yaw fallback: 6 bearing bolts, 1 sheaf connector, 1 drive cable, per `base_yaw.service`, C35; not recounted for the T9/10 joint). On the bench: **all 6 tendons** de-tensioned and pulled out; the **sheaf** pulled out with one end connector off; then **4 vertebrae** slid off one end, with the flexion strap and 2 side straps opened at each of the **5 levels** crossed (15 straps) and the gap blocks removed. Each vertebra comes off with its tube, plates, dome or cup and ring loose | count from `parts.json` (arithmetic); C35 |
| One vertebra without unstringing | **No.** The tendon tubes are closed, so the column must be unstrung. Slotted tubes that let a tendon drop out sideways are an option, `not analysed` | |
| Time to restring and preload | Hours, not minutes (class only; not computed, not measured) | C35 |

### 13.4 Stringing, preloading and zeroing `[design]`

Tools: hex keys, spanners for the adjusters, the arbor press (swaging), feeler gauges and the pin set, a phone or tablet with a spectrum
analyser app, a luggage-type in-line scale.

1. **Prepare.** Fit each tube into its vertebra with the bushes and liners. Fit the end plates, domes and cups. Lay the rings on the cups.
2. **Stack on a jig.** Build a printed straight jig (a non-functional print, adr-0021 D5a) that holds the block's bottom plate and the S1
   plate at their neutral spacing and every vertebra at neutral. Stack S1 plate, L5 up to T10, block plate. Fit the facet pads.
3. **Thread the sheaf** through the tube bores before the tendons, with its block-end connector fitted after it emerges.
4. **Thread the tendons** from the drive end up through the S1 plate and every vertebra, two back, two front, one each side. Fit the
   swage studs at the block end (swaged on the arbor press with a matching die, die `unsourced`; or bought pre-swaged to length) and run
   the locknuts on loosely.
5. **Lock the drive shafts at their zero.** With no drive fitted, clamp the stepped pulley and side pulley (or a stand-in) at zero.
6. **Tension in steps, side pair first.** Bring both side tendons to 303 N, then the front pair to 1368 N and the back pair to 781 N
   (bench values, zero moment, section 6), in at least four rounds of a quarter each, alternating front and back so the jig is never
   loaded one way.
7. **Measure each tendon by pluck frequency** on a free span of known length between two fixed points (say 200 mm `[design]` between the
   S1 plate's exit and a fixed fairlead in the drive module). The ideal-string formula is T = 4 μ L² f² (`recalled, unsourced`; a short
   stiff cable reads high), with μ the cable's mass per metre: 0.061 kg/m for 4 mm 7x19 (`materials.md` W1, galvanized row; the stainless
   row is about the same). Per cable on a 200 mm span (arithmetic):

   | Group | Per cable, bench | Pluck frequency, bench | Per cable, standing | Pluck frequency, standing |
   |---|---|---|---|---|
   | Back (2 cables) | 390 N | 200 Hz | 441 N | 213 Hz |
   | Front (2 cables) | 684 N | 265 Hz | 650 N | 258 Hz |
   | Each side (1 cable) | 303 N | 176 Hz | 300 N | 175 Hz |

   Calibrate the pluck reading once against the in-line scale on a spare length of the same cable (in-line scale accuracy `unsourced`).
   A three-point gauge (Loos PT-1 fits 2.4 to 4 mm cable) reads 1x19 calibrations, not 7x19, so use it only to compare cables
   (`materials.md` topic 6).
8. **Lock the locknuts.** Remove the jig.
9. **Zero.** With the column upright and no load, check every level's angle against neutral (an angle gauge on the spinous tips, or the
   block and L1 IMUs). An unloaded level more than 0.3 deg `[design]` off neutral points to a ring, a cup seat or a tendon out of balance.
10. **Set the stops.** Set each flexion strap's slack, each spinous screw's gap and each side strap's slack to the values the model gives
    (section 7), with feeler gauges and the pin set.
11. **Check under the trunk.** With the trunk on it, the tensions should read the standing values above.
12. **Re-tension at 100 h**, then at the interval the rig sets (section 6).

## 14. Damping, shock, wobble and noise

**Finding: no joint family gives the column useful passive damping** (C29, C30). With the tendons taut, the cables hold 0.988 to 0.998
of the strain energy, so whatever damps in the joints barely matters. What that means for Freyja:

- **Shock passes straight through** for every family. Transmission from pelvis to block averaged over 9 to 25 Hz is 1.01 to 1.04 with the
  tendons taut; 1.02 for the pivot family (axial natural frequency 116 to 147 Hz). The urethane discs alone would give 1.33 to 1.66 but
  are bypassed by the taut cables (C29). The human reference (L3 over shank, 0.21 to 0.30) includes the heel pad, knee, hip and pelvis,
  so the column adds no attenuation of its own (C29). Shock must be taken out in the legs, feet and control.
- **The trunk's wobble must be damped by the drives.** The damping ratio is 0.005 to 0.007 (C30). For comparison, human trunk muscle
  damping would give 0.095 to 0.135 on this column's stiffness (`dynamics_tables.md`, S25).

Natural frequencies of the trunk on the held lead column (full solve, `dynamics_tables.md`; C30):

| Mode | f_n, Hz | Walking frequency it sits near (1.4 m/s: stride 1 Hz, step 2 Hz) | Flag |
|---|---|---|---|
| Pitch | 4.02 | 4 Hz: the step's second harmonic | **on a harmonic** |
| Roll | 2.71 | between 2 Hz (step) and 3 Hz (stride x3) | near; on the frozen-share stiffness roll is 3.82 Hz with a magnification of 10.2 at 4 Hz |
| Yaw | 0.68 (a lower bound: tendon twist only) | 1 Hz, the stride frequency | **near the stride frequency** |
| Axial | 146.6 | none | - |

Walking amplitude for the lead: 1.17 deg unsealed, 0.50 deg sealed (C30). The drives' own compliance (gearbox, belt, controller) is in
series and lowers every frequency here; with the T9/10 joint or the base yaw fallback the yaw mode is set partly by the twist drive,
not only the column. A controller that damps pitch
near 4 Hz and yaw near 1 Hz is the requirement this places on the drives.

Noise was not assessed (C37): no level, spectrum or impact energy was computed, and the rig plan has no noise test. The table is a
qualitative list of sources (`dynamics_tables.md` D12):

| Source | Mechanism | How to quiet it |
|---|---|---|
| Flexion strap reaching its length | the strap snaps taut and rings the printed vertebra | a strap with some elastic lead-in; the drive slows before the end of range |
| Spinous stop landing | screw head meets the pad: a click | a softer (80A) pad face, at the cost of a load-dependent stop angle; controller slow-down |
| Side strap reaching its length | as the flexion strap | as the flexion strap |
| Cables in tube liners | stick-slip at the mouths when tension changes slowly (squeak, tick) | PTFE liners with flared mouths; the preload keeps tensions away from zero |
| Tendon going slack and taut | a slack cable slaps its tube | the preload; at the carried preload a pair can go slack in large reversals (section 6) |
| Pivot | stick-slip of the cup at low sliding speed under constant squeeze (creak), most at slow bends and reversals | a lower-friction cup material; the ring in parallel damps the slip. Measured on the rig |
| Facet pads at the twist limit | printed surfaces knocking | urethane facet pads (in the parts list) |
| Drive and pulleys | outside the column | outside this spec |

## 15. Mass and parts

The lead weighs 0.858 kg in 208 parts of 54 kinds; round 1's crown column was 0.85 kg in 175 parts of 29 kinds, including its twist
shaft and a 150 g allowance (C31). The lead's count excludes the twist mechanism.

| Part | Count | Kinds | Mass, g | Made or bought | Process |
|---|---|---|---|---|---|
| Printed vertebrae T10 to L5 | 8 | 8 | 299.7 | made | printed |
| Tendons, 4 mm 7x19 (back 2, front 2, side 2) | 6 | 1 | 125.7 | bought | cut to length |
| Threaded swage stud and locknut | 12 | 2 | 60.0 | bought | |
| PTFE tube liners | 48 | 1 | 34.1 | bought | cut to length |
| Flexion straps | 9 | 1 | 13.5 | made | assembled |
| Side straps | 18 | 1 | 27.0 | made | assembled |
| Spinous stop screws | 9 | 1 | 18.0 | bought | |
| Spinous stop pads (urethane) | 9 | 1 | 4.5 | made | cast |
| Facet pads (urethane) | 36 | 1 | 10.8 | made | cast |
| Rings (urethane) | 9 | 9 | 46.3 | made | cast |
| Centre tubes 16 x 13 mm | 8 | 1 | 29.6 | bought | cut to length |
| End plates (at 3 mm) | 18 | 9 | 107.0 | made | milled aluminium |
| Domes | 9 | 9 | 34.6 | made | milled aluminium |
| Cups | 9 | 9 | 47.1 | made | milled POM |

Source: `parts_tables.md` "B_custom_core" (C31).

Not in the count, to add when the model sizes them: about +107 g for 6 mm plates (arithmetic, section 4.3); up to 96 tube-mouth bushes;
36 stop pad backings; 24 gap blocks; the block and S1 anchor plates; the T9/10 twist drive (not sized), or with the fallback the base yaw bearing (McMaster 2010N12 row, 198.5 g at a [design] fill of
0.6, `parts_tables.md` add-ons; C27). The custom parts by process: 54 cast, 27 milled aluminium, 9 milled POM, 8 printed, 27 assembled (C31).

## 16. What the 3D model must check

In this order. Each has the number that says pass.

1. **Regenerate the meshes** from the committed fit (`levels_note.md` section 1) and rerun `levels.py`. Pass: body centres within 1 mm of
   `spine_column.json` at T9 to L5, and every value in `levels.json` reproduced within 1 mm.
2. **Pivot fit with the metal rim, on the real outline.** Place each pivot (27 mm seat) on its disc centre. Pass: the seat lies inside the
   body section 3 mm inside the endplate at every level, with at least 0.5 mm `[design]` of print outside the rim. Expected to fail at 7
   of 9 levels on the disc centre (T9/10..L2/3 -0.25 to -2.00 mm; L5/S1 has no bone at the disc centre 3 mm in, +1.0 mm at 8 mm in;
   `ringfit.json` `pivot`, C39). Report the overlap; do not move the pivot without rerunning the lever layout.
3. **Tube walls.** Pass: at least 3.0 mm of print from the tube to the canal at T12 and L1 (3.25 mm expected) and everywhere else.
4. **Height stack.** Dome (12.7 to 15.4 mm), cup recess (7.2 to 9.8 mm), two 6 mm plates and the tube fit each vertebral body and disc
   space. Pass: no part breaks the body's top or bottom face outside the plate seat; at least 1.5 mm of print wall round every seat.
5. **Ring room.** Pass: a ring section that can give section 4.2's stiffness fits round the pivot at every level. Expected to fail at
   every level (C39; -0.2 to 0.1 mm of room beside the rim at T9/10 to T12/L1): report the room the model finds.
6. **Lever positions and bosses.** Pass: every tendon tube at its tabled lever within 0.2 mm `[design]`; every front and side boss inside
   memo 115's 10 mm allowance; back tubes behind the lamina or pillar and at least 12 mm short of the spinous tip.
7. **Stops act before the rim.** Pass: at every level and direction the strap or spinous stop engages before the dome reaches its cup rim,
   and each level stops within 0.3 deg of its range, one axis at a time, then in pairs (forward with side).
8. **Tendon paths.** Each tendon's length through every tube over the full range. Pass: front and back pair mismatch on the 0.57 pulley
   under 0.4 mm over the whole range (data: -0.36 to -0.02 mm, C12); travels within 2 mm of 60.5 mm (back) and 34.5 mm (front), side 14.5
   mm each way; every kink at a mouth inside its flare, flare at 50 mm radius inside the bush.
9. **Collisions.** At full range in every axis and pair: no contact other than the intended stops. Watch the front bosses of neighbours
   in forward bend at L2/3 to L5/S1 (bosses up to 10 mm), side bosses in side bend, and the spinous fills.
10. **Plate thickness.** Pass: the end plate with its real outline and cup seat stays under 184 MPa (yield / 1.5 on the recalled 276 MPa)
    at the 3110 N peak squeeze; 6 mm is the first cut.
11. **Sheaf route.** Pass: a 12 mm rod passes from the block through every tube, dome, cup and plate to the S1 plate at every pose with no
    bend under 96 mm radius; the bore flares (14.05 to 15.32 mm) fit inside the domes and cups; the bottom exit leaves S1's front face
    along the disc normal and turns outside the bone.
12. **Twist envelope.** Recommended: the T9/10 drive (link or cable pair) and its sweep through 7.1 deg each way; pass: no collision
    with the ribs, the block or the tendons' tubes. If the fallback is chosen, the base yaw bearing (20 x 70 x 12 mm candidate) under the sacral plate and the sweep of the column and drive module
    through 14.8 deg each way. Pass: no collision with the pelvis or body; report the volume for Harmonia.
13. **Envelope containment.** Pass: the column with bosses, straps, bushes and plates inside memo 115's column allowance and the body
    envelope.
14. **Loaded shape by eye.** Pose the column at the level angles of hang lean 60 and reach lean 45 from the full solve, beside the share
    pose. This is the check on whether the loaded bend looks human.

## 17. Still open

Each with a recommended answer and what settles it.

1. **The pivot.** Untested: POM creep, wear, friction and stick-slip under 9.6 MPa standing. Recommended: build it, on the one-level rig
   first. Settled by: the rig plan's creep (10^3 h), friction, wear and crush tests (`package/rig-plan.md`) (C10).
2. **G4 as written** (fail: a 4 mm printed wall fits only L3/4 and L4/5). With the 1.5 mm metal rim it fits on diameters, but on the
   real outline, centred on the disc centre, it fits only L3/4 and L4/5; at the best point (0.8 to 2.5 mm forward) it fits 8 of 9, with
   the lever ratio to restore and the S1 seat set deeper (C39). Open. Settled by: Joe's ruling on the rim and the pivot position, a
   lever-layout rerun around the moved pivot, then model check 2 (C10, C39).
3. **The ring.** Sized by `ringfit.py` (C39): no listed urethane ring gives the needed stiffness inside its strain limit at any level,
   circular or oval over the whole outline; at the junction the room beside the rim is -0.2 to 0.1 mm for 11.5 to 19.6 N m/deg. The
   evaluated alternatives fail: a smaller junction pivot breaks the 10 MPa pressure figure, springs or ties need 2.9 to 5.7 kN/mm and
   1.6 to 3.1 kN in sub-millimetre room, and a softer junction ring breaks the 1.0 deg walking nod bar. Open; no recommendation is made
   here, because each way out moves a lever that is Joe's: rescues (b), (c) and (d) at the top of this spec name them; none is in
   `docs/levers.md` yet. Elastic links between the posterior elements, outside the body outline, are not computed and are the next
   check. Settled by: Joe's choice of lever, then a rerun of the carried solve with a stiffness element that exists, then rig T2.
4. **G2's wording and the bound.** L2 fails G2 as written (C14). Rescue (a), Joe's lever: reword G2 from "no tendon slack inside the
   reversal bound" to "no lost motion at reversal" (dead band 0.000 deg at the carried 2782 N); G2 as written needs 4167 N and breaks the
   pivot's pressure limit (14.4 MPa standing against 10). Settled by: Joe, and the signed gait rerun on his PC
   (`package/pc-prompt-signed-gait.md`), which would shrink the bound (C5, C6, C14).
5. **Twist. Decision for Joe.** Recommended: a single twist joint at T9/10 for V1 (most humanlike of the options buildable today: RMS
   2.11 deg, largest level 2.63 x in vivo, 6.0 mm step), with the gait model's trunk twist capped at 7.1 deg each way. Fallback: base yaw,
   if the rig shows the 19.1 deg tendon kink is not acceptable or Joe wants the gait model's full range; base yaw is worst of the ten on
   likeness (RMS 4.97 deg) and is not recommended on Joe's ordering. The junction Cardan with T12/L1 stays named as the most humanlike
   option not buildable today. Joe also decides between likeness and control for the other junction gaps (open: up to 6.6 deg of
   undriven twist under the 16.9 N m load in the base yaw case; closed: 1.6 deg). Settled by: Joe; a rig check of the tendon kink at
   T9/10; for the fallback, the bearing's moment rating from a data sheet and Harmonia's room in the pelvis (C22 to C27).
6. **End plates.** Recommended: 6 mm `[design]`. Settled by: model check 10 with the real outline, and a 6061 stock entry with its
   specified minimum (adr-0021 D3(c)) (C16).
7. **Tube-mouth bushes and stop pad backings.** Sizes and materials not sourced. Recommended: milled 6061, or bought bushing if a standard
   size fits; at least 5.2 mm of bearing at a mouth; pad backings of at least 101 / 77 / 69 mm2. Settled by: the model and a bought-parts
   search (C17).
8. **Per-level stop gaps, fills, kinks and flares** for the new levers. Settled by: the model (sections 5.4 and 7).
9. **Retention.** POM creep and cable bedding-in `unsourced`; 614 N per 0.1 mm and 1658 N per 1 % cup creep. Recommended: re-tension at
   100 h, then as the rig says. Settled by: the rig (C18).
10. **Print material.** With the centre path, PETG carries no squeeze and is limited only by the mouths and pads, which bushes and metal
    pads fix. Recommended: PETG, after rm.v1-printing-qualified. Without the centre path PETG fails at every preload scored (C17). PA12-CF
    is not needed for this column; if wanted later it needs an enclosure, Elegoo's hardened nozzle kit and drying at 100 C for 8 h, none
    of which the Neptune 4 Plus has as shipped, and its compressive strength and creep are `unsourced` (C17).
11. **Synthetic tendons for Harmonia.** Smaller pulleys, but creep would unload the column. Settled by: a creep test on the rig (5.3).
12. **Check against an original data sheet before money or metal** (every sourced number this round is `fetch-summary`, C33):
    - 4 mm 7x19 316 breaking load 8.34 kN (S3i) and the 25 d bend rule;
    - PETG compressive yield across layers 22.5 MPa (P1), the 13.3 MPa short-term gate (P2), Romeijn 2022's creep law and the 2.56 MPa
      long-term figure derived from it (P6, flexural, extrapolated from 22 h tests);
    - Gallagher's urethane strain limits and compression set (U1);
    - POM friction 0.2 (Curbell, carried from round 1);
    - the base yaw bearing's rating, and its moment rating (`unsourced`);
    - the 16 x 13 mm 6061 tube as a stock size;
    - the cable's mass per metre used for the pluck check (0.061 kg/m, a galvanized row).
13. **Unsourced inputs to confirm:** Pearcy's lumbar forward and back split (sets the back ranges and so the ring's back stiffness and the
    spinous gaps); POM's long-term pressure limit (10 MPa) and creep; 6061 properties (recalled); urethane loss factor (recalled); cable
    bedding-in; connector sizes; every price.
14. **What this round did not cover:** falls; the neck; any actuator; combined-axis loads beyond the x1.12 cable check; dynamics with real
    drives in series; facet pad loads in twist; the rigid block's visibility (round 1's open check); the first moving level at T8/9 or
    T7/8 for this column (round 1's section 10 figures were for the crown and are not rerun).

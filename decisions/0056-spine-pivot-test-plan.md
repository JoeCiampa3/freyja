---
id: adr-0056
status: accepted
date: 2026-12-18
links: [adr-0021, adr-0022, adr-0024]
---
## Context

This record closes rm.v1-spine-pivot-plan. It fixes the article for the first physical spine test: one level, L4/5, of the round 3 column (dg-007, memo 124, `experiments/dg-007-spine-column-r3/package/spine-design-spec.md`, cited below as "spec"). It also fixes the tests run on that article, with each test's method, instrument and pass threshold. As with adr-0022, the thresholds are written before any part exists, so they cannot be tuned to what the part happens to do.

State of play, 2026-12-18:
- Joe accepted the round 3 column for V1 (2026-12-16 to 2026-12-18): a rigid T1 to T8 block with one twist joint at T8/9 (a pulled lever in `docs/levers.md`), and below it nine pivot levels, each an aluminium dome in a PET-P cup. The first prototype and this test have no sharing springs, and plate tabs are kept for adding them later. The final spine gets springs or something analogous, tested in the full-spine mockup (Joe, 2026-12-18).
- This test is a proof of concept for the joint, not for the column. It settles what every level shares and what is most likely to fail: the cup on bare aluminium (friction, creep, wear), one level held by its tendons (lost motion, stiffness, preload hold), the stops and the twist pads. How the column shares a bend between levels, its curve, the routing over nine levels and the column preload are for the complete spine bench (rm.v1-spine-bench), with its own plan, once this passes.
- Joe wants parts made and tested now. The spine is the first candidate because its volume is fixed whatever the body plan.
- The pivot is untested. Its friction, creep and wear figures come from maker summaries against a steel counterface, not anodised or bare aluminium (spec 4.2, C49, C70).
- The column preload of 940.9 / 1400 / 300 N was searched for a column with the stiffness ring, which does not fit. No preload has been searched for the column without it (spec 6, open item 3).
- Round 3's own test plan (`package/test-plan.md`, Stage 1) tested one pivot with a spring unit at L3/4. Joe has since left springs out of the first prototype and this test, so that stage is replaced here.
- A rig is not a functional part (adr-0021 D1), so the article may be cut before the DMC2 is qualified. Every number from a part cut before adr-0022 T0 to T4 pass is provisional, and the confirming runs are repeated on qualified parts.

Tags as in adr-0022: [design] is a value chosen here; [source: ...] is carried from a named file; [derived: ...] is computed from named inputs, with the computation shown.

## Decision

**D1 The level is L4/5** [design]. Reasons:
- Its seat sits where round 2 put it (moved 0 mm), with the largest margin of any level, 4.28 mm (spec 4.1). The cup tilt computed in round 2 therefore still applies, and the fit is not knife-edge. Five of nine seats have zero margin.
- Its seat (r_p 12.00 mm, rim 1.5 mm, seat OD 27.0 mm) is the same as at T10/11, L2/3, L3/4 and L5/S1, so one result covers five levels.
- It has the largest lumbar range: 12.74 forward, 1.96 back, 4.3 each side, in deg (spec 2). Wear and stop tests see the most motion there.
- It does not carry the worst pressure; L1/2 does. D4 raises the squeeze so that the L4/5 cup sees the worst level's pressures.

**D2 The article.** L4 and L5 as the 3D model draws them. Each part comes from its spec row; the Hephaestus CAD brief draws it.

| Part | Spec | Source |
|---|---|---|
| L4, L5 vertebrae | Printed from the fitted meshes, with spinous and transverse processes, facets, tendon tubes and bosses as drawn | spec 3, 14.1 |
| Dome with its end plate | 6061-T6, sphere r_p 12.00 mm, 14 mm bore, 5 mm plate, on L4's lower end plate | spec 4.1, 4.3 |
| Cup | PET-P (Ertalyte TX), rim 1.5 mm, seat OD 27.0 mm, cut to the measured dome so that 0 <= dr <= 0.110 mm | spec 4.2, 14.3 |
| Centre tubes | 6061-T6 16 x 13 mm, tube length left 8.00 mm (L4) and 8.70 mm (L5) | spec 4.3 |
| End plates | 6061-T6, 5 mm, with the front and back tabs reserved for a later sharing element | spec 4.3, 8.3 |
| Tendons | Six 4 mm 7x19 AISI 316, swaged. Back pair 9 mm either side of the mid-line on a 48.80 mm lever; front pair on 27.82 mm; one each side on 31.30 mm | spec 5.1, 5.2 |
| Mouth bushes and liners | Flanged plain bush 6 x 8 x 5, flange 12 x 1; PTFE liner 6 x 4.5 | spec 5.4 |
| Stops | UHMW-PE (TIVAR 1000) pads on 6061 backings: flexion strap anchor 13.2 dia x 2.0, spinous 11.2 x 2.0, side strap anchors 10.5 x 1.5 | spec 7 |
| Facet anti-twist | UHMW pad on a 6061 backing each side, at least 6.70 mm square (the BOM carries 10 x 10 x 2), design play 0.13 deg each way | spec 4.4 |

The four L4/5 items the spec leaves open are settled in CAD before cutting. Each settlement is a bench deviation, recorded in the brief, and not a change to the column design:
- the spinous pads overlap the back bosses by 2.1 mm in plan, so they are separated in height (spec 7, check 10);
- the back left and right mouths have no room for the flare (kinks 13.4 and 13.8 deg, spec 5.4), so they are built as drawn and inspected under D6 B6;
- the L4 bosses stand 17.7 mm (front), 14.2 (side) and 11.7 (back) outside the bone, against a 10 mm allowance. Skin clearance is not a bench criterion, so they are built as drawn (spec 5.2);
- the cup pocket depth tolerance is +/-0.05 mm (spec 14.3, open item 8), a placeholder until the DMC2 qualification gives the machine's own numbers (Joe, 2026-12-18). Parts may be cut before then, as Context says.

**D3 The fixture** [design]:
- L5 is bolted through an adapter on its lower end plate to a base plate on a 5 kN load cell, which reads the squeeze.
- L4's upper end plate carries a 250 mm lever with a weight hanger. The lever can be turned for forward and back, for each side, and for twist about the level's twist axis.
- The six tendons run from swaged terminals under L5 to M6 adjusters above L4. Each tendon is tensioned by its adjuster and read on an in-line tension scale.
- A dial indicator on a height stand reads the lever at 250 mm: one count of 0.0001 in is 0.0006 deg [derived: atan(0.00254 / 250)].
- For phase A only, the tendons are slack and a centre tie replaces them: a steel wire rope through the 14 mm bore, tensioned through a disc-spring stack. Like the sheaf, the rope passes the pivot centre, so its length does not change with bend. The CAD brief checks that it clears the bore over the range.
- With fixed adjusters, the article stands for the column with its drive held, which is the walking-lock state.

**D4 Loads.** The squeeze and pressure figures come from round 2's pivot function (`leadcheck.pivot_level`): standing pressure is the squeeze over the contact area, and peak pressure is the peak load over the area left at full tilt.

| Load | Value | Basis |
|---|---|---|
| Standing squeeze | 2941 N, cup at 10.19 MPa | [source: spec 4.1, 6] |
| Creep squeeze | 3330 N, cup at 11.53 MPa, the column's worst standing pressure (L1/2) | [derived: area 2941 / 10.19 = 288.6 mm2; 11.53 x 288.6 = 3328 N] |
| Peak squeeze at full forward tilt | 4040 N, cup at 18.15 MPa, the column's worst peak without springs | [derived: full-tilt area 3269 / 14.69 = 222.5 mm2; 18.15 x 222.5 = 4038 N; 18.15 from spec 4.1 (C62, C63)] |
| Tendon preload | 470.5 N on each back tendon, 700 N on each front tendon, 300 N on each side tendon | [derived: spec 6 back / front / side 940.9 / 1400 / 300 N, squeeze = back + front + 2 x side = 2941 N, so back and front are pair totals] |

**D5 Before any test counts.**
- (a) Dome and cup are measured (adr-0022 D9 instruments) at 20 °C as in adr-0022 D3 (b). The measured dr is between 0 and 0.110 mm.
- (b) The CAD brief has written into this record, under Amendments, the predictions D6 tests against: the bench level's forward-back and side stiffness and the moment at which a tendon first goes slack, each at 0.75, 1.0 and 1.25 x the D4 preload; the 7-day preload loss; the cup wall thickness under the dome; r_p f_zone, the friction radius, and the A1 moment it gives at mu 0.15 and 0.22; and the article's CAD mass. rm.v1-spine-pivot-benchmark compares these predictions with the measurements.
- (c) Joe has accepted this record with those predictions in it. Accepting it before then would leave D6 B2 without a threshold.

**D6 Tests.** Phase A is the pivot alone on the centre tie; phase B is the level as designed, on its tendons; phase C is wear. They run in that order, and phase C starts only once A and B pass.

| Test | Method | Pass |
|---|---|---|
| A1 Friction | At 2941 N, a moment-angle loop on the lever, weights in steps, both directions, forward-back and side; record breakaway and sliding moment. mu = M / (N x r_p f_zone) | Sliding mu at most 0.22 [source: PET-P on steel, top of the maker range, `materials.json`, fetch-summary]. Expected 11.0 to 16.2 N m at mu 0.15 to 0.22 [derived: r_p f_zone 24.99 mm at L4/5, Amendments 2026-12-18 and 2026-12-19; was 13.6 to 20.0 from 30.9 mm, T9/10's radius] |
| A2 Creep | Tie at 3330 N for 7 days, indoors at a logged 18 to 25 °C [design]; L4-to-L5 height on the indicator and squeeze on the load cell at 1, 24 and 168 h | A power-law fit of the 1 to 168 h strain of the cup wall stays under 1 % at 10^4 h [source: `materials.json` criteria.long_term]. The squeeze loss is reported |
| A3 Peak | Lever at the forward stop, tie at 4040 N for 1 h, then unload and wait 1 h | Permanent set at most 0.01 mm on the indicator [design]; no crack, extrusion or rim mark |
| B1 Preload | The tendons set to D4, the centre tie removed; per-tendon tension and total squeeze recorded | Squeeze 2941 N +/-5 % [design]. This is a setup condition, not a capability |
| B2 Stiffness and lost motion | Moment 0, +M, -M, +M in 10 steps a side, to 0.8 x the stop moment, forward-back and side, at 0.75, 1.0 and 1.25 x the D4 preload [design] | Lost motion at reversal under 0.05 deg [source: round 3 `springs.json` constants.g2_jump_floor_deg]. Stiffness and slack onset within +/-20 % of the D5 (b) predictions [design] |
| B3 Stops | Drive to each stop (forward, back, each side) and load the stop to its spec force (flexion strap anchor 1428 N, spinous 1031, side strap anchor 915), 100 times | Each stop within 0.3 deg of its V1 range (spec check 11); the dome never touches the rim (witness film); pad set at most 0.1 deg after 100 hits [design, as round 3's twist stop] |
| B4 Twist play | Torque arm about the twist axis to +/-20.3 N m, the factored facet moment [derived: 472 N x 43.1 mm, spec 4.4] | Play each way at most 0.20 deg, the largest per-level design play in the column [design]. Design play is 0.13 |
| B5 Preload hold | D4 preload for 7 days at a logged 18 to 25 °C; squeeze at 1, 24 and 168 h | Squeeze loss under 10 % at 7 days [source: round 3 `test-plan.md` Stage 1, design] |
| B6 Routing | After B2 to B5, inspect each tendon, liner and bush mouth, the back L and R mouths most of all | Report only: wear marks, broken wires, bush deformation |
| C1 Wear | Motor crank, +/-3 deg forward-back at 1 Hz on the tendons at the D4 preload, 10^6 cycles (278 h); height and squeeze logged daily; re-tension at 10 % loss, counted | Wear rate at most 16.1 um per 10^6 cycles after subtracting the A2 creep fit [source: `materials.json`, derived from fetch-summary, steel counterface]. Report the cycles between re-tensions (the service interval) |
| C2 Noise | Phone at 0.3 m through C1 and B2 | No stick-slip squeak or tick at reversal above background [source: round 3 Stage 1] |

**D7 Failure** (as adr-0022 D2):
- (a) A failed test is diagnosed and fixed, then rerun in full. A test has at most three attempts.
- (b) A threshold here never moves once the first article part is cut.
- (c) What a third failure sends back:
  - friction to the cup material (bearing PEEK next, spec 4.2) or the dome finish;
  - creep or peak set to a larger seat or to PEEK;
  - lost motion or slack onset to the tendon anchors and the preload search (spec open item 3);
  - stops to the pad size;
  - twist play to the facet pads;
  - preload loss to the re-tension interval and the swage terminals;
  - wear to the cup material or the dome finish.

**D8 Records** (as adr-0022 D3 (c)). One record per session, `bench/spine-pivot/<date>-<test>.md`, until a bench record format exists. Each holds: the temperatures, the instruments and their reference checks, the attempt number, each measured value against its threshold, and pass or fail with what changed before any rerun. The results go into a memo with this record's thresholds beside them (rm.v1-spine-pivot-tested).

**D9 Instruments.** On hand, or bought under adr-0022 D9: calipers, the 0.0001 in dial indicator, a height stand, a granite plate, 1-2-3 blocks, micrometers and telescoping gauges. To buy under this record, and nothing more:
- a 5 kN compression load cell with readout;
- an in-line tension scale of at least 1 kN;
- weights and a hanger, to about 40 kg;
- a room thermometer;
- for phase C only, a small gear motor and crank.

## Consequences

- rm.v1-spine-pivot-plan closes when this record is accepted. rm.v1-spine-pivot-built (the article and fixture) and rm.v1-spine-pivot-tested (D6, D8) have their scope.
- A Hephaestus CAD brief comes next: L4, L5 and the fixture, the D2 deviations, and the D5 (b) predictions written into this record.
- The measured mu, creep, stiffness and wear replace the fetch-summary figures in the column model, and B2's stiffness at three preloads feeds the preload search the column still needs (spec open item 3).
- Finding: round 3's `test-plan.md` gives the expected friction as 5.3 to 7.8 N m at mu 0.15 to 0.22. That is mu x N x r_p without the contact-zone factor, which the same package applies elsewhere (2.575 at r_p 12, `spring_fit3.friction_band`). The expected moment is 13.6 to 20.0 N m. A1 therefore passes on mu, not on a moment.
- Joe's calls, 2026-12-18:
  - the level is L4/5, as a proof of concept for the joint (Context);
  - one bare 6061 dome. Anodising is out of scope until the design is locked: too expensive to source now. A1 is therefore the first friction figure for PET-P on bare aluminium;
  - the cup pocket depth band of +/-0.05 mm stands as a placeholder (D2);
  - phase C's motor fixture is designed after A and B pass.
- This record is accepted once the D5 (b) predictions are in it.

## Rejected options, and why each one died

- *Round 3's Stage 1: one pivot and a spring unit at L3/4.* Joe left springs out of the first prototype (2026-12-16); they belong in the full-spine mockup (2026-12-18).
- *Two domes, bare and hard-anodised.* Anodising is too expensive to source before the design is locked (Joe, 2026-12-18).
- *Printed stubs instead of the real vertebrae.* They test the cup but not the stops, facets, bosses or tendon routing, which are what the CAD must get right.
- *Three levels first.* Joe set one level first (2026-12-15), and a three-level rig needs the sharing element, which is still open.
- *L1/2, the worst pressure.* Its seat is moved 1.75 mm with a 0.23 mm margin at r_p 11.5, a geometry no other level shares. Raising the squeeze at L4/5 (D4) reaches its pressures.
- *Passing friction on a moment.* The expected moment depends on a contact-zone factor that two round 3 files disagree on. mu is the material property.
- *Wear over 10^5 cycles.* The predicted 1.6 um is under one indicator count (2.5 um).
- *Thresholds equal to the model's numbers.* A prediction is not a tolerance. The +/-20 % band is set here, before the part exists.

## Amendments

- 2026-12-18. Predictions for D5 (b), from `data/spine_bench/l45_predictions.json` (spine pivot CAD brief 1, T3; memo 133). Written by Code; the record stays proposed and no D6 threshold is changed. Every value carries its tag; the models are stated in that file. The rope modulus is 47.5 GPa (round 2 `targets.json` `cable.steel_7x19.e_rope_gpa`, a reseller page at fetch-summary, not EN 12385 or a maker sheet): `unsourced`, so each stiffness is also given at 0.7 and 1.3 times it.

  | Prediction | 0.75 x D4 | 1.0 x D4 | 1.25 x D4 | Tag |
  |---|---|---|---|---|
  | Forward-back stiffness about the pivot, stops not touching (N m/deg) | 1281.4 | 1281.3 (897 to 1666 at 0.7 to 1.3 x modulus) | 1281.3 | [derived: rope only, rigid seats, frictionless tubes; unsourced modulus] |
  | Side stiffness (N m/deg) | 377.3 | 377.3 (264 to 491) | 377.3 | same |
  | First slack, forward: tendon, angle, moment | front_R, 0.129 deg, 170.4 N m | front_R, 0.172 deg, 227.2 N m | front_R, 0.215 deg, 284.0 N m | [derived] |
  | First slack, back | back_L, 0.033 deg, 36.5 N m | back_L, 0.043 deg, 48.6 N m | back_L, 0.054 deg, 60.8 N m | [derived] |
  | First slack, side right / left | side_R / side_L, 0.044 deg, 16.6 N m | 0.059 deg, 22.1 / 22.2 N m | 0.073 deg, 27.6 / 27.7 N m | [derived] |
  | Holding moment at the layout's neutral, forward-back (N m) | 5.25 | 7.00 | 8.74 | [derived: the back and front preloads' levers do not balance; the level rests 0.005 deg into extension] |

  | Prediction | Value | Tag |
  |---|---|---|
  | 7-day preload loss | at most 30.3 % of the squeeze (892 N; 23.0 to 36.6 % at 0.7 to 1.3 x modulus); 20.6 % with POM-C's creep exponent, borrowed | [design]: no sourced PET-P creep curve exists; the bound is materials.json's long-term criterion (1 % total strain at 15.07 MPa, 10^4 h) scaled linearly to 10.19 MPa, minus the elastic 0.31 %, over the cup's 5.37 mm harmonic-mean thickness, given back through the tendon (60 700 N/mm) and cup (177 400 N/mm) loop |
  | Cup wall under the dome | 3.00 mm along the bore axis at the bore edge (3.69 mm along the sphere's normal), 10.97 mm at the rim | [derived: layout pivot] |
  | r_p f_zone, the friction radius | 24.99 mm (f_zone 2.0827 at r_p 12, bore 14, tilt need 8.52 deg) | [derived: round 2 `leadcheck.pivot_level` at the laid-out geometry] |
  | A1 moment at the standing squeeze 2941 N | 11.03 N m at mu 0.15, 16.17 N m at mu 0.22 | [derived: mu x squeeze x r_p f_zone] |
  | The article's CAD mass | not yet: it waits for the solids (Part B) | - |

  Findings against this record: the expected 30.9 mm and 13.6 to 20.0 N m (Consequences) are 14 mm x 2.2072, round 2's chosen r_p 14 at T9/10, which `spring_fit3.friction_band` carries through `leadcheck.pivot_friction_params`; at the laid-out r_p 12 the level's radius is 24.99 mm, and a moment read with 30.9 mm gives a mu 19 % low. The loss bound exceeds B5's 10 %. Both are for Joe (memo 133).

- 2026-12-19. Joe's calls on memo 133 (decisions a to e). Written by Code; the record stays proposed, and accepting it under D5 (c) is Joe's.
  - A1: the expected moment is 11.0 to 16.2 N m, from r_p f_zone 24.99 mm (the D6 row is updated). A1 still passes on mu. The friction radius differs between levels (f_zone 2.0827 at L4/5, 2.3465 at T9/10, both at r_p 12), so each mu the bench measures is logged with its level's r_p f_zone, and the column model carries friction per level or per group of levels with one seat, not one figure for the column.
  - B2: the stiffness and slack-onset check does not count until the series compliance has been measured in phase B (tendon stretch against load, seat to seat) and the D5 (b) stiffness has been predicted again with it. The +/-20 % band is unchanged. Until then the rope-only figures above are upper bounds. Lost motion under 0.05 deg counts as written.
  - B5: the 10 % threshold counts only against a sourced compressive creep curve for Ertalyte TX (ISO 899), or failing that one for a similar PET-P grade. Without either, B5 runs as a measurement with no predicted pass. Search on 2026-12-19: the maker's current datasheets for Ertalyte TX FG and TX give no creep figure, only ISO 604 compressive stress at 1 / 2 / 5 % strain (31 / 60 / 102 MPa). A third-party listing of Quadrant's Ertalyte TX gives a 1000 h tensile creep modulus of 23.0 MPa (ISO 899-1) with no stress or temperature, which is unusable. No public compressive curve was found. The next step is to ask the maker (Mitsubishi Chemical Advanced Materials) for it (memo 133b).
  - D2 spinous pads: the 7.0 x 14.03 mm UHMW pad (the round pad's area, 1031 N), with both stacks 4.75 mm lower, is accepted at 0.96 mm least clearance, against the 1 mm rule (missed by 0.04 and 0.02 mm). It replaces D2's "separated in height", which fails at L4/5.
  - The bench document "Freyja L45 Bench" was rebuilt with `fy cad bench` (214 parameters, the cup pre-tilt included) and saved by Joe.

- 2026-12-19, after acceptance. Joe's call on B5 (memo 133b): B5 runs as a measurement. Joe has asked the maker for Ertalyte TX's compressive creep data, and the answer may take days or never come. Until a sourced curve is written in here, the placeholder holds:
  - B5 has no pass or fail. Its result is the measured squeeze loss at 1, 24 and 168 h, reported against the D5 (b) bound: at most 30.3 % at 7 days (23.0 to 36.6 % over the modulus band), or 20.6 % with POM-C's borrowed creep exponent, both [design].
  - The 10 % in the D6 row is not applied, and it is not dropped. If a sourced curve arrives, Code predicts the loss again from it and writes the prediction in here, and the row's 10 % (or a threshold Joe sets from the new prediction) counts from then on. A B5 run made before then stays a measurement.
  - The measured 1 to 168 h loss is fitted as a power law, like A2's strain, and reported beside A2. Together they give the first PET-P on bare aluminium creep figure the column model can use (Consequences).
  - Nothing else in D6 waits on the maker.

- 2026-12-25. Cable positions: Joe decided on 2026-12-23 (memo 144) to replace D2's L4/5 tendon positions. adr-0064 (proposed, PR 178) carries the new ones and takes effect here when Joe accepts it: back pair 13 mm either side on a 41.25 mm lever, front pair on 20.21 mm, one each side on 29.30 mm, bosses up to 12 mm outside the bone. It also changes the phase B squeeze and back preload (D4, D6 B1). The D5 (b) tendon predictions above, `data/spine_bench/l45_layout.json`, `l45_predictions.json` and `l45_build.md` still use the old positions, so no phase B cable part, bush seat or tendon tube is cut from them. Phase A runs on the centre tie and is not affected.

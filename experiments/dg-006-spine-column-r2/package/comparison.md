# dg-006 comparison: the column candidates against the scoring vector

This file sets the five column candidates against the ticket's hard gates and its scoring vector, in Joe's order (movement first). The vector is never collapsed into one score: each row stands alone, and the last column only names the best value on that row.

Headline. No column passes the ticket's hard gates as written. K, round 1's crown, is disproven under preload (C11). L2, the in-house bored pivot with a urethane ring and a metal centre path, remains only the least-bad route. L1, the keyed urethane disc with the same metal centre path, is the runner-up. At its carried preload L2 fails four gates as written: G2, G4, G5 core_plate and G5 print_remaining (C14). L2 is not ready to be modelled as the spec'd design: its per-level stiffness element, the ring, has no design that fits (C39), so its nod-bar passes rest on a stiffness no listed urethane gives in the room, and its pivot does not fit the real outline at 7 of 9 levels (C39). The rescues, each a lever that is Joe's to pull and none pulled here (spec, top section): (a) G2 reworded to "no lost motion at reversal" (dead band 0.000 deg), and the signed gait rerun would shrink the bound; (b) the junction's humanlike share target relaxed (at half junction stiffness the walking nod is 1.22 deg against 1.0); (c) the per-level stiffness moved outside the outline (posterior-element springs or links, not computed) or to springs or ties (2878 to 5723 N/mm, 1.6 to 3.1 kN each); (d) the frozen "printed vertebrae in V1" relaxed at the end plates, or a local metal rim, and the 1:1 outline and wall rule for the pivot (disc-centre margins -0.25 to -2.00 mm at T9/10..L2/3, -13.5 mm at L5/S1).

Three numbers separate L2 from L1:

| What | L2 | L1 | Bar or reference |
|---|---|---|---|
| Nod at the governing load, at each column's own preload (upright) | -0.53 deg | 8.41 deg | 3.0 deg `[design]` (C14, C15) |
| Squeeze needed to meet the nod bars, against what the column's own parts tolerate | meets every nod bar at 2782 N standing only if each level's ring gives its target stiffness, which no listed ring does in the room (C39); pivot 9.6 MPa standing, 14.0 MPa at the full-solve peak of 3110 N (r_p 12), against a 10 MPa limit (limit unsourced) | meets no nod bar at any preload on the grid; disc strain caps the reversal bound at 20 N m (1812 N standing, nod 7.53 deg); at the 3696 N needed for the 85.8 N m bound the disc is 1.84 times its static strain limit | (C8, C10, C14, C15) |
| Held stiffness forward and back, walking lock open | 40.5 N m/deg | 7.4 N m/deg | trunk wobble in walking: 1.17 deg (L2) against 14.6 deg (L1) (C14, C15, C30) |

Terms used below. Nod is the block's rotation under load with the drive shafts held. Dead band is rotation at a load reversal with no restoring moment. Hysteresis is rotation lost to friction at a reversal. The reversal bound is the walking moment through which no bend tendon may go slack; G2 as written uses plus and minus the p95 stride peak, 85.8 N m forward and back and 30.55 N m sideways (C5). Carried preload is the preload each column is sized at in `leadcheck.json` `carried` (C14, C15). Sealed means the walking lock holds T9/10 to L2/3 and leaves L3/4, L4/5 and L5/S1 free (C32).

## 1. Hard gates

Pass or fail, with the number behind it. K, D_unbonded and B are shown at their design points, which are sized to G2 as written at 85.8 N m. L1 and L2 are shown at their carried preloads, and G2 is also shown as written.

| Gate | K (crown) | D_unbonded | L1 (D_keyed_core) | B (catalogue pivot) | L2 (B_custom_core) |
|---|---|---|---|---|---|
| Standing squeeze at the point shown | 4684 N | 3696 N | 1683 N | 4010 N | 2782 N |
| G1 in house | open: 17-4 PH needs H900 ageing in a controlled oven with a thermocouple, which the shop lacks (review section 3); route not rechecked this round | pass: discs cast at room temperature in printed moulds | pass, assessed, not demonstrated (hand-written note in `leadcheck.json`): discs cast; plates milled on the DMC2 (waits on adr-0022) | pass: bought pivot | pass, assessed, not demonstrated (hand-written note in `leadcheck.json`): dome, cup and plates milled on the DMC2 (waits on adr-0022); ring cast, but no ring design fits (C39); D6 tolerance table not done |
| G2 at the carried preload | pass with a rigid loop (lowest walking tension 38 N), but a sprung take-up leaves a 2.05 deg dead band (C11) | pass (lowest walking tension 32 N) | fail as written: sized to 41.4 N m only; first slack at 30.0 to 42.8 N m forward and back and 21.4 to 23.0 N m sideways; dead band 0.37 deg sealed, frictionless (C6, C15) | pass (lowest walking tension 27 N) | fail as written: a tendon goes slack at 57.1 to 71.4 N m forward and back and 22.9 to 24.4 N m sideways, inside the bound; dead band 0.000 deg; passes the hold_pitch p95 reading (C6, C14) |
| G2 as written at plus and minus 85.8 N m | pass at 4684 N | pass at 3696 N | pass at 3696 N, then G5 disc strain fails at 1.84 (C15) | pass at 4010 N | pass at 4167 N, then G5 pivot pressure fails: 14.4 MPa standing against 10 |
| G3 no bonded per-level assembly | pass: glue only on the grease side of a loose cover | pass | pass, assessed, not demonstrated: keyed, no glue | pass | pass, assessed, not demonstrated: loose dome and cup |
| G4 fit | pass (levers in their windows) | fail: L2/3 needs a 19.6 mm disc in 18.3 mm of space (C7) | pass | fail: needs 32 to 50 mm outside diameter against 27.0 to 36.5 mm inscribed (C9) | fail: with a 4 mm printed wall r_p 12 fits only L3/4 and L4/5; with a 1.5 mm metal rim it fits all 9 levels on inscribed diameters, 0.0 mm margin at L1/2, but on the real outline at the solve's bend axis 7 of 9 levels fail (worst -2.0 mm at L1/2 and -13.5 mm at S1); at the inscribed centre 5 of 9 pass, worst -2.75 mm (C10, C39) |
| G5 cables (x1.12 corner, need 4.0) | fail: 1.56 with 2 x 4 mm, 3.3 with 3 x 4 mm (C11) | pass: 4.20 | pass: 4.19 | pass: 6.00 | pass: 6.05 (C19) |
| G5 print (long-term 2.56 MPa standing, 13.3 MPa peak) | fail: 10.4 standing, 24.9 peak | fail: 15.5 standing, 15.5 peak | fail: tube mouth 1.53 standing passes; stop pad 26.5 transient fails (C17) | fail: 9.6 standing; 9.9 peak passes | fail: tube mouth 3.32 standing; stop pad 26.9 transient (C17) |
| G5 contact, pivot or disc strain | crown contact not recomputed this round (round 1's figures stand) | fail: worst disc strain miss 1.15 at L4/5 (C7) | pass at 1683 N: worst static 0.84 of the limit; fail at 3696 N: 1.84 (C8, C15) | not a contact check; see rating | pass: r_p 12 at 9.6 MPa standing against 10, 13.97 MPa peak against 66.7 (limits unsourced) (C10) |
| G5 joint or bearing rating | no bought joint | no bought joint | no bought joint | pass: INA GE15-AX margin 19.8 at peak (C9) | custom pivot, untested: creep, wear, stick-slip and crush unknown (C10) |
| G5 metal end plate (6061, Kirchhoff, yield / 1.5) | no core | no core | fail: 322 MPa; 3.24 mm plate needed, 3 mm used (C16) | no core | fail: 584 MPa; 4.36 mm plate needed, 3 mm used (C16) |

Concept fails and detail fails. A concept fail cannot be removed by resizing a part inside the family; a detail fail is a first-cut dimension the claims show how to change.

- Concept fails. K's cable factor: the crown's rolling makes the pair mismatch depend on pose, so no pulley keeps a rigid loop matched, and a take-up is lost motion (C11). D_unbonded's disc strain and fit: no option in the whole option space passes at 4 levels (C7). B's catalogue fit: no bought pivot fits any level (C9). L1's disc strain at the 85.8 N m bound and its three nod bars (C8, C15).
- Detail fails. The 3 mm end plates on both carried columns: 4.36 mm (L2) and 3.24 mm (L1) clear yield at peak (C16). The print loads left with the core: L2 needs a 5.2 mm tube-mouth length to bring the mouth to 2.56 MPa, and the stop pads are a 50 mm2 `[design]` first cut that runs 2.0 times over (C17); a larger pad or a metal bush under it is a detail change that no script has checked. L2's G4: the 1.5 mm metal rim fits all 9 levels on diameters, but the gate rule was not changed for it (C10), and on the real outline it fails at 7 of 9 levels on the bend axis (C39). L2's ring: no ring of any listed urethane meets its level's stiffness within strain in the room at any level; the best gives 0.00 to 0.26 of the target on a circle and 0.02 to 0.48 on the oval footprint; this is open (C39).
- Gate definition, for Joe. L2 at its carried preload lets a tendon go slack at 57.1 to 71.4 N m, inside the 85.8 N m bound, so it fails G2 as written; `leadcheck.json` now records it as a fail (C14). Its dead band stays 0.000 deg because the pivot is fixed. A slack tendon on a fixed pivot costs stiffness (the one-slack to taut ratio is 0.17 to 0.20), not position (C6). If Joe rewords G2 to "no lost motion", L2 passes; as worded, it fails. That rewording is a lever that is Joe's to pull (rescue (a) in the headline); this package does not pull it.

## 2. The joint, the vector in Joe's order

Values at each column's carried preload (L1, L2) or design point (K, D_unbonded, B). "Round 1" is round 1's K2b, as quoted in `leadcheck.json` `carried.round1_k2b`. "Others" gives D_unbonded and B only where a script wrote a number for them.

| Row | K | L1 | L2 | Round 1 (K2b) | Others | Best |
|---|---|---|---|---|---|---|
| m1 worst level error, unloaded | not computed | 1.32 deg | 0.06 deg | not computed | not computed | L2 |
| m1 worst level error, in record 0049's holds | 3.48 deg | 8.50 deg | 3.06 deg (hang lean 60, L5/S1) | 4.7 deg | D_unbonded 8.95, B 3.08 deg | L2 |
| m2 largest jump between neighbouring levels | 3.22 deg | 3.71 deg | 2.37 deg | not computed | D_unbonded 8.30, B 2.40 deg | L2 |
| m2 in-vivo jump for reference | not computed | not computed | not computed | not computed | - | - |
| m4 range forward / back / side | 57.1 / 20.4 / 31.4 deg, the in-vivo targets, for every family: stops are placed at the targets (C2, carryover.md C28 row) | same | same | same | same | equal |
| m5 nod at the governing load, upright / mid-range | -0.37 / 2.35 deg | 8.41 / 4.49 deg | -0.53 / -0.39 deg | 2.0 to 2.4 deg (one-sided tendons) | D_unbonded -1.37 / -2.07, B -0.53 / -0.39 deg | L2 |
| m5 nod at the walking p95 load, unsealed / sealed (bar 1.0) | 0.83 / 0.82 deg | 6.62 / 13.20 deg | 0.85 / 0.97 deg | not computed | D_unbonded 2.27 unsealed; B 0.86 / 0.67 deg | K |
| m5 dead band at reversal | 2.05 deg with a sprung take-up | 0.37 deg (sealed, frictionless); 0 with friction | 0.000 deg | 5.2 deg | B 0.000 deg | L2 |
| m5 hysteresis at reversal, low / high friction | not computed at the design point | 0.28 / 1.01 deg | 0.94 / 0.72 deg | not computed | - | L1 at low friction, L2 at high |
| m5 held stiffness forward and back, unsealed / sealed | 37.5 / 102.2 N m/deg | 7.4 / 115.4 N m/deg | 40.5 / 170.2 N m/deg | not computed | B 40.2 / 168.2 N m/deg | L2 |
| m5 trunk wobble amplitude in walking, unsealed / sealed | 1.49 / 0.45 deg | 14.63 / 0.88 deg | 1.17 / 0.50 deg | not computed | - | L2 unsealed, K sealed |
| f1 standing / peak squeeze | 4684 / 11272 N | 1683 / 2071 N | 2782 / 3110 N | 1200 / 4600 N | D_unbonded 3696 / 3700, B 4010 / 4126 N | L1 |
| f1 print stress, standing against 2.56 MPa long-term | 10.4 MPa (no core) | 1.53 MPa at a tube mouth | 3.32 MPa at a tube mouth | not computed | D_unbonded 15.5, B 9.6 MPa | L1 |
| f1 print stress, peak against 13.3 MPa | 24.9 MPa | stop pad 26.5 MPa | stop pad 26.9 MPa | not computed | D_unbonded 15.5, B 9.9 MPa | B |
| f1 retention of the preload | 63 % lost at 1000 h, 89 % at 10000 h (print in the squeeze path) | disc compression set 415 to 581 N (25 to 34 %, an upper bound); 11 N per 0.1 mm of seating | 614 N per 0.1 mm of shortening; 1658 N per 1 % of cup creep (POM creep unsourced) | not computed | B as K: 63 % / 89 % | L1 (per mm); unknown overall until POM creep is measured |
| f2 urethane loss factor | 0.01 steel `[design]` | 0.221 to 0.383 (from rebound, unsourced) | same as L1 (ring) | not computed | - | L1, L2 |
| f2 shock share reaching the block, 9 to 25 Hz average | 1.01 | 1.04 (D family row) | 1.02 (B family row) | not computed | human L3 / shank 0.21 to 0.30 (S18, includes heel, knee, hip, pelvis) | none: every family is a rigid link (C29) |
| f2 wobble damping ratio, pitch | 0.005 | 0.006 to 0.007 | 0.005 to 0.006 | not computed | B 0.005 to 0.006 | L1 |
| f3 least cable factor at x1.12 (need 4.0) | 1.56 | 4.19 | 6.05 | 4.1 to 5.4 (ticket) | D_unbonded 4.20, B 6.00 | L2 |
| f3 contact margin | not computed this round | disc static strain 0.84 of its limit | pivot 9.6 of 10 MPa standing (limit unsourced) | not computed | - | L1 |
| f3 stop loads, strap / spinous / side strap | not computed | 1327 / 1028 / 914 N | 1346 / 1031 / 915 N | not computed | - | equal |
| f3 end plate stress against 184 MPa (6061 yield / 1.5, recalled) | no plate | 322 MPa | 584 MPa | no plate | - | L1 |
| b1 custom parts by process | 99: cast 45, milled 17-4 plus heat treat 18, printed 9, assembled 27 | 107: cast 54, milled aluminium 18, printed 8, assembled 27 | 125: cast 54, milled POM 9, milled aluminium 27, printed 8, assembled 27 | not computed | - | K (fewest) |
| b1 tightest tolerance against the process | not computed | not computed | not computed | not computed | - | - |
| b2 qualifications waited on | DMC2 (adr-0022), printing (rm.v1-printing-qualified), an oven and thermocouple for H900 | DMC2, printing | DMC2, printing | - | - | L1, L2 |
| b3 bought parts price scale | no price sourced (11 of 11 rows) | no price sourced (11 of 11) | no price sourced (8 of 8) | not computed | - | - |
| v1 bonded joints | 0 | 0 | 0 | round 1's sealed boot was bonded | - | equal |
| v2 parts and cables off for the worst replacement | not computed | not computed | column out as a unit (8 parts off, 0 tendons), then all 6 tendons pulled and 4 vertebrae slid off for the cup at L1/2 or T12/L1 (C35) | not computed | - | - |
| v3 grease | yes, under a loose cover | no | optional: friction 0.1 assumes a greased or lined cup, 0.2 is dry POM (`leadcheck.json` constants) | yes | - | L1 |
| v4 restring and preload time, as a class | hours, plus setting the take-up `[design]` | hours, plus a re-tension after compression set `[design]` | hours `[design]` | - | - | L2 |
| w1 sheaf passage | 0 mm: every joint blocked (16 mm conduit outside) | 13.0 mm tube bore | 13.0 mm tube bore | - | D_unbonded and D_keyed 12.5 mm, B 12.0 mm | L1, L2 |
| w2 length change over the full range | 46.2 mm (outside conduit) | 0.000 mm | 0.000 mm | not computed; a canal route changes 22.5 mm (C28) | - | L1, L2 |
| w3 conflict with the twist mechanism | canal shared with a twist shaft: no room | centre route free for every option | centre route free for every option | - | - | L1, L2 |
| w4 volume moved out of the spine | 64.3 cm3 conduit plus a 423 cm3 service loop (46 % of the thorax allowance) | 0 | 0 | - | - | L1, L2 |
| Mass | 1.253 kg | 0.895 kg | 0.858 kg | 0.85 kg (with its twist shaft and a 150 g allowance) | D_keyed 0.827, B 1.540 kg | L2 of this round's three |
| Parts / kinds | 252 / 32 | 343 / 39 | 208 / 54 | 175 / 29 | D_keyed 335 / 38, B 209 / 30 | L2 on parts, K on kinds |

Sources by row: m1 and m2 (C13); m5 nod (C4, C14, C15); dead band and hysteresis (C6); wobble (C30); f1 (C14, C15, C17, C18); f2 (C29, C30, `dynamics_tables.md`); f3 (C14, C16, C19, C20); b1 and mass (C31, `parts_tables.md`); b3 (C38); v2 (C35); b2 (`leadcheck.json` G1 notes); w1 to w4 (C28). Round 1's twist shaft is inside its 0.85 kg and 175 parts; this round's totals exclude the twist mechanism (C31).

What moved from round 1. Round 1's crown nodded 2.0 to 2.4 deg with one-sided tendons and lost 5.2 deg at every reversal. L2 nods about 0.5 deg with every tendon preloaded and loses none to dead band, at about the same mass (0.858 against 0.85 kg) and 33 more parts. Its worst loaded level error fell from 4.7 to 3.06 deg. Its standing squeeze rose from 1200 to 2782 N, which is why the print now needs the metal centre path (C17).

## 3. The twist mechanism

The ticket ranks the twist mechanism with movement likeness first and sets no numeric bar. Values from `twist_tables.md` and `twist.json`. In vivo per level, each way: T9/10 2.7, T10/11 2.6, T11/12 1.3, T12/L1 0.5, L1/2 1.3, L2/3 1.4, L3/4 1.7, L4/5 1.7, L5/S1 1.6 deg (Fujimori 2012, Fujii 2007). The walking gap is measured against the gait model's lumbosacral twist peaks, 12.68 to 13.87 deg p95 and 7.49 to 8.01 deg median. Human thorax-to-pelvis twist in walking is 7.2 to 7.65 deg each way near 1.4 m/s (S12), so the gait model's p95 is about 1.7 to 1.9 times the human figure.

| Option | Driven each way | RMS / max error | Largest level twist (ratio to in vivo) | Rib 10 (in vivo 2.7) | Spinous step / in vivo | Walking: short of p95 by; covers median | Input sits at | Fits and rated with sourced parts | Backlash or coupling | What must detach |
|---|---|---|---|---|---|---|---|---|---|---|
| Cardan shaft, junction (round 1) | 6.6 deg | 1.17 / 1.70 deg | 2.7 deg at T9/10 (1.00) | 2.7 | 2.37 / 2.37 mm (1.00) | 6.1 to 7.3 deg; no | block | no: joint spacing 56.6 mm against 67.2 needed; US10 rated 17.2 N m at angle against a 27.3 N m drive; canal opened 5.1 mm, 1.8 mm of lamina left (C23) | backlash 0.93 to 1.50 deg, 14 to 23 % of the range (per-size backlash unsourced) | 4 parts, 0 cables |
| Cardan shaft, junction with T12/L1 | 7.1 deg | 1.15 / 1.70 deg | 2.7 deg (1.00) | 2.7 | 2.37 / 2.37 mm (1.00) | 5.6 to 6.8 deg; no | block | fits (88.1 mm), not rated: US10 15.8 N m at 9.35 deg against 27.3; canal opened 6.0 mm at L1 (C23) | backlash 13 to 21 % of the range | 4 parts, 0 cables |
| Single joint at T9/10 | 7.1 deg | 2.11 / 4.40 deg | 7.1 deg (2.63) | 7.1 | 6.04 / 2.29 mm (2.63) | 5.6 to 6.8 deg; no | at the level (placement is Harmonia's) | on L2: no added bearing, drive 44.5 N m; tendons kink up to 19.1 deg and gain up to 1215 N; on L1 the 42 mm thrust pair does not fit (C25) | undriven slop 1.42 deg | L2: 1 part; L1: 7 parts, 6 cables |
| Single joint at T10/11 | 7.1 deg | 2.15 / 4.50 deg | 7.1 deg (2.73) | 0.0 | 6.48 / 2.37 mm (2.73) | 5.6 to 6.8 deg; no | at the level | as T9/10; drive 44.8 N m | slop 1.41 deg | as T9/10 |
| Single joint at T11/12 | 7.1 deg | 2.58 / 5.80 deg | 7.1 deg (5.46) | 0.0 | 6.17 / 1.13 mm (5.46) | 5.6 to 6.8 deg; no | at the level | as T9/10; drive 46.0 N m | slop 1.42 deg | as T9/10 |
| Single joint at T12/L1 | 7.1 deg | 2.81 / 6.60 deg | 7.1 deg (14.20) | 0.0 | 6.20 / 0.44 mm (14.20) | 5.6 to 6.8 deg; no | at the level | as T9/10; drive 51.7 N m; kink up to 22.0 deg, gain up to 1630 N | slop 1.42 deg | as T9/10 |
| Spiral tendons, junction | 6.6 deg | 1.17 / 1.70 deg | 2.7 deg (1.00) | 2.7 | 2.37 / 2.37 mm (1.00) | 6.1 to 7.3 deg; no | pelvis end or block | no bought part; a quarter turn needs 2614 N | coupling: a full side bend with the pair held forces 12.4 deg of twist (C26) | 2 cables, 4 parts; restring through every tube |
| Spiral tendons, full length | 14.8 deg | 0.00 / 0.00 deg | 2.7 deg (1.00) | 2.7 | 2.37 / 2.37 mm (1.00) | covers; yes | pelvis end or block | no: a quarter turn needs 8.26 kN; a full turn crosses the canal at T12/L1, L1/2, L2/3 (C26) | capstan loss 33 % at full bend (full turn) | 2 cables, 4 parts |
| Full-length torque shaft | 14.8 deg | 0.00 / 0.00 deg | 2.7 deg (1.00) | 2.7 | 2.37 / 2.37 mm (1.00) | covers; yes | pelvis | no: a Cardan chain reaches 34.8 deg and 5.8 N m (US10) against 27.3; flexible shafts need 200 to 305 mm bend radius against 107 (C24) | flexible shaft wind-up 8.3 to 47.8 deg at the load (unit uncertain) | chain 6 parts or flexible shaft 2 parts |
| Base yaw | 14.8 deg | 4.97 / 14.80 deg over ten joints, the base joint against 0 in vivo (1.76 / 2.70 over the nine levels only) | 14.8 deg at the base joint (9.25) | 0.0 | 15.09 / 1.63 mm at the sacrum (9.25) | covers; yes | pelvis, under the sacral plate | bought McMaster 2010N12 crossed-roller bearing (20 x 70 x 12 mm, no price), 8.2 kN; the SKF 61806 in round 1's parts list is not this bearing (C27, C38); carries 288 N axial, 142.7 N m bend and 65.6 N m side moment; moment rating unsourced (C27) | undriven slop 1.62 deg in the column's facets | 8 parts (6 bolts, 1 sheaf connector, 1 drive cable), 0 tendons; column and drive module lift off together |

On L2 every distributed option (both Cardan shafts, both spiral options, the torque shaft) meets the pivot's friction: 2.77 N m per level leaves a stick band of up to 1.14 deg per level, 42 % of a level's range, so the twist share is not deterministic on L2 (C26). The base yaw bearing is a bought catalogue crossed-roller bearing, not the crossed-cylinder rocker joint Joe ruled out.

Best per row.

The error vector counts every joint that twists: the nine levels against in vivo, plus base yaw's added base joint against its in-vivo value 0 (`twist.json` `likeness.error_vector_convention`; review 2 finding 1). Round 2's 1.76 deg for base yaw left that joint out.

Best per row, and the order of all ten (`twist.json` `ranking.rows[].order_best_first`).

- Distribution (RMS error): the full-length spiral and the full-length torque shaft, 0.00 deg; neither can be built from sourced parts. Then Cardan T12/L1 1.15, junction Cardan and spiral 1.17, single joints T9/10 2.11, T10/11 2.15, T11/12 2.58, T12/L1 2.81, base yaw 4.97 (last).
- Max error: the same order; base yaw last at 14.80 deg (single joints 4.40 to 6.60).
- Largest level twist and step ratio: both Cardan shafts, both spiral options and the torque shaft, all at 1.00 times in vivo; then single joints T9/10 2.63, T10/11 2.73, T11/12 5.46, base yaw 9.25, single joint T12/L1 14.20 (last). In mm, base yaw's 15.1 mm step is the largest of the ten.
- Rib 10: the five distributed options 0.0 deg off; base yaw and the single joints at T10/11..T12/L1 2.7 off (rib 10 still); T9/10 4.4 off (it turns 7.1 against 2.7), last on this row.
- Walking range: base yaw, the full spiral and the torque shaft cover the gait p95; base yaw is the only one built from a bought part.
- Build and service: the single joint on L2 needs no added bearing and 1 part off; base yaw needs 8 parts off and no tendon.

Recommendation (decision for Joe). Joe ranks humanlike movement first. Of the options buildable today from sourced parts, the single twist joint at T9/10 is the most humanlike: RMS 2.11 deg, largest level 2.63 times in vivo, rib 10 turns 7.1 deg against 2.7 in vivo, a 6.0 mm step; on the pivot column it needs no added bearing. It gives 7.1 deg each way: about the human walking value (7.2 to 7.65 deg each way, S12) but 5.6 to 6.8 deg short of the gait model's p95, so the gait model's trunk twist needs a cap at 7.1 deg. Its costs: tendons kink up to 19.1 deg at T9/10 and gain up to 1215 N, a drive torque of 44.5 N m (B design preload; about 37.6 N m scaled to L2's carried preload, C25), and 1.42 deg of undriven slop. So the recommendation is a single twist joint at T9/10 for V1, with base yaw as the fallback if the rig shows the tendon kink is not acceptable or Joe wants the gait model's full range. Base yaw is worst of the ten on RMS and max error and is not recommended on Joe's ordering; it uses a bought crossed-roller bearing whose moment rating is unsourced. The junction Cardan with T12/L1 (1.15 deg RMS, 7.1 deg each way) stays named as the most humanlike option not buildable today: the 15.7 mm joint is rated 0.58 to 0.62 of the 27.3 N m drive torque at angle, and the 22.1 mm joint is rated 1.07 to 1.14 but needs the canal opened 11.5 mm, through the lamina (corrected after Athena round 3, not re-reviewed). The single joint's tendon gain has not been put through the cable gate (the referee's arithmetic: front-group factor 4.10 against 4.0), so the recommendation is provisional. Note that T9/10 is the worst of the ten on the rib 10 row (4.4 deg off), the one likeness row on which base yaw (2.7 off) beats it.

## 4. What each requirement of Joe's review got

| Joe's requirement or dislike | What this round gives | Claim |
|---|---|---|
| Every custom part built in house | L2: dome, cup and plates milled in aluminium and POM on the DMC2, ring cast, vertebrae printed; waits on DMC2 qualification and rm.v1-printing-qualified. No steel, no heat treatment. Assessed from parts.json and the spec, not demonstrated; the ring has no sized design (C39) | C14, C31, C34 |
| Bend tendons preloaded, no lost motion at reversal | L2: every group at or above 300 N (back 882, front 1300, side 300 N); dead band 0.000 deg. A tendon still goes slack at 57.1 to 71.4 N m inside the 85.8 N m bound, so G2 fails as written; the slack costs stiffness, not position | C6, C14 |
| No bonded or sealed per-level assembly | 0 bonded joints on L1 and L2 | C14, C15 |
| Permanent wiring sheaf through the spine | 13.0 mm passage through the aluminium tube bores, 0.000 mm length change over the full range; a 10 x 25 mm connector fits inside no vertebra | C28 |
| Score shock damping | Scored. With tendons taut every family passes 1.01 to 1.04 of a pelvis shock to the block; the column adds no attenuation, so damping must come from elsewhere | C29 |
| Humanlike movement first in the twist choice | Ranked first in section 3. Recommended (decision for Joe): a single twist joint at T9/10, the most humanlike buildable option (2.11 deg RMS), with the gait model's twist capped at 7.1 deg each way; base yaw, last of ten on RMS (4.97 deg) with a 15.1 mm step at the sacrum, is the fallback only | C22, C25, C27 |
| Crown: needs grease and sealing | L2 needs no seal; grease is optional, and friction 0.2 (dry POM) against 0.1 (greased) decides it on the rig | C10 |
| Crown: adds mass | L2 0.858 kg against K 1.253 kg | C31 |
| Crown: gives up in-spine cable routing | L2 keeps a 13.0 mm centre passage | C28 |
| Crown: lever ratio depends on pose | L2's pivot is fixed: lever part of the pair mismatch 0.000 mm with front levers at 0.57 of the back | C12 |
| Crown: must be machinable on his setup | L2 is aluminium and POM; no hardened steel | C14 |
| U-joints in a small canal, and easy to detach | The recommended T9/10 joint keeps the canal empty and detaches with 1 part on L2; the base yaw fallback keeps it empty and detaches with 8 parts and no tendon; the junction Cardan needs the canal opened per joint: about 5.1 mm for the Ruland US10, 11.5 mm for the US14 (lamina goes negative) | C23, C27 |
| Crown: no ground-reaction damping | L2 has none either (1.02 transmissibility); no family does with tendons taut | C29 |
| Crown: needs real machining before the concept is known | L2's rig can start with a bought ball and a POM cup as stand-ins before the mill is qualified (`rig-plan.md`) | C10 |

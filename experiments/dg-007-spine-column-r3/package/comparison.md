# dg-007 comparison: spring options and twist options against the scorer

The ticket's hard gates and its vector, side by side, never collapsed into one score. Each number names its claim (C<n>) or, where
no claim covers it, its JSON key and "no claim". Units mm, N, N m, MPa, deg.

Headline. No spring option passes. The lead column as detailed fails G1, G2, G4 and G5 with no springs and with the stock springs
that fit, and the ticket's Promising test for part A is not met by any case (C72, C74). The custom balanced couple, the best case on
paper, still misses 16 mm of chest shift and the cable gate (C10). The twist joint at T8/9 does not meet its Promising test as
written: G4 as written fails (the housing stands 10.5 mm outside the bone outline) and G5 rests on fetch-summary bearing ratings
with a 6 % margin. It meets the test only if Joe accepts the reshaped block and the rating is confirmed from the maker's table (C73,
C75).

"Literature basis" below means the human shares of `rom.json`: in vivo where in vivo data exists (side bend, twist, lumbar
forward-back), with the junction forward-back from White and Panjabi's mostly in vitro compilation and an unsourced 60/40
flexion/extension split (C3, C65, C66).

The four column cases. "No springs" and "stock that fits" are buildable today. "Ring" is round 2's ring on the detailed column: it
does not fit (C39 of dg-006) and is here for comparison. "Couple" is balanced front and canal units at the required rates: not stock,
and the canal half does not fit (C9, C10). All at preload 941 / 1400 / 300 N, standing squeeze 2941 N (C59), round 2 basis unless
stated.

## (a) Hard gates

| Gate | No springs | Stock that fits | Ring (not buildable) | Couple (not buildable) |
|---|---|---|---|---|
| G1 in house | FAIL: cup pocket depth +/-0.02 mm; 30 of 31 parts routed (C55) | FAIL, same (C55); the spring parts themselves have a route (C5) | FAIL, same (C74) | not assessed: custom springs, not stock (C11) |
| G2 no lost motion, memo 123 signed bound | FAIL: 3.815 deg (C7) | FAIL: 0.07777 deg (C61) | pass: 0.0 deg (C7) | 0.0 deg (`spring_set.json` `hypothetical.couple_required_rates_1200.round2_basis.g2_dead_band_deg`, no claim) |
| G3 no bonded per-level assembly | pass (C72) | pass (C5) | pass (C72) | not assessed |
| G4 fit | FAIL: canal -1.17 mm, spinous pads over back bosses at 8 of 9 (up to 2.09 mm), bosses 17.9 mm out against 10 (C72) | FAIL: the same, plus L2/3..L5/S1 without a unit (C5) and side units at L2/3 and L3/4 overlapping by 2.04 mm (C27) | FAIL: the same column items (C72), and the ring has -0.2 to 0.1 mm of room (C39 of dg-006) | FAIL: canal room 8.18 to 12.82 mm against 13.5 (C9, C10) |
| G5 cables (4.0 at x1.12) | pass: 4.628 (C60) | pass: 5.099 (C60) | pass: 6.043 (C60) | FAIL: 2.84 (C10) |
| G5 pivot, chosen cup (Ertalyte TX; its allowable is `borrowed`, not sourced) | pass: standing ratio 0.7652 (C62) | pass: 0.7726 (C62) | pass (C62) | pass (`pivot_materials_pass`, no claim) |
| G5 cable bend radius at the mouths | FAIL: 5 mouths (C53) | FAIL (C72) | FAIL (C72) | FAIL (same column) |
| G5 spring life at walking cycles | no springs | FAIL: not shown, no maker chart read (C5) | no springs | not shown |
| Result | fails G1, G2, G4, G5 (C72) | fails G1, G2, G4, G5 (C72) | fails G1, G4, G5 (C74) | fails G4, G5 (C10) |

## (b) The vector, in Joe's order

| Row | No springs | Stock that fits | Ring | Couple | Claim |
|---|---|---|---|---|---|
| m1 hang lean 60, deg / mm, round 2 basis | 14.01 / 37.22 | 11.07 / 27.94 | 5.304 / 16.4 | 5.076 / 16.29 | C60, C10 |
| m1 hang lean 60, literature basis | 19.68 / 53.33 | 16.04 / 44.07 | 10.22 / 32.59 | 10.23 / 32.47 (no claim) | C60 |
| m1 worst hold, deg / mm | 20.39 / 45.45 | 14.63 / 28.62 | 5.39 / 16.67 | 5.16 / 16.54 | C60, C10 |
| m1 reference to beat | 5.4 deg / 16 mm (memo 121, reproduced at 5.43 / 16.21) | | | | C1 |
| m1 worst unloaded share error, literature basis | 3939 % | 515.6 % | 59.87 % | 515.6 % (no claim) | C60 |
| m1 worst unloaded share error, round 2 basis | 2707.5 % (no claim) | 300 % | 1.5 % (r2 ring, no claim) | 300 % (no claim) | C8 |
| m1 most levels on stops in a hold | 8 | 4 | 2 | 2 (no claim) | C60 |
| m2 worst kink between neighbours, deg | 13.44 (no claim) | 13.19 (no claim) | 2.167 (no claim) | 2.437 (no claim) | `lead_column.json` `shape.worst_kink` |
| m3 twist range, joint | 30.9 each way at T8/9, same for all four | | | | C32 |
| m3 visible jog at full twist | 26.82 mm (in vivo about 2.27) | | | | C39 |
| m3 undriven twist of the column below | 1.61 deg each way | | | | C40 |
| m4 range per axis | stops at the V1 targets: 57.1 / 20.4 / 31.4 deg; V1 junction forward-back 45 to 68.3 % under White and Panjabi's representative values (a compilation, mostly in vitro) | | | | C66, C2 of dg-006 |
| m5 nod governing / walk unsealed / walk sealed (bars 3.0 / 1.0) | 1.767 / 5.333 / 1.778 | 0.3876 / 0.1883 / 1.736 | 0.5135 / 0.8007 / 0.9584 | 0.4996 / - / 0.963 | C61, C10 |
| m5 dead band | 3.815 deg | 0.07777 deg | 0.0 | 0.0 (no claim) | C7, C61 |
| m5 hysteresis with friction, mu 0.1 / 0.2 | 3.788 / 1.85 deg | 0.17 / 0.02 deg (no claim) | 0.97 / 0.79 deg (no claim) | not computed | C7 |
| m5 held pitch stiffness sealed / unsealed, N m/deg | none (on stops) | none | 164.4 / 45.11 | not computed | C61 |
| f1 largest standing pivot load / peak, N | 2941 / 3695 | 3056 / 4818 | 2941 / 3269 | 5240 peak | C60, C63 |
| f1 largest standing pivot pressure / peak, MPa | 11.53 / 18.15 | 11.64 / 23.28 | 11.53 / 16.06 | not computed | C62 |
| f1 print at the mouths with bushes, standing / peak | 2.41 / 10.58 MPa against 2.56 / 13.33 (all cases) | | | | C52 |
| f2 damping | not redone; damping ratio 0.005 to 0.007 carried | | | | C30 of dg-006 |
| f2 largest level swing in sealed walking, deg | 13.98 (no claim) | 13.0 (no claim) | 2.345 (no claim) | not computed | `walking_sealed_largest_level_swing_deg` |
| f3 cable factor | 4.628 | 5.099 | 6.043 | 2.84 | C60, C10 |
| f3 lowest pivot load, N | 2420 | 610.1 | 1436 | 1273 (no claim) | C60 |
| b1 processes and tolerances | 291 milled, 8 printed, 27 cut; pocket depth fails | plus spring cartridges, all routed | as no springs, plus a cast ring | custom springs | C55, C57, C5 |
| b2 qualifications | 8 named, 14 of 40 feature rows wait | same | same | not assessed | C55 |
| b3 prices | none of 31 bought rows priced | same | same | none | C57 |
| v1 to v4 service | not scored this round; retension after 331000 cycles at the predicted cup wear | spring units add 440 parts to service | | | C68, C57 |
| w1 to w4 wiring | 10 mm sheaf passes; 12 mm needs 18 x 14 tube (12.66 MPa); 427 deg/m in the twist shaft | same | same | same | C54, C42 |
| mass and parts | 1169 parts, 2.076 kg with the stock units; spring units 440 parts, 523.7 g | units add 888.6 g by `spring_set.json` (C5) against 523.7 g by `bom.json` (C57) | round 2 rings 46.3 g | not computed | C57, C5, C31 of dg-006 |

## (c) Spring placements and unit types tried

| Site and unit | Lever | Fits at | The number that kills it | Claim |
|---|---|---|---|---|
| Ring around the pivot (round 2) | - | none | -0.2 to 0.1 mm of room at the junction | C39 of dg-006 |
| Midline between spinous processes (ticket's lead) | 40 to 50 (ticket) | none | 0 to 3.39 mm of diameter for a 20 mm unit | C21 |
| All posterior sites, cylinder model at 1200 N | posterior | forward-back T9/10..T11/12; side at 6 levels (superseded, C28) | forward-back short 4.78 to 8.38 mm at T12/L1..L3/4 | C22 |
| Gutter, back tendons moved | posterior | none (forward-back) | gain 0.27 mm; L3/4 room 13.22 mm for a unit that needs more | C23 |
| Transverse side pair (A1) | side | couples into forward bend | 1.07 x over at T9/10, 2.65 x at T11/12; on the pivot line nod fails at every T_full | C17 |
| Front outrigger, centring cartridge | 35.75 to 71.25 (`spring_set.json` `levels[].fe.lever_mm`, no claim) | forward-back T9/10..L1/2 | L3/4 best unit 46.0 mm too long | C24 |
| Side site, centring cartridge | 26 to 59 (no claim) | side T9/10..L3/4 | L2/3 and L3/4 units overlap by 2.04 mm | C24, C27 |
| Front face, opposed disc stacks | 13.3 to 27.6 (no claim) | none | over the span by 19.17 to 40.22 mm | C9 |
| Front face, one stack in a push-pull cage | short | forward-back T11/12, T12/L1 only (no claim) | lumbar over by 2.94 to 17.43 mm; breakaway at zero | C9, C11 |
| Front units alone (no back half) | - | T9/10..L1/2 | pivot lifts off: -934 N (spring_fit2 set), -412.9 N (required rates) | C25, C10 |
| Canal, disc stacks | 20.3 to 28.2 (no claim) | none | room 8.18 to 12.82 mm against 13.5 | C9 |
| Side site, push-pull disc pair | 52.0 (no claim) | side L4/5 | the only new fit; L5/S1 has no side room | C5 |
| Balanced front + canal couple, required rates | front 23.7 to 37.55, canal 20.3 to 28.2 (no claim) | not buildable | canal too narrow; cables 2.84 | C10 |
| A2 leaf, glass or steel | - | - | glass 1.7 % strain against 1.5; steel 0.62 % against 0.60 (both limits recalled, unsourced); leaves that pass strain reach cable factor 0.3991 | C29 |
| A3 progressive knee spring | - | - | cable factor 1.20; peak pivot load 19430 N | C30 |
| CFRP rod bundle at L3/4 | - | - | 73 rods, 903.9 mm2 | C27 |

Why every site fails at the lumbar levels: at T_full 1200 N the forward-back springs must store 4.062 J (L2/3), 5.524 J (L3/4),
6.513 J (L4/5) and 4.372 J (L5/S1), 9.4 times T9/10's 0.6956 J (C12).

## (d) T_full trade curve, A1 formula springs, both bases

Round 2's levers and preload, continuous rates, fit ignored (C13). Worst hold over every hold. Key `springs.json` `trade_curve[i]`.

| T_full, N | Literature basis: deg / mm | Cable factor | Nod passes | Round 2 basis: deg / mm | Cable factor | Beats 5.4 / 16 and passes | Claim |
|---|---|---|---|---|---|---|---|
| 300 | 16.38 / 48.11 | 4.50 | no | 14.05 / 37.20 | 4.37 | no | no claim ([0], [18]) |
| 600 | 12.41 / 39.68 | 4.90 | no | 9.28 / 27.41 | 4.85 | no | no claim ([1], [19]) |
| 900 | 10.61 / 32.65 | 5.42 | yes | 6.97 / 20.44 | 5.39 | no | no claim ([2], [20]) |
| 1200 | **9.47 / 29.02** | 4.06 | yes | 5.60 / 16.71 | 6.01 | no | C13, C14 ([3]); [21] no claim |
| 1600 | 8.44 / 24.58 | 3.04 (fails) | yes | **4.42 / 13.36** | 4.51 | yes | C13 ([4], [22]) |
| 2000 | 7.84 / 21.95 | 2.43 (fails) | yes | 3.56 / 10.77 | 3.61 (fails) | no | no claim ([5], [23]) |

A1 with per-level levers, round 2 basis: 4.11 / 15.17 at 1200 N (no claim, [27]) and 3.28 / 11.57 at 1600 N (C13, [28]). On the
literature basis no setting beats 5.4 / 16 while passing cables, pivot and nod; every setting fails the 25 % share gate (C13). The
best literature-basis setting, 1200 N, has a cable margin of 1.6 % (C14). These rates do not fit the room (C21 to C25).

## (e) Twist: the three levels and the thin ring

At each level's chosen axis point (`twist_choice.json` `level_table`, `thin_ring`).

| Row | T8/9, two 6805 at 45 (chosen) | T7/8, two 6805 at 40 | T9/10, two 6805 at 50 | Thin ring CSXA020 at T8/9 | Claim |
|---|---|---|---|---|---|
| Rank by the level rule | 1 | 2 | 3 | runner-up | C36, C35 |
| Fit gates (skin, hidden, rib 1 mm): G4 with the block reshaped | pass | pass | FAIL | FAIL (rib to hub -4.7 mm, no claim) | C36 |
| G4 as written (inside the bone outline, the body, under the skin) | FAIL (10.5 mm out) | not computed | not computed | not computed | C37, C73 |
| Frozen wording ("inside the block, above the anchors") | respected | respected | crosses; costs 6 deg forward-back and 1.6 deg side | respected | C36 |
| Ribs crossing / head cut, mm3 | 4 / 4698 | 6 / 4826 (no claim) | 2 / 2461 (no claim) | as T8/9 | C36, C38 |
| Rib clearance to the other piece, mm | 1.94 | 2.34 (no claim) | 0.23 | -4.7 (no claim) | C36 |
| Spinous cut, mm3 | 41.6 | 107 | 0 (no claim) | 41.6 (no claim) | C36, C39 |
| Jog at full twist / at 10 deg, mm | 26.82 / 9.03 | 24.0 / 8.10 (no claim) | 26.2 / 8.85 (no claim) | 26.82 (no claim) | C39, C73 |
| Static factor on x1.5 loads (bar 1.5) | 1.60 | 1.55 (no claim) | 1.62 (no claim) | 4.39 on an unsourced rule (CSXA025: 6.23) | C34, C35 |
| Departure from the bone outline, mm | 10.5 | 13.5 (no claim) | 14.25 (no claim) | 24.25 | C35, C37 |
| Shaft inside the vertebral bodies, of total, mm | 7 of 77 | 0 of 72 (no claim) | 44 of 82 (no claim) | no shaft | C37 |
| Skin clearance, mm | 37.0 | 35.1 (no claim) | 38.0 (no claim) | 27.9 (no claim) | C37 |
| Likeness, RMS over all 17 joints, deg | 6.25 (no claim) | 6.30 (no claim) | 6.20 (no claim) | not computed | `likeness_rms_17_deg` |
| Drive torque, unfactored / factored x1.5, N m | 29.3 / 44.0 | not stored / 42.3 (no claim) | not stored / 47.4 (no claim) | not stored / 44.0 | C33, C41 |
| Cage volume claimed, mL | 20.8 (no claim) | 20.1 (no claim) | 21.9 (no claim) | 15.0 (no claim) | `cage_volume_ml` |
| Undriven twist of the column below, deg each way | 1.61 | 1.61 (no claim) | 1.41 (no claim) | 1.61 | C40 |

The ticket's 17 N m is the unfactored twist about the trunk axis at T12/L1 (reproduced at 17.2 and 17.03 N m); about the joint axis
at T8/9 it is 29.3 N m (C33). The thin ring's moment rating is not published in what was read (C35).

## (f) The Promising tests, as written in the ticket

**Spring set.** "A spring set is promising when, with the lead column, it passes G1 to G5 and makes every level's unloaded share
within plus or minus 25 % of its in-vivo share, keeps the loaded redistribution in record 0049's holds below memo 121's 5.4 deg and
16 mm, and keeps nod within 3.0 deg governing and 1.0 deg at walking p95, all as magnitudes."

| Item | No springs | Stock that fits | Couple (not buildable) | Claim |
|---|---|---|---|---|
| G1 to G5 | not met: G1, G2, G4, G5 fail | not met: G1, G2, G4, G5 fail | not met: G4, G5 (cables 2.84) | C72, C10 |
| Unloaded share within 25 %, literature basis (the ticket's "in-vivo share") | not met: 3939 % | not met: 515.6 % | not met: 515.6 % (no claim) | C60 |
| Redistribution below 5.4 deg and 16 mm in every hold | not met: 20.39 / 45.45 | not met: 14.63 / 28.62 | not met: 5.16 / 16.54 | C60, C10 |
| Nod within 3.0 deg governing | met: 1.767 | met: 0.3876 | met: 0.4996 | C61, C10 |
| Nod within 1.0 deg at walking p95 | not met: 5.333 | not met: 1.736 (sealed) | met: 0.963 | C61, C10 |
| **Promising** | **not met** (7 items fail) | **not met** (7 items fail) | **not met** | C74 |

**Twist joint.** "A twist joint is promising when it passes G1 to G5 at full range, fits with rib 9 and the spinous row handled, and
needs only stock bearings."

| Item | T8/9, two 6805 at 45 | Claim |
|---|---|---|
| G1 to G5 at full range (30.9 deg each way) | not met as written: G4 as written FAILS (housing 10.5 mm outside the bone outline, shaft inside the bodies for 7.0 of 77 mm, sleeve 12.25 mm into the canal); G5 not shown on sourced ratings (s0 1.60 against 1.5 on fetch-summary ratings). G1 and G3 pass; G2 is the column's gate (null) | C73 |
| G4 with the block reshaped (Negotiable crossing) | passes: skin 37.0 mm, housing not visible, rib 1.94 mm; cost 0.0 mm visible from the housing, the unused canal, 20.8 mL of cage | C73 |
| Fits with rib 9 handled | met: ribs 9 and 10 ride with the chest, rib gate 1.94 mm against 1 | C36, C38 |
| Spinous row handled | met as computed: 41.6 mm3 cut, housing hidden; the 26.82 mm step shows | C39, C75 |
| Only stock bearings | met: two 6805-2RS | C75 |
| **Promising** | **not met as written**; met only if Joe accepts the reshaped block and the rating is confirmed from the maker's table | C75 |

**Disproven and the fallback, as the ticket wrote them.**

| Ticket line | Result | Claim |
|---|---|---|
| "If no spring set fits and works, the fallback is memo 121's shape (5.4 deg worst redistribution) with stops" | Memo 121's shape assumed the ring, which does not fit. The buildable fallback is the column on its stops: 14.01 deg / 37.22 mm at hang lean 60, 2.6 times memo 121 | C6 |
| "...and name the lever that would rescue the springs" | seven named, none pulled, none yet in `docs/levers.md` | C11 |
| "If no two-bearing shaft fits at any level, report the thin-section alternative" | a shaft fits at T8/9 and T7/8; the thin ring is the runner-up | C35, C36 |

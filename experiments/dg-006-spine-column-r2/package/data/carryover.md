# dg-006 carry-over of round 1's 31 claims (ticket part A)

Written by `package/scripts/carryover.py` (no hand editing). Rules in the script's docstring. Round 1's `audit.py` and `candidates.py` were rerun unchanged, once on round 1's levels.json (reproduction: audit.json identical yes, candidates.json identical yes) and once on this round's regenerated levels.json, with round 1's targets.json, so only the geometry changes. Keys round 1's spinelib needs that the new levels.json lacks: none.

Verdicts: 9 hold, 12 changed, 10 overturned (C1, C15, C16, C18, C19, C20, C21, C23, C24, C29). 'holds' needs every quoted number within 5 % on fresh geometry and no new requirement or source touching the claim.

## Verdicts

| Claim | Verdict | Cause | Largest drift on fresh geometry % | Why | This round's numbers (script, file key) |
|---|---|---|---|---|---|
| C1 | overturned | new preload, sourced input | 8.79 | the 7.25 deg disc nod is the one-sided case; with both tendon pairs preloaded the unbonded disc column nods about 2 deg, but at the squeeze G2 needs the unbonded disc fails its sourced static strain limit at 4 levels and the print exceeds PETG's sourced long-term allowable (2.56 MPa, not the 3.4 MPa 25 % rule); the PA12-CF escape rests on an unsourced creep figure | D_unbonded nod gov upright deg -1.37 (column.py, column.json design_points.D_unbonded.nod_gov_upright_deg); D_unbonded nod gov mid deg -2.07 (column.py, column.json design_points.D_unbonded.nod_gov_mid_deg); D_unbonded G2 standing squeeze N 3696 (column.py, column.json gates.D_unbonded.G2.standing_squeeze_n); D_unbonded worst disc strain miss 1.15 (column.py, column.json gates.D_unbonded.G5.components.disc_strain.worst_miss); PETG long-term allowable MPa 2.56 (column.py, column.json gates.D_unbonded.G5.components.print_long_term_petg.allowable_mpa); D_unbonded print standing MPa 15.5 (column.py, column.json gates.D_unbonded.G5.components.print_long_term_petg.standing_stress_max_mpa) |
| C2 | holds | - | 2.94 | round 1's uniform-lever, single-tendon arithmetic; fresh geometry moves the residual ratio 3.4 to 3.3 | - |
| C3 | holds | - | 0 | disc-only arithmetic with no geometry input that changed; fatigue in compression still has no source | - |
| C4 | holds | - | 2.94 | tendon force and one-sided stretch arithmetic; the 8.34 kN row behind the 5.84 factor is now sourced (S3i, fetch-summary) | 4 mm 7x19 316 breaking load kN (sourced) 8.34 ((input, targets.json), targets.json r2.sourced.cable_mbl_4mm_7x19_kn.stainless_316_s3i) |
| C5 | holds | - | 0 | kink and flare geometry at T9/10 is unchanged by the regeneration | - |
| C6 | changed | fresh geometry, sourced input | 15.6 | the conclusion (no joint at every disc) stands and is stronger: the sourced joints are 57.2 to 76.2 mm long, not 34 mm; the canal slide grows to 22.6 mm on the regenerated canal positions | Ruland US10 length mm 57.2 (twist.py, twist.json constants.joints.Ruland US10.length_mm); Ruland US14 length mm 76.2 (twist.py, twist.json constants.joints.Ruland US14.length_mm); backlash per joint arcmin (low, high) 28 / 45 (twist.py, twist.json constants.backlash_single_arcmin) |
| C7 | holds | - | 0 | free-level ranges come from targets.json ranges, unchanged; this round's leadcheck reproduces 12.6 and 6.9 deg; the lumbar split behind them is still unsourced | three free levels, side each way deg 12.6 (leadcheck.py, leadcheck.json job1_walking_sealed.free_level_ranges.three.side_each_way_deg); two free levels, side each way deg 6.9 (leadcheck.py, leadcheck.json job1_walking_sealed.free_level_ranges.two.side_each_way_deg) |
| C8 | holds | - | 0 | sensor count arithmetic; no input changed | - |
| C9 | changed | new preload | 0 | the conclusion stands and is stronger: the stiffness scales with tension, and the tendons now carry 3 to 4 kN standing, not 1.2 kN | cardan_junction D_keyed: torque to full junction twist N m 10.4 (twist.py, twist.json options.cardan_junction.families.D_keyed.torque_to_full_twist_nm) |
| C10 | changed | new preload, new family | 0 | the friction scales with the squeeze, now about 4 kN: a custom POM cup at r_p 12 to 14 mm gives 19 to 25 N m (mu 0.2); a stiffer ring (T_full 1200) keeps friction below the ring's full-range moment (0.32 to 0.64) but leaves a stick band of 1.1 to 4.8 deg per level, so friction still blurs the share | B_custom r_p 14, T9/10 friction mu 0.2 N m 24.8 (leadcheck.py, leadcheck.json job5_custom_pivot.options.14.levels.0.friction.0.2.friction_nm); B_custom r_p 14, L4/5 stick band fwd deg 4.82 (leadcheck.py, leadcheck.json job5_custom_pivot.options.14.levels.7.friction.0.2.by_t_full.1200.stick_band_deg.forward) |
| C11 | holds | - | - | closed-form rolling statics checked by round 1's tests; no input | - |
| C12 | changed | fresh geometry | 5.74 | the radius rule is a design equation and stands; its lumbar radii move with the regenerated levels; the crown family itself is disproven under preload (C29 overturned) | - |
| C13 | changed | fresh geometry, new preload | 192 | the conclusion (stops and lever layout set the loaded shape) stands; this round's preloaded, ratio-matched carried column has a worst loaded level error of about 3 deg | L2 B_custom_core worst level error loaded deg 3.06 (leadcheck.py, leadcheck.json carried.B_custom_core.m1_worst_level_error_loaded_deg); L1 D_keyed_core worst level error loaded deg 8.5 (leadcheck.py, leadcheck.json carried.D_keyed_core.m1_worst_level_error_loaded_deg) |
| C14 | changed | new preload | 231 | strap and spinous stops still carry the end-of-range moments; with the new preload the loads rise | L2 largest strap N 1346 (leadcheck.py, leadcheck.json carried.B_custom_core.stops.largest_strap_n); L2 largest spinous N 1031 (leadcheck.py, leadcheck.json carried.B_custom_core.stops.largest_spinous_n); L2 largest side strap N 915 (leadcheck.py, leadcheck.json carried.B_custom_core.stops.largest_side_strap_n) |
| C15 | overturned | sourced input, new preload | 7.23 | the 8.34 kN was a real 4 mm stainless row, not a scaled one (now sourced, S3i fetch-summary); and for the crown under the required preload the 2 x 4 mm set falls to a factor of 1.56 at the x1.12 corner (3 x 4 mm gives 3.3), so 'enough' no longer holds for K2b; it does hold for the fixed-pivot columns | 4 mm 7x19 316 breaking load kN 8.34 ((input, targets.json), targets.json r2.sourced.cable_mbl_4mm_7x19_kn.stainless_316_s3i); K cable factor x1.12 (2 x 4 mm) 1.56 (leadcheck.py, leadcheck.json carried.K.cable_factor_min_x1_12); K_3x4 least cable factor x1.12 3.33 (column.py, column.json design_points.K_3x4.cable_factor_min_combined); L2 cable factor x1.12 back 8.24 (leadcheck.py, leadcheck.json carried.B_custom_core.cable_factor_x1_12.back) |
| C16 | overturned | new preload | 8.05 | 2.0 to 2.4 deg (K2b) and 7.25 deg (K1) are one-sided nods; with both pairs taut the squash is pinned: K nods -0.37 / 2.35 deg and the carried fixed-pivot column about 0.5 deg at the governing load | K nod gov upright deg -0.372 (column.py, column.json design_points.K.nod_gov_upright_deg); K nod gov mid deg 2.35 (column.py, column.json design_points.K.nod_gov_mid_deg); L2 nod gov upright deg -0.527 (leadcheck.py, leadcheck.json carried.B_custom_core.nod_gov_upright_deg); L2 nod gov mid deg -0.394 (leadcheck.py, leadcheck.json carried.B_custom_core.nod_gov_mid_deg) |
| C17 | changed | new preload | 8.76 | hardened steel is still needed; at K's preloaded peak squeeze the contact pressure rises by the cube root of the squeeze ratio (derived below); K's crown contact was not recomputed with its own solver this round | K peak squeeze N 11270 (column.py, column.json design_points.K.peak_squeeze_n); K crown contact pressure at its preloaded peak squeeze MPa (derived: round 1 peak x (N_K / N_r1)^(1/3), point contact) 2378; yield strength needed at that peak MPa (derived: pressure / 1.6, round 1's rule) 1486 |
| C18 | overturned | new preload | 0 | at the preloaded standing squeeze the friction needed to carry the weight above falls below greased steel (0.16), so friction alone no longer forces a shear keeper; moot for a disproven family | K standing squeeze N 4684 (column.py, column.json design_points.K.standing_squeeze_n); friction needed at K's preloaded standing squeeze (derived: weight above / squeeze) 0.0655 |
| C19 | overturned | new requirement | 5.13 | Joe now requires the drives to hold the preload against each other (ruling 2); the spring loop that avoided it goes, and the 6-tendon pattern is the one carried, with every group at 300 N or more | L2 preload back N 882 (leadcheck.py, leadcheck.json carried.B_custom_core.preload.back); L2 preload front N 1300 (leadcheck.py, leadcheck.json carried.B_custom_core.preload.front); L2 preload side N 300 (leadcheck.py, leadcheck.json carried.B_custom_core.preload.side) |
| C20 | overturned | new requirement | 1.1 | the looped spring cable and its 1200 N spring are removed: the tendons supply the squeeze (standing squeeze of the carried column) | L2 standing squeeze N 2782 (leadcheck.py, leadcheck.json carried.B_custom_core.standing_squeeze_n); L1 standing squeeze N 1683 (leadcheck.py, leadcheck.json carried.D_keyed_core.standing_squeeze_n) |
| C21 | overturned | new requirement, fresh geometry | 50 | fixed pivots with ratio-matched levers have zero pair mismatch and zero dead band at any preload (no take-up, no lost motion); the crown's mismatch cannot be removed (pose-dependent lever ratio): a rigid loop gives about 14 kN of tension swing, a sprung take-up a 2.05 deg dead band | L2 dead band at reversal deg 0 (leadcheck.py, leadcheck.json carried.B_custom_core.reversal.dead_band_deg); K stepped mismatch range mm 4.01 (column.py, column.json variants.K crown (round 1 K2b, insert 2 mm forward).mismatch.stepped_range_mm); K tension swing stepped N 13950 (column.py, column.json variants.K crown (round 1 K2b, insert 2 mm forward).mismatch.tension_swing_stepped_n); K sprung take-up dead band deg 2.05 (column.py, column.json variants.K crown (round 1 K2b, insert 2 mm forward).mismatch.sprung_take_up.dead_band_deg) |
| C22 | holds | - | 0.588 | kink and flare geometry within 5 % on the regenerated levels | - |
| C23 | overturned | fresh geometry, sourced input | 2.78 | the joint angle is 6.1 to 6.7 deg in 3D (7.57 with twist), not 3.2; two sourced joints and a slider do not fit T9/10 to T11/12 (56.6 mm against 67.2 needed); no sourced joint both fits the canal and carries the drive torque at its angle | largest joint angle deg 7.57 (twist.py, twist.json options.cardan_junction.cardan.largest_joint_angle_deg); US10 rated at angle over drive torque (D_keyed) 0.629 (twist.py, twist.json options.cardan_junction.cardan.joints.Ruland US10.rated_at_angle_over_drive_torque.D_keyed); US10 fits length no (twist.py, twist.json options.cardan_junction.cardan.joints.Ruland US10.fits_length); backlash of the pair deg 0.933 / 1.5 (twist.py, twist.json options.cardan_junction.cardan.backlash_total_deg) |
| C24 | overturned | sourced input | 1.96 | a tensile across-layer strength (13.4 MPa) and an unsourced 25 % rule were used for a compressive load; the sourced compressive yield across the layers is 22.5 MPa and the creep law gives 2.56 MPa long-term; every preloaded family's print exceeds it | PETG compressive yield Z MPa 22.5 ((input, targets.json), targets.json r2.sourced.petg.compressive_yield_z_mpa); PETG long-term allowable MPa 2.56 (column.py, column.json gates.B.G5.components.print_long_term_petg.allowable_mpa); B print standing MPa 9.58 (column.py, column.json design_points.B.print.standing_stress_max_mpa) |
| C25 | changed | new requirement | 0 | the preload, keyed discs or pivots, the metal centre path and no spring loop change the counts | L2 B_custom_core parts 208 (parts.py, parts.json families.B_custom_core.totals.parts); L2 B_custom_core mass g 858 (parts.py, parts.json families.B_custom_core.totals.mass_g); L1 D_keyed_core parts 343 (parts.py, parts.json families.D_keyed_core.totals.parts) |
| C26 | changed | new preload | 186 | length, driven twist and part count per added level stand; the nod figures are one-sided (C16 overturned) and the worst level error moves with the regenerated lumbar geometry | - |
| C27 | changed | fresh geometry | 100 | the copies are still stale (confirmed: 3.2 to 19.1 mm at L2 to L5); the lumbar meshes were regenerated from the committed fit, which reproduces torso_fit.json, and every level size here now comes from them | largest body-centre offset T9..L5, regenerated mm 1 (levels.py, levels.json column.spine_column_check_max_mm); T9..L5 within 1 mm yes (levels.py, levels.json column.spine_column_check_pass_t9_to_l5) |
| C28 | holds | - | 0 | ranges from targets.json, unchanged | - |
| C29 | overturned | new preload, sourced input | 32 | K1 is not promising under preload: the unbonded disc fails its static strain limit at the G2 squeeze; K2b fails cables (1.56) and lost motion (rigid loop or a 2.05 deg take-up band) under preload, so neither round 1 lead survives | D_unbonded worst disc strain miss 1.15 (column.py, column.json gates.D_unbonded.G5.components.disc_strain.worst_miss); K cable factor x1.12 1.56 (leadcheck.py, leadcheck.json carried.K.cable_factor_min_x1_12); K sprung take-up dead band deg 2.05 (leadcheck.py, leadcheck.json carried.K.sprung_take_up_dead_band_deg) |
| C30 | changed | fresh geometry | 1047 | the junction fills stand; the lumbar values were from stale meshes and are replaced: L1/2 is now a +3.4 mm gap (a 0.2 mm fill, not a 5.6 mm trim), and the L4/5 and L5/S1 stops sit 12.6 to 17.2 mm ahead of the tip line, not 1.5 mm ahead and 7.3 mm behind | - |
| C31 | changed | new preload, new requirement | 6.3 | ratio-matched levers and the preload change the drive: pulley front / back 0.57 and the largest shaft torque of the carried column | L2 largest shaft torque N m 113 (leadcheck.py, leadcheck.json carried.B_custom_core.drive.shaft_torque_largest_nm); L2 pulley front / back 0.57 (leadcheck.py, leadcheck.json carried.B_custom_core.drive.pulley_front_over_back) |

## Round 1's quoted numbers, rerun on the regenerated geometry

| Claim | Number | Round 1 | Fresh geometry | Drift % |
|---|---|---|---|---|
| C1 | levels with a closed in-limit disc | 9 | 9 | 0 |
| C1 | squeeze to stay closed, least-squash discs N | 2096 / 3797 | 2171 / 3964 | 4.4 |
| C1 | smallest preload closed at every angle N | 2600 | 2800 | 7.69 |
| C1 | squash under the tendon mm | 6.33 | 6.09 | 3.79 |
| C1 | nod at 50 mm deg | 7.25 | 6.98 | 3.72 |
| C1 | nod at the K2b mean lever deg | 10.4 | 9.82 | 5.58 |
| C1 | 60A full-footprint edge strain at governing | 0.46 / 0.66 | 0.443 / 0.718 | 8.79 |
| C1 | 2600 N on the smallest passing disc MPa | 6.3 | 6.6 | 4.76 |
| C2 | governing moment T9/10 N m | 57.7 | 57.7 | 0 |
| C2 | governing moment L5/S1 N m | 143 | 143 | 0 |
| C2 | ratio top / bottom | 0.404 | 0.404 | 0 |
| C2 | best single tension N | 2006 | 2006 | 0 |
| C2 | largest residual N m | 42.6 | 42.6 | 0 |
| C2 | residual / closed-disc capacity | 3.4 | 3.3 | 2.94 |
| C2 | tension lost, full bend | 0.065 | 0.065 | 0 |
| C2 | tension lost, bend and twist | 0.185 | 0.185 | 0 |
| C3 | tilt-only edge strain | 0.349 | 0.349 | 0 |
| C3 | with the closing squeeze | 0.698 | 0.698 | 0 |
| C3 | thickness for 25 % mm | 27.9 | 27.9 | 0 |
| C4 | tendon force N | 2854 | 2854 | 0 |
| C4 | doc check stretch mm | 2.14 | 2.14 | 0 |
| C4 | doc check nod deg | 2.46 | 2.46 | 0 |
| C4 | 2 x 4 mm nod deg | 0.84 | 0.83 | 1.19 |
| C4 | print squash nod PA12-CF deg | 0.34 | 0.33 | 2.94 |
| C4 | print squash nod PETG deg | 0.56 | 0.55 | 1.79 |
| C4 | spinous tip behind centre T10/11..T12/L1 mm | 49.4 / 51.9 | 49.5 / 51.7 | 0.385 |
| C5 | kink at 30 mm deg | 8 | 8 | 0 |
| C5 | kink at 50 mm deg | 13.3 | 13.3 | 0 |
| C5 | 4 mm 7x19 flare length mm | 12.9 | 12.9 | 0 |
| C5 | 2 mm break / tendon force | 0.73 | 0.73 | 0 |
| C6 | joint length mm | 34 | 34 | 0 |
| C6 | pitches shorter than a joint | 4 | 4 | 0 |
| C6 | smallest pitch mm | 27.6 | 27.5 | 0.362 |
| C6 | backlash of nine joints deg | 4.5 / 9 | 4.5 / 9 | 0 |
| C6 | canal behind the bend centre mm | 17.3 / 23.1 | 17.5 / 26.7 | 15.6 |
| C6 | slide if run in the canal mm | 20.4 | 22.6 | 10.8 |
| C6 | wall left on the centre line mm | 7.2 / 12.2 | 7.2 / 13.1 | 7.38 |
| C6 | disc area lost to a 15 mm bore % | 10 / 22 | 9 / 22 | 10 |
| C7 | side bend, bottom 1 deg | 2.6 | 2.6 | 0 |
| C7 | side bend, bottom 2 deg | 6.9 | 6.9 | 0 |
| C7 | side bend, bottom 3 deg | 12.6 | 12.6 | 0 |
| C7 | twist, bottom 3 deg | 4 / 7.6 | 4 / 7.6 | 0 |
| C7 | sealed-part moment p95 / max N m | 54.5 / 70.1 | 54.5 / 70.1 | 0 |
| C8 | signals | 6 | 6 | 0 |
| C8 | level angles | 27 | 27 | 0 |
| C8 | block shift per 10 deg moved mm | 45 | 45 | 0 |
| C9 | cable twist stiffness at 1200 N, N m/rad per level | 108 | 108 | 0 |
| C9 | with the governing tendon | 365 | 365 | 0 |
| C9 | disc 60A / 95A N m/rad | 17.9 / 238 | 17.9 / 238 | 0 |
| C9 | unbonded disc friction torque N m | 5.6 | 5.6 | 0 |
| C10 | ball friction at preload N m | 1.2 | 1.2 | 0 |
| C10 | at governing N m | 4.05 | 4.05 | 0 |
| C10 | 60A ring moment at full range N m | 1.81 | 1.81 | 0 |
| C10 | friction / ring, preload and governing | 0.66 / 2.24 | 0.66 / 2.24 | 0 |
| C12 | travel / lever bend, side | 0.209 / 0.21 | 0.197 / 0.21 | 5.74 |
| C12 | crown radius ahead mm | 37 / 194 | 38 / 184 | 5.16 |
| C12 | crown radius behind mm | 52 / 277 | 50 / 273 | 3.85 |
| C12 | crown radius side mm | 50 / 160 | 50 / 160 | 0 |
| C12 | largest forward roll mm | 9.1 | 9.1 | 0 |
| C13 | K2b tapered behind the lamina: worst level deg | 4.69 | -4.32 | 192 |
| C13 | junction error deg | -8.9 | -8.6 | 3.37 |
| C13 | cases with a level on a stop | 13 | 13 | 0 |
| C13 | through the pedicles: worst deg | -5.11 | -5.11 | 0 |
| C13 | uniform 50: worst deg | 6.37 | 6.37 | 0 |
| C13 | K2b at 2400 N / 600 N: worst deg | 4.09 / 5.65 | 3.08 / -5.11 | 190 |
| C14 | largest flexion-stop moment N m | 59.5 | 55.9 | 6.05 |
| C14 | largest strap force N | 1070 | 1017 | 4.95 |
| C14 | largest front-rim force N | 8601 | 7503 | 12.8 |
| C14 | largest extension-stop moment N m | 54.7 | 55.5 | 1.46 |
| C14 | largest spinous force N | 1306 | 1342 | 2.76 |
| C14 | largest side-stop moment N m | 42.6 | 42.6 | 0 |
| C14 | fitted spinous gaps mm | -2.6 / 13.8 | 3.4 / 14.3 | 231 |
| C14 | gaps needed mm | 0.7 / 3.94 | 0.67 / 3.88 | 4.29 |
| C15 | back tendon if alone N | 3100 | 2932 | 5.42 |
| C15 | front N | 3411 | 3321 | 2.64 |
| C15 | side each N | 2011 | 2007 | 0.199 |
| C15 | factors back / front / side | 5.4 / 4.9 / 4.1 | 5.7 / 5 / 4.2 | 5.56 |
| C15 | peak squeeze N | 4611 | 4521 | 1.95 |
| C15 | unloaded full forward bend N | 318 | 295 | 7.23 |
| C16 | K2b nod PA12-CF / PETG deg | 2.01 / 2.36 | 1.85 / 2.17 | 8.05 |
| C16 | cable stretch mm | 0.79 | 0.75 | 5.06 |
| C16 | K1 nod deg | 7.25 | 6.98 | 3.72 |
| C17 | contact pressure at 1200 N MPa | 464 / 1119 | 474 / 1127 | 2.15 |
| C17 | at the peak squeeze MPa | 1752 | 1754 | 0.114 |
| C17 | yield needed at peak / at preload MPa | 1095 / 699 | 1096 / 704 | 0.715 |
| C17 | junction crown height change mm | 0.116 / 0.137 | 0.11 / 0.125 | 8.76 |
| C18 | weight above N | 307 | 307 | 0 |
| C18 | friction needed at 1200 N | 0.26 | 0.26 | 0 |
| C18 | friction needed at governing | 0.07 | 0.07 | 0 |
| C19 | pattern 4: back factor | 2.7 | 2.8 | 3.7 |
| C19 | pattern 2-each-side: governing tension N | 9152 | 9255 | 1.12 |
| C19 | pattern 6: drives hold at rest N | 600 | 600 | 0 |
| C19 | series spring pays out mm | 39 | 37 | 5.13 |
| C20 | spring force N | 1200 | 1200 | 0 |
| C20 | full forward bend lengthens each run mm | 9.1 | 9 | 1.1 |
| C20 | spring cable behind the apex mm | 1.6 / 7.2 | 1.6 / 7.2 | 0 |
| C20 | standing moment N m | 1.9 / 8.6 | 1.9 / 8.6 | 0 |
| C21 | back travel full flexion / extension mm | 40.7 / 12.1 | 41.9 / 12.5 | 3.31 |
| C21 | front travel mm | 18.1 / 8.6 | 18.8 / 8.6 | 3.87 |
| C21 | stepped mismatch, even motion mm | -3.1 / 7.1 | -3 / 6.8 | 4.22 |
| C21 | lost motion stepped / profiled deg | 12 / 5.2 | 11.5 / 5.2 | 4.17 |
| C21 | profiled mismatch mm | -0.2 / 1.8 | -0.2 / 1.7 | 5.56 |
| C21 | fixed pivots, stepped mm | -0.4 / 0.6 | -0.6 / 0.6 | 50 |
| C22 | largest kink deg | 7.6 | 7.6 | 0 |
| C22 | longest flare mm | 8.3 | 8.3 | 0 |
| C22 | deepest flare mm | 0.7 | 0.7 | 0 |
| C22 | tension lost, bend + twist % | 17 | 17.1 | 0.588 |
| C23 | driven twist each way deg | 6.6 | 6.6 | 0 |
| C23 | joint angle deg | 3.2 | 3.2 | 0 |
| C23 | shaft slide mm | 3.6 | 3.7 | 2.78 |
| C23 | facet force per facet N | 377 / 1050 | 368 / 1050 | 2.39 |
| C23 | facet distance from the mid-line mm | 8.1 / 22.4 | 8.1 / 23 | 2.68 |
| C23 | facet stress MPa | 4.7 / 13.1 | 4.6 / 13.1 | 2.13 |
| C24 | under the flange at 1200 N MPa | 2.7 | 2.7 | 0 |
| C24 | at the peak squeeze MPa | 10.2 | 10 | 1.96 |
| C24 | PETG strength used / sustained MPa | 13.4 / 3.4 | 13.4 / 3.4 | 0 |
| C25 | K2b parts / kinds | 175 / 29 | 175 / 29 | 0 |
| C25 | K2b mass kg | 0.85 | 0.85 | 0 |
| C25 | K1 parts / kinds | 166 / 28 | 166 / 28 | 0 |
| C26 | T8/9: length mm, driven deg, parts | 292 / 9.1 / 194 | 290 / 9.1 / 194 | 0.685 |
| C26 | T8/9: nod deg | 2.23 / 2.63 | 2.06 / 2.43 | 7.62 |
| C26 | T8/9: worst level error deg | 5.17 | -4.42 | 186 |
| C26 | T7/8: length mm, driven deg, parts | 318 / 11.4 / 213 | 316 / 11.4 / 213 | 0.629 |
| C26 | T7/8: worst level error deg | 5.51 | -4.54 | 182 |
| C27 | body-centre offset along ap, L2 / L3 / L4 / L5 mm | 3 / 7.6 / 13.9 / 19.1 | 0 / 0 / 0.5 / 0.4 | 100 |
| C27 | body-centre offset, length, T9..L5 largest mm | 19.1 | 0.88 | 95.4 |
| C27 | disc depth mm | 29.3 / 39.5 | 29.4 / 41.2 | 4.3 |
| C27 | disc width mm | 30.7 / 54.7 | 30.7 / 54.7 | 0 |
| C27 | disc thickness mm | 5.9 / 11.5 | 5.9 / 11.2 | 2.61 |
| C27 | pitch mm | 27.6 / 38.2 | 27.5 / 37.1 | 2.88 |
| C27 | canal inscribed mm | 12.7 / 16.6 | 12.5 / 17.2 | 3.61 |
| C28 | forward / back / side / twist range deg | 57.1 / 20.4 / 31.4 / 12.1 | 57.1 / 20.4 / 31.4 / 12.1 | 0 |
| C29 | share-matched set: share error uniform / tapered % | 25 / 18 | 17 / 23 | 32 |
| C29 | its squash mm | 6.8 | 6.36 | 6.47 |
| C29 | its nod at 50 mm deg | 7.79 | 7.29 | 6.42 |
| C29 | squeeze to stay closed at every angle N | 3865 | 3694 | 4.42 |
| C29 | moments at full range N m | 9.06 / 13.8 | 8.13 / 11.3 | 18.5 |
| C30 | junction fill mm | 8.3 / 12.9 | 8.3 / 13.4 | 3.88 |
| C30 | L2/3..L4/5 fill mm | 3.3 / 3.8 | 3.4 / 4.1 | 7.89 |
| C30 | L1/2 and L5/S1 fill (negative = trim) mm | -5.6 / -0.6 | 0.2 / -0.3 | 104 |
| C30 | junction fill ahead of the tip line mm | 8.2 / 18.9 | 8.6 / 19.2 | 4.88 |
| C30 | L4/5 and L5/S1 stop ahead of the tip line mm | 1.5 / -7.3 | 17.2 / 12.6 | 1047 |
| C31 | pulley radii front / back mm | 50 / 112 | 50 / 111 | 0.893 |
| C31 | bend shaft torque N m | 349 | 327 | 6.3 |
| C31 | side shaft torque N m | 101 | 100 | 0.99 |
| C31 | twist shaft N m | 16.9 | 16.9 | 0 |

C11 quotes no number (closed-form checks in round 1's tests). C27's numbers are read from the two levels.json files.

## The five claims Athena weakened in round 1

| Claim | Unsourced or stale in round 1 | This round | Resolved |
|---|---|---|---|
| C6 | joint rows (Huco 13 mm, 65 N m break, 34 mm) unsourced; backlash 0.5 to 1.0 deg per joint unsourced; stale lumbar canal | Ruland US10 / US14 and HPC JCS02/SS rows (hardware.md, fetch-summary): 57.2 to 76.2 mm long; backlash per joint 28 to 45 arcmin from twist.py's constants (hardware.md lists per-size backlash as not sourced); canal from the regenerated meshes | partly |
| C7 | Pearcy 1984 per-level flexion / extension split unsourced; stale lumbar meshes | anatomy-dynamics.md S1 (Pearcy 1985 thesis) holds the table but its OCR is unreadable through the fetch tool: still unsourced; S2 (upright MRI, fetch-summary) supports the shape only; meshes regenerated | partly |
| C21 | lumbar geometry from stale meshes; poses outside the 26 holds and combined axes not covered | regenerated meshes; this round's full solve over the walking reversal cases, both axes, shows zero dead band for ratio-matched fixed pivots and no fix for the crown; the claim is overturned | yes |
| C23 | joint rows 'matched by order', backlash unsourced, lumbar facet positions from stale meshes | joint rows re-read (hardware.md, fetch-summary; angle and speed basis of the Ruland rating not stated); backlash per size still unsourced; facets from the regenerated meshes; the claim is overturned | partly |
| C24 | the 25 % sustained-load fraction unsourced; a tensile layer strength used | materials.md P1 (Mercado-Colmenero 2020, compressive yield Z 22.5 MPa, fetch-summary) and P6 (Romeijn 2022 creep law, flexural, 22 h, fetch-summary): 2.56 MPa at 1 % in 10^4 h ([design] criterion); compressive creep of printed PETG still unsourced | partly |

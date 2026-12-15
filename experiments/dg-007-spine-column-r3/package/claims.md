# dg-007-spine-column-r3: claims

Numbered claims, one per paragraph, `C<n>:` first. Each names the script in `package/scripts/` that reproduces it, the json file and key path, and the numbers it produces. Each claim ends with machine-readable lines: `check: <file under package/> :: <key path> == <value>` (the value as cited, at its cited precision; terms joined by ` / `, ` * `, ` - `, ` + ` are evaluated left to right) and, where a number has no json key, `nocheck:` with the reason. `tests/test_claims.py` reloads every check line and asserts that every number written in a claim is covered by one of its check or nocheck lines.

How to rerun, from `package/scripts/`: `python rom.py`, `python springs.py`, `python spring_room.py`, `python spring_fit2.py`, `python build_spring_model.py`, `python twist_design.py`, `python twist_fit.py`, `python materials.py`, `python detail.py`, `python bom.py`. Tests: `python -m pytest experiments/dg-007-spine-column-r3/tests -q -p no:cacheprovider` from the repo root.

Names. The lead column is round 2's L2 (B_custom_core): an aluminium dome of sphere radius 12 mm in a POM cup at each level, a `16 x 13` mm aluminium tube through each vertebra between aluminium end plates, front levers at 0.57 of the back, preload back 882 / front 1300 / side 300 N. Redistribution is the lower-versus-upper shift of bend in degrees and chest shift the chest's displacement in mm, measured as memo 121's thread did; the reference to beat is 5.4 deg / 16 mm. Two share bases are used: `invivo` (per-level shares from this round's primary range table, `rom.json`) and `round2` (round 2's range shares, which memo 121 used). `T_full` is the spring force at the end of a level's range. Source tags: `primary` (read in the original), `fetch-summary` (read through a summarising fetch tool), `[design]` (a choice), `unsourced` (recalled).

Method limits that apply to every claim. First-order statics, one bend axis at a time, small angles, rigid parts except tendons, ring and springs. Friction and spring axial stiffness are absent from the column solver. No maker PDF was read: every catalogue row (springs, bearings, plastics, aluminium) is `fetch-summary` or `unsourced`.

## A. Springs

### Reference and basis

C1: The memo 121 reference is reproduced. `springs.py` -> `data/springs.json` `reference`: with round 2's ring and no springs, `hang lean 60` gives 5.43 deg of redistribution and 16.21 mm of chest shift (15.79 mm on the linear measure), against memo 121's 5.4 deg / 16 mm. `reproduced` is true. Linear springs of equal rate on the ring leave the angles unchanged (largest difference 0.0 deg). The worst level error in that hold is 3.065 deg.
check: data/springs.json :: reference.redistribution_deg == 5.43
check: data/springs.json :: reference.chest_shift_mm == 16.21
check: data/springs.json :: reference.chest_shift_linear_mm == 15.79
check: data/springs.json :: reference.reproduced == true
check: data/springs.json :: reference.linear_springs_equal_ring_max_angle_diff_deg == 0.0
check: data/springs.json :: reference.hold_detail.worst_level_error_deg == 3.065
check: data/springs.json :: constants.reference_redistribution_deg.value == 5.4
check: data/springs.json :: constants.reference_chest_shift_mm.value == 16

C2: The reference column scores much worse on the in-vivo basis than on round 2's. `springs.py` -> `data/springs.json` `reference.round2_basis`, `reference.invivo_basis`: over all holds the no-spring column's worst case is 5.53 deg / 16.46 mm on round 2's shares (`side lean 60`) and 11.41 deg / 34.03 mm on the in-vivo shares (`side lean 75`). Its worst unloaded share error is 0.0151 on round 2's shares and 0.609 on the in-vivo shares. So the 5.4 deg / 16 mm target was set on a basis that this round's range table replaces, and the same hardware is about twice as far from the human on the new basis. `spring_fit2.py` recomputes the same four numbers (`data/spring_fit2.json` `reference_recomputed`: 5.531 / 16.46 and 11.41 / 34.03).
check: data/springs.json :: reference.round2_basis.worst_redistribution_deg == 5.53
check: data/springs.json :: reference.round2_basis.worst_chest_shift_mm == 16.46
check: data/springs.json :: reference.invivo_basis.worst_redistribution_deg == 11.41
check: data/springs.json :: reference.invivo_basis.worst_chest_shift_mm == 34.03
check: data/springs.json :: reference.round2_basis.unloaded_share_worst == 0.0151
check: data/springs.json :: reference.invivo_basis.unloaded_share_worst == 0.609
check: data/spring_fit2.json :: reference_recomputed.round2.worst_redistribution_deg == 5.531
check: data/spring_fit2.json :: reference_recomputed.invivo.worst_chest_shift_mm == 34.03
check: data/springs.json :: constants.reference_redistribution_deg.value == 5.4
check: data/springs.json :: constants.reference_chest_shift_mm.value == 16

C3: The in-vivo basis cannot be met with V1's junction ranges, whatever the springs. `springs.py` -> `data/springs.json` `shares.stop_floor.invivo`: on the in-vivo shares a level reaches its V1 stop early (T11/12 at 0.3967 of the flexion pose), so even a perfect spring set leaves a redistribution floor of 0.95 deg at `forward 45 deg lean`, 3.58 deg at `forward 60 deg lean` and 6.62 deg at `forward 75 deg lean`, and 1.91 deg at full side bend. On round 2's shares every floor is 0.0. The floor at `forward 75 deg lean` alone is above the 5.4 deg target. Clearing it needs wider junction stops, which V1 fixes.
check: data/springs.json :: shares.stop_floor.invivo.first_stop.flex.least_pose_fraction_where_a_level_meets_its_stop == 0.3967
check: data/springs.json :: shares.stop_floor.invivo.first_stop.flex.level == "T11/12"
check: data/springs.json :: shares.stop_floor.invivo.redistribution_floor_deg["forward 45 deg lean"] == 0.95
check: data/springs.json :: shares.stop_floor.invivo.redistribution_floor_deg["forward 60 deg lean"] == 3.58
check: data/springs.json :: shares.stop_floor.invivo.redistribution_floor_deg["forward 75 deg lean"] == 6.62
check: data/springs.json :: shares.stop_floor.invivo.redistribution_floor_deg["side at 1 of range"] == 1.91
check: data/springs.json :: shares.stop_floor.round2.redistribution_floor_deg["forward 75 deg lean"] == 0.0
check: data/springs.json :: constants.reference_redistribution_deg.value == 5.4

### Solver

C4: The slider page's solver matches the Python solver. `build_spring_model.py` -> `data/spring_model_check.json`: over 18 cases the largest angle difference is 0.0 deg, the largest redistribution difference 0.0 deg, the page's own metric port 0.0 deg, and the largest pivot load difference 0.000002 N (rounding). It reproduces the reference at 5.429835 deg / 16.214396 mm. The bar is 0.05 deg [design]; `gate.pass` is true. Both solvers leave out friction and spring axial stiffness, so the page agrees with a model that has the same blind spots. The check was run in node, not in a browser.
check: data/spring_model_check.json :: n_cases == 18
check: data/spring_model_check.json :: max_abs_angle_diff_deg == 0.0
check: data/spring_model_check.json :: max_abs_redistribution_diff_deg == 0.0
check: data/spring_model_check.json :: max_abs_metric_port_redistribution_diff_deg == 0.0
check: data/spring_model_check.json :: max_abs_N_pivot_diff_n == 2e-06
check: data/spring_model_check.json :: reference_reproduced.ring_hang_lean_60_redistribution_v1_basis_deg == 5.429835
check: data/spring_model_check.json :: reference_reproduced.ring_hang_lean_60_chest_shift_v1_basis_mm == 16.214396
check: data/spring_model_check.json :: gate.pass == true
nocheck: the 0.05 deg bar is written in the text of gate.criterion, not as a number

<!-- SPRING SET CLAIMS: lead fills C-numbers here -->

### Trade

C5: No spring setting beats 5.4 deg / 16 mm on the in-vivo basis while passing cables, pivot and nod; on round 2's basis some do. `springs.py` -> `data/springs.json` `verdict`, `trade_curve`: on the in-vivo basis the stiffest A1 setting that passes cables, pivot and nod is `T_full` 1200 N, at 9.47 deg / 29.02 mm; 1600 N gives 8.44 deg / 24.58 mm but fails the cable gate. On round 2's basis A1 at 1600 N gives 4.42 deg / 13.36 mm and A1 with per-level levers at 1600 N 3.28 deg / 11.57 mm, both under the reference. Every setting on the in-vivo basis fails the 25 % unloaded share gate.
check: data/springs.json :: verdict.any_setting_beats_5_4_deg_16_mm_passing_cable_pivot_nod.invivo == false
check: data/springs.json :: verdict.any_setting_beats_5_4_deg_16_mm_passing_cable_pivot_nod.round2 == true
check: data/springs.json :: verdict.limits.invivo.A1.largest_t_full_passing_cable_pivot_nod == 1200
check: data/springs.json :: trade_curve[3].worst_redistribution_deg == 9.47
check: data/springs.json :: trade_curve[3].worst_chest_shift_mm == 29.02
check: data/springs.json :: trade_curve[4].t_full_n == 1600
check: data/springs.json :: trade_curve[4].worst_redistribution_deg == 8.44
check: data/springs.json :: trade_curve[4].worst_chest_shift_mm == 24.58
check: data/springs.json :: verdict.limits.invivo.A1.fails_there[3] == "G5_cables"
check: data/springs.json :: trade_curve[22].worst_redistribution_deg == 4.42
check: data/springs.json :: trade_curve[22].worst_chest_shift_mm == 13.36
check: data/springs.json :: trade_curve[28].worst_redistribution_deg == 3.28
check: data/springs.json :: trade_curve[28].worst_chest_shift_mm == 11.57
check: data/springs.json :: constants.share_gate_fraction.value == 0.25
check: data/springs.json :: constants.reference_redistribution_deg.value == 5.4
check: data/springs.json :: constants.reference_chest_shift_mm.value == 16
check: data/springs.json :: trade_curve[3].t_full_n == 1200

C6: The best in-vivo A1 setting passes the hard gates but misses the share gate by a wide margin. `springs.py` -> `data/springs.json` `recommended` (`A1|invivo|1200`): it passes the hard gates (cables, pivot, nod, zero dead band) but its unloaded share error is 0.5511 at T11/12 (gate 0.25), and its worst case is 9.47 deg / 29.02 mm against the in-vivo reference column's 11.41 / 34.03. Its cable factor is 4.06 against the 4.0 bar, a margin of 1.6 %. Nod at the governing load 0.44 deg (bar 3.0), walking 0.72 unsealed and 0.93 sealed (bar 1.0). `promising_here` is false.
check: data/springs.json :: recommended.label == "A1|invivo|1200"
check: data/springs.json :: recommended.passes_hard_gates == true
check: data/springs.json :: recommended.summary.unloaded_share_worst == 0.5511
check: data/springs.json :: recommended.summary.worst_redistribution_deg == 9.47
check: data/springs.json :: recommended.summary.worst_chest_shift_mm == 29.02
check: data/springs.json :: reference.invivo_basis.worst_redistribution_deg == 11.41
check: data/springs.json :: reference.invivo_basis.worst_chest_shift_mm == 34.03
check: data/springs.json :: recommended.summary.cable_factor_min == 4.06
check: data/springs.json :: constants.cable_factor_min.value == 4.0
check: data/springs.json :: recommended.summary.cable_factor_min / 4.0 - 1 == 0.016
check: data/springs.json :: recommended.summary.nod_gov_deg == 0.44
check: data/springs.json :: constants.nod_governing_max_deg.value == 3.0
check: data/springs.json :: recommended.summary.nod_walk_unsealed_deg == 0.72
check: data/springs.json :: recommended.summary.nod_walk_sealed_deg == 0.93
check: data/springs.json :: constants.nod_walk_max_deg.value == 1.0
check: data/springs.json :: trade_curve[3].beats_and_passes_cable_pivot_nod == false
check: data/springs.json :: constants.share_gate_fraction.value == 0.25

C7: The springs at A1 1200 N add little squeeze but raise the peak pivot pressure. `springs.py` -> `data/springs.json` `recommended.summary`: the largest standing pivot load is 2848 N against the tendon squeeze of 2782 N; the springs add between -87.8 N (T9/10) and +65.6 N (L5/S1) per level. Standing pivot pressure 9.80 MPa (round 2's column 9.64), peak 19.08 MPa (round 2's 13.97), lowest pivot load 1158 N (no lift-off). These use round 2's levers and preloads, which C36 and C38 move.
check: data/springs.json :: recommended.summary.standing_N_pivot_largest_n == 2848
check: data/springs.json :: recommended.summary.standing_tendon_squeeze_n == 2782
check: data/springs.json :: recommended.summary.standing_added_by_springs_n[0] == -87.8
check: data/springs.json :: recommended.summary.standing_added_by_springs_n[8] == 65.6
check: data/springs.json :: recommended.summary.pressure_standing_mpa == 9.80
check: data/springs.json :: reference.invivo_basis.pressure_standing_mpa == 9.64
check: data/springs.json :: recommended.summary.pressure_peak_mpa == 19.08
check: data/springs.json :: reference.invivo_basis.pressure_peak_mpa == 13.97
check: data/springs.json :: recommended.summary.lowest_N_pivot_n == 1158
check: data/springs.json :: recommended.label == "A1|invivo|1200"
nocheck: 1200 N is the T_full setting named in the keys

C8: The springs keep zero dead band and do not make G2 pass as written. `springs.py` -> `data/springs.json` `recommended.summary`: dead band 0.0 deg; a bend tendon still goes slack at 59.2 N m forward-back (one direction) and 22.3 to 22.9 N m sideways, below round 2's reversal bound. Stiffness while one tendon is slack is 32.2 N m/deg against 65.4 taut. G2 here is the zero-dead-band reading, not the as-written reading.
check: data/springs.json :: recommended.summary.g2_dead_band_deg == 0.0
check: data/springs.json :: recommended.summary.g2_first_slack_fe_nm.minus == 59.2
check: data/springs.json :: recommended.summary.g2_first_slack_lat_nm.plus == 22.3
check: data/springs.json :: recommended.summary.g2_first_slack_lat_nm.minus == 22.9
check: data/springs.json :: recommended.summary.g2_least_stiffness_while_slack_nm_per_deg == 32.2
check: data/springs.json :: recommended.summary.g2_least_taut_stiffness_nm_per_deg == 65.4

C9: The transverse (side) units couple into forward bend, and at two levels they cannot sit where the side-bend target needs them. `springs.py` -> `data/springs.json` `A1.coupling.invivo`: at T9/10 the side units sit 30.5 mm from the pivot front-to-back where at most 29.5 mm keeps their forward-bend share on target (1.07 x over); at T11/12 they sit at 27.25 mm against at most 16.73 mm (2.65 x over). Putting the side units on the pivot line (`A1ap0`) removes the coupling but fails nod at every `T_full` on the in-vivo basis (largest passing setting: none).
check: data/springs.json :: A1.coupling.invivo[0].ap_mm == 30.5
check: data/springs.json :: A1.coupling.invivo[0].ap_max_mm == 29.5
check: data/springs.json :: A1.coupling.invivo[0].side_pair_over_forward_target == 1.07
check: data/springs.json :: A1.coupling.invivo[2].ap_mm == 27.25
check: data/springs.json :: A1.coupling.invivo[2].ap_max_mm == 16.73
check: data/springs.json :: A1.coupling.invivo[2].side_pair_over_forward_target == 2.65
check: data/springs.json :: verdict.limits.invivo.A1ap0.largest_t_full_passing_cable_pivot_nod == null
check: data/springs.json :: verdict.limits.invivo.A1ap0.fails_there[3] == "nod"

C10: Spring preload trades share accuracy for walking stiffness, and full preload locks the column. `springs.py` -> `data/springs.json` `A1.preload_effect`, `A1.preload`: with no preload the share error at small bend is 0.5513; at 50 % preload 0.646; at 100 % preload T9/10 is held by the preload and the share error is 1.0. At 10 % preload the breakaway moment per level is 0.85 to 1.10 N m. At 100 % preload the cable factor drops to 3.47, under the 4.0 bar.
check: data/springs.json :: A1.preload_effect["0"].share_error_at_0_05 == 0.5513
check: data/springs.json :: A1.preload_effect["50"].share_error_at_0_05 == 0.646
check: data/springs.json :: A1.preload_effect["100"].levels_held_at_0_05[0] == "T9/10"
check: data/springs.json :: A1.preload_effect["100"].share_error_at_0_05 == 1.0
check: data/springs.json :: A1.preload_effect["10"].breakaway_fe_nm[3] == 0.85
check: data/springs.json :: A1.preload_effect["10"].breakaway_fe_nm[8] == 1.10
check: data/springs.json :: A1.preload["preload|invivo|1200|100"].cable_factor_min == 3.47
check: data/springs.json :: constants.cable_factor_min.value == 4.0
nocheck: 10, 50 and 100 % are the preload_effect keys (spring preload as a share of the spring's end force)

C11: The results are not sensitive to the spring rates at the stock tolerance. `springs.py` -> `data/springs.json` `sensitivity`: the largest change of worst redistribution is 0.59 deg and of share error 0.08 over the rate and position perturbations tried.
check: data/springs.json :: sensitivity.largest_redistribution_change_deg == 0.59
check: data/springs.json :: sensitivity.largest_share_change == 0.08

C12: Matching A1 to stock rates changes almost nothing, but the stock match ignores fit. `springs.py` -> `data/springs.json` `stock`: 18 stock units replace the ideal rates with a largest rate error of 5.0 % and no unmatched unit; the column then scores 9.46 deg / 29.10 mm and share error 0.5505. Every catalogue row is `fetch-summary`, and this join did not check whether the unit fits in the room (C13 to C17 do).
check: len(data/springs.json :: stock.selection) == 18
check: data/springs.json :: stock.largest_rate_error == 0.050
check: data/springs.json :: stock.unmatched_units == 0
check: data/springs.json :: stock.summary.worst_redistribution_deg == 9.46
check: data/springs.json :: stock.summary.worst_chest_shift_mm == 29.10
check: data/springs.json :: stock.summary.unloaded_share_worst == 0.5505

### Placement and room

C13: The springs do not fit on the midline between the spinous processes. `spring_room.py` -> `data/spring_room.json` `levels[].sites.midline.d_max_for_len["20"]`: for a 20 mm long unit the largest diameter that fits on the midline is 1.46 mm at T9/10, 2.90 mm at T10/11, 0.24 mm at T11/12, 1.16 mm at T12/L1, 0.0 mm at L1/2 to L4/5 and 3.39 mm at L5/S1. The ticket's placement (one unit between neighbouring spinous processes) has no room at any level for any stock spring.
check: data/spring_room.json :: levels[0].sites.midline.d_max_for_len["20"] == 1.46
check: data/spring_room.json :: levels[1].sites.midline.d_max_for_len["20"] == 2.90
check: data/spring_room.json :: levels[2].sites.midline.d_max_for_len["20"] == 0.24
check: data/spring_room.json :: levels[3].sites.midline.d_max_for_len["20"] == 1.16
check: data/spring_room.json :: levels[4].sites.midline.d_max_for_len["20"] == 0.0
check: data/spring_room.json :: levels[7].sites.midline.d_max_for_len["20"] == 0.0
check: data/spring_room.json :: levels[8].sites.midline.d_max_for_len["20"] == 3.39
nocheck: 20 mm is the unit length named in the key d_max_for_len["20"]

C14: Behind the column, every posterior site together still fails at 1200 N. `spring_room.py` -> `data/spring_room.json` `summary_by_t_full["1200"]`, `gates`, `join`: forward-back units fit only at T9/10, T10/11 and T11/12 and side units at six levels (T10/11, T12/L1 to L4/5). The forward-back shortfall at the lower levels is 4.78 mm at T12/L1, 7.85 mm at L1/2, 6.88 mm at L2/3, 8.38 mm at L3/4. No `T_full` fits every level (`largest_t_full_all_levels_fit` null). G4 fit fails. G5 spring life at `10^7` cycles is not shown, because no maker life rating was read.
check: data/spring_room.json :: summary_by_t_full["1200"].levels_fe_fit[2] == "T11/12"
check: len(data/spring_room.json :: summary_by_t_full["1200"].levels_lb_fit) == 6
check: data/spring_room.json :: join[42].shortfall_mm == 4.78
check: data/spring_room.json :: join[54].shortfall_mm == 7.85
check: data/spring_room.json :: join[66].shortfall_mm == 6.88
check: data/spring_room.json :: join[78].shortfall_mm == 8.38
check: data/spring_room.json :: largest_t_full_all_levels_fit == null
check: data/spring_room.json :: gates.G4_fit_at_1200 == false
check: data/spring_room.json :: gates.G5_life_at_1e7_shown == false
check: data/springs.json :: recommended.label == "A1|invivo|1200"
nocheck: 1200 N is the T_full setting named in the keys

C15: Moving the back tendons out of the gutter does not make room. `spring_fit2.py` -> `data/spring_fit2.json` `gutter_tendon_study`: the gain at T10/11 is 0.27 mm, and no forward-back unit fits at 1200 N at any level with the back tendons moved. At L3/4 the gutter has 13.22 mm of room for a unit that needs more.
check: data/spring_fit2.json :: gutter_tendon_study.room["T10/11"].gain_mm == 0.27
check: data/spring_fit2.json :: gutter_tendon_study.fe_fits_at_1200_with_back_tendons_moved["T9/10"] == false
check: data/spring_fit2.json :: gutter_tendon_study.fe_fits_at_1200_with_back_tendons_moved["L3/4"] == false
check: data/spring_fit2.json :: sweep["plus_32_40|best_fit|1200"].levels["L3/4"].misses.fe.gutter.largest_room_d_mm == 13.22
check: data/springs.json :: recommended.label == "A1|invivo|1200"
nocheck: 1200 N is the T_full setting named in the keys

C16: Front outriggers and a side site fit 12 of the 18 level-axes at 1200 N; the four lowest levels stay open. `spring_fit2.py` -> `data/spring_fit2.json` `sweep["plus_32_40|best_fit|1200"]`, `verdict`: forward-back units fit in front at T9/10 to L1/2 and side units at the side site at T9/10 to L3/4; L2/3 and L3/4 have no forward-back unit and L4/5 and L5/S1 have neither. At L3/4 the best front unit is 46.0 mm too long. At 1600 N five levels miss. The script's verdict is `fallback`.
check: data/spring_fit2.json :: sweep["plus_32_40|best_fit|1200"].fits_every_level == false
check: len(data/spring_fit2.json :: sweep["plus_32_40|best_fit|1200"].levels_not_fitting) == 4
check: data/spring_fit2.json :: sweep["plus_32_40|best_fit|1200"].levels["L1/2"].fe.site == "front"
check: data/spring_fit2.json :: sweep["plus_32_40|best_fit|1200"].levels["L3/4"].lb.site == "side0"
check: data/spring_fit2.json :: sweep["plus_32_40|best_fit|1200"].levels["L4/5"].lb == null
check: data/spring_fit2.json :: sweep["plus_32_40|best_fit|1200"].levels["L3/4"].misses.fe.front.len_over_mm == 46.0
check: len(data/spring_fit2.json :: sweep["plus_32_40|best_fit|1600"].levels_not_fitting) == 5
check: data/spring_fit2.json :: verdict == "fallback"
check: 9 + 9 - 4 - 2 == 12
nocheck: 18 level-axes are 9 levels x 2 axes; 12 is counted from the per-level fe and lb entries of the sweep
check: data/spring_fit2.json :: sweep["plus_32_40|best_fit|1600"].t_full_n == 1600

C17: The partial front set beats the reference on round 2's basis but not on the in-vivo basis, and it lifts the pivot off. `spring_fit2.py` -> `data/spring_fit2.json` `evaluations["plus_32_40|best_fit|1200|no_breakaway"]`: round 2's basis 4.19 deg / 12.42 mm with a share error of 25.93 % (gate 25 %); in-vivo basis 11.32 deg / 32.65 mm and 69.3 %. The lowest pivot load is -934 N: the dome lifts out of the cup in some hold, which the G5 pivot check forbids. With the selected stock parts and their breakaway friction (`as_selected`) the result is worse: 6.60 / 19.84 on round 2's basis and 12.78 / 37.33 in vivo. At 1600 N: 3.00 deg / 9.13 mm on round 2's basis, 10.03 / 29.33 in vivo, cable factor 4.01, lowest pivot load -1591 N.
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].round2.worst_redistribution_deg == 4.19
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].round2.worst_chest_shift_mm == 12.42
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].round2.unloaded_share_error_pct_worst == 25.93
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.worst_redistribution_deg == 11.32
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.worst_chest_shift_mm == 32.65
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.unloaded_share_error_pct_worst == 69.3
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot.lowest_N_pivot_n == -934
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|as_selected"].round2.worst_redistribution_deg == 6.60
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|as_selected"].round2.worst_chest_shift_mm == 19.84
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|as_selected"].invivo.worst_redistribution_deg == 12.78
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|as_selected"].invivo.worst_chest_shift_mm == 37.33
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1600|no_breakaway"].round2.worst_redistribution_deg == 3.00
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1600|no_breakaway"].round2.worst_chest_shift_mm == 9.13
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1600|no_breakaway"].invivo.worst_redistribution_deg == 10.03
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1600|no_breakaway"].invivo.worst_chest_shift_mm == 29.33
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1600|no_breakaway"].invivo.cable_factor_min == 4.01
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1600|no_breakaway"].invivo.pivot.lowest_N_pivot_n == -1591
nocheck: the 25 % share gate is the ticket's Promising rule (springs.json constants.share_gate_fraction 0.25)
check: data/spring_fit2.json :: sweep["plus_32_40|best_fit|1600"].t_full_n == 1600

C18: With the front units the standing pivot pressure passes POM-C on no basis that counts the springs. `spring_fit2.py` -> `data/spring_fit2.json` `evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot`: the largest standing pivot pressure is 11.62 MPa and the peak 18.46 MPa. POM-C on the ISO 604 route (11.18 MPa) gives a standing ratio of 1.039 (fails). Ertalyte TX (ratio 0.771) and bearing PEEK (0.520) pass on pressure but the check still fails them, because the pivot lifts off (C17).
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot.largest_standing_mpa == 11.62
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot.largest_peak_mpa == 18.46
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot.materials["pom_c (ISO 604 x K_POM)"].long_term_allow_mpa == 11.18
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot.materials["pom_c (ISO 604 x K_POM)"].ratio_standing == 1.039
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot.materials["pet_p_tx (Ertalyte TX)"].ratio_standing == 0.771
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot.materials["pet_p_tx (Ertalyte TX)"].pass == false
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot.materials["peek_bearing (Ketron HPV)"].ratio_standing == 0.520
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot.materials["peek_bearing (Ketron HPV)"].pass == false
nocheck: ISO 604 is a standard's name, not a result

C19: Units placed side by side collide, and the cage room is tight. `spring_fit2.py` -> `data/spring_fit2.json` `g4_between_units`, `harmonia`, `harmonia_claim_l`, `rods`: the side units at L2/3 and L3/4 overlap by 2.04 mm (fails). The springs claim 0.31 L in the thorax and 0.087 L in the abdomen; Harmonia's thorax is already 54.2 to 103.1 % filled (14.39 L usable), so the thorax claim may not fit on the fullest body plan. A rod-spring alternative at L3/4 needs 73 pultruded CFRP rods (903.9 square mm of bundle) and is not a candidate.
check: data/spring_fit2.json :: g4_between_units.least_clearance_mm == -2.04
check: data/spring_fit2.json :: g4_between_units.pass == false
check: data/spring_fit2.json :: harmonia_claim_l.thorax == 0.31
check: data/spring_fit2.json :: harmonia_claim_l.abdomen == 0.087
check: data/spring_fit2.json :: harmonia.thorax.fill_pct_least == 54.2
check: data/spring_fit2.json :: harmonia.thorax.fill_pct_most == 103.1
check: data/spring_fit2.json :: harmonia.thorax.usable_l == 14.39
check: data/spring_fit2.json :: rods.cfrp_pultruded[6].rods == 73
check: data/spring_fit2.json :: rods.cfrp_pultruded[6].bundle_area_mm2 == 903.9

C20: The two room studies disagree about which side-bend levels fit. `spring_room.py` -> `data/spring_room.json` `summary_by_t_full["1200"].levels_lb_fit` lists L4/5 as fitting and T9/10 as not; `spring_fit2.py` -> `data/spring_fit2.json` `sweep["plus_32_40|best_fit|1200"].levels` has no side unit at L4/5 and a side unit at T9/10 (site `side0`, which `spring_room.py` did not search). Neither script reconciles the other, so the side-bend fit at L4/5 is unresolved.
check: data/spring_room.json :: summary_by_t_full["1200"].levels_lb_fit[5] == "L4/5"
check: data/spring_room.json :: summary_by_t_full["1200"].levels_lb_fit[0] == "T10/11"
check: data/spring_fit2.json :: sweep["plus_32_40|best_fit|1200"].levels["L4/5"].lb == null
check: data/spring_fit2.json :: sweep["plus_32_40|best_fit|1200"].levels["T9/10"].lb.site == "side0"

### Alternatives (A2 leaf, A3 lever profile and progressive)

C21: A2, a bending leaf, is not a candidate. `springs.py` -> `data/springs.json` `A2.variants`: one glass leaf at 1200 N strains to 1.7 % over the full range against an unsourced 1.5 % static limit (fails); two glass leaves pass strain (1.35 %) but the cable factor falls to 0.21 and the full-side tension on the right tendon reaches 35025 N. Four steel leaves strain 0.62 % against 0.60 % (fails). The "junction" leaf variants score exactly as A1 (cable factor 4.06, 9.47 deg) because their leaf stack thickness is 0.0 mm: they are A1 with no leaf.
check: data/springs.json :: A2.variants["leaf|invivo|1200|gfrp|1|alone"].leaf_strain_full_range_max == 0.017
check: data/springs.json :: A2.variants["leaf|invivo|1200|gfrp|1|alone"].leaf_static_limit == 0.015
check: data/springs.json :: A2.variants["leaf|invivo|1200|gfrp|1|alone"].leaf_strain_pass == false
check: data/springs.json :: A2.variants["leaf|invivo|1200|gfrp|2|alone"].leaf_strain_full_range_max == 0.0135
check: data/springs.json :: A2.variants["leaf|invivo|1200|gfrp|2|alone"].cable_factor_min == 0.21
check: data/springs.json :: A2.variants["leaf|invivo|1200|gfrp|2|alone"].full_side_tension_n.right == 35025
check: data/springs.json :: A2.variants["leaf|invivo|1200|steel|4|alone"].leaf_strain_full_range_max == 0.0062
check: data/springs.json :: A2.variants["leaf|invivo|1200|steel|4|alone"].leaf_static_limit == 0.0060
check: data/springs.json :: A2.variants["leaf|invivo|1200|gfrp|2|junction"].cable_factor_min == 4.06
check: data/springs.json :: A2.variants["leaf|invivo|1200|gfrp|2|junction"].worst_redistribution_deg == 9.47
check: data/springs.json :: A2.variants["leaf|invivo|1200|gfrp|2|junction"].leaf_stack_t_mm_max == 0.0
check: data/springs.json :: recommended.label == "A1|invivo|1200"
nocheck: 1200 N is the T_full setting named in the keys

C22: A3, a progressive (knee) spring, improves shape but breaks the cables and the pivot. `springs.py` -> `data/springs.json` `A3.progressive["knee|invivo|1200|0.5|5"]`: 7.12 deg / 15.77 mm in vivo, under 16 mm of chest shift, but the cable factor is 1.20 (bar 4.0), the peak front tension 12460 N and the peak pivot load 19430 N. With levers added (`A3.combinations`) 7.34 deg, peak pivot pressure 83.8 MPa and a lowest pivot load of -1849 N (lift-off). Per-level lever profiles gain -0.20 deg in vivo and 1.49 deg on round 2's basis (`A3.lever_gain`).
check: data/springs.json :: A3.progressive["knee|invivo|1200|0.5|5"].worst_redistribution_deg == 7.12
check: data/springs.json :: A3.progressive["knee|invivo|1200|0.5|5"].worst_chest_shift_mm == 15.77
check: data/springs.json :: A3.progressive["knee|invivo|1200|0.5|5"].cable_factor_min == 1.20
check: data/springs.json :: constants.cable_factor_min.value == 4.0
check: data/springs.json :: A3.progressive["knee|invivo|1200|0.5|5"].peak_tension_n.front == 12460
check: data/springs.json :: A3.progressive["knee|invivo|1200|0.5|5"].peak_N_pivot_n == 19430
check: data/springs.json :: A3.combinations["combo|invivo|1200|levers + knee 0.5 x5"].worst_redistribution_deg == 7.34
check: data/springs.json :: A3.combinations["combo|invivo|1200|levers + knee 0.5 x5"].pressure_peak_mpa == 83.8
check: data/springs.json :: A3.combinations["combo|invivo|1200|levers + knee 0.5 x5"].lowest_N_pivot_n == -1849
check: data/springs.json :: A3.lever_gain["invivo|1200"].redistribution_gain_deg == -0.20
check: data/springs.json :: A3.lever_gain["round2|1200"].redistribution_gain_deg == 1.49
check: data/springs.json :: constants.reference_chest_shift_mm.value == 16

## B. Twist joint

C23: The twist axis at T8/9 is derived from the bone, but the derivation methods spread widely. `twist_design.py` -> `data/twist_design.json` `axis`: the fitted circle centre at T8/9 sits 2.98 mm forward and 2.05 mm left of the reference, the methods disagree by 17.2 mm, and the axis leans 11.8 deg from vertical. The spread is 11.7 mm at T7/8 and 15.0 mm at T9/10. The body is 14.35 mm half-deep at T8/9, so the method spread is larger than the half-depth. The literature gives the axis only qualitatively (Xia 2010 is not in Joe's folder).
check: data/twist_design.json :: axis["T8/9"].fit.circle_centre_ap_ml_mm[0] == 2.98
check: data/twist_design.json :: axis["T8/9"].fit.circle_centre_ap_ml_mm[1] == -2.05
check: data/twist_design.json :: axis["T8/9"].fit.methods_distance_mm == 17.2
check: data/twist_design.json :: axis["T8/9"].angle_to_vertical_deg == 11.8
check: data/twist_design.json :: axis["T7/8"].fit.methods_distance_mm == 11.7
check: data/twist_design.json :: axis["T9/10"].fit.methods_distance_mm == 15.0
check: data/twist_design.json :: axis_statement.levels["T8/9"].body_half_depth_mm == 14.35
nocheck: Xia 2010 is a citation (inputs/literature/index.md)

C24: The joint is built for 30.9 deg each way, with the stop at 32.9 deg. `twist_design.py` -> `data/twist_design.json` `range`: the design range is the high end of the primary T1-S1 twist range (28.9 to 30.9 deg, C51), because the levels below are locked and the joint carries all of T1-S1 [design]. If the column below twisted passively the joint would need 15.8 to 17.8 deg. Walking humans twist the thorax against the pelvis 7.2 to 7.65 deg each way (`fetch-summary`). Round 2 and the ticket used 33 deg, which is unsourced and 6.8 to 14.2 % over the primary figure.
check: data/twist_design.json :: range.design_range_each_way_deg == 30.9
check: data/twist_design.json :: range.stop_deg == 32.9
check: data/rom.json :: ar_t1_s1.t1_s1_each_way_deg[0] == 28.9
check: data/twist_design.json :: range.joint_if_column_twists_passively_deg[0] == 15.8
check: data/twist_design.json :: range.joint_if_column_twists_passively_deg[1] == 17.8
check: data/twist_design.json :: range.walking_human_each_way_deg[0] == 7.2
check: data/twist_design.json :: range.walking_human_each_way_deg[1] == 7.65
check: data/twist_design.json :: range.walking_human_tag == "fetch-summary"
check: data/rom.json :: ar_t1_s1.round2_figure_deg == 33
check: data/rom.json :: ar_t1_s1.round2_figure_pct_over_primary[0] == 6.8
check: data/rom.json :: ar_t1_s1.round2_figure_pct_over_primary[1] == 14.2

C25: The twist torque at the joint is well above the ticket's 17 N m. `twist_design.py` -> `data/twist_design.json` `levels["T8/9"]`: about the joint axis the unfactored twist is 29.3 N m, 1.72 times the ticket's 17 N m; with the package's 1.5 factor applied to twist as well as bend it is 44.0 N m, 2.59 times. The ticket's 17 N m is the twist about the trunk axis at T12/L1, which the package reproduces (17.2 N m); about the joint axis at T12/L1 it is 34.3 N m. The bend at T8/9 is 60.6 N m unfactored and 90.8 N m factored. The loads match the sim's tj rows over 216 static cases to 0.0005 N m. P1's early estimate of the factored bend, 178.6 N m, was about twice the final figure.
check: data/twist_design.json :: levels["T8/9"].loads_unfactored.twist_nm == 29.3
check: data/twist_design.json :: levels["T8/9"].loads_unfactored.twist_nm / 17 == 1.72
check: data/twist_design.json :: levels["T8/9"].loads.twist_nm == 44.0
check: data/twist_design.json :: levels["T8/9"].loads.twist_nm / 17 == 2.59
check: data/twist_design.json :: loads_detail["T12/L1"].loads.unfactored.twist_about_trunk_axis_nm == -17.2
check: data/twist_design.json :: loads_detail["T12/L1"].loads.unfactored.twist_nm == 34.3
check: data/twist_design.json :: levels["T8/9"].loads_unfactored.bend_resultant_nm == 60.6
check: data/twist_design.json :: levels["T8/9"].loads.bend_resultant_nm == 90.8
check: data/twist_design.json :: cross_check_tj.static_cases == 216
check: data/twist_design.json :: cross_check_tj.static_max_abs_diff_nm == 0.0005
check: data/p1_explore.json :: twist_loads[1].bend_x1_5_nm == 178.6
check: data/p1_explore.json :: twist_loads[1].ax_nm == 17.0
nocheck: the ticket's figures (17 N m twist, the 1.5 factor on bends) are in the ticket's B section, line "Loads at the joint level"

C26: Two `6805-2RS` deep-groove bearings 45 mm apart carry the joint, on fetch-summary ratings. `twist_design.py` -> `data/twist_design.json` `loads_detail["T8/9"]`, `twist_fit.py` -> `data/twist_choice.json` `recommended`: 45 mm is the least spacing that passes, 60 mm the least for a static safety factor of 2. At 45 mm the factored peak radial load is 1973 N, the static factor 1.60 against a 1.5 bar, the life ratio 15.8, friction 0.068 N m. The C0 rating (3.15 kN) is `fetch-summary` from NSK product pages; no maker PDF was read.
check: data/twist_design.json :: loads_detail["T8/9"].sizing["6805"].smallest_passing_spacing_mm == 45
check: data/twist_design.json :: loads_detail["T8/9"].sizing["6805"].smallest_spacing_s0_2_mm == 60
check: data/twist_design.json :: loads_detail["T8/9"].options["B1-6805x2-s45"].housing.peak_radial_factored_n == 1973
check: data/twist_choice.json :: level_table[0].s0 == 1.60
check: data/twist_design.json :: loads_detail["T8/9"].options["B1-6805x2-s45"].life.life_ratio == 15.8
check: data/twist_design.json :: loads_detail["T8/9"].options["B1-6805x2-s45"].friction_torque_nm == 0.068
check: data/bearing_catalogue.json :: deep_groove[2].C0_r_kn == 3.15
check: data/bearing_catalogue.json :: deep_groove[2].tag == "fetch-summary"
check: data/twist_choice.json :: recommended.bearings[0].tag == "fetch-summary"
nocheck: the 1.5 static factor bar is twist_choice.json gates.G5.criterion text ("s0 >= 1.5 on x1.5 loads")

C27: A thin-section ring is the runner-up, on an unsourced rating rule. `twist_fit.py` -> `data/twist_choice.json` `thin_ring`, `twist_design.py` -> `data/twist_design.json`: the `CSXA020` ring gives a static factor of 4.39 and `CSXA025` 6.23, but the moment rating is not published in what was read (`bearing_catalogue.json` `thin_section[].moment_rating` null) and the factor uses an unsourced composite rule. It departs 24.25 mm from the bone against the 6805 pair's 10.5 mm.
check: data/twist_design.json :: loads_detail["T8/9"].options["B2-CSXA020"].s0 == 4.39
check: data/twist_design.json :: loads_detail["T8/9"].options["B2-CSXA025"].s0 == 6.23
check: data/bearing_catalogue.json :: thin_section[0].moment_rating == null
check: data/twist_choice.json :: thin_ring.departure_from_bone_mm == 24.25
check: data/twist_choice.json :: level_table[0].departure_from_bone_mm == 10.5
nocheck: 6805 is a bearing designation

C28: T8/9 is the chosen level; T9/10 fails the rib gate and crosses the ticket's Frozen wording. `twist_fit.py` -> `data/twist_choice.json` `level_table`: T8/9 ranks first (4 ribs crossing, 41.6 cubic mm of spinous cut, rib gate 1.94 mm); T7/8 second (6 ribs, 107 cubic mm of spinous cut); T9/10 third with a rib gap of 0.23 mm against the 1 mm rule. A joint at T9/10 would also take 6 deg of forward-back bend and 1.6 deg of side bend out of the moving column (`twist_design.json` `t9_10_consequence`).
check: data/twist_choice.json :: level_table[0].level == "T8/9"
check: data/twist_choice.json :: level_table[0].n_ribs_crossing == 4
check: data/twist_choice.json :: level_table[0].spinous_cut_mm3 == 41.6
check: data/twist_choice.json :: level_table[0].rib_gate_mm == 1.94
check: data/twist_choice.json :: level_table[1].n_ribs_crossing == 6
check: data/twist_choice.json :: level_table[1].spinous_cut_mm3 == 107
check: data/twist_choice.json :: level_table[2].rib_gate_mm == 0.23
check: data/twist_choice.json :: level_table[2].fit_gates_pass == false
check: data/twist_choice.json :: level_table[2].frozen_ok == false
check: data/twist_design.json :: t9_10_consequence.fe_total_lost_deg == 6
check: data/twist_design.json :: t9_10_consequence.lb_each_way_lost_deg == 1.6
nocheck: the 1 mm rib clearance rule is twist_choice.json gates.G4.criterion text

C29: The T8/9 shaft leaves the vertebral bodies after 7 of its 77 mm, and the housing enters the canal. `twist_fit.py` -> `data/twist_choice.json` `level_table[0]`, `recommended.housing`: 7.0 mm of the shaft is inside bone and 70.0 mm outside, breaking out at the back. The parts depart 10.5 mm from the bone outline, and the sleeve outline reaches 12.25 mm into the spinal canal's space. G4 passes as worded (not visible, skin clearance 37.0 mm, 18.7 mm under the back envelope) but the ticket's "inside the block" is met only in the sense of not showing.
check: data/twist_choice.json :: level_table[0].shaft_inside_body_mm == 7.0
check: data/twist_choice.json :: level_table[0].shaft_length_total_mm == 77
check: data/twist_choice.json :: level_table[0].shaft_outside_body_mm == 70.0
check: data/twist_choice.json :: level_table[0].shaft_breaks_out_sector == "back"
check: data/twist_choice.json :: level_table[0].departure_from_bone_mm == 10.5
check: data/twist_choice.json :: recommended.housing.outline_per_part.sleeve.canal_intrusion_mm == 12.25
check: data/twist_choice.json :: gates.G4.pass == true
check: data/twist_choice.json :: level_table[0].skin_clearance_mm == 37.0
check: data/twist_choice.json :: level_table[0].under_back_envelope_mm == 18.7

C30: Ribs 9 and 10 have to be re-rooted and cut. `twist_fit.py` -> `data/twist_choice.json` `recommended.ribs`, `recommended.costal_margin`, `level_table[0]`: ribs L9, L10, R9 and R10 cross the joint and ride with the upper piece; their heads are released from the lower vertebrae by cutting 4698 cubic mm in all (1141, 1079, 1210 and 1268 cubic mm; about plus or minus 30 % from the voxel size). The housing runs up to 4.35 mm into the fitted rib heads above (R7). If the ribs flexed with the lower piece instead, the rib 9 front would move 54.2 mm, which the costal margin would tear.
check: data/twist_choice.json :: level_table[0].rib_cut_mm3 == 4698
check: data/twist_choice.json :: recommended.ribs[1].number == 1141
check: data/twist_choice.json :: recommended.ribs[2].number == 1079
check: data/twist_choice.json :: recommended.ribs[7].number == 1210
check: data/twist_choice.json :: recommended.ribs[8].number == 1268
check: data/twist_choice.json :: level_table[0].reroot_max_mm == 4.35
check: data/twist_choice.json :: recommended.costal_margin.L.rib9_front_moves_full_mm == 54.2
nocheck: the plus or minus 30 % is the text of twist_choice.json open[6] (voxel resolution of the rib cut)
nocheck: 9 and 10 are rib numbers

C31: The spinous row jogs 26.8 mm at full twist, and the joint hits the spinous processes inside its range without a cut. `twist_fit.py` -> `data/twist_choice.json` `level_table[0]`: at the chosen axis the upper spinous tip moves sideways 26.8 mm at full twist and 9.0 mm at 10 deg; in vivo the jog at that level is about 2.27 mm (`twist_design_tables.md`). The spinous processes first touch at +24 and -28 deg, inside the 30.9 deg range, so 41.6 cubic mm is cut. `twist-fit/README.md` says "What shows: nothing"; that is the G4 envelope reading, and the jog is a visible departure from a human back. (`twist_design.json` `levels["T8/9"].logistics.jog_mm` gives 26.7 mm at its own axis point.)
check: data/twist_choice.json :: level_table[0].jog_full_mm == 26.8
check: data/twist_choice.json :: level_table[0].jog_10deg_mm == 9.0
check: data/twist_choice.json :: level_table[0].spinous_first_contact_deg.positive == 24
check: data/twist_choice.json :: level_table[0].spinous_first_contact_deg.negative == -28
check: data/twist_design.json :: range.design_range_each_way_deg == 30.9
check: data/twist_choice.json :: level_table[0].spinous_cut_mm3 == 41.6
check: data/twist_design.json :: levels["T8/9"].logistics.jog_mm.full == 26.7
nocheck: the in vivo jog of 2.27 mm at T8/9 is in twist_design_tables.md "Visible jog, ribs" and is not stored in a json key
nocheck: 10 deg is the twist angle named in the key jog_10deg_mm

C32: The column below is kept from twisting by facets with UHMW pads; the dome key fails. `twist_fit.py` -> `data/twist_choice.json` `recommended.anti_twist_below.totals`: the facets leave 1.61 deg of twist play each way, with a worst pad pressure of 34.8 MPa on a 9.07 mm UHMW pad side and up to 16.4 N m of friction against bend (0.86 N m in walking). The dome key's POM slot sees 335 MPa (fails), and a third option (rods) leaves 0.60 deg of play on 5.58 mm rods. This round's first pass had recommended the dome key (`twist_design.json` `lower_column_lock_first_pass`), which the full check overturned.
check: data/twist_choice.json :: recommended.anti_twist_below.totals.a_play_each_way_deg == 1.61
check: data/twist_choice.json :: recommended.anti_twist_below.totals.a_worst_pressure_mpa == 34.8
check: data/twist_choice.json :: recommended.anti_twist_below.totals.a_worst_uhmw_side_mm == 9.07
check: data/twist_choice.json :: recommended.anti_twist_below.totals.a_worst_bend_friction_nm == 16.4
check: data/twist_choice.json :: recommended.anti_twist_below.totals.a_worst_walking_bend_friction_nm == 0.86
check: data/twist_choice.json :: recommended.anti_twist_below.totals.b_worst_pom_slot_mpa == 335
check: data/twist_choice.json :: recommended.anti_twist_below.totals.b_all_pass == false
check: data/twist_choice.json :: recommended.anti_twist_below.totals.c_play_each_way_deg == 0.60
check: data/twist_choice.json :: recommended.anti_twist_below.totals.c_worst_rod_d_mm == 5.58

C33: The drive needs 44.0 N m with a stop force of 1759 N at 25 mm. `twist_fit.py` -> `data/twist_choice.json` `recommended.drive`: factored torque 44.0 N m (walking p95 only 2.28 N m), the stop at 32.9 deg takes 1759 N at a 25 mm radius. The shaft is a bought hardened steel tube 25 mm across with a 16 mm bore, at 71.5 MPa against 226.7 MPa allowed; misalignment 1.37 arcmin.
check: data/twist_choice.json :: recommended.drive.factored_torque_nm == 44.0
check: data/twist_choice.json :: recommended.drive.walking_torque_p95_nm == 2.28
check: data/twist_choice.json :: recommended.drive.stop_deg == 32.9
check: data/twist_choice.json :: recommended.drive.stop_force_n == 1759
check: data/twist_choice.json :: recommended.drive.stop_radius_mm == 25
check: data/twist_choice.json :: recommended.shaft.od_mm == 25
check: data/twist_choice.json :: recommended.shaft.bore_mm == 16
check: data/twist_choice.json :: recommended.shaft.von_mises_mpa == 71.5
check: data/twist_choice.json :: recommended.shaft.allow_mpa == 226.7
check: data/twist_choice.json :: recommended.shaft.misalignment_arcmin == 1.37

C34: The wiring sheaf twists faster through the shaft than an unsourced cable rating allows. `twist_fit.py` -> `data/twist_choice.json` `recommended.drive.sheaf`: over the 77 mm of shaft the sheaf twists 427 deg per m each way against a recalled 180 deg per m; meeting it needs 182.8 mm between clamps. The 16 mm bore passes a 10 mm and a 12 mm sheaf by diameter. G5 for the joint passes without this check (C60).
check: data/twist_choice.json :: recommended.drive.sheaf.shaft_length_above_clamp_mm == 77
check: data/twist_choice.json :: recommended.drive.sheaf.twist_deg_per_m_each_way == 427
check: data/twist_choice.json :: recommended.drive.sheaf.rating_deg_per_m_unsourced == 180
check: data/twist_choice.json :: recommended.drive.sheaf.free_length_needed_mm == 182.8
check: data/twist_choice.json :: recommended.drive.sheaf.passes_rating_over_shaft == false
check: data/twist_choice.json :: recommended.drive.sheaf.bore_mm == 16
check: data/twist_choice.json :: recommended.drive.sheaf.passes_10mm == true
check: data/twist_choice.json :: recommended.drive.sheaf.passes_12mm == true
nocheck: 10 and 12 mm are the sheaf diameters named in passes_10mm and passes_12mm

C35: The milled sleeve cannot hold the bearing maker's fit, and the two reports disagree on the setup. `twist_fit.py` -> `data/twist_choice.json` `recommended.housing`: the maker's N7 fit is beyond the mill (`mill_holds_maker_fit` false), so the bore is a 37.00 to 37.06 mm clearance fit with a retainer compound, in a 43 mm sleeve. `twist_choice.json` `gates.G1` says both bores are cut in one setup and wait on nothing; `bom.py` -> `data/bom.json` `findings[3]` says the far seat at 55.0 mm is out of the 10 mm tool's 40 mm reach, so the bores are cut from both ends and coaxiality waits on the adr-0022 T3 flip test.
check: data/twist_choice.json :: recommended.housing.mill_holds_maker_fit == false
check: data/twist_choice.json :: recommended.housing.sleeve_od_mm == 43
nocheck: the 37.00 to 37.06 mm bore and N7 are in recommended.housing.remedy and maker_fit text; 55.0, 10 and 40 mm are in the text of bom.json findings[3]

## C. Detail of the lead column

C36: Moving the pivots fixes the seat fit at every level. `detail.py` -> `data/detail.json` `pivot_fit`: with round 2's centred seats 7 levels fail, worst margin -3.47 mm; with the pivots moved forward by up to 1.75 mm (and at L5/S1 dropped 1.0 mm into S1) every level fits at a margin of 0.0 mm. At L1/2 the sphere radius drops to 11.5 mm and the standing pressure at 2782 N rises to 10.91 MPa.
check: len(data/detail.json :: pivot_fit.levels_failing_before) == 7
check: data/detail.json :: pivot_fit.worst_margin_before_mm == -3.47
check: data/detail.json :: pivot_fit.worst_margin_chosen_mm == 0.0
check: data/detail.json :: pivot_fit.levels[4].chosen.ap_mm == 1.75
check: data/detail.json :: pivot_fit.levels[8].chosen.pivot_drop_mm == 1.0
check: data/detail.json :: pivot_fit.levels[4].chosen.r_p_mm == 11.5
check: data/detail.json :: pivot_fit.levels[4].chosen.pressure_standing_mpa == 10.91
check: data/detail.json :: headline.old.standing_squeeze_n == 2782

C37: The lever ratio holds in the facet windows, but the tendon bosses stick out of the vertebra and the canal is touched. `detail.py` -> `data/detail.json` `levers`, `gates.G4`: front/back 0.57 holds at every level (a free fit would give 0.53); if the front boss centre may sit only 4.5 mm off the bone surface, the ratio does not hold everywhere. The largest boss protrusion is 17.9 mm against a 10 mm allowance [design], and the least gap to the canal is -1.17 mm. G4 fails.
check: data/detail.json :: levers.ratio_held_everywhere == true
check: data/detail.json :: levers.rho == 0.57
check: data/detail.json :: levers.free_rho_on_r2_grid == 0.53
check: data/detail.json :: levers.allowance_on_boss_surface.front_boss_centre_max_mm == 4.5
check: data/detail.json :: levers.allowance_on_boss_surface.ratio_holds_everywhere == false
check: data/detail.json :: gates.G4.tendon_bosses.largest_protrusion_mm == 17.9
check: data/detail.json :: clearances.boss_max_mm == 10
check: data/detail.json :: gates.G4.canal.least_gap_mm == -1.17
check: data/detail.json :: gates.G4.pass == false

C38: The moved pivots need more preload, and the standing squeeze rises to 2941 N. `detail.py` -> `data/detail.json` `headline`: under round 2's preload rule (least grid preload with a 300 N floor, both nod bars, zero dead band) the new levers need back 941 / front 1400 / side 300 N, standing squeeze 2941 N (round 2: 2782 N), peak 3269 N (3110), cable factor 6.03, nod -0.51 deg upright, pivot pressure 10.19 MPa standing and 14.69 MPa peak at sphere radius 12. Round 2's gate list at this preload still names G2, G4, G5 pivot pressure, G5 core plate and G5 print remaining (`fails`); the core plate entry is round 2's 3 mm plate, which C43 replaces. The spring results in A (C5 to C22) were computed with round 2's levers and preloads, not these.
check: data/detail.json :: headline.new_rule_j6.preload.back == 941
check: data/detail.json :: headline.new_rule_j6.preload.front == 1400
check: data/detail.json :: headline.new_rule_j6.preload.side == 300
check: data/detail.json :: headline.new_rule_j6.standing_squeeze_n == 2941
check: data/detail.json :: headline.old.standing_squeeze_n == 2782
check: data/detail.json :: headline.new_rule_j6.peak_squeeze_n == 3269
check: data/detail.json :: headline.old.peak_squeeze_n == 3110
check: data/detail.json :: headline.new_rule_j6.cable_factor_min_x1_12 == 6.03
check: data/detail.json :: headline.new_rule_j6.fails[4] == "G5 print_remaining"
check: data/detail.json :: headline.new_rule_j6.nod_gov_upright_deg == -0.51
check: data/detail.json :: headline.new_rule_j6.pivot_pressure_standing_mpa == 10.19
check: data/detail.json :: headline.new_rule_j6.pivot_pressure_peak_mpa == 14.69
check: data/springs.json :: constants.r_p_mm.value == 12
nocheck: 2 and 3 in "round 2's 3 mm plate" are the round number and round 2's plate thickness (dg-006 C14)

C39: The pivot pressure fails POM's limit, and three different POM limits are in use. `detail.py` -> `data/detail.json` `pivot_pressure_new`, `gates.G5.pivot_pressure`: with the moved pivots at 2941 N the largest standing pressure is 11.53 MPa and the peak 16.06 MPa. The gate uses round 2's 10 MPa [design, unsourced] and fails. `materials.py` -> `data/materials.json` gives POM-C 11.18 MPa (ISO 604 route) and 11.66 MPa (own creep route), both `fetch-summary`; 11.53 passes the second and fails the first.
check: data/detail.json :: pivot_pressure_new.largest_standing_mpa == 11.53
check: data/detail.json :: pivot_pressure_new.largest_peak_mpa == 16.06
check: data/detail.json :: pivot_pressure_new.pom_long_term_r2_mpa == 10
check: data/detail.json :: gates.G5.pivot_pressure.pass == false
check: data/materials.json :: pivot_cup_verdict[1].long_term_allow_mpa == 11.18
check: data/materials.json :: pivot_cup_verdict[0].long_term_allow_mpa == 11.66
check: data/materials.json :: pivot_cup_verdict[0].tag == "fetch-summary"
check: data/detail.json :: headline.new_rule_j6.standing_squeeze_n == 2941
nocheck: ISO 604 is a standard's name

C40: "POM-C fails with the spring squeeze" rests on the lead's allowances, not on a computed spring set. `materials.py` -> `data/materials.json` `pivot_cup_verdict`, `load_case`: at round 2's 9.6 MPa POM-C is at 0.82 to 0.86 of its limit; with the lead's brief's spring allowance of +36 % it is at 1.12 to 1.17 and with +58 % at 1.30 to 1.36 (fails). The springs computed in A add 2.4 % to the largest standing pivot load (2848 over 2782 N, C7); the front set in C18 reaches 11.62 MPa. On the ISO 604 route POM-C passes only if the springs add less than about 16 % to round 2's 9.6 MPa.
check: data/materials.json :: load_case.p_stand_mpa == 9.6
check: data/materials.json :: pivot_cup_verdict[0].ratio_at_9_6 == 0.82
check: data/materials.json :: pivot_cup_verdict[1].ratio_at_9_6 == 0.86
check: data/materials.json :: load_case.spring_allowance["36pct"] == 0.36
check: data/materials.json :: pivot_cup_verdict[0].ratio_at_spring_36pct == 1.12
check: data/materials.json :: pivot_cup_verdict[1].ratio_at_spring_36pct == 1.17
check: data/materials.json :: load_case.spring_allowance["58pct"] == 0.58
check: data/materials.json :: pivot_cup_verdict[0].ratio_at_spring_58pct == 1.30
check: data/materials.json :: pivot_cup_verdict[1].ratio_at_spring_58pct == 1.36
check: data/springs.json :: recommended.summary.standing_N_pivot_largest_n / data/springs.json :: recommended.summary.standing_tendon_squeeze_n - 1 == 0.024
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot.largest_standing_mpa == 11.62
check: data/materials.json :: pivot_cup_verdict[1].long_term_allow_mpa / 9.6 - 1 == 0.16
nocheck: load_case.source reads "lead's brief (round 2 leadcheck)"
check: data/springs.json :: recommended.summary.standing_N_pivot_largest_n == 2848
check: data/springs.json :: recommended.summary.standing_tendon_squeeze_n == 2782
nocheck: ISO 604 is a standard's name

C41: The cup material moves to Ertalyte TX (PET-P), on borrowed and recalled numbers. `bom.py` -> `data/bom.json` `meta.cup_material`, `materials.py` -> `data/materials.json`: the rule [design] takes the first of POM-C, Ertalyte TX and bearing PEEK whose worst long-term allowable covers 11.53 MPa; POM-C's worst is 11.18 (fails), Ertalyte TX 15.07 (passes, ratio 0.64 at 9.6 MPa) and is chosen. Its allowable is POM's ISO 604 route scaled to PET-P (tag `borrowed`), and the claim that PET-P creeps less than POM is unsourced. Against the springs' +58 % allowance it is at 1.007 (fails by a hair). Wear on a steel counterface is 16.1 um per million cycles for PET-P against 361.9 for POM-C (`pivot_cup_sliding`, derived from fetch-summary).
check: data/bom.json :: meta.cup_material.chosen == "PET-P (Ertalyte TX)"
check: data/bom.json :: meta.cup_material.largest_standing_mpa == 11.53
check: data/bom.json :: meta.cup_material.candidates[0].long_term_allow_mpa_worst == 11.18
check: data/bom.json :: meta.cup_material.candidates[1].long_term_allow_mpa_worst == 15.07
check: data/materials.json :: pivot_cup_verdict[4].ratio_at_9_6 == 0.64
check: data/materials.json :: pivot_cup_verdict[4].tag == "borrowed"
check: data/materials.json :: pivot_cup_verdict[4].ratio_at_spring_58pct == 1.007
check: data/materials.json :: pivot_cup_sliding.rows[1].wear_um_per_1e6_cycles_at_9_6mpa == 16.1
check: data/materials.json :: pivot_cup_sliding.rows[0].wear_um_per_1e6_cycles_at_9_6mpa == 361.9
check: data/materials.json :: load_case.p_stand_mpa == 9.6
check: data/materials.json :: load_case.spring_allowance["58pct"] == 0.58
nocheck: ISO 604 is a standard's name

C42: No source was found for carbon fibre rubbing on carbon fibre. `materials.py` -> `data/materials.json` `cf_on_cf`: every tribology paper reached tests carbon fibre against metal; `self_mated_source_found` is false. The advice to put a dissimilar pad on one face is unsourced practice.
check: data/materials.json :: cf_on_cf.self_mated_source_found == false
nocheck: no number in the claim; the advice tag is the text of cf_on_cf.advice_tag

C43: The 4 mm end plates pass only on a typical yield that the data source says is not for design. `detail.py` -> `data/detail.json` `gates.G5.end_plates`, `plates`, `height_stack`: at peak load plus 1.6 kN the 4.0 mm 6061 plate sees 169.7 MPa against 184.0 MPa (typical yield 276 MPa over 1.5, `fetch-summary`, "not for design"). On the unsourced specified minimum of 240 MPa the plate needs 5.0 mm. With 5 mm plates the tube has less than the 3 mm spool flag at T10 and T11. Round 2's 3 mm plate reproduces at 583.7 MPa.
check: data/detail.json :: gates.G5.end_plates.thickness_mm == 4.0
check: data/detail.json :: gates.G5.end_plates.stress_mpa == 169.7
check: data/detail.json :: gates.G5.end_plates.limit_mpa == 184.0
check: data/materials.json :: materials.al_6061_t6.yield_mpa.value == 276
check: data/materials.json :: materials.al_6061_t6.yield_mpa.conditions == "AA typical, not for design"
check: data/materials.json :: materials.al_6061_t6.yield_mpa_min.value == 240
check: data/materials.json :: materials.al_6061_t6.yield_mpa_min.tag == "unsourced"
check: data/detail.json :: plates.thinnest_passing_at_peak_plus_1_6kn.al_6061_t6_at_min_spec_yield == 5.0
check: data/detail.json :: height_stack.spool_flag_mm == 3.0
check: data/detail.json :: height_stack.vertebrae_under_flag["5"][1] == "T11"
check: data/detail.json :: plates.r2_reproduction_3mm_with_ring_mpa == 583.7
check: 276 / 1.5 == 184.0
nocheck: 1.6 kN is the plate criterion's added load (gates.G5.end_plates.criterion text)
nocheck: 6061 is the alloy designation

C44: Bushes keep the bearing pressure on the printed tube mouths low; the spinous stop pads collide with the back bosses. `detail.py` -> `data/detail.json` `bushes`, `pads`: an 8 mm bush brings the print bearing pressure to 2.41 MPa standing and 10.58 MPa peak (17.64 MPa peak without a bush). The stop force at flexion is 1428 N. The spinous stop pad overlaps the back tendon bosses at 8 of 9 levels, by up to 2.09 mm (only L1/2 clears, by 0.71 mm). The urethane pad thickness is left open (null).
check: data/detail.json :: bushes.design.od8.print_bearing_standing_mpa == 2.41
check: data/detail.json :: bushes.design.od8.print_bearing_peak_mpa == 10.58
check: data/detail.json :: bushes.unbushed_24mm2_peak_mpa == 17.64
check: data/detail.json :: pads.rows[0].force_used_n == 1428
check: data/detail.json :: pads.plan_clearance_spinous_to_back_bosses[2].clearance_to_back_boss_mm == -2.09
check: data/detail.json :: pads.plan_clearance_spinous_to_back_bosses[4].clearance_to_back_boss_mm == 0.71
check: data/detail.json :: pads.rows[0].pads[0].thickness_mm == null
nocheck: 8 of 9 levels is counted from pads.plan_clearance_spinous_to_back_bosses (one positive entry, L1/2)

C45: Five tube mouths have no room for the cable flare. `detail.py` -> `data/detail.json` `routing`, `gates.G5.cable_bend_radius`: at the 50 mm cable bend radius the flare does not fit half the tube at 5 mouths (G5 cable bend radius fails). The bisected routing has a largest kink of 26.0 deg and a least gap of 3.31 mm; the plain placement had 38.7 deg and 0.44 mm. The worst capstan loss is 0.35 at high friction (back right tendon, back-side pose).
check: data/detail.json :: gates.G5.cable_bend_radius.mouths_failing == 5
check: data/detail.json :: gates.G5.cable_bend_radius.pass == false
check: data/detail.json :: routing.rc_mm == 50
check: data/detail.json :: routing.largest_kink_deg == 26.0
check: data/detail.json :: routing.least_gap_mm == 3.31
check: data/detail.json :: routing_normal_placement.largest_kink_deg == 38.7
check: data/detail.json :: routing_normal_placement.least_gap_mm == 0.44
check: data/detail.json :: routing.worst_capstan.loss_high_mu == 0.35

C46: A 12 mm wiring sheaf needs a larger tube and pushes the pivot pressure higher. `detail.py` -> `data/detail.json` `sheaf`: on round 2's geometry a 12 mm sheaf fails at L1/2, L2/3, L4/5 and L5/S1; with an `18 x 14` mm tube and a 15 mm joint bore it passes, but the standing pivot pressure rises to 12.66 MPa (peak 18.13). The 10 mm sheaf passes in the present tube at 11.53 MPa. The rule is a bend radius of 8 sheaf diameters [design].
check: len(data/detail.json :: sheaf.full["12"].r2_geometry.levels_failing) == 4
check: data/detail.json :: sheaf.chosen["12"].joint_bore_mm == 15
check: data/detail.json :: sheaf.chosen["12"].pivot_pressure.standing_mpa == 12.66
check: data/detail.json :: sheaf.chosen["12"].pivot_pressure.peak_mpa == 18.13
check: data/detail.json :: sheaf.chosen["10"].pivot_pressure.standing_mpa == 11.53
check: data/detail.json :: sheaf.rule_per_d == 8
nocheck: 10 and 12 mm are the sheaf diameters the keys are named for

C47: G1 fails on one feature: the cup pocket depth. `bom.py` -> `data/bom.json` `gates.G1`: of 16 parts checked 15 have a route on Joe's equipment; the cup plate's pocket depth at plus or minus 0.02 mm (a guess in `detail.json`) cannot be held in one setup. Widening it to 0.05 mm would pass, but that is a design change not made here. 13 of 27 feature rows wait on a qualification, across 7 named qualifications.
check: data/bom.json :: gates.G1.result == "FAIL"
check: data/bom.json :: gates.G1.parts_checked == 16
check: data/bom.json :: gates.G1.parts_pass == 15
check: data/bom.json :: gates.G1.result_if_design_change_remedies_accepted == "pass"
check: data/bom.json :: gates.G1.rows_waiting_on_qualification == 13
check: data/bom.json :: gates.G1.rows == 27
check: len(data/bom.json :: gates.G1.qualifications_needed) == 7
nocheck: 0.02 and 0.05 mm are in gates.G1.design_change_remedies text

C48: The tolerance on the tendon tube positions is stated two ways in `detail.json`. `bom.py` -> `data/bom.json` `findings[0]`: the detail status says the tubes need about plus or minus 0.05 mm, while its own numbers allow 0.256 mm all one way (0.313 mm worst mismatch at a 0.2 mm print against a 0.4 mm budget). The BOM uses the numbers.
nocheck: 0.05, 0.256, 0.313, 0.2 and 0.4 mm are in the text of bom.json findings[0]

C49: The BOM has 585 parts and 1.33 kg, and nothing is priced. `bom.py` -> `data/bom.json` `totals`: 585 parts of 66 kinds, 1.326 kg (18.9 % of the mass estimated), 159 custom and 426 bought. The round 2 scope alone is 328 parts and 0.851 kg (round 2 counted 208 parts and 0.858 kg); the twist joint adds 13 parts and 346 g. None of the 16 bought rows is priced. The only prices seen anywhere are on HPC die springs, `fetch-summary` and with no currency stated. Spring units are left out of the totals until the spring set is final.
check: data/bom.json :: totals.parts == 585
check: data/bom.json :: totals.kinds == 66
check: data/bom.json :: totals.mass_kg == 1.326
check: data/bom.json :: totals.mass_kg == 1.33
check: data/bom.json :: totals.mass_estimated_share == 0.189
check: data/bom.json :: totals.custom_parts == 159
check: data/bom.json :: totals.bought_parts == 426
check: data/bom.json :: totals.core_like_round2.parts == 328
check: data/bom.json :: totals.core_like_round2.mass_kg == 0.851
check: data/bom.json :: totals.round2_b_custom_core.parts == 208
check: data/bom.json :: totals.round2_b_custom_core.mass_kg == 0.858
check: data/bom.json :: totals.by_group["6 twist joint"].parts == 13
check: data/bom.json :: totals.by_group["6 twist joint"].mass_g == 346
check: data/bom.json :: totals.bought_rows == 16
check: data/bom.json :: totals.bought_rows_priced == 0

C50: The BOM still lists a dome-key slot in the cup. `bom.py` -> `data/bom.json` `bom[1].item` reads "cup, 3 mm wall, with the dome-key slot", while the anti-twist chosen is the facet lock and the dome key fails (C32).
check: data/bom.json :: bom[1].item == "cup, 3 mm wall, with the dome-key slot"
check: data/twist_choice.json :: level_table[0].anti_twist == "a_facets_uhmw_pad"
nocheck: 3 mm is the cup wall in the quoted item text

## D. Range table

C51: The twist range of T1-S1 is 28.9 to 30.9 deg each way from primary sources, not round 2's 33 deg. `rom.py` -> `data/rom.json` `ar_t1_s1`: Fujimori 2012 measured T1-L1 whole at 24.9 deg against a per-level sum of 21.4; adding Pearcy's lumbar gives 28.9 to 30.9 deg. The per-level sum over T1-S1 is 27.4 deg, of which T1-T9 is 14.3 and T9-S1 13.1 (round 2 used 14.8). V1's column twists 13.1 deg (high 19.2), so a passive column below would leave the joint 15.8 to 17.8 deg.
check: data/rom.json :: ar_t1_s1.fujimori_t1_l1_direct_deg == 24.9
check: data/rom.json :: ar_t1_s1.fujimori_t1_l1_per_level_sum_deg == 21.4
check: data/rom.json :: ar_t1_s1.t1_s1_each_way_deg[0] == 28.9
check: data/rom.json :: ar_t1_s1.t1_s1_each_way_deg[1] == 30.9
check: data/rom.json :: ar_t1_s1.round2_figure_deg == 33
check: data/rom.json :: ar_t1_s1.t1_s1_per_level_sum_deg == 27.4
check: data/rom.json :: ar_t1_s1.t1_t9_per_level_sum_deg == 14.3
check: data/rom.json :: ar_t1_s1.t9_s1_per_level_sum_deg == 13.1
check: data/rom.json :: ar_t1_s1.round2_t9_s1_deg == 14.8
check: data/rom.json :: ar_t1_s1.column_v1_each_way_deg == 13.1
check: data/rom.json :: ar_t1_s1.column_v1_each_way_high_deg == 19.2
check: data/rom.json :: ar_t1_s1.twist_joint_needs_each_way_deg[0] == 15.8
check: data/rom.json :: ar_t1_s1.twist_joint_needs_each_way_deg[1] == 17.8
nocheck: Fujimori 2012 is a citation

C52: The rigid block T1-T9 gives up a large share of human motion. `rom.py` -> `data/rom.json` `zones["T1-T9 (rigid block)"]`: 37 deg of forward-back bend (26.7 % of T1-S1), 9.9 deg of side bend each way (26.2 %) and 14.3 deg of twist each way (52.2 %). The twist joint returns the twist; the bend is not returned.
check: data/rom.json :: zones["T1-T9 (rigid block)"].fe_total_deg.given_up == 37
check: data/rom.json :: zones["T1-T9 (rigid block)"].fe_total_deg.given_up_pct_of_t1_s1 == 26.7
check: data/rom.json :: zones["T1-T9 (rigid block)"].lb_each_way_deg.given_up == 9.9
check: data/rom.json :: zones["T1-T9 (rigid block)"].lb_each_way_deg.given_up_pct_of_t1_s1 == 26.2
check: data/rom.json :: zones["T1-T9 (rigid block)"].ar_each_way_deg.given_up == 14.3
check: data/rom.json :: zones["T1-T9 (rigid block)"].ar_each_way_deg.given_up_pct_of_t1_s1 == 52.2

C53: Round 2's range targets differ from the primary sources by more than 25 % in 14 of 37 rows. `rom.py` -> `data/rom.json` `differences_from_round2`: round 2's junction forward-back totals are 45 % (T9/10), 60 % (T10/11), 68.3 % (T11/12) and 65 % (T12/L1) under the primary figure; its lumbar side bend is 43.3 % over at L4/5 and 73.3 % over at L5/S1. The T9/10 primary forward-back total is 6 deg (`primary`). These are the junction ranges whose stops set the floor in C3.
check: len(data/rom.json :: differences_from_round2) == 37
check: data/rom.json :: differences_from_round2[0].pct == -45.0
check: data/rom.json :: differences_from_round2[3].pct == -60.0
check: data/rom.json :: differences_from_round2[6].pct == -68.3
check: data/rom.json :: differences_from_round2[9].pct == -65.0
check: data/rom.json :: differences_from_round2[28].pct == 43.3
check: data/rom.json :: differences_from_round2[33].pct == 73.3
check: data/rom.json :: in_vivo.fe_total_deg["T9/10"].value == 6
check: data/rom.json :: in_vivo.fe_total_deg["T9/10"].tag == "primary"
nocheck: 14 is the count of over_25pct true in differences_from_round2 (counted by test reading, not a stored key); 25 % is the differences_rule threshold

C54: V1 covers walking side bend but not walking twist on its free levels. `rom.py` -> `data/rom.json` `walking.v1`: the three free levels give 12.6 deg of side bend each way against the gait model's 8.92 deg p95 (covers); they give 4.0 deg of twist each way (7.6 high) against 12.68 to 13.87 deg in the model (does not cover). So the walking twist the model asks for needs the twist joint, not only the free levels. Human thorax-pelvis twist in walking is 7.65 deg each way at 1.4 m/s (`fetch-summary`; `rom-table.md` rounds it to 7.7).
check: data/rom.json :: walking.v1.side_each_way_deg == 12.6
check: data/rom.json :: walking.v1.model_side_p95_max_deg == 8.92
check: data/rom.json :: walking.v1.covers_model_side_p95 == true
check: data/rom.json :: walking.v1.twist_each_way_free_levels_deg == 4.0
check: data/rom.json :: walking.v1.twist_each_way_free_levels_high_deg == 7.6
check: data/rom.json :: walking.v1.model_twist_p95_range_deg[0] == 12.68
check: data/rom.json :: walking.v1.model_twist_p95_range_deg[1] == 13.87
check: data/rom.json :: walking.v1.covers_model_twist_p95_with_free_levels_only == false
check: data/rom.json :: walking.in_vivo.thorax_pelvis_round2.each_way_deg["1.4 m/s"] == 7.65
check: data/rom.json :: walking.in_vivo.thorax_pelvis_round2.tag == "fetch-summary"
nocheck: 1.4 m/s is the gait speed named in the key; 7.7 is the rounded figure printed in rom-table.md

## E. Test plan

C55: The test plan's numbers come from the detail and materials files, at the moved-pivot squeeze. `bom.py` -> `data/bom.json` `test_plan`, `test-plan.md`: the rig squeezes a cup at 2941 N standing (`detail.json` J6), expects a friction torque of 5.29 to 7.76 N m at a friction coefficient of 0.15 to 0.22, and runs a wear test of one million cycles (277.8 h at 1 Hz) on Ertalyte TX, where 16.08 um per million cycles predicts a retension every 331000 cycles. The test triple by stock fit is T10/11 to T12/L1. The Stage 1 unit is not named (null).
check: data/bom.json :: test_plan.squeeze_standing_n == 2941
check: data/bom.json :: test_plan.friction_torque_expected_nm[0] == 5.29
check: data/bom.json :: test_plan.friction_torque_expected_nm[1] == 7.76
check: data/bom.json :: test_plan.mu_range[0] == 0.15
check: data/bom.json :: test_plan.mu_range[1] == 0.22
check: data/bom.json :: test_plan.wear_cycles == 1000000
check: data/bom.json :: test_plan.wear_hours_at_1hz == 277.8
check: data/bom.json :: test_plan.wear_um_per_1e6 == 16.08
check: data/bom.json :: test_plan.retension_cycles_at_predicted_wear == 331000
check: data/bom.json :: test_plan.triple_by_stock_fit[0] == "T10/11"
check: data/bom.json :: test_plan.stage1_unit == null
nocheck: 1 Hz is the cycle rate in the key name wear_hours_at_1hz

## Sources

C56: Nothing from a maker was read in the original, and only one primary-tagged material property exists. `materials.py` -> `data/materials.json` `tag_counts_props`: of the material properties 84 are `fetch-summary`, 12 `unsourced`, 1 `primary` and 1 derived. All 164 spring catalogue rows are `fetch-summary` (`spring_catalogue.json` `n_rows`). The bearing catalogue's `6805` row is `fetch-summary`. The proxy refused direct downloads from every maker host tried (HTTP 403: nsk, skf, schaeffler, kaydon, misumi, ntn, koyo, mcmaster, rs-online, spirol, hpceurope, Mitsubishi Chemical).
check: data/materials.json :: tag_counts_props["fetch-summary"] == 84
check: data/materials.json :: tag_counts_props.unsourced == 12
check: data/materials.json :: tag_counts_props.primary == 1
check: data/materials.json :: tag_counts_props.derived == 1
check: data/spring_catalogue.json :: n_rows == 164
check: data/bearing_catalogue.json :: deep_groove[2].tag == "fetch-summary"
nocheck: HTTP 403 and the host list are from sources/bearings.md, springs.md and materials.md

C57: Every verdict above that depends on an input tagged other than primary, by topic. Springs: every rate, free length, solid height and price (`fetch-summary`); spring life at `10^7` cycles (not read: G5 spring life not shown); glass and steel leaf strain limits (`unsourced`, recalled). Pivot: POM long-term 10 MPa (round 2, [design, unsourced]); POM-C 11.18 / 11.66 MPa (`fetch-summary` plus derived creep factor 0.486); Ertalyte TX and PEEK allowables (`borrowed` from POM's route); wear rates (derived from fetch-summary, steel counterface, not anodised aluminium); peak limit 100 / 1.5 MPa (`unsourced`). Aluminium: 6061 typical yield 276 MPa (`fetch-summary`, not for design) and minimum 240 MPa (`unsourced`). Cable: 4 mm 7x19 break load 8.34 kN (`fetch-summary`). Twist: `6805` ratings (`fetch-summary`), the housing fit table (`fetch-summary`), ISO 286 deviations and the shaft fit (`unsourced`), the hollow shaft's bore (16 mm [design]), the thin-section moment rule (`unsourced`), the cable twist rating 180 deg per m (`unsourced`), walking thorax-pelvis twist 7.2 to 7.65 deg (`fetch-summary`). Range: lumbar forward-back split (`fetch-summary` V1 target) and T1-T9 extension (`unsourced`).
check: data/materials.json :: k_pom.value == 0.486
check: data/materials.json :: cable.steel_7x19.mbl_kn["4.0"] == 8.34
check: data/materials.json :: materials.al_6061_t6.yield_mpa.value == 276
check: data/materials.json :: materials.al_6061_t6.yield_mpa_min.value == 240
check: data/materials.json :: pivot_cup_verdict[1].long_term_allow_mpa == 11.18
check: data/materials.json :: pivot_cup_verdict[0].long_term_allow_mpa == 11.66
check: data/detail.json :: pivot_pressure_new.pom_long_term_r2_mpa == 10
check: data/twist_choice.json :: recommended.drive.sheaf.rating_deg_per_m_unsourced == 180
check: data/twist_choice.json :: recommended.shaft.bore_mm == 16
check: data/twist_design.json :: range.walking_human_each_way_deg[0] == 7.2
check: data/twist_design.json :: range.walking_human_each_way_deg[1] == 7.65
check: data/rom.json :: zones["T1-T9 (rigid block)"].ext_deg.tags[0] == "unsourced"
nocheck: 100 / 1.5 MPa is the peak criterion in springs.json recommended.summary gates text; 4 mm is the cable size key; ISO 286 is a standard's name
nocheck: 6061 is the alloy designation

C58: Several of the ticket's Inputs were not delivered. Papers named in the job and absent from Joe's folder (`inputs/literature/index.md`, "Named in the job but not in the folder"): Morita 2013, Fujii 2007, Huthwelker 2023, Luu 2021, and Pearcy, Portek and Shepherd 1984 (the per-level lumbar flexion and extension split, so that split stays unsourced). Xia 2010 (the lumbar twist axis) is cited but absent. Maker data the ticket asked for (Misumi springs and bearings, INA thin-section, POM and urethane data sheets) was not fetched as PDF: the proxy refused every maker host (C56). Of 39 files in the folder, most hold no spine data.
nocheck: names and years are citations; 39 is the file count stated in inputs/literature/index.md
nocheck: citation years Morita 2013, Fujii 2007, Huthwelker 2023, Luu 2021, Pearcy 1984, Xia 2010

## Gates summary

C59: The lead column, as detailed here, fails G1, G4 and G5, and G2 passes only as zero dead band. G1: FAIL on the cup pocket depth (C47). G2: dead band 0.0 deg, but a bend tendon goes slack at 59.2 N m, so the as-written reading still fails (C8). G3: not computed for the column. G4: FAIL, bosses 17.9 mm out against 10 mm and the canal gap -1.17 mm (C37), plus the spring units that do not fit (C14, C16). G5: FAIL on pivot pressure (11.53 MPa against 10, C39) and cable bend radius (5 mouths, C45); end plates pass only on a typical yield (C43).
check: data/bom.json :: gates.G1.result == "FAIL"
check: data/springs.json :: recommended.summary.g2_dead_band_deg == 0.0
check: data/springs.json :: recommended.summary.g2_first_slack_fe_nm.minus == 59.2
check: data/detail.json :: gates.G4.pass == false
check: data/detail.json :: gates.G4.tendon_bosses.largest_protrusion_mm == 17.9
check: data/detail.json :: clearances.boss_max_mm == 10
check: data/detail.json :: gates.G4.canal.least_gap_mm == -1.17
check: data/detail.json :: gates.G5.pivot_pressure.standing_mpa == 11.53
check: data/detail.json :: gates.G5.cable_bend_radius.mouths_failing == 5

C60: The twist joint's own gates all read pass, with caveats each claim above states. `twist_fit.py` -> `data/twist_choice.json` `gates`: G1 pass (but C35: the BOM says two setups); G2 null (the column's gate, not the joint's; facets leave 1.61 deg of play); G3 pass "on the words" (one retainer compound in one sleeve); G4 pass (not visible, but 10.5 mm off the bone, 12.25 mm into the canal space and a 26.8 mm spinous jog, C29 and C31); G5 pass (bearing static factor 1.60 on `fetch-summary` ratings, and the sheaf twist check, which fails, is not part of G5, C34). `promising` is true. The open list has 8 items.
check: data/twist_choice.json :: gates.G1.pass == true
check: data/twist_choice.json :: gates.G2.pass == null
check: data/twist_choice.json :: recommended.anti_twist_below.totals.a_play_each_way_deg == 1.61
check: data/twist_choice.json :: gates.G3.pass == true
check: data/twist_choice.json :: gates.G4.pass == true
check: data/twist_choice.json :: level_table[0].departure_from_bone_mm == 10.5
check: data/twist_choice.json :: recommended.housing.outline_per_part.sleeve.canal_intrusion_mm == 12.25
check: data/twist_choice.json :: level_table[0].jog_full_mm == 26.8
check: data/twist_choice.json :: gates.G5.pass == true
check: data/twist_choice.json :: level_table[0].s0 == 1.60
check: data/twist_choice.json :: gates.promising.pass == true
check: len(data/twist_choice.json :: open) == 8

## My own limits

C61: What this claims file does not cover. The final spring set (its parts, rates and fit) is left to the lead's block above; no claim here cites the spring set file. The squeeze and pivot pressure are quoted under three conditions (2782 N round 2, 2848 N with the A1 springs, 2941 N with the moved pivots) because no script combines the moved pivots with any spring set. The slider page was checked in node only (C4). The rib cuts carry about plus or minus 30 % from the voxel size (C30). No result here was checked against a built part.
check: data/springs.json :: reference.round2_basis.standing_tendon_squeeze_n == 2782
check: data/springs.json :: recommended.summary.standing_N_pivot_largest_n == 2848
check: data/detail.json :: headline.new_rule_j6.standing_squeeze_n == 2941
nocheck: plus or minus 30 % is twist_choice.json open[6] text
